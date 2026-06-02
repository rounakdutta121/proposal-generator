import base64
import re
import logging
from io import BytesIO
from typing import Any, Dict, Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem,
    Image, PageBreak, Table, TableStyle,
)

logger = logging.getLogger(__name__)

# ── Color Palette ──
DARK_BG      = HexColor('#0B1120')
ACCENT       = HexColor('#3B82F6')
PRIMARY      = HexColor('#1E293B')
TEXT_DARK    = HexColor('#1E293B')
TEXT_MUTED   = HexColor('#64748B')
WHITE        = HexColor('#FFFFFF')
BG_LIGHT     = HexColor('#F8FAFC')
DIVIDER_CLR  = HexColor('#E2E8F0')
BULLET_CLR   = HexColor('#3B82F6')
COVER_MUTED  = HexColor('#94A3B8')
BODY_BG      = HexColor('#F1F5F9')

PAGE_W, PAGE_H = A4
MARGIN = 22 * mm
USABLE_W = PAGE_W - 2 * MARGIN
COVER_MARGIN = 40 * mm

METADATA_KEYS = {"company_name", "company", "website", "industry", "title"}


def _build_styles():
    base = getSampleStyleSheet()

    base.add(ParagraphStyle(
        'CoverTitle',
        fontName='Helvetica-Bold',
        fontSize=36,
        leading=42,
        alignment=TA_CENTER,
        textColor=WHITE,
        spaceAfter=8,
    ))

    base.add(ParagraphStyle(
        'CoverSubtitle',
        fontName='Helvetica',
        fontSize=11,
        leading=15,
        alignment=TA_CENTER,
        textColor=COVER_MUTED,
        spaceAfter=4,
    ))

    base.add(ParagraphStyle(
        'SectionTitle',
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=PRIMARY,
        spaceBefore=0,
        spaceAfter=0,
    ))

    base.add(ParagraphStyle(
        'SubSectionTitle',
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=PRIMARY,
        spaceBefore=10,
        spaceAfter=3,
    ))

    base.add(ParagraphStyle(
        'CustomBody',
        fontName='Helvetica',
        fontSize=10,
        leading=15,
        alignment=TA_JUSTIFY,
        textColor=TEXT_DARK,
        spaceAfter=8,
    ))

    base.add(ParagraphStyle(
        'BulletText',
        fontName='Helvetica',
        fontSize=10,
        leading=15,
        textColor=TEXT_DARK,
        spaceAfter=4,
        leftIndent=24,
    ))

    return base


def _section_header(title: str, styles) -> Table:
    tbl = Table(
        [[Paragraph(title, styles['SectionTitle'])]],
        colWidths=[USABLE_W],
    )
    tbl.setStyle(TableStyle([
        ('LEFTPADDING', (0, 0), (-1, -1), 14),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('LINELEFT', (0, 0), (-1, -1), 4, ACCENT),
        ('BACKGROUND', (0, 0), (-1, -1), BODY_BG),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LINEBELOW', (0, 0), (-1, -1), 0.5, DIVIDER_CLR),
    ]))
    return tbl


def _render_content(content: Any, styles, indent: int = 0) -> list:
    elements = []

    if content is None:
        return elements

    if isinstance(content, (bool, int, float)):
        elements.append(Paragraph(str(content), styles['CustomBody']))

    elif isinstance(content, str):
        elements.append(Paragraph(content, styles['CustomBody']))

    elif isinstance(content, list):
        items = []
        for item in content:
            if isinstance(item, str):
                items.append(ListItem(Paragraph(item, styles['BulletText'])))
            else:
                sub = _render_content(item, styles, indent + 1)
                for el in sub:
                    items.append(ListItem(el))
        if items:
            elements.append(ListFlowable(
                items,
                bulletType='bullet',
                bulletFontSize=6,
                bulletColor=BULLET_CLR,
                leftIndent=10 + indent * 15,
            ))

    elif isinstance(content, dict):
        for key, value in content.items():
            title = key.replace('_', ' ').title()
            elements.append(Paragraph(title, styles['SubSectionTitle']))
            elements.extend(_render_content(value, styles, indent + 1))

    return elements


# ── Page drawing callbacks ──

