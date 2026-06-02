import base64
import re
import logging
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem,
    Image, PageBreak, Table, TableStyle, KeepTogether,
)

logger = logging.getLogger(__name__)

# ── Default palette (used when brand colors are absent) ──
DEF_PRIMARY   = HexColor("#0B1120")
DEF_ACCENT    = HexColor("#3B82F6")
DEF_SECONDARY = HexColor("#1E293B")
DEF_MUTED     = HexColor("#64748B")
DEF_WHITE     = HexColor("#FFFFFF")
DEF_BG_LIGHT  = HexColor("#F1F5F9")
DEF_DIVIDER   = HexColor("#E2E8F0")
DEF_TEXT      = HexColor("#1E2939")
DEF_BULLET    = HexColor("#3B82F6")
DEF_COVER_MUTED = HexColor("#94A3B8")

PAGE_W, PAGE_H = A4
MARGIN = 22 * mm
USABLE_W = PAGE_W - 2 * MARGIN
COVER_MARGIN = 40 * mm

SPECIAL_SECTIONS = {
    "timeline", "risks", "budget",
}

TITLE_NAMES = {
    "project_overview", "type", "client_goals", "recommended_solution",
    "overview", "key_features", "technical_requirements",
    "implementation_strategy", "project_deliverables", "timeline",
    "budget", "risks", "success_metrics", "business_benefits",
    "future_upgrade_opportunities",
}


def _parse_hex(h: str) -> HexColor:
    try:
        return HexColor(h)
    except Exception:
        return DEF_ACCENT


class BrandPalette:
    def __init__(self, brand_colors: Optional[List[str]] = None):
        if brand_colors and len(brand_colors) >= 1:
            self.accent = _parse_hex(brand_colors[0])
        else:
            self.accent = DEF_ACCENT
        if brand_colors and len(brand_colors) >= 2:
            self.dark = _parse_hex(brand_colors[1])
        else:
            self.dark = DEF_PRIMARY
        if brand_colors and len(brand_colors) >= 3:
            self.light_bg = _parse_hex(brand_colors[2])
        else:
            self.light_bg = DEF_BG_LIGHT


def _build_styles(palette: BrandPalette):
    base = getSampleStyleSheet()

    base.add(ParagraphStyle(
        "CoverTitle",
        fontName="Helvetica-Bold",
        fontSize=36,
        leading=42,
        alignment=TA_CENTER,
        textColor=DEF_WHITE,
        spaceAfter=6,
    ))
    base.add(ParagraphStyle(
        "CoverSubtitle",
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        alignment=TA_CENTER,
        textColor=DEF_COVER_MUTED,
        spaceAfter=4,
    ))
    base.add(ParagraphStyle(
        "CoverAccent",
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        alignment=TA_CENTER,
        textColor=palette.accent,
        spaceAfter=8,
    ))
    base.add(ParagraphStyle(
        "SectionTitle",
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=DEF_SECONDARY,
        spaceBefore=0,
        spaceAfter=0,
    ))
    base.add(ParagraphStyle(
        "SubSectionTitle",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=DEF_SECONDARY,
        spaceBefore=10,
        spaceAfter=3,
    ))
    base.add(ParagraphStyle(
        "CustomBody",
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        alignment=TA_JUSTIFY,
        textColor=DEF_TEXT,
        spaceAfter=8,
    ))
    base.add(ParagraphStyle(
        "BulletText",
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        textColor=DEF_TEXT,
        spaceAfter=4,
        leftIndent=24,
    ))
    base.add(ParagraphStyle(
        "SmallText",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=DEF_MUTED,
        alignment=TA_CENTER,
    ))
    base.add(ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=DEF_TEXT,
    ))
    base.add(ParagraphStyle(
        "TableHeader",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=DEF_WHITE,
    ))
    base.add(ParagraphStyle(
        "BudgetLabel",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=palette.accent,
        spaceBefore=0,
        spaceAfter=2,
    ))
    base.add(ParagraphStyle(
        "BudgetValue",
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=DEF_SECONDARY,
        spaceAfter=6,
    ))

    return base


