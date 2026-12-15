from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


BRAND_GREEN = colors.HexColor("#14532D")
INK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#64748B")
PALE_SLATE = colors.HexColor("#F8FAFC")
RULE = colors.HexColor("#E2E8F0")


def _text(value: Any, fallback: str = "Not recorded") -> str:
    if value is None or value == "":
        return fallback
    return escape(str(value)).replace("\n", "<br/>")


def _money(value: Any, currency: str = "USD") -> str:
    try:
        return f"{currency} {float(value):,.2f}"
    except (TypeError, ValueError):
        return "Not estimated"


def _section_title(title: str, styles: dict[str, ParagraphStyle]) -> Paragraph:
    return Paragraph(escape(title), styles["section"])


def _key_value_table(
    rows: list[tuple[str, Any]],
    styles: dict[str, ParagraphStyle],
    width: float,
) -> Table:
    data = [
        [Paragraph(_text(label), styles["label"]), Paragraph(_text(value), styles["body"])]
        for label, value in rows
    ]
    table = Table(data, colWidths=[width * 0.29, width * 0.71], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PALE_SLATE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def _data_table(
    headers: list[str],
    rows: list[list[Any]],
    widths: list[float],
    styles: dict[str, ParagraphStyle],
) -> Table:
    data = [[Paragraph(_text(header), styles["table_header"]) for header in headers]]
    for row in rows:
        data.append([Paragraph(_text(value), styles["table_cell"]) for value in row])
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_SLATE]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def _draw_page(canvas: Any, document: SimpleDocTemplate) -> None:
    canvas.saveState()
    page_width, page_height = A4
    canvas.setFillColor(BRAND_GREEN)
    canvas.rect(0, page_height - 18 * mm, page_width, 18 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(document.leftMargin, page_height - 11.5 * mm, "ReMatriX AI")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(page_width - document.rightMargin, page_height - 11.5 * mm, "E-WASTE RECOVERY REPORT")
    canvas.setStrokeColor(RULE)
    canvas.line(document.leftMargin, 14 * mm, page_width - document.rightMargin, 14 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(document.leftMargin, 9 * mm, "Confidential analysis record · For informational use")
    canvas.drawRightString(page_width - document.rightMargin, 9 * mm, f"Page {document.page}")
    canvas.restoreState()


def generate_analysis_report_pdf(report: dict[str, Any]) -> bytes:
    analysis = report["analysis"]
    customer = report["customer"]
    components = report.get("components", [])
    valuations = report.get("valuations", [])
    recommendations = report.get("recommendations", [])
    page_width, _ = A4
    margin = 18 * mm
    content_width = page_width - 2 * margin

    styles_base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=styles_base["Title"],
            fontName="Helvetica-Bold",
            fontSize=21,
            leading=26,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=5,
        ),
        "subtitle": ParagraphStyle(
            "ReportSubtitle",
            parent=styles_base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=MUTED,
            spaceAfter=10,
        ),
        "section": ParagraphStyle(
            "ReportSection",
            parent=styles_base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=BRAND_GREEN,
            spaceBefore=13,
            spaceAfter=7,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            parent=styles_base["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=INK,
        ),
        "label": ParagraphStyle(
            "ReportLabel",
            parent=styles_base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=MUTED,
        ),
        "table_header": ParagraphStyle(
            "ReportTableHeader",
            parent=styles_base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=colors.white,
        ),
        "table_cell": ParagraphStyle(
            "ReportTableCell",
            parent=styles_base["BodyText"],
            fontName="Helvetica",
            fontSize=7.3,
            leading=10,
            textColor=INK,
        ),
        "note": ParagraphStyle(
            "ReportNote",
            parent=styles_base["BodyText"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=MUTED,
            spaceAfter=4,
        ),
    }

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=margin,
        leftMargin=margin,
        topMargin=25 * mm,
        bottomMargin=20 * mm,
        title=f"ReMatriX AI Recovery Report - {analysis['analysis_id']}",
        author="ReMatriX AI",
    )
    story: list[Any] = [
        Paragraph("E-Waste Recovery Analysis", styles["title"]),
        Paragraph(
            f"Analysis record <b>#{_text(analysis.get('analysis_id'))}</b> · "
            f"Generated {datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')}",
            styles["subtitle"],
        ),
        _key_value_table(
            [
                ("Device", analysis.get("device_name")),
                ("Device category", analysis.get("board_type")),
                ("Analysis date", analysis.get("created_at")),
                ("Analysis status", analysis.get("status")),
                ("Estimated recovery value", _money(
                    report.get("reusability_summary", {}).get("estimated_recovery_value_usd")
                )),
            ],
            styles,
            content_width,
        ),
        _section_title("Customer information", styles),
        _key_value_table(
            [
                ("Customer", customer.get("full_name")),
                ("Email", customer.get("email")),
                ("Phone", customer.get("mobile_number")),
            ],
            styles,
            content_width,
        ),
        _section_title("Uploaded image", styles),
    ]

    image_path = report.get("image_path")
    if image_path and Path(image_path).is_file():
        story.append(
            Image(
                image_path,
                width=content_width,
                height=72 * mm,
                kind="proportional",
                hAlign="LEFT",
            )
        )
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(f"Source file: {_text(analysis.get('image_filename'))}", styles["note"]))
    else:
        story.append(Paragraph("The original uploaded image is no longer available.", styles["note"]))

    story.append(_section_title("Identified components and condition", styles))
    if components:
        component_rows = []
        component_widths = [
            content_width * 0.19,
            content_width * 0.16,
            content_width * 0.22,
            content_width * 0.23,
            content_width * 0.20,
        ]
        for component in components:
            assessment = component.get("condition_assessment") or {}
            reusability = component.get("reusability") or {}
            condition = assessment.get("visual_condition") or component.get("condition")
            electrical = assessment.get("electrical_status") or "Not bench-tested"
            component_rows.append(
                [
                    component.get("name"),
                    component.get("category"),
                    f"{condition}; {electrical}",
                    reusability.get("disposition", "Not assessed"),
                    f"{float(component.get('confidence') or 0) * 100:.1f}%",
                ]
            )
        story.append(
            _data_table(
                ["Component", "Category", "Condition assessment", "Reusability", "Detection confidence"],
                component_rows,
                component_widths,
                styles,
            )
        )
    else:
        story.append(Paragraph("No components were identified in this analysis record.", styles["note"]))

    story.append(_section_title("Reusability assessment", styles))
    reusability_rows = []
    for component in components:
        prediction = component.get("reusability") or {}
        assessment = component.get("condition_assessment") or {}
        reusability_rows.append(
            [
                component.get("name"),
                prediction.get("disposition", "Not assessed"),
                f"{prediction.get('score')} / 100" if prediction.get("score") is not None else "Not scored",
                assessment.get("reusability_category") or "No separate condition assessment",
                prediction.get("rationale") or assessment.get("explanation") or "No recorded rationale",
            ]
        )
    if reusability_rows:
        story.append(
            _data_table(
                ["Component", "Result", "Score", "Assessment", "Recorded rationale"],
                reusability_rows,
                [
                    content_width * 0.17,
                    content_width * 0.15,
                    content_width * 0.11,
                    content_width * 0.21,
                    content_width * 0.36,
                ],
                styles,
            )
        )
    else:
        story.append(Paragraph("No reusability predictions were saved for this analysis.", styles["note"]))

    story.append(_section_title("Estimated recovery value", styles))
    if valuations:
        value_rows = [
            [
                row.get("component_name"),
                row.get("recommended_pathway"),
                _money(row.get("recommended_value_usd"), row.get("currency", "USD")),
                row.get("price_reference_date"),
            ]
            for row in valuations
        ]
        story.append(
            _data_table(
                ["Component", "Recommended pathway", "Estimated value", "Price reference date"],
                value_rows,
                [
                    content_width * 0.27,
                    content_width * 0.28,
                    content_width * 0.23,
                    content_width * 0.22,
                ],
                styles,
            )
        )
    else:
        story.append(
            Paragraph(
                f"Total recorded reusability value: "
                f"{_money(report.get('reusability_summary', {}).get('estimated_recovery_value_usd'))}. "
                "No separate persisted valuation record is linked to this analysis.",
                styles["body"],
            )
        )

    story.append(_section_title("AI recommendations", styles))
    if recommendations:
        recommendation_rows = [
            [
                row.get("component_name"),
                row.get("recommended_pathway"),
                row.get("recommended_next_action") or row.get("explanation_summary"),
            ]
            for row in recommendations
        ]
        story.append(
            _data_table(
                ["Component", "Recommended recovery method", "AI recommendation / next action"],
                recommendation_rows,
                [content_width * 0.24, content_width * 0.27, content_width * 0.49],
                styles,
            )
        )
    else:
        pathway_rows = [
            [component.get("name"), (component.get("reusability") or {}).get("disposition"), "No separate recommendation record"]
            for component in components
            if component.get("reusability")
        ]
        if pathway_rows:
            story.append(
                _data_table(
                    ["Component", "Recorded pathway", "Recommendation status"],
                    pathway_rows,
                    [content_width * 0.3, content_width * 0.3, content_width * 0.4],
                    styles,
                )
            )
        else:
            story.append(Paragraph("No AI recommendation was saved for this analysis.", styles["note"]))

    story.append(_section_title("Price data sources and assumptions", styles))
    if valuations:
        for row in valuations:
            reference = row.get("reference") or {}
            source = row.get("price_source") or reference.get("price_source")
            source_date = row.get("price_reference_date") or reference.get("reference_date")
            demo_note = " Demonstration/reference pricing." if row.get("is_demonstration_data") else ""
            story.append(
                Paragraph(
                    f"<b>{_text(row.get('component_name'))}</b>: "
                    f"Source: {_text(source)}; reference date: {_text(source_date)}.{demo_note}",
                    styles["body"],
                )
            )
            assumptions = row.get("assumptions") or []
            if assumptions:
                for assumption in assumptions:
                    story.append(Paragraph(f"- {_text(assumption)}", styles["note"]))
            elif reference.get("notes"):
                story.append(Paragraph(_text(reference["notes"]), styles["note"]))
        for row in valuations:
            if row.get("disclaimer"):
                story.append(Paragraph(_text(row["disclaimer"]), styles["note"]))
    else:
        story.append(
            Paragraph(
                "No persisted price source or dated valuation reference is associated with this analysis. "
                "Any component-level values shown above are stored model estimates, not live market quotes.",
                styles["note"],
            )
        )
        reference_rows: dict[str, dict[str, Any]] = {}
        for component in components:
            reference = component.get("price_reference")
            if reference and reference.get("price_source"):
                reference_rows.setdefault(component.get("category", "Unknown"), reference)
        if reference_rows:
            for category, reference in reference_rows.items():
                demo_note = " Demonstration/reference pricing." if reference.get("is_demonstration_data") else ""
                story.append(
                    Paragraph(
                        f"<b>{_text(category)}</b>: Source: {_text(reference.get('price_source'))}; "
                        f"reference date: {_text(reference.get('reference_date'))}.{demo_note}",
                        styles["body"],
                    )
                )
                if reference.get("notes"):
                    story.append(Paragraph(_text(reference["notes"]), styles["note"]))
        story.append(
            Paragraph(
                "Estimates may rely on reference component prices and visual condition indicators; "
                "actual resale, refurbishment, handling, and recycler fees can change the recoverable amount.",
                styles["note"],
            )
        )

    story.append(_section_title("Collection and recycler delivery history", styles))
    collection_rows = [
        [
            row.get("device_name"),
            row.get("status"),
            row.get("preferred_pickup_date") or row.get("created_at"),
            row.get("matched_recycler_name") or "Not assigned",
        ]
        for row in report.get("collection_requests", [])
    ]
    delivery_rows = [
        [
            row.get("batch_title"),
            row.get("recycler_name"),
            row.get("status"),
            row.get("status_notes"),
        ]
        for row in report.get("delivery_requests", [])
    ]
    if collection_rows:
        story.append(
            _data_table(
                ["Collection request", "Status", "Date", "Recycler"],
                collection_rows,
                [content_width * 0.27, content_width * 0.18, content_width * 0.27, content_width * 0.28],
                styles,
            )
        )
    else:
        story.append(Paragraph("No collection request is linked to this analysis.", styles["note"]))
    if delivery_rows:
        story.append(Spacer(1, 2 * mm))
        story.append(
            _data_table(
                ["Delivery batch", "Recycler", "Status", "Latest status note"],
                delivery_rows,
                [content_width * 0.24, content_width * 0.25, content_width * 0.16, content_width * 0.35],
                styles,
            )
        )
    else:
        story.append(Paragraph("No recycler delivery is linked to this analysis.", styles["note"]))

    story.append(_section_title("Model limitations", styles))
    limitations = [
        f"Analysis status: {analysis.get('status', 'UNKNOWN')}; model mode: {analysis.get('model_mode') or 'not recorded'}.",
        "Image-based identification and condition scoring can miss hidden damage, obstructions, or components outside the camera view.",
        "A visual assessment does not establish electrical or functional fitness; bench testing and safe handling are recommended before reuse.",
        "Recovery values are estimates, not guaranteed offers. Market prices, component demand, transport, refurbishment, and recycler fees may differ.",
    ]
    if analysis.get("analysis_message"):
        limitations.append(f"Recorded model note: {analysis['analysis_message']}")
    for recommendation in recommendations:
        if recommendation.get("transparency_notice"):
            limitations.append(str(recommendation["transparency_notice"]))
    for limitation in dict.fromkeys(limitations):
        story.append(Paragraph(f"- {_text(limitation)}", styles["note"]))

    document.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
    return output.getvalue()


