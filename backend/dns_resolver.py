import logging
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional

import dns.exception
import dns.resolver

from config import ResolverConfig
from constants import (
    DEFAULT_RESOLVER_LIFETIME_SECONDS,
    DEFAULT_RESOLVER_TIMEOUT_SECONDS,
    DEFAULT_RESOLVERS,
    KEY_ATTEMPT_COUNT,
    KEY_DATA,
    KEY_DEBUG,
    KEY_ERRORS,
    KEY_FINAL_RESOLVER,
    KEY_RESOLVERS_TRIED,
    KEY_STATUS,
)
from utils.logger import get_logger, log_event


class DNSStatus:
    """Canonical DNS status values used across outputs."""

    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    NXDOMAIN = "NXDOMAIN"
    ERROR = "ERROR"


@dataclass
class DNSQueryResult:
    """Structured DNS query result used by analyzer and exporters."""

    status: str
    data: List[str] = field(default_factory=list)
    resolver: Optional[str] = None
    attempts: int = 0
    resolvers_tried: List[str] = field(default_factory=list)
    errors: List[Dict[str, str]] = field(default_factory=list)

    def to_structured(self) -> Dict[str, object]:
        """Serialize to structured output format with debug section."""
        return {
            KEY_STATUS: self.status,
            KEY_DATA: self.data,
            KEY_DEBUG: {
                KEY_RESOLVERS_TRIED: self.resolvers_tried,
                KEY_FINAL_RESOLVER: self.resolver,
                KEY_ATTEMPT_COUNT: self.attempts,
                KEY_ERRORS: self.errors,
            },
        }

    def to_raw(self) -> Dict[str, object]:
        """Serialize full dataclass payload for audit-level output."""
        return asdict(self)


