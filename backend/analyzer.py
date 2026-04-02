from typing import Dict, List, Tuple

from constants import (
    INTERPRETATION_DNS_ERROR,
    INTERPRETATION_DOMAIN_INVALID,
    INTERPRETATION_IPV6_READY_MAIL,
    INTERPRETATION_IPV6_READY_NO_MAIL,
    INTERPRETATION_NO_IPV6_MAIL,
    INTERPRETATION_NO_IPV6_NO_MAIL,
    IPV6_INTERPRETATION_NONE,
    IPV6_INTERPRETATION_SUPPORTED,
    IPV6_INTERPRETATION_WWW_ONLY,
    WWW_AAAA_NOT_CHECKED,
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
    def _build_not_checked_record_structured() -> Dict[str, object]:
        """Build a structured record for lookups intentionally skipped."""
        return {
            "status": WWW_AAAA_NOT_CHECKED,
            "data": [],
            "debug": IPv6DNSReadinessAnalyzer._empty_debug_payload(),
        }

    @staticmethod
    def _build_not_checked_record_raw() -> Dict[str, object]:
        """Build a raw record for lookups intentionally skipped."""
        return {
            "status": WWW_AAAA_NOT_CHECKED,
            "data": [],
            "resolver": None,
            "attempts": 0,
            "resolvers_tried": [],
            "errors": [],
        }

    @staticmethod
    def _final_ipv6_status(root_aaaa_status: str, www_aaaa_status: str) -> str:
        """Compute final IPv6 status from root and fallback www checks."""
        if root_aaaa_status == DNSStatus.FOUND:
            return DNSStatus.FOUND
        if www_aaaa_status == DNSStatus.FOUND:
            return DNSStatus.FOUND
        return DNSStatus.NOT_FOUND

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

    @staticmethod
    def _interpret_ipv6_path(root_aaaa_status: str, www_aaaa_status: str, valid_domain: bool) -> str:
        """Derive IPv6 reachability interpretation for root and www lookup path."""
        if not valid_domain:
            return INTERPRETATION_DOMAIN_INVALID

        if root_aaaa_status == DNSStatus.FOUND:
            return IPV6_INTERPRETATION_SUPPORTED

        if root_aaaa_status == DNSStatus.NOT_FOUND and www_aaaa_status == DNSStatus.FOUND:
            return IPV6_INTERPRETATION_WWW_ONLY

        if root_aaaa_status == DNSStatus.NOT_FOUND and www_aaaa_status == DNSStatus.NOT_FOUND:
            return IPV6_INTERPRETATION_NONE

        if root_aaaa_status == DNSStatus.NXDOMAIN:
            return INTERPRETATION_DOMAIN_INVALID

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
                "root_aaaa": self._build_invalid_record_structured(),
                "www_aaaa": self._build_invalid_record_structured(),
                "mx": self._build_invalid_record_structured(),
                "root_aaaa_status": DNSStatus.ERROR,
                "www_aaaa_status": DNSStatus.ERROR,
                "final_ipv6_status": DNSStatus.ERROR,
                "ipv6_interpretation": INTERPRETATION_DOMAIN_INVALID,
                "interpretation": INTERPRETATION_DOMAIN_INVALID,
            }
            raw = {
                "domain": normalized_domain,
                "aaaa": self._build_invalid_record_raw(),
                "root_aaaa": self._build_invalid_record_raw(),
                "www_aaaa": self._build_invalid_record_raw(),
                "mx": self._build_invalid_record_raw(),
                "root_aaaa_status": DNSStatus.ERROR,
                "www_aaaa_status": DNSStatus.ERROR,
                "final_ipv6_status": DNSStatus.ERROR,
                "ipv6_interpretation": INTERPRETATION_DOMAIN_INVALID,
                "interpretation": INTERPRETATION_DOMAIN_INVALID,
            }
            return structured, raw

        aaaa_result = self.resolver.resolve(normalized_domain, "AAAA")
        root_aaaa_result = aaaa_result
        root_aaaa_status = aaaa_result.status
        www_aaaa_status = WWW_AAAA_NOT_CHECKED
        www_aaaa_result = None

        if root_aaaa_status == DNSStatus.NOT_FOUND:
            www_domain = f"www.{normalized_domain}"
            www_aaaa_result = self.resolver.resolve(www_domain, "AAAA")
            www_aaaa_status = www_aaaa_result.status

        if aaaa_result.status == DNSStatus.NXDOMAIN:
            # Preserve explicit NXDOMAIN from AAAA lookup and avoid inferring MX outcome.
            mx_result = aaaa_result
        else:
            mx_result = self.resolver.resolve(normalized_domain, "MX")

        final_ipv6_status = self._final_ipv6_status(root_aaaa_status, www_aaaa_status)
        interpretation = self._interpret(final_ipv6_status, mx_result.status, is_domain_valid)
        ipv6_interpretation = self._interpret_ipv6_path(root_aaaa_status, www_aaaa_status, is_domain_valid)

        if www_aaaa_result is None:
            www_aaaa_structured = self._build_not_checked_record_structured()
            www_aaaa_raw = self._build_not_checked_record_raw()
        else:
            www_aaaa_structured = www_aaaa_result.to_structured()
            www_aaaa_raw = www_aaaa_result.to_raw()

        structured = {
            "domain": normalized_domain,
            "aaaa": aaaa_result.to_structured(),
            "root_aaaa": root_aaaa_result.to_structured(),
            "www_aaaa": www_aaaa_structured,
            "mx": mx_result.to_structured(),
            "root_aaaa_status": root_aaaa_status,
            "www_aaaa_status": www_aaaa_status,
            "final_ipv6_status": final_ipv6_status,
            "ipv6_interpretation": ipv6_interpretation,
            "interpretation": interpretation,
        }
        raw = {
            "domain": normalized_domain,
            "aaaa": aaaa_result.to_raw(),
            "root_aaaa": root_aaaa_result.to_raw(),
            "www_aaaa": www_aaaa_raw,
            "mx": mx_result.to_raw(),
            "root_aaaa_status": root_aaaa_status,
            "www_aaaa_status": www_aaaa_status,
            "final_ipv6_status": final_ipv6_status,
            "ipv6_interpretation": ipv6_interpretation,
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
