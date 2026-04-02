from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from dns_resolver import DNSStatus


def _build_summary(results: List[Dict[str, object]]) -> Counter:
    """Count interpretation labels across all domain results."""
    return Counter(result.get("interpretation", "Unknown") for result in results)


def _percentage(part: int, total: int) -> float:
    """Compute one-decimal percentage safely for empty denominators."""
    if total == 0:
        return 0.0
    return round((part / total) * 100.0, 1)


def _build_executive_summary(results: List[Dict[str, object]], summary_counts: Counter) -> str:
    """Build an executive overview paragraph for the report."""
    total = len(results)
    if total == 0:
        return (
            "No domains were provided for assessment. Re-run with a valid domain set to produce "
            "an actionable readiness analysis."
        )

    ipv6_ready = summary_counts.get("IPv6 Ready + Mail Configured", 0) + summary_counts.get(
        "IPv6 Ready, No Mail Server", 0
    )
    ipv6_not_ready = summary_counts.get("No IPv6, Mail Present (Upgrade Needed)", 0) + summary_counts.get(
        "No IPv6, No Mail (Critical Gap)", 0
    )
    dns_error = summary_counts.get("DNS Resolution Error", 0)
    critical_gap = summary_counts.get("No IPv6, No Mail (Critical Gap)", 0)

    return (
        f"Across {total} assessed domains, {ipv6_ready} ({_percentage(ipv6_ready, total)}%) are IPv6 reachable "
        f"while {ipv6_not_ready} ({_percentage(ipv6_not_ready, total)}%) still lack IPv6 readiness. "
        f"Key risks include {critical_gap} domains with critical DNS gaps and {dns_error} domains with resolver-level "
        "errors requiring revalidation. Overall, readiness is measurable but uneven, and targeted AAAA/MX remediation "
        "is recommended for non-compliant domains."
    )


def _build_observations(results: List[Dict[str, object]], summary_counts: Counter) -> List[str]:
    """Generate observation bullet points from summary distribution."""
    total = len(results)
    if total == 0:
        return ["No observations available because the input dataset was empty."]

    no_ipv6 = summary_counts.get("No IPv6, Mail Present (Upgrade Needed)", 0) + summary_counts.get(
        "No IPv6, No Mail (Critical Gap)", 0
    )
    mail_present_no_ipv6 = summary_counts.get("No IPv6, Mail Present (Upgrade Needed)", 0)
    no_mail = summary_counts.get("IPv6 Ready, No Mail Server", 0) + summary_counts.get(
        "No IPv6, No Mail (Critical Gap)", 0
    )
    dns_errors = summary_counts.get("DNS Resolution Error", 0)

    no_ipv6_pct = _percentage(no_ipv6, total)
    mail_no_ipv6_pct = _percentage(mail_present_no_ipv6, total)
    no_mail_pct = _percentage(no_mail, total)

    observations: List[str] = []

    if no_ipv6_pct >= 50.0:
        observations.append(
            f"A significant portion of domains lack IPv6 support ({no_ipv6}/{total}, {no_ipv6_pct}%)."
        )
    elif no_ipv6 > 0:
        observations.append(
            f"IPv6 adoption is partial: {no_ipv6}/{total} domains ({no_ipv6_pct}%) still have no AAAA records."
        )
    else:
        observations.append("All assessed domains expose AAAA records, indicating strong IPv6 baseline readiness.")

    if mail_present_no_ipv6 > 0:
        observations.append(
            f"Mail infrastructure exists but is not IPv6-enabled for {mail_present_no_ipv6}/{total} domains "
            f"({mail_no_ipv6_pct}%)."
        )

    if no_mail > 0:
        observations.append(
            f"{no_mail}/{total} domains ({no_mail_pct}%) have no MX records, which may impact mail deliverability."
        )

    if dns_errors:
        observations.append(
            f"{dns_errors}/{total} domains encountered resolver-level errors and should be rechecked for audit certainty."
        )

    critical_gaps = summary_counts.get("No IPv6, No Mail (Critical Gap)", 0)
    if critical_gaps:
        observations.append(
            f"{critical_gaps} domains are missing both IPv6 and MX records, indicating service readiness gaps."
        )

    return observations