# ── Helpers ──

def _section_header(title: str, styles, accent: HexColor) -> Table:
    tbl = Table(
        [[Paragraph(title, styles["SectionTitle"])]],
        colWidths=[USABLE_W],
    )
    tbl.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LINELEFT", (0, 0), (-1, -1), 4, accent),
        ("BACKGROUND", (0, 0), (-1, -1), DEF_BG_LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, DEF_DIVIDER),
    ]))
    return tbl


def _render_content(content: Any, styles, accent: HexColor, indent: int = 0) -> list:
    elements = []
    if content is None:
        return elements
    if isinstance(content, (bool, int, float)):
        elements.append(Paragraph(str(content), styles["CustomBody"]))
    elif isinstance(content, str):
        elements.append(Paragraph(content, styles["CustomBody"]))
    elif isinstance(content, list):
        items = []
        for item in content:
            if isinstance(item, str):
                items.append(ListItem(Paragraph(item, styles["BulletText"])))
            else:
                sub = _render_content(item, styles, accent, indent + 1)
                for el in sub:
                    items.append(ListItem(el))
        if items:
            elements.append(ListFlowable(
                items,
                bulletType="bullet",
                bulletFontSize=6,
                bulletColor=accent,
                leftIndent=10 + indent * 15,
            ))
    elif isinstance(content, dict):
        for key, value in content.items():
            title = key.replace("_", " ").title()
            elements.append(Paragraph(title, styles["SubSectionTitle"]))
            elements.extend(_render_content(value, styles, accent, indent + 1))
    return elements


# ── Special section renderers ──

def _render_timeline(phases: List[dict], styles, accent: HexColor) -> list:
    elements = []
    header = ["Phase", "Date", "Resources"]
    col_w = [USABLE_W * 0.50, USABLE_W * 0.20, USABLE_W * 0.30]

    data = [[
        Paragraph(h, styles["TableHeader"]) for h in header
    ]]

    for i, phase in enumerate(phases):
        phase_name = phase.get("phase", "")
        date = phase.get("date", "")
        resources = phase.get("resource_allocation", {})
        res_str = ", ".join(f"{k}: {v}h" for k, v in resources.items())
        data.append([
            Paragraph(phase_name, styles["TableCell"]),
            Paragraph(date, styles["TableCell"]),
            Paragraph(res_str, styles["TableCell"]),
        ])

    tbl = Table(data, colWidths=col_w, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), accent),
        ("TEXTCOLOR", (0, 0), (-1, 0), DEF_WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("ALIGN", (0, 0), (-1, 0), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, DEF_DIVIDER),
        ("LINEBELOW", (0, 0), (-1, 0), 2, accent),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), DEF_BG_LIGHT))

    tbl.setStyle(TableStyle(style_cmds))
    elements.append(tbl)
    return elements


def _render_risks(risks: List[dict], styles, accent: HexColor) -> list:
    elements = []
    header = ["Risk", "Mitigation"]
    col_w = [USABLE_W * 0.45, USABLE_W * 0.55]

    data = [[Paragraph(h, styles["TableHeader"]) for h in header]]

    for i, item in enumerate(risks):
        risk = item.get("risk", "")
        mitigation = item.get("mitigation", "")
        data.append([
            Paragraph(risk, styles["TableCell"]),
            Paragraph(mitigation, styles["TableCell"]),
        ])

    tbl = Table(data, colWidths=col_w, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), accent),
        ("TEXTCOLOR", (0, 0), (-1, 0), DEF_WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, DEF_DIVIDER),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), DEF_BG_LIGHT))

    tbl.setStyle(TableStyle(style_cmds))
    elements.append(tbl)
    return elements


