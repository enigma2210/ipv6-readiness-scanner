"""Shared constants for the IPv6 DNS readiness analyzer.

This module centralizes magic values and output keys used across modules
so behavior stays consistent and maintainable.
"""

from typing import Final

DEFAULT_RESOLVERS: Final[list[str]] = ["8.8.8.8", "1.1.1.1", "9.9.9.9"]
DEFAULT_RESOLVER_TIMEOUT_SECONDS: Final[float] = 2.0
DEFAULT_RESOLVER_LIFETIME_SECONDS: Final[float] = 2.0

DEFAULT_MAX_WORKERS: Final[int] = 20
DEFAULT_BATCH_SIZE: Final[int] = 0
DEFAULT_INTER_BATCH_DELAY_SECONDS: Final[float] = 0.0

DEFAULT_OUTPUT_DIR: Final[str] = "output"
DEFAULT_OUTPUT_PREFIX: Final[str] = "ipv6_dns_readiness_report"

KEY_DOMAIN: Final[str] = "domain"
KEY_AAAA: Final[str] = "aaaa"
KEY_MX: Final[str] = "mx"
KEY_STATUS: Final[str] = "status"
KEY_DATA: Final[str] = "data"
KEY_INTERPRETATION: Final[str] = "interpretation"
KEY_DEBUG: Final[str] = "debug"

KEY_RESOLVERS_TRIED: Final[str] = "resolvers_tried"
KEY_FINAL_RESOLVER: Final[str] = "final_resolver"
KEY_ATTEMPT_COUNT: Final[str] = "attempt_count"
KEY_ERRORS: Final[str] = "errors"

INTERPRETATION_IPV6_READY_MAIL: Final[str] = "IPv6 Ready + Mail Configured"
INTERPRETATION_IPV6_READY_NO_MAIL: Final[str] = "IPv6 Ready, No Mail Server"
INTERPRETATION_NO_IPV6_MAIL: Final[str] = "No IPv6, Mail Present (Upgrade Needed)"
INTERPRETATION_NO_IPV6_NO_MAIL: Final[str] = "No IPv6, No Mail (Critical Gap)"
INTERPRETATION_DOMAIN_INVALID: Final[str] = "Domain Invalid"
INTERPRETATION_DNS_ERROR: Final[str] = "DNS Resolution Error"

WWW_AAAA_NOT_CHECKED: Final[str] = "NOT_CHECKED"
IPV6_INTERPRETATION_SUPPORTED: Final[str] = "IPv6 Ready"
IPV6_INTERPRETATION_WWW_ONLY: Final[str] = "IPv6 available via www (CDN)"
IPV6_INTERPRETATION_NONE: Final[str] = "No IPv6 support"