def _create_document(output_path: str) -> tuple[SimpleDocTemplate, Path]:
    """Create output directory and reportlab document template."""
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    document = SimpleDocTemplate(
        str(output_file),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )
    return document, output_file


def _build_styles(spacing_unit: int = 8) -> Dict[str, ParagraphStyle]:
    """Build and return all paragraph styles used by the report."""
    base_styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitleStyle",
        parent=base_styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=30,
        leading=36,
        textColor=colors.HexColor("#1F3A5F"),
        alignment=1,
    )
    subtitle_style = ParagraphStyle(
        "SubtitleStyle",
        parent=base_styles["Heading3"],
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#4C657A"),
        alignment=1,
    )
    section_style = ParagraphStyle(
        "SectionStyle",
        parent=base_styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        textColor=colors.HexColor("#1F3A5F"),
        spaceBefore=spacing_unit,
        spaceAfter=spacing_unit,
    )
    body_style = ParagraphStyle(
        "BodyStyle",
        parent=base_styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#2A3B4D"),
        leftIndent=4,
        rightIndent=4,
    )
    section_intro_style = ParagraphStyle(
        "SectionIntroStyle",
        parent=body_style,
        textColor=colors.HexColor("#334E68"),
        leftIndent=0,
        rightIndent=0,
        spaceAfter=spacing_unit,
    )
    centered_body_style = ParagraphStyle(
        "CenteredBodyStyle",
        parent=body_style,
        alignment=1,
        leftIndent=0,
        rightIndent=0,
    )
    table_cell_style = ParagraphStyle(
        "TableCellStyle",
        parent=base_styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#22303C"),
    )
    cover_date_style = ParagraphStyle(
        "CoverDate",
        parent=centered_body_style,
        textColor=colors.HexColor("#2F4858"),
    )
    cover_sub_style = ParagraphStyle(
        "CoverSub",
        parent=centered_body_style,
        fontSize=9.8,
        textColor=colors.HexColor("#4C657A"),
    )

    return {
        "title": title_style,
        "subtitle": subtitle_style,
        "section": section_style,
        "body": body_style,
        "section_intro": section_intro_style,
        "table_cell": table_cell_style,
        "cover_date": cover_date_style,
        "cover_sub": cover_sub_style,
    }


def _vspace(spacing_unit: int, multiplier: int) -> Spacer:
    """Create vertical spacing using the document spacing scale."""
    return Spacer(1, spacing_unit * multiplier)


def _append_cover_page(elements: List[object], styles: Dict[str, ParagraphStyle], spacing_unit: int) -> None:
    """Append premium cover page elements to flowable list."""
    elements.append(_vspace(spacing_unit, 22))
    elements.append(Paragraph("IPv6 Readiness Assessment Report", styles["title"]))
    elements.append(_vspace(spacing_unit, 1))
    elements.append(Paragraph("Domain Assessment Report", styles["subtitle"]))
    elements.append(_vspace(spacing_unit, 1))
    elements.append(Paragraph("DNS Audit Focus: AAAA and MX Readiness", styles["subtitle"]))
    elements.append(_vspace(spacing_unit, 3))
    elements.append(HRFlowable(width="72%", thickness=0.8, color=colors.HexColor("#C3CFDB"), hAlign="CENTER"))
    elements.append(_vspace(spacing_unit, 3))
    elements.append(Paragraph(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles["cover_date"]))
    elements.append(_vspace(spacing_unit, 1))
    elements.append(
        Paragraph(
            "This report evaluates IPv6 reachability and mail readiness using authoritative DNS AAAA and MX lookups.",
            styles["cover_sub"],
        )
    )
    elements.append(_vspace(spacing_unit, 10))
    elements.append(PageBreak())


def _build_summary_table(summary_counts: Counter) -> Table:
    """Build and style summary category table."""
    table_data = [["Category", "Count"]]
    for category, count in sorted(summary_counts.items()):
        table_data.append([category, str(count)])

    table = Table(table_data, colWidths=[120 * mm, 40 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDF3")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#22303C")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("FONTSIZE", (0, 1), (-1, -1), 9.5),
                ("ALIGN", (1, 1), (1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D3D9E3")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FB")]),
            ]
        )
    )
    return table


