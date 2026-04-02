import csv
from pathlib import Path
from typing import Dict, List

CSV_FIELDNAMES = [
    "domain",
    "aaaa_status",
    "aaaa_data",
    "mx_status",
    "mx_data",
    "interpretation",
]


def _build_csv_row(result: Dict[str, object]) -> Dict[str, str]:
    """Build one CSV row from a structured domain result."""
    return {
        "domain": str(result.get("domain", "")),
        "aaaa_status": str(result.get("aaaa", {}).get("status", "")),
        "aaaa_data": "; ".join(result.get("aaaa", {}).get("data", [])),
        "mx_status": str(result.get("mx", {}).get("status", "")),
        "mx_data": "; ".join(result.get("mx", {}).get("data", [])),
        "interpretation": str(result.get("interpretation", "")),
    }


def export_csv(results: List[Dict[str, object]], output_path: str) -> str:
    """Export structured report results to CSV.

    Args:
        results: Structured result list.
        output_path: Target CSV file path.

    Returns:
        Written CSV file path.
    """
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()

        for result in results:
            writer.writerow(_build_csv_row(result))

    return str(output_file)
