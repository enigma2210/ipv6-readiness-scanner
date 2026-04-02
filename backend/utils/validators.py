import re
from typing import Optional
from urllib.parse import urlsplit

DOMAIN_PATTERN = re.compile(
    r"^(?=.{1,253}$)(?!-)(?:[a-zA-Z0-9-]{1,63}(?<!-)\.)+[a-zA-Z]{2,63}$"
)
MAX_DOMAIN_LENGTH = 253
MIN_DOMAIN_LABEL_COUNT = 2
MARKDOWN_LINK_PATTERN = re.compile(r"^\[[^\]]*\]\(([^)]+)\)$")
SEPARATOR_PATTERN = re.compile(r"[/?#]", re.IGNORECASE)


def _extract_markdown_link_target(raw_input: str) -> str:
    """Extract URL target from markdown link format when present."""
    match = MARKDOWN_LINK_PATTERN.match(raw_input.strip())
    return match.group(1) if match else raw_input


def _extract_host_component(candidate: str) -> str:
    """Extract host component from URL-like or plain domain-like input."""
    stripped_candidate = candidate.strip()

    if "://" in stripped_candidate:
        parsed = urlsplit(stripped_candidate)
        host_component = parsed.netloc or parsed.path
    else:
        scheme_less_candidate = stripped_candidate[2:] if stripped_candidate.startswith("//") else stripped_candidate
        host_component = SEPARATOR_PATTERN.split(scheme_less_candidate, maxsplit=1)[0]

    host_without_userinfo = host_component.rsplit("@", maxsplit=1)[-1]

    if ":" in host_without_userinfo and host_without_userinfo.count(":") == 1:
        hostname, port = host_without_userinfo.rsplit(":", maxsplit=1)
        if port.isdigit():
            return hostname

    return host_without_userinfo


def normalize_domain(domain: str) -> str:
    """Normalize domain text to a canonical DNS form.

    Args:
        domain: User-provided domain text.

    Returns:
        Lowercase ASCII IDNA domain with protocol, path/query, trailing slash,
        and leading www prefix removed.

    Edge Cases:
        If IDNA encoding fails, returns the normalized Unicode-safe fallback.
    """
    markdown_target = _extract_markdown_link_target(domain)
    extracted_host = _extract_host_component(markdown_target)
    cleaned_domain = extracted_host.strip().strip("'\"").rstrip("/").rstrip(".").lower()

    if cleaned_domain.startswith("www."):
        cleaned_domain = cleaned_domain[4:]

    try:
        return cleaned_domain.encode("idna").decode("ascii")
    except UnicodeError:
        return cleaned_domain


def is_valid_domain(domain: str) -> bool:
    """Validate whether a normalized domain is syntactically valid.

    Args:
        domain: Domain string to validate.

    Returns:
        True when domain satisfies basic DNS naming rules, else False.

    Edge Cases:
        Rejects empty values, single-label names, and empty labels.
    """
    if not domain or not isinstance(domain, str):
        return False
    normalized_domain = normalize_domain(domain)
    if len(normalized_domain) > MAX_DOMAIN_LENGTH:
        return False
    labels = normalized_domain.split(".")
    if len(labels) < MIN_DOMAIN_LABEL_COUNT:
        return False
    if any(len(label) == 0 for label in labels):
        return False
    return bool(DOMAIN_PATTERN.match(normalized_domain))


def normalize_if_valid(domain: str) -> Optional[str]:
    """Normalize and validate a domain in one operation.

    Args:
        domain: User-provided domain text.

    Returns:
        Normalized domain if valid, otherwise None.
    """
    normalized_domain = normalize_domain(domain)
    return normalized_domain if is_valid_domain(normalized_domain) else None