def _render_budget(budget: dict, styles, accent: HexColor) -> list:
    elements = []

    total = budget.get("total_budget", "")
    alignment = budget.get("alignment", "")
    methods = budget.get("cost_optimization_methods", [])
    pricing = budget.get("pricing_model", "")

    bg_color = HexColor("#FEF9E7") if accent.hexval() != DEF_ACCENT.hexval() else HexColor("#EFF6FF")
    border_color = accent

    rows = []
    if total:
        rows.append([
            Paragraph("Total Budget", styles["BudgetLabel"]),
            Paragraph(str(total), styles["BudgetValue"]),
        ])
    if alignment:
        rows.append([
            Paragraph("Scope Alignment", styles["BudgetLabel"]),
            Paragraph(alignment, styles["BudgetValue"]),
        ])
    if methods:
        methods_text = "<br/>".join(f"&bull; {m}" for m in methods)
        rows.append([
            Paragraph("Cost Optimization", styles["BudgetLabel"]),
            Paragraph(methods_text, styles["CustomBody"]),
        ])
    if pricing:
        rows.append([
            Paragraph("Pricing Model", styles["BudgetLabel"]),
            Paragraph(pricing, styles["BudgetValue"]),
        ])

    inner = Table(rows, colWidths=[USABLE_W * 0.28, USABLE_W * 0.72])
    inner.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))

    wrapper = Table([[inner]], colWidths=[USABLE_W])
    wrapper.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg_color),
        ("BOX", (0, 0), (-1, -1), 1.5, border_color),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINELEFT", (0, 0), (-1, -1), 4, border_color),
    ]))

    elements.append(wrapper)
    return elements


# ── Page callbacks ──

def _make_cover_bg(palette: BrandPalette):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(palette.dark)
        canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        c = COVER_MARGIN
        gap = 40
        canvas.setStrokeColor(palette.accent)
        canvas.setLineWidth(2)
        canvas.line(c, PAGE_H - c - gap, c, PAGE_H - c)
        canvas.line(c, PAGE_H - c, c + gap, PAGE_H - c)
        canvas.line(PAGE_W - c, c + gap, PAGE_W - c, c)
        canvas.line(PAGE_W - c, c, PAGE_W - c - gap, c)
        y = PAGE_H * 0.38
        canvas.setStrokeColor(palette.accent)
        canvas.setLineWidth(0.75)
        canvas.line(PAGE_W * 0.12, y, PAGE_W * 0.88, y)
        canvas.restoreState()
    return draw


