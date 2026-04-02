import argparse
from pathlib import Path
from typing import Any, Dict, List, Tuple

from analyzer import IPv6DNSReadinessAnalyzer
from constants import (
    DEFAULT_BATCH_SIZE,
    DEFAULT_INTER_BATCH_DELAY_SECONDS,
    DEFAULT_MAX_WORKERS,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_OUTPUT_PREFIX,
)
from exporter import export_csv, export_json, export_pdf
from input_handler import collect_domains
from parallel_processor import process_domains_in_parallel


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for domain analysis execution."""
    parser = argparse.ArgumentParser(description="IPv6 DNS Readiness Analyzer")
    parser.add_argument("--domain", type=str, help="Single domain to analyze")
    parser.add_argument("--file", type=str, help="Path to text file containing domains")
    parser.add_argument(
        "--domains",
        nargs="+",
        help="Space-separated domain list (e.g. --domains example.com github.com)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_MAX_WORKERS,
        help="Thread pool worker count for parallel DNS queries",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help="Optional number of domains processed per batch (0 = all at once)",
    )
    parser.add_argument(
        "--inter-batch-delay",
        type=float,
        default=DEFAULT_INTER_BATCH_DELAY_SECONDS,
        help="Optional delay in seconds between domain batches",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory where reports will be written",
    )
    parser.add_argument(
        "--output-prefix",
        type=str,
        default=DEFAULT_OUTPUT_PREFIX,
        help="Output file prefix",
    )

    return parser.parse_args()


def analyze_domains(
    domains: List[str],
    workers: int = DEFAULT_MAX_WORKERS,
    batch_size: int = DEFAULT_BATCH_SIZE,
    inter_batch_delay: float = DEFAULT_INTER_BATCH_DELAY_SECONDS,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Analyze domain list using parallel processing configuration."""
    analyzer = IPv6DNSReadinessAnalyzer()
    return process_domains_in_parallel(
        domains,
        analyzer=analyzer,
        max_workers=workers,
        batch_size=batch_size if batch_size > 0 else None,
        inter_batch_delay=inter_batch_delay,
    )


def _write_outputs(
    structured_results: List[Dict[str, Any]],
    raw_results: List[Dict[str, Any]],
    output_dir: Path,
    output_prefix: str,
) -> Tuple[str, str, str]:
    """Write JSON, CSV, and PDF outputs and return output file paths."""
    json_path = export_json(
        structured_results=structured_results,
        raw_results=raw_results,
        output_path=str(output_dir / f"{output_prefix}.json"),
    )
    csv_path = export_csv(
        results=structured_results,
        output_path=str(output_dir / f"{output_prefix}.csv"),
    )
    pdf_path = export_pdf(
        results=structured_results,
        output_path=str(output_dir / f"{output_prefix}.pdf"),
    )
    return json_path, csv_path, pdf_path


def _print_completion_summary(domain_count: int, json_path: str, csv_path: str, pdf_path: str) -> None:
    """Print output locations and completion summary for CLI users."""
    print("Analysis complete")
    print(f"Domains analyzed: {domain_count}")
    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")
    print(f"PDF: {pdf_path}")


def run() -> int:
    """Run the CLI workflow from input collection through output export."""
    args = parse_args()

    try:
        domains = collect_domains(
            single_domain=args.domain,
            file_path=args.file,
            domain_list=args.domains,
        )
    except Exception as exc:
        print(f"Input error: {exc}")
        return 1

    structured_results, raw_results = analyze_domains(
        domains,
        workers=args.workers,
        batch_size=args.batch_size,
        inter_batch_delay=args.inter_batch_delay,
    )

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path, csv_path, pdf_path = _write_outputs(
        structured_results=structured_results,
        raw_results=raw_results,
        output_dir=output_dir,
        output_prefix=args.output_prefix,
    )

    _print_completion_summary(len(structured_results), json_path, csv_path, pdf_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(run())
