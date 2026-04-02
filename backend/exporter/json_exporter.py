import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

def _build_export_payload(
    structured_results: List[Dict[str, object]],
    raw_results: List[Dict[str, object]],
) -> Dict[str, object]:
    """Build the JSON report payload with generation metadata."""
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "structured_results": structured_results,
        "raw_results": raw_results,
    }


def export_json(
    structured_results: List[Dict[str, object]],
    raw_results: List[Dict[str, object]],
    output_path: str,
) -> str:
    """Export report results to JSON.

    Args:
        structured_results: User-facing structured result list.
        raw_results: Audit-level raw result list.
        output_path: Target JSON file path.

    Returns:
        Written JSON file path.
    """
    payload = _build_export_payload(structured_results, raw_results)

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")
    return str(output_file)
