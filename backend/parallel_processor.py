from concurrent.futures import ThreadPoolExecutor
import time
from typing import Dict, List, Tuple

from analyzer import IPv6DNSReadinessAnalyzer
from constants import (
    DEFAULT_MAX_WORKERS,
    INTERPRETATION_DNS_ERROR,
    KEY_AAAA,
    KEY_DATA,
    KEY_DEBUG,
    KEY_DOMAIN,
    KEY_ERRORS,
    KEY_INTERPRETATION,
    KEY_MX,
    KEY_STATUS,
)
from dns_resolver import DNSStatus

StructuredResult = Dict[str, object]
RawResult = Dict[str, object]


def _error_debug_payload(error_message: str) -> Dict[str, object]:
    """Build debug payload for unexpected processing failures."""
    return {
        "resolvers_tried": [],
        "final_resolver": None,
        "attempt_count": 0,
        KEY_ERRORS: [{"error": error_message}],
    }


def _error_record_structured(error_message: str) -> Dict[str, object]:
    """Build structured record payload for processing exceptions."""
    return {
        KEY_STATUS: DNSStatus.ERROR,
        KEY_DATA: [],
        KEY_DEBUG: _error_debug_payload(error_message),
    }


def _error_record_raw(error_message: str) -> Dict[str, object]:
    """Build raw record payload for processing exceptions."""
    return {
        KEY_STATUS: DNSStatus.ERROR,
        KEY_DATA: [],
        "resolver": None,
        "attempts": 0,
        "resolvers_tried": [],
        KEY_ERRORS: [{"error": error_message}],
    }


def _safe_analyze_domain(
    analyzer: IPv6DNSReadinessAnalyzer,
    index: int,
    domain: str,
) -> Tuple[int, StructuredResult, RawResult]:
    """Run per-domain analysis with explicit fallback on unexpected errors."""
    try:
        structured_result, raw_result = analyzer.analyze_domain(domain)
        return index, structured_result, raw_result
    except Exception as exc:
        error_message = str(exc)
        return (
            index,
            {
                KEY_DOMAIN: domain,
                KEY_AAAA: _error_record_structured(error_message),
                KEY_MX: _error_record_structured(error_message),
                KEY_INTERPRETATION: INTERPRETATION_DNS_ERROR,
            },
            {
                KEY_DOMAIN: domain,
                KEY_AAAA: _error_record_raw(error_message),
                KEY_MX: _error_record_raw(error_message),
                KEY_INTERPRETATION: INTERPRETATION_DNS_ERROR,
            },
        )


def _filter_completed_results(results: List[StructuredResult | None]) -> List[StructuredResult]:
    """Remove None placeholders from ordered structured results."""
    return [result for result in results if result is not None]


def _filter_completed_raw_results(results: List[RawResult | None]) -> List[RawResult]:
    """Remove None placeholders from ordered raw results."""
    return [result for result in results if result is not None]


def process_domains_in_parallel(
    domains: List[str],
    analyzer: IPv6DNSReadinessAnalyzer,
    max_workers: int = DEFAULT_MAX_WORKERS,
    batch_size: int | None = None,
    inter_batch_delay: float = 0.0,
) -> Tuple[List[StructuredResult], List[RawResult]]:
    """Process domains concurrently while preserving input order.

    Args:
        domains: Ordered domain list.
        analyzer: Domain analyzer instance.
        max_workers: Thread pool size.
        batch_size: Optional max domains submitted per batch.
        inter_batch_delay: Delay between batches to reduce resolver pressure.

    Returns:
        Tuple of structured and raw results in input order.

    Edge Cases:
        Unexpected per-domain failures are captured as explicit ERROR results.
    """
    structured_results: List[StructuredResult | None] = [None] * len(domains)
    raw_results: List[RawResult | None] = [None] * len(domains)
    effective_batch_size = batch_size or len(domains)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for start in range(0, len(domains), effective_batch_size):
            end = min(start + effective_batch_size, len(domains))
            batch_domains = domains[start:end]

            # Collect results in submission order to guarantee output order == input order.
            futures = [
                executor.submit(_safe_analyze_domain, analyzer, start + offset, domain)
                for offset, domain in enumerate(batch_domains)
            ]

            for future in futures:
                index, structured_result, raw_result = future.result()
                structured_results[index] = structured_result
                raw_results[index] = raw_result

            if inter_batch_delay > 0 and end < len(domains):
                time.sleep(inter_batch_delay)

    return _filter_completed_results(structured_results), _filter_completed_raw_results(raw_results)
