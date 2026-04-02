"""FastAPI API layer for the IPv6 DNS Readiness Analyzer backend.

This module intentionally wraps existing business logic without modifying it.
"""

from pathlib import Path
from datetime import datetime
from typing import Any, List

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from analyzer import IPv6DNSReadinessAnalyzer
from constants import (
    DEFAULT_BATCH_SIZE,
    DEFAULT_INTER_BATCH_DELAY_SECONDS,
    DEFAULT_MAX_WORKERS,
    DEFAULT_OUTPUT_DIR,
)
from exporter import export_pdf
from input_handler import collect_domains
from parallel_processor import process_domains_in_parallel


app = FastAPI(title="IPv6 DNS Readiness Analyzer API", version="1.0.0")
app.state.latest_structured_results: List[dict[str, object]] = []

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _extract_domain_list(payload: Any) -> List[str]:
    """Extract a domain list from supported bulk payload formats.

    Supports either a raw JSON array or an object with a domains key.
    """
    if isinstance(payload, list):
        return [str(item) for item in payload]

    if isinstance(payload, dict) and isinstance(payload.get("domains"), list):
        return [str(item) for item in payload["domains"]]

    raise HTTPException(
        status_code=400,
        detail="Invalid bulk payload. Provide a JSON array or an object with a 'domains' array.",
    )


def _build_runtime_pdf_path(output_dir: Path) -> Path:
    """Build a timestamped PDF path for fresh per-request generation."""
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    return output_dir / f"runtime_report_{timestamp}.pdf"


@app.get("/analyze")
def analyze_single_domain(domain: str = Query(..., min_length=1)) -> dict[str, object]:
    """Analyze one domain using existing analyzer logic and return structured result."""
    try:
        normalized_domains = collect_domains(single_domain=domain)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    analyzer = IPv6DNSReadinessAnalyzer()
    structured_result, _raw_result = analyzer.analyze_domain(normalized_domains[0])
    app.state.latest_structured_results = [structured_result]
    return structured_result


@app.post("/analyze-bulk")
def analyze_bulk_domains(payload: Any = Body(...)) -> List[dict[str, object]]:
    """Analyze multiple domains and return ordered structured results."""
    raw_domains = _extract_domain_list(payload)

    try:
        normalized_domains = collect_domains(domain_list=raw_domains)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    analyzer = IPv6DNSReadinessAnalyzer()
    structured_results, _raw_results = process_domains_in_parallel(
        domains=normalized_domains,
        analyzer=analyzer,
        max_workers=DEFAULT_MAX_WORKERS,
        batch_size=DEFAULT_BATCH_SIZE if DEFAULT_BATCH_SIZE > 0 else None,
        inter_batch_delay=DEFAULT_INTER_BATCH_DELAY_SECONDS,
    )
    app.state.latest_structured_results = structured_results
    return structured_results


@app.get("/download/pdf")
def download_latest_pdf() -> FileResponse:
    """Generate and download a fresh PDF from latest runtime analysis results."""
    latest_results: List[dict[str, object]] = app.state.latest_structured_results
    if not latest_results:
        raise HTTPException(
            status_code=404,
            detail="No analysis results available. Run /analyze or /analyze-bulk first.",
        )

    print("PDF Results:", latest_results)

    output_directory = Path(DEFAULT_OUTPUT_DIR)
    latest_pdf_path = _build_runtime_pdf_path(output_directory)
    export_pdf(results=latest_results, output_path=str(latest_pdf_path))

    return FileResponse(
        path=latest_pdf_path,
        media_type="application/pdf",
        filename=latest_pdf_path.name,
    )