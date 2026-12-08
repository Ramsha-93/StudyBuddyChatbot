"""AI study notes: JSON banwao, phir ReportLab se PDF banao."""
import json
import re
from io import BytesIO
from xml.sax.saxutils import escape as xml_escape

from pydantic import BaseModel, Field, ValidationError
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

PURPLE = colors.HexColor("#7c3aed")
SOFT = colors.HexColor("#f1ecfd")


class Section(BaseModel):
    heading: str = Field(min_length=1)
    points: list[str] = Field(min_length=1)


class Definition(BaseModel):
    term: str = Field(min_length=1)
    meaning: str = Field(min_length=1)


class Notes(BaseModel):
    title: str = Field(min_length=1)
    summary: str = ""
    sections: list[Section] = Field(min_length=1)
    definitions: list[Definition] = []
    key_points: list[str] = []
    practice_questions: list[str] = []


def build_notes_prompt(language: str = "roman_urdu", level: str = "Beginner") -> str:
    lang = (
        "Notes Roman Urdu mein likho (English technical terms theek hain)."
        if language == "roman_urdu"
        else "Write the notes in simple English."
    )
    return (
        f"Tum ek study notes maker ho. Student ke liye saaf, mukhtasar notes banao, level: {level}. {lang} "
        "Di gayi baat-cheet ya topic ke mutabiq 3 se 5 sections banao (har ek mein 3 se 5 points), "
        "3 se 6 definitions, 5 key points aur 3 practice questions. "
        "Sirf JSON wapas do, koi aur text ya markdown nahi, is format mein: "
        '{"title": "...", "summary": "2 se 3 jumlay", '
        '"sections": [{"heading": "...", "points": ["...", "..."]}], '
        '"definitions": [{"term": "...", "meaning": "..."}], '
        '"key_points": ["..."], "practice_questions": ["..."]}'
    )


def parse_notes(text: str) -> Notes:
    """LLM ke jawab se Notes banao. Ghalat format par ValueError."""
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("JSON nahi mila")
    try:
        return Notes(**json.loads(cleaned[start:end + 1]))
    except (json.JSONDecodeError, TypeError, ValidationError) as e:
        raise ValueError(f"Notes ka format theek nahi: {e}") from e


_REPL = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
         "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u2192": "->", "\u00a0": " "}


def safe(text) -> str:
    """Standard PDF font ke liye: emoji hatao, markup escape karo."""
    text = str(text or "")
    for k, v in _REPL.items():
        text = text.replace(k, v)
    text = re.sub(r"[*`]+", "", text)
    text = text.encode("latin-1", "ignore").decode("latin-1")
    return xml_escape(text.strip())


def filename_for(notes: Notes) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", notes.title.lower()).strip("_")[:40] or "notes"
    return f"study_notes_{slug}.pdf"


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, "Study Buddy AI")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def render_notes_pdf(notes: Notes, date_text: str = "") -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title=safe(notes.title), author="Study Buddy AI",
    )
    ss = getSampleStyleSheet()
    title = ParagraphStyle("NTitle", parent=ss["Title"], textColor=PURPLE, fontSize=22, spaceAfter=4)
    head = ParagraphStyle("NHead", parent=ss["Heading2"], textColor=PURPLE, spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("NBody", parent=ss["BodyText"], fontSize=10.5, leading=15)
    bullet = ParagraphStyle("NBullet", parent=body, leftIndent=14, bulletIndent=2)
    small = ParagraphStyle("NSmall", parent=body, fontSize=9, textColor=colors.grey, alignment=1)

    story = [Paragraph(safe(notes.title), title)]
    if date_text:
        story.append(Paragraph(safe(date_text), small))
    story.append(Spacer(1, 8))
    if notes.summary:
        story.append(Paragraph(safe(notes.summary), body))

    for sec in notes.sections:
        story.append(Paragraph(safe(sec.heading), head))
        for p in sec.points:
            story.append(Paragraph(safe(p), bullet, bulletText="-"))

    if notes.definitions:
        story.append(Paragraph("Definitions", head))
        rows = [[Paragraph(f"<b>{safe(d.term)}</b>", body), Paragraph(safe(d.meaning), body)]
                for d in notes.definitions]
        table = Table(rows, colWidths=[4.5 * cm, 12.5 * cm])
        table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("BACKGROUND", (0, 0), (0, -1), SOFT),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(table)

    if notes.key_points:
        story.append(Paragraph("Important points", head))
        cell = [Paragraph(safe(k), bullet, bulletText="*") for k in notes.key_points]
        box = Table([[cell]], colWidths=[17 * cm])
        box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), SOFT),
            ("BOX", (0, 0), (-1, -1), 0.8, PURPLE),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(box)

    if notes.practice_questions:
        story.append(Paragraph("Practice questions", head))
        for i, q in enumerate(notes.practice_questions, 1):
            story.append(Paragraph(safe(q), bullet, bulletText=f"{i}."))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()