def generate_admin_dashboard_pdf(overview: dict[str, Any]) -> bytes:
    from io import BytesIO

    page_width, _ = A4
    margin = 18 * mm
    content_width = page_width - 2 * margin
    styles_base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "AdminReportTitle",
            parent=styles_base["Title"],
            fontName="Helvetica-Bold",
            fontSize=21,
            leading=26,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=5,
        ),
        "subtitle": ParagraphStyle(
            "AdminReportSubtitle",
            parent=styles_base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=MUTED,
            spaceAfter=10,
        ),
        "section": ParagraphStyle(
            "AdminReportSection",
            parent=styles_base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=BRAND_GREEN,
            spaceBefore=13,
            spaceAfter=7,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "AdminReportBody",
            parent=styles_base["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=INK,
        ),
        "label": ParagraphStyle(
            "AdminReportLabel",
            parent=styles_base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=MUTED,
        ),
        "table_header": ParagraphStyle(
            "AdminReportTableHeader",
            parent=styles_base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=colors.white,
        ),
        "table_cell": ParagraphStyle(
            "AdminReportTableCell",
            parent=styles_base["BodyText"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=10,
            textColor=INK,
        ),
        "note": ParagraphStyle(
            "AdminReportNote",
            parent=styles_base["BodyText"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=MUTED,
            spaceAfter=4,
        ),
    }

    summary_rows = [
        ("Total users", overview.get("total_users", 0)),
        ("Collecting agents", overview.get("total_collecting_agents", 0)),
        ("Recyclers", overview.get("total_recyclers", 0)),
        ("Pickup requests", overview.get("total_pickup_requests", 0)),
        ("Analyses", overview.get("total_analyses", 0)),
        ("Components identified", overview.get("total_components_identified", 0)),
        ("Completed collections", overview.get("completed_collections", 0)),
        ("Estimated recovery value", _money(overview.get("estimated_recovery_value_usd"))),
    ]
    story: list[Any] = [
        Paragraph("Administrator Platform Report", styles["title"]),
        Paragraph(
            f"ReMatriX AI · Generated {datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')}",
            styles["subtitle"],
        ),
        _key_value_table(summary_rows, styles, content_width),
    ]
    analytics = overview.get("analytics") or {}
    sections = [
        (
            "Monthly analysis trends",
            "Month",
            "Analyses",
            analytics.get("monthly_analysis_trends", []),
            lambda row: [row.get("month"), row.get("count")],
        ),
        (
            "Component category distribution",
            "Category",
            "Components",
            analytics.get("component_category_distribution", []),
            lambda row: [row.get("category"), row.get("count")],
        ),
        (
            "Reusability distribution",
            "Disposition",
            "Components",
            analytics.get("reusability_distribution", []),
            lambda row: [row.get("disposition"), row.get("count")],
        ),
        (
            "Collection activity",
            "Month",
            "Requests / completed",
            analytics.get("collection_activity", []),
            lambda row: [row.get("month"), f"{row.get('requests', 0)} / {row.get('completed', 0)}"],
        ),
        (
            "Recycler delivery statistics",
            "Status",
            "Deliveries",
            analytics.get("recycler_delivery_statistics", []),
            lambda row: [row.get("status"), row.get("count")],
        ),
        (
            "Recovery recommendation distribution",
            "Pathway",
            "Recommendations",
            analytics.get("recovery_recommendation_distribution", []),
            lambda row: [row.get("pathway"), row.get("count")],
        ),
    ]
    for title, first_header, second_header, rows, format_row in sections:
        story.append(_section_title(title, styles))
        if rows:
            story.append(
                _data_table(
                    [first_header, second_header],
                    [format_row(row) for row in rows],
                    [content_width * 0.62, content_width * 0.38],
                    styles,
                )
            )
        else:
            story.append(Paragraph("No records are available for this reporting period.", styles["note"]))

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=margin,
        leftMargin=margin,
        topMargin=25 * mm,
        bottomMargin=20 * mm,
        title="ReMatriX AI Administrator Platform Report",
        author="ReMatriX AI",
    )
    document.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
    return output.getvalue()