class DNSResolver:
    """Resolve DNS record types with retryable multi-resolver behavior."""

    def __init__(
        self,
        resolvers: Optional[List[str]] = None,
        timeout: float = DEFAULT_RESOLVER_TIMEOUT_SECONDS,
        lifetime: float = DEFAULT_RESOLVER_LIFETIME_SECONDS,
    ) -> None:
        """Initialize resolver runtime settings.

        Args:
            resolvers: Ordered resolver IP list.
            timeout: Timeout per resolver attempt.
            lifetime: Lifetime bound per resolver query.
        """
        self.resolvers = resolvers or DEFAULT_RESOLVERS
        self.config = ResolverConfig(timeout_seconds=timeout, lifetime_seconds=lifetime)
        self.logger = get_logger("dns_resolver")

    def _format_answer(self, answer: dns.resolver.Answer, record_type: str) -> List[str]:
        """Convert DNS answer objects into stable string values."""
        formatted_records: List[str] = []

        for rdata in answer:
            if record_type == "AAAA":
                formatted_records.append(getattr(rdata, "address", str(rdata)))
            elif record_type == "MX":
                exchange = str(getattr(rdata, "exchange", "")).rstrip(".")
                preference = getattr(rdata, "preference", "")
                formatted_records.append(f"{preference} {exchange}".strip())
            else:
                formatted_records.append(str(rdata))

        return formatted_records

    def _create_dns_resolver(self, resolver_ip: str) -> dns.resolver.Resolver:
        """Build a configured dnspython resolver instance for one nameserver."""
        dns_client = dns.resolver.Resolver(configure=False)
        dns_client.nameservers = [resolver_ip]
        dns_client.timeout = self.config.timeout_seconds
        dns_client.lifetime = self.config.lifetime_seconds
        return dns_client

    def _build_error_info(self, resolver_ip: str, error: Exception) -> Dict[str, str]:
        """Build a normalized error record for audit output."""
        return {
            "resolver": resolver_ip,
            "error_type": type(error).__name__,
            "error": str(error),
        }

    def _build_result(
        self,
        *,
        status: str,
        data: List[str],
        resolver: Optional[str],
        attempts: int,
        resolvers_tried: List[str],
        errors: List[Dict[str, str]],
    ) -> DNSQueryResult:
        """Create a DNSQueryResult from shared fields."""
        return DNSQueryResult(
            status=status,
            data=data,
            resolver=resolver,
            attempts=attempts,
            resolvers_tried=resolvers_tried,
            errors=errors,
        )

    def resolve(self, domain: str, record_type: str) -> DNSQueryResult:
        """Resolve one DNS record type with ordered resolver retries.

        Args:
            domain: Target domain.
            record_type: Record type such as AAAA or MX.

        Returns:
            DNSQueryResult with status, data, and debug metadata.

        Edge Cases:
            NXDOMAIN is only emitted from explicit dnspython NXDOMAIN exceptions.
            Timeout and resolver failures are retried and become ERROR if exhausted.
        """
        resolver_errors: List[Dict[str, str]] = []
        resolvers_tried: List[str] = []
        attempt_count = 0

        for resolver_ip in self.resolvers:
            attempt_count += 1
            resolvers_tried.append(resolver_ip)
            dns_client = self._create_dns_resolver(resolver_ip)

            log_event(
                self.logger,
                logging.INFO,
                "dns_query_attempt",
                domain=domain,
                record_type=record_type,
                resolver=resolver_ip,
                attempt=attempt_count,
            )

            try:
                dns_response = dns_client.resolve(domain, record_type)
                response_data = self._format_answer(dns_response, record_type)

                log_event(
                    self.logger,
                    logging.INFO,
                    "dns_query_success",
                    domain=domain,
                    record_type=record_type,
                    resolver=resolver_ip,
                    resolved_addresses=response_data,
                )

                return self._build_result(
                    status=DNSStatus.FOUND,
                    data=response_data,
                    resolver=resolver_ip,
                    attempts=attempt_count,
                    resolvers_tried=resolvers_tried,
                    errors=resolver_errors,
                )
            except dns.resolver.NoAnswer as exc:
                log_event(
                    self.logger,
                    logging.INFO,
                    "dns_no_answer",
                    domain=domain,
                    record_type=record_type,
                    resolver=resolver_ip,
                    error=str(exc),
                )
                return self._build_result(
                    status=DNSStatus.NOT_FOUND,
                    data=[],
                    resolver=resolver_ip,
                    attempts=attempt_count,
                    resolvers_tried=resolvers_tried,
                    errors=resolver_errors,
                )
            except dns.resolver.NXDOMAIN as exc:
                # NXDOMAIN is assigned only on an explicit dnspython NXDOMAIN exception.
                # It is never inferred from timeouts, resolver errors, or empty responses.
                log_event(
                    self.logger,
                    logging.INFO,
                    "dns_nxdomain",
                    domain=domain,
                    record_type=record_type,
                    resolver=resolver_ip,
                    error=str(exc),
                )
                return self._build_result(
                    status=DNSStatus.NXDOMAIN,
                    data=[],
                    resolver=resolver_ip,
                    attempts=attempt_count,
                    resolvers_tried=resolvers_tried,
                    errors=resolver_errors,
                )
            except dns.resolver.Timeout as exc:
                # Timeout is retryable and non-authoritative for existence checks.
                resolver_errors.append(self._build_error_info(resolver_ip, exc))

                log_event(
                    self.logger,
                    logging.WARNING,
                    "dns_timeout",
                    domain=domain,
                    record_type=record_type,
                    resolver=resolver_ip,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )

                log_event(
                    self.logger,
                    logging.WARNING,
                    "dns_retryable_failure",
                    domain=domain,
                    record_type=record_type,
                    resolver=resolver_ip,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )
                continue
            except dns.resolver.NoNameservers as exc:
                # No nameserver response is retryable and non-authoritative.
                resolver_errors.append(self._build_error_info(resolver_ip, exc))
                log_event(
                    self.logger,
                    logging.WARNING,
                    "dns_retryable_failure",
                    domain=domain,
                    record_type=record_type,
                    resolver=resolver_ip,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )
                continue
            except dns.exception.DNSException as exc:
                # Other DNS exceptions remain non-authoritative for record/domain existence.
                # They are treated as retryable failures, ultimately surfacing as ERROR.
                resolver_errors.append(self._build_error_info(resolver_ip, exc))
                log_event(
                    self.logger,
                    logging.WARNING,
                    "dns_general_failure",
                    domain=domain,
                    record_type=record_type,
                    resolver=resolver_ip,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )
                continue

        return self._build_result(
            status=DNSStatus.ERROR,
            data=[],
            resolver=None,
            attempts=attempt_count,
            resolvers_tried=resolvers_tried,
            errors=resolver_errors,
        )
