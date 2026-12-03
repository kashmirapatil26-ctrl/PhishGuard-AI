"""PDF report builder (ReportLab). The PDF is built in memory; no files are written.

Everything that comes from the user (URL, email text, QR content) is cleaned and
XML-escaped first, because ReportLab's Paragraph parses markup, and long
unbroken strings (URLs) are wrapped with `wordWrap="CJK"` so they never run off
the page.
"""
import re
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

INK = colors.HexColor("#0E1B2E")
TEAL = colors.HexColor("#0B7285")
MUTED = colors.HexColor("#5B6B7F")
LINE = colors.HexColor("#DCE2EA")
LEVEL_COLORS = {
    "Low": colors.HexColor("#1B7F4B"),
    "Medium": colors.HexColor("#A86A0C"),
    "High": colors.HexColor("#C2410C"),
    "Critical": colors.HexColor("#B42318"),
}
SCAN_LABELS = {"url": "URL", "email": "Email", "sms": "SMS", "qr": "QR code"}
MAX_CONTENT_CHARS = 3000

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def scan_label(kind):
    return SCAN_LABELS.get(kind, "Scan")


def report_filename(kind, when=None):
    """e.g. PhishGuard_URL_Report_20261201_153000.pdf"""
    when = when or datetime.now()
    label = {"url": "URL", "email": "Email", "sms": "SMS", "qr": "QR"}.get(kind, "Scan")
    return f"PhishGuard_{label}_Report_{when.strftime('%Y%m%d_%H%M%S')}.pdf"


def _clean(text):
    """Make text safe for ReportLab's built-in fonts.

    Control characters are dropped. Characters the standard PDF fonts cannot draw
    (other alphabets, emoji) become '?' instead of black boxes.
    Returns (text, had_replacements).
    """
    text = _CONTROL.sub("", str(text or "")).replace("\r\n", "\n").replace("\r", "\n")
    safe = text.encode("cp1252", "replace").decode("cp1252")
    return safe, safe != text


def _para(text, style):
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def generate_report(result, analysis_type="url", submitted="", tips=None, scanned_at=None, note="",
                    explanations=None):
    """Build the PDF and return a BytesIO positioned at the start."""
    result = result or {}
    scanned_at = scanned_at or datetime.now()
    buffer = BytesIO()

    base = getSampleStyleSheet()
    body = ParagraphStyle("pg_body", parent=base["BodyText"], fontName="Helvetica", fontSize=10,
                          leading=14, textColor=INK, alignment=TA_LEFT, wordWrap="CJK")
    small = ParagraphStyle("pg_small", parent=body, fontSize=8.5, leading=12, textColor=MUTED)
    h2 = ParagraphStyle("pg_h2", parent=body, fontName="Helvetica-Bold", fontSize=12.5, leading=16,
                        textColor=INK, spaceBefore=14, spaceAfter=6)
    brand = ParagraphStyle("pg_brand", parent=body, fontName="Helvetica-Bold", fontSize=22, leading=26,
                           textColor=INK)
    sub = ParagraphStyle("pg_sub", parent=body, fontSize=10.5, textColor=MUTED)
    mono = ParagraphStyle("pg_mono", parent=body, fontName="Courier", fontSize=9, leading=12.5,
                          backColor=colors.HexColor("#F3F6FA"), borderColor=LINE, borderWidth=0.6,
                          borderPadding=(6, 6, 6, 6), spaceBefore=4, spaceAfter=4)
    bullet = ParagraphStyle("pg_bullet", parent=body, leftIndent=12, bulletIndent=0, spaceAfter=3)

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.line(20 * mm, 14 * mm, A4[0] - 20 * mm, 14 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(20 * mm, 9.5 * mm, "PhishGuard is an awareness tool, not a security certification.")
        canvas.drawRightString(A4[0] - 20 * mm, 9.5 * mm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=20 * mm,
                            title="PhishGuard Report", author="PhishGuard")
    story = [Paragraph("PhishGuard", brand), Paragraph("Phishing analysis report", sub), Spacer(1, 5 * mm)]

    level = result.get("level") or "Low"
    score = result.get("score", 0)
    level_color = LEVEL_COLORS.get(level, INK)
    rows = [
        ["Scan type", scan_label(analysis_type)],
        ["Scan date and time", scanned_at.strftime("%d %b %Y, %H:%M:%S")],
        ["Risk score", f"{score} / 100"],
        ["Risk level", level],
    ]
    summary = Table(rows, colWidths=[42 * mm, 128 * mm])
    summary.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica"), ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"), ("TEXTCOLOR", (1, 0), (1, -1), INK),
        ("TEXTCOLOR", (1, 3), (1, 3), level_color), ("FONTSIZE", (0, 0), (-1, -1), 10.5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE), ("LINEABOVE", (0, 0), (-1, 0), 1.2, TEAL),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(summary)

    replaced = False
    if note:
        n, r = _clean(note)
        replaced |= r
        story += [Spacer(1, 3 * mm), _para(n, small)]

    story.append(Paragraph("Analyzed content", h2))
    content, r = _clean(submitted)
    replaced |= r
    if not content.strip():
        content = "(no content was provided)"
    truncated = len(content) > MAX_CONTENT_CHARS
    if truncated:
        content = content[:MAX_CONTENT_CHARS]
    story.append(_para(content, mono))
    if truncated:
        story.append(_para(f"Content shortened to the first {MAX_CONTENT_CHARS} characters.", small))

    story.append(Paragraph("Detection reasons", h2))
    reasons = result.get("reasons") or ["No suspicious indicators were detected."]
    for reason in reasons:
        text, r = _clean(reason)
        replaced |= r
        story.append(Paragraph(escape(text), bullet, bulletText="\u2022"))

    keywords = []
    for k in result.get("keywords") or []:
        if k and k not in keywords:
            keywords.append(k)
    if keywords and analysis_type in ("email", "sms", "url", "qr"):
        story.append(Paragraph("Suspicious keywords", h2))
        text, r = _clean(", ".join(keywords))
        replaced |= r
        story.append(_para(text, body))

    if explanations:
        story.append(Paragraph("What the findings mean", h2))
        for item in explanations:
            word, r1 = _clean(item.get("word", ""))
            why, r2 = _clean(item.get("why", ""))
            replaced |= r1 or r2
            story.append(Paragraph(f"<b>{escape(word)}</b>: {escape(why)}", bullet, bulletText="\u2022"))

    tip_list = tips or ["Always verify the sender and the website before sharing information."]
    tip_flow = [Paragraph("Security tips for this scan", h2)]
    for tip in tip_list:
        text, r = _clean(tip)
        replaced |= r
        tip_flow.append(Paragraph(escape(text), bullet, bulletText="\u2022"))
    story.append(KeepTogether(tip_flow))

    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(
        "A safe result does not guarantee that a website or message is completely safe. "
        "PhishGuard checks content with fixed rules and never opens links.", small))
    if replaced:
        story.append(Paragraph("Some characters could not be shown in this PDF and appear as '?'.", small))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    buffer.seek(0)
    return buffer