def _make_inner_page(palette: BrandPalette):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(palette.dark)
        canvas.rect(0, PAGE_H - 5, PAGE_W, 5, fill=1, stroke=0)
        canvas.setStrokeColor(DEF_DIVIDER)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN, 20 * mm, PAGE_W - MARGIN, 20 * mm)
        canvas.setFillColor(DEF_MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(PAGE_W / 2, 16 * mm, str(doc.page))
        canvas.restoreState()
    return draw


# ── Section router ──

SPECIAL = {"timeline", "risks", "budget"}


def _route_section(
    name: str, content: Any, styles, palette: BrandPalette,
) -> list:
    elements = []
    label = name.replace("_", " ").title()
    elements.append(_section_header(label, styles, palette.accent))
    elements.append(Spacer(1, 4 * mm))

    key = name.lower().replace(" ", "_").replace("-", "_")

    if key == "timeline" and isinstance(content, list):
        elements.extend(_render_timeline(content, styles, palette.accent))
    elif key == "risks" and isinstance(content, list):
        elements.extend(_render_risks(content, styles, palette.accent))
    elif key == "budget" and isinstance(content, dict):
        elements.extend(_render_budget(content, styles, palette.accent))
    elif isinstance(content, dict):
        elements.extend(_render_content(content, styles, palette.accent))
    elif isinstance(content, list):
        elements.extend(_render_content(content, styles, palette.accent))
    elif isinstance(content, str):
        elements.append(Paragraph(content, styles["CustomBody"]))

    elements.append(Spacer(1, 6 * mm))
    return elements


# ── Main ──

def generate_proposal_pdf(
    client: Dict[str, Any],
    proposal: Dict[str, Any],
    assets: Optional[Dict[str, Any]] = None,
) -> bytes:
    buf = BytesIO()

    # determine palette from brand colors
    brand_colors = None
    if client and client.get("branding"):
        brand_colors = client["branding"].get("brand_colors")
    palette = BrandPalette(brand_colors)

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=MARGIN,
        bottomMargin=24 * mm,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        title="Business Proposal",
    )

    styles = _build_styles(palette)
    elements = []

    # ── Client / cover info ──
    cover_company = (client or {}).get("company", "") or ""
    cover_name = (client or {}).get("name", "") or ""
    cover_website = (client or {}).get("website", "") or ""
    cover_industry = (client or {}).get("industry", "") or ""

    # ── Cover Page ──
    elements.append(Spacer(1, 50 * mm))

    # logo
    if assets and (assets.get("logo_base64") or assets.get("has_logo")):
        try:
            raw = assets.get("logo_base64", "")
            if raw:
                if raw.startswith("data:image"):
                    raw = re.sub(r"^data:image/\w+;base64,", "", raw)
                img_data = base64.b64decode(raw)
                img = Image(BytesIO(img_data))
                max_w, max_h = 140, 100
                aspect = img.imageWidth / img.imageHeight
                if aspect > 1:
                    img.drawWidth = max_w
                    img.drawHeight = max_w / aspect
                else:
                    img.drawHeight = max_h
                    img.drawWidth = max_h * aspect
                img.hAlign = "CENTER"
                elements.append(img)
                elements.append(Spacer(1, 12 * mm))
        except Exception:
            logger.warning("Logo processing failed", exc_info=True)

    elements.append(Paragraph(cover_company or "Business Proposal", styles["CoverTitle"]))
    elements.append(Spacer(1, 3 * mm))

    # proposal type as accent subtitle
    prop_type = ""
    if isinstance(proposal.get("project_overview"), dict):
        prop_type = proposal["project_overview"].get("type", "")
    if prop_type:
        elements.append(Paragraph(prop_type, styles["CoverAccent"]))
        elements.append(Spacer(1, 2 * mm))

    # accent line
    line = Table([[""]], colWidths=[100 * mm])
    line.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 1.5, palette.accent)]))
    line.hAlign = "CENTER"
    elements.append(line)
    elements.append(Spacer(1, 8 * mm))

    if cover_website:
        elements.append(Paragraph(cover_website, styles["CoverSubtitle"]))
    if cover_industry:
        elements.append(Paragraph(cover_industry, styles["CoverSubtitle"]))
    if cover_name:
        elements.append(Spacer(1, 4 * mm))
        elements.append(
            Paragraph(f"Prepared for: {cover_name}", styles["CoverSubtitle"])
        )

    # timeline & budget on cover
    overview = proposal.get("project_overview", {})
    if isinstance(overview, dict):
        timeline = overview.get("timeline", "")
        budget = overview.get("budget", "")
        if timeline or budget:
            elements.append(Spacer(1, 4 * mm))
            line2 = Table([[""]], colWidths=[60 * mm])
            line2.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.5, DEF_COVER_MUTED)]))
            line2.hAlign = "CENTER"
            elements.append(line2)
            elements.append(Spacer(1, 4 * mm))
        if timeline:
            elements.append(Paragraph(f"Timeline: {timeline}", styles["CoverSubtitle"]))
        if budget:
            elements.append(Paragraph(f"Budget: {budget}", styles["CoverSubtitle"]))

    # ── Determine section order ──
    # Preserve insertion order + place special sections correctly
    section_order = [
        "project_overview", "client_goals", "recommended_solution",
        "project_deliverables", "timeline", "budget", "risks",
        "success_metrics", "business_benefits", "future_upgrade_opportunities",
    ]

    # Build ordered section content from proposal, skipping those not present
    ordered_sections = []
    for key in section_order:
        if key in proposal:
            ordered_sections.append((key, proposal[key]))
    # Add any extra keys not in the defined order
    for key, value in proposal.items():
        if key not in section_order:
            ordered_sections.append((key, value))

    if ordered_sections:
        elements.append(PageBreak())

    for sec_name, sec_content in ordered_sections:
        elements.extend(_route_section(sec_name, sec_content, styles, palette))

    doc.build(
        elements,
        onFirstPage=_make_cover_bg(palette),
        onLaterPages=_make_inner_page(palette),
    )

    buf.seek(0)
    return buf.getvalue()
