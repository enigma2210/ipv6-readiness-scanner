from typing import Dict, List, Tuple

from constants import (
    INTERPRETATION_DNS_ERROR,
    INTERPRETATION_DOMAIN_INVALID,
    INTERPRETATION_IPV6_READY_MAIL,
    INTERPRETATION_IPV6_READY_NO_MAIL,
    INTERPRETATION_NO_IPV6_MAIL,
    INTERPRETATION_NO_IPV6_NO_MAIL,
)
from dns_resolver import DNSResolver, DNSStatus
from utils.validators import is_valid_domain, normalize_domain


class IPv6DNSReadinessAnalyzer:
    """Analyze IPv6 and mail DNS readiness for one or more domains."""

    def __init__(self, resolver: DNSResolver | None = None) -> None:
        """Initialize analyzer with injectable DNS resolver."""
        self.resolver = resolver or DNSResolver()

    @staticmethod
    def _empty_debug_payload() -> Dict[str, object]:
        """Return an empty debug payload for non-resolved records."""
        return {
            "resolvers_tried": [],
            "final_resolver": None,
            "attempt_count": 0,
            "errors": [],
        }

    @classmethod
    def _build_invalid_record_structured(cls) -> Dict[str, object]:
        """Build a structured record for invalid domain inputs."""
        return {
            "status": DNSStatus.ERROR,
            "data": [],
            "debug": cls._empty_debug_payload(),
        }

    @staticmethod
    def _build_invalid_record_raw() -> Dict[str, object]:
        """Build a raw record for invalid domain inputs."""
        return {
            "status": DNSStatus.ERROR,
            "data": [],
            "resolver": None,
            "attempts": 0,
            "resolvers_tried": [],
            "errors": [],
        }

    @staticmethod
    def _interpret(aaaa_status: str, mx_status: str, valid_domain: bool) -> str:
        """Derive human-readable readiness interpretation from DNS statuses."""
        if not valid_domain:
            return INTERPRETATION_DOMAIN_INVALID

        if aaaa_status == DNSStatus.NXDOMAIN or mx_status == DNSStatus.NXDOMAIN:
            return INTERPRETATION_DOMAIN_INVALID

        if aaaa_status == DNSStatus.ERROR or mx_status == DNSStatus.ERROR:
            return INTERPRETATION_DNS_ERROR

        if aaaa_status == DNSStatus.FOUND and mx_status == DNSStatus.FOUND:
            return INTERPRETATION_IPV6_READY_MAIL

        if aaaa_status == DNSStatus.FOUND and mx_status == DNSStatus.NOT_FOUND:
            return INTERPRETATION_IPV6_READY_NO_MAIL

        if aaaa_status == DNSStatus.NOT_FOUND and mx_status == DNSStatus.FOUND:
            return INTERPRETATION_NO_IPV6_MAIL

        if aaaa_status == DNSStatus.NOT_FOUND and mx_status == DNSStatus.NOT_FOUND:
            return INTERPRETATION_NO_IPV6_NO_MAIL

        return INTERPRETATION_DNS_ERROR

    def analyze_domain(self, domain: str) -> Tuple[Dict[str, object], Dict[str, object]]:
        """Analyze one domain and return both structured and raw outputs.

        Args:
            domain: Input domain text.

        Returns:
            Tuple of structured result and raw result payloads.

        Edge Cases:
            Invalid domains return deterministic ERROR payloads with empty debug traces.
        """
        normalized_domain = normalize_domain(domain)
        is_domain_valid = is_valid_domain(normalized_domain)

        if not is_domain_valid:
            structured = {
                "domain": normalized_domain,
                "aaaa": self._build_invalid_record_structured(),
                "mx": self._build_invalid_record_structured(),
                "interpretation": INTERPRETATION_DOMAIN_INVALID,
            }
            raw = {
                "domain": normalized_domain,
                "aaaa": self._build_invalid_record_raw(),
                "mx": self._build_invalid_record_raw(),
                "interpretation": INTERPRETATION_DOMAIN_INVALID,
            }
            return structured, raw

        aaaa_result = self.resolver.resolve(normalized_domain, "AAAA")

        if aaaa_result.status == DNSStatus.NXDOMAIN:
            # Preserve explicit NXDOMAIN from AAAA lookup and avoid inferring MX outcome.
            mx_result = aaaa_result
        else:
            mx_result = self.resolver.resolve(normalized_domain, "MX")

        interpretation = self._interpret(aaaa_result.status, mx_result.status, is_domain_valid)

        structured = {
            "domain": normalized_domain,
            "aaaa": aaaa_result.to_structured(),
            "mx": mx_result.to_structured(),
            "interpretation": interpretation,
        }
        raw = {
            "domain": normalized_domain,
            "aaaa": aaaa_result.to_raw(),
            "mx": mx_result.to_raw(),
            "interpretation": interpretation,
        }

        return structured, raw

    def analyze_domains(self, domains: List[str]) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
        """Analyze multiple domains sequentially.

        Args:
            domains: Domain list in desired output order.

        Returns:
            Tuple of ordered structured and raw result lists.
        """
        structured_results: List[Dict[str, object]] = []
        raw_results: List[Dict[str, object]] = []

        for domain in domains:
            structured, raw = self.analyze_domain(domain)
            structured_results.append(structured)
            raw_results.append(raw)

        return structured_results, raw_results
