from pathlib import Path
from typing import Iterable, List, Optional

from utils.validators import normalize_domain


def _deduplicate_preserve_order(domains: Iterable[str]) -> List[str]:
    """Normalize and deduplicate domains while preserving first-seen order.

    Args:
        domains: Iterable of raw domain values.

    Returns:
        Ordered list of unique normalized domains.
    """
    seen = set()
    unique_domains: List[str] = []

    for raw_domain in domains:
        normalized_domain = normalize_domain(raw_domain)
        if normalized_domain and normalized_domain not in seen:
            seen.add(normalized_domain)
            unique_domains.append(normalized_domain)

    return unique_domains


def _iter_file_domains(file_path: Path) -> Iterable[str]:
    """Yield non-empty and non-comment domain lines from a text file.

    Args:
        file_path: Path to the domain input file.

    Yields:
        Raw domain entries, one per valid line.
    """
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        candidate_domain = raw_line.strip()
        if not candidate_domain or candidate_domain.startswith("#"):
            continue
        yield candidate_domain


def load_domains_from_file(file_path: str) -> List[str]:
    """Load domain values from a text file.

    Args:
        file_path: File path containing one domain per line.

    Returns:
        Deduplicated normalized domain list.

    Edge Cases:
        Ignores blank lines and comment lines beginning with '#'.
    """
    domain_file_path = Path(file_path)
    if not domain_file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    return _deduplicate_preserve_order(_iter_file_domains(domain_file_path))


def collect_domains(
    single_domain: Optional[str] = None,
    file_path: Optional[str] = None,
    domain_list: Optional[List[str]] = None,
) -> List[str]:
    """Collect domains from all supported input sources.

    Args:
        single_domain: One domain from CLI input.
        file_path: Optional path to domain file.
        domain_list: Optional in-memory domain list.

    Returns:
        Deduplicated normalized domain list.

    Edge Cases:
        Raises ValueError when all inputs are empty after normalization.
    """
    collected_domains: List[str] = []

    if single_domain:
        collected_domains.append(single_domain)

    if file_path:
        collected_domains.extend(load_domains_from_file(file_path))

    if domain_list:
        collected_domains.extend(domain_list)

    normalized_domains = _deduplicate_preserve_order(collected_domains)
    if not normalized_domains:
        raise ValueError("No domains were provided after normalization.")

    return normalized_domains