def _build_detailed_table(results: List[Dict[str, object]], table_cell_style: ParagraphStyle) -> Table:
    """Build and style detailed domain assessment table."""
    table_data: List[List[object]] = [["Domain", "AAAA Status", "MX Status", "Interpretation"]]
    for row in results:
        table_data.append(
            [
                Paragraph(str(row.get("domain", "")), table_cell_style),
                str(row.get("aaaa", {}).get("status", "")),
                str(row.get("mx", {}).get("status", "")),
                Paragraph(str(row.get("interpretation", "")), table_cell_style),
            ]
        )

    table = Table(table_data, colWidths=[58 * mm, 22 * mm, 22 * mm, 68 * mm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDF3")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#22303C")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("FONTSIZE", (0, 1), (-1, -1), 8.5),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#D3D9E3")),
                ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#CBD6E2")),
                ("LINEBELOW", (0, 1), (-1, -1), 0.35, colors.HexColor("#E3EAF2")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ALIGN", (1, 0), (2, -1), "CENTER"),
                ("ALIGN", (3, 1), (3, -1), "LEFT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ]
        )
    )
    return table


def _append_section_header(
    elements: List[object],
    section_title: str,
    section_intro: str,
    styles: Dict[str, ParagraphStyle],
) -> None:
    """Append a section header and intro sentence."""
    elements.append(Paragraph(section_title, styles["section"]))
    elements.append(Paragraph(section_intro, styles["section_intro"]))


def export_pdf(results: List[Dict[str, object]], output_path: str) -> str:
    """Export domain readiness results to a polished PDF report.

    Args:
        results: Structured result list.
        output_path: Target PDF path.

    Returns:
        Written PDF file path.
    """
    spacing_unit = 8
    document, output_file = _create_document(output_path)
    styles = _build_styles(spacing_unit)

    summary_counts = _build_summary(results)
    observations = _build_observations(results, summary_counts)
    executive_summary = _build_executive_summary(results, summary_counts)
    total = len(results)
    aaaa_present = sum(1 for row in results if row.get("aaaa", {}).get("status") == DNSStatus.FOUND)
    mx_present = sum(1 for row in results if row.get("mx", {}).get("status") == DNSStatus.FOUND)
    section_gap = _vspace(spacing_unit, 2)

    elements: List[object] = []

    # Cover page
    _append_cover_page(elements, styles, spacing_unit)

    # Executive summary section
    elements.append(Paragraph("Executive Summary", styles["section"]))
    elements.append(Paragraph(executive_summary, styles["body"]))
    elements.append(section_gap)

    # Summary section
    _append_section_header(
        elements,
        "Summary",
        "Overview of assessed domains and interpretation category counts.",
        styles,
    )
    elements.append(Paragraph(f"Total domains assessed: {len(results)}", styles["body"]))
    elements.append(
        Paragraph(
            f"AAAA presence: {aaaa_present}/{total} domains ({_percentage(aaaa_present, total)}%)",
            styles["body"],
        )
    )
    elements.append(
        Paragraph(
            f"MX presence: {mx_present}/{total} domains ({_percentage(mx_present, total)}%)",
            styles["body"],
        )
    )
    elements.append(_vspace(spacing_unit, 1))

    elements.append(_build_summary_table(summary_counts))
    elements.append(section_gap)

    # Detailed table
    _append_section_header(
        elements,
        "Detailed Results",
        "Domain-level AAAA and MX status with derived interpretation.",
        styles,
    )
    elements.append(_build_detailed_table(results, styles["table_cell"]))
    elements.append(section_gap)

    # Observations
    _append_section_header(
        elements,
        "Observations",
        "Key findings derived from the analyzed result distribution.",
        styles,
    )
    for insight in observations:
        elements.append(Paragraph(f"- {insight}", styles["body"]))
    elements.append(section_gap)

    # Recommendations
    _append_section_header(
        elements,
        "Recommendations",
        "Actionable DNS hardening steps to improve IPv6 and mail readiness.",
        styles,
    )
    recommendations = [
        "Enable IPv6 support by publishing AAAA records for all externally reachable services.",
        "Ensure mail infrastructure readiness by configuring valid MX records where email delivery is required.",
        "Re-run DNS checks for domains classified as DNS Resolution Error to confirm resolver stability.",
    ]
    for rec in recommendations:
        elements.append(Paragraph(f"- {rec}", styles["body"]))

    document.build(elements)
    return str(output_file)