def _draw_cover_bg(canvas, doc):
    canvas.saveState()

    canvas.setFillColor(DARK_BG)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    c = COVER_MARGIN
    gap = 40
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(2)
    # top-left corner bracket
    canvas.line(c, PAGE_H - c - gap, c, PAGE_H - c)
    canvas.line(c, PAGE_H - c, c + gap, PAGE_H - c)
    # bottom-right corner bracket
    canvas.line(PAGE_W - c, c + gap, PAGE_W - c, c)
    canvas.line(PAGE_W - c, c, PAGE_W - c - gap, c)

    # accent stripe across middle area
    y = PAGE_H * 0.38
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(0.75)
    canvas.line(PAGE_W * 0.12, y, PAGE_W * 0.88, y)

    canvas.restoreState()


def _draw_inner_page(canvas, doc):
    canvas.saveState()

    # top accent bar
    canvas.setFillColor(DARK_BG)
    canvas.rect(0, PAGE_H - 5, PAGE_W, 5, fill=1, stroke=0)

    # footer line
    canvas.setStrokeColor(DIVIDER_CLR)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, 20 * mm, PAGE_W - MARGIN, 20 * mm)

    # page number
    canvas.setFillColor(TEXT_MUTED)
    canvas.setFont('Helvetica', 8)
    canvas.drawCentredString(PAGE_W / 2, 16 * mm, str(doc.page))

    canvas.restoreState()


# ── Main ──

def generate_proposal_pdf(
    proposal: Dict[str, Any],
    assets: Optional[Dict[str, Any]] = None,
) -> bytes:
    buf = BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=MARGIN,
        bottomMargin=24 * mm,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        title='Business Proposal',
    )

    styles = _build_styles()
    elements = []

    # separate metadata from section content
    cover = {}
    sections = {}
    for key, value in proposal.items():
        norm = key.lower().replace(' ', '_')
        if norm in METADATA_KEYS or key in METADATA_KEYS:
            cover[key] = value
        else:
            sections[key] = value

    company = cover.get('company_name') or cover.get('company') or 'Business Proposal'
    website = cover.get('website', '')
    industry = cover.get('industry', '')
    prop_title = cover.get('title', '')

    # ══════════════════════════════════════════
    #  COVER PAGE
    # ══════════════════════════════════════════

    elements.append(Spacer(1, 55 * mm))

    # logo
    if assets and assets.get('logo_base64'):
        try:
            raw = assets['logo_base64']
            if raw.startswith('data:image'):
                raw = re.sub(r'^data:image/\w+;base64,', '', raw)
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
            img.hAlign = 'CENTER'
            elements.append(img)
            elements.append(Spacer(1, 14 * mm))
        except Exception:
            logger.warning('Logo processing failed', exc_info=True)

    elements.append(Paragraph(company, styles['CoverTitle']))
    elements.append(Spacer(1, 3 * mm))

    if prop_title:
        ps = ParagraphStyle('_ct', parent=styles['CoverSubtitle'],
                            fontName='Helvetica-Bold', fontSize=13,
                            leading=17, textColor=ACCENT)
        elements.append(Paragraph(prop_title, ps))
        elements.append(Spacer(1, 8 * mm))

    # accent line under title
    line = Table([['']], colWidths=[100 * mm])
    line.setStyle(TableStyle([('LINEBELOW', (0, 0), (-1, -1), 1.5, ACCENT)]))
    line.hAlign = 'CENTER'
    elements.append(line)
    elements.append(Spacer(1, 8 * mm))

    if website:
        elements.append(Paragraph(website, styles['CoverSubtitle']))
    if industry:
        elements.append(Paragraph(industry, styles['CoverSubtitle']))

    if sections:
        elements.append(PageBreak())

    # ══════════════════════════════════════════
    #  PROPOSAL SECTIONS
    # ══════════════════════════════════════════

    for sec_title, sec_content in sections.items():
        formatted = sec_title.replace('_', ' ').title()
        elements.append(_section_header(formatted, styles))
        elements.append(Spacer(1, 4 * mm))
        elements.extend(_render_content(sec_content, styles))
        elements.append(Spacer(1, 6 * mm))

    doc.build(
        elements,
        onFirstPage=_draw_cover_bg,
        onLaterPages=_draw_inner_page,
    )

    buf.seek(0)
    return buf.getvalue()
