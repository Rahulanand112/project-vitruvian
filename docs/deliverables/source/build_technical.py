"""Comprehensive technical document for Project Vitruvian.

Deliberately a different document from both the slide deck and the university
report: this one goes as deep as the code goes. Every formula corresponds to
an implemented function, every figure quoted was measured, and anything not
yet established says so.
"""

from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

FIGS = Path(sys.argv[1])
OUT = Path(sys.argv[2])

for name, file in [("Times", "times.ttf"), ("Times-Bold", "timesbd.ttf"),
                   ("Times-Italic", "timesi.ttf"), ("Times-BoldItalic", "timesbi.ttf")]:
    pdfmetrics.registerFont(TTFont(name, f"C:/Windows/Fonts/{file}"))
pdfmetrics.registerFontFamily("Times", normal="Times", bold="Times-Bold",
                              italic="Times-Italic", boldItalic="Times-BoldItalic")
for name, file in [("Mono", "consola.ttf"), ("Mono-Bold", "consolab.ttf")]:
    pdfmetrics.registerFont(TTFont(name, f"C:/Windows/Fonts/{file}"))

PAGE_W, PAGE_H = A4
LM, RM, TM, BM = 62, 56, 62, 56
COL_W = PAGE_W - LM - RM

INK = HexColor("#111418")
ACCENT = HexColor("#1f4e79")
RULE = HexColor("#c9d1d9")
SOFT = HexColor("#f4f6f8")
SOFT_ACCENT = HexColor("#eaf1f8")
WARN_BG = HexColor("#fdf6e6")
WARN_EDGE = HexColor("#d9a441")

body = ParagraphStyle("body", fontName="Times", fontSize=10.5, leading=14.6,
                      alignment=TA_JUSTIFY, spaceAfter=7, textColor=INK)
h1 = ParagraphStyle("h1", fontName="Times-Bold", fontSize=19, leading=23,
                    textColor=ACCENT, spaceBefore=0, spaceAfter=4)
h1n = ParagraphStyle("h1n", fontName="Times-Bold", fontSize=10, leading=13,
                     textColor=ACCENT, spaceAfter=2)
h2 = ParagraphStyle("h2", fontName="Times-Bold", fontSize=13, leading=16,
                    textColor=INK, spaceBefore=13, spaceAfter=5)
h3 = ParagraphStyle("h3", fontName="Times-BoldItalic", fontSize=11, leading=14,
                    textColor=INK, spaceBefore=9, spaceAfter=3)
cap = ParagraphStyle("cap", fontName="Times-Italic", fontSize=9, leading=11.6,
                     alignment=TA_CENTER, textColor=HexColor("#5a6472"),
                     spaceBefore=4, spaceAfter=11)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=15, bulletIndent=4,
                        spaceAfter=3)
mono = ParagraphStyle("mono", fontName="Mono", fontSize=8.6, leading=12.4,
                      textColor=INK, leftIndent=10, spaceBefore=3, spaceAfter=7)
eq = ParagraphStyle("eq", fontName="Times-Italic", fontSize=11.5, leading=16,
                    alignment=TA_CENTER, spaceBefore=6, spaceAfter=6)
callout = ParagraphStyle("callout", fontName="Times", fontSize=10, leading=13.6,
                         alignment=TA_JUSTIFY, textColor=INK)
lead = ParagraphStyle("lead", fontName="Times-Italic", fontSize=11.5, leading=15.5,
                      alignment=TA_JUSTIFY, textColor=HexColor("#3d4650"), spaceAfter=9)


def para(text):
    return Paragraph(text, body)


def bullets(items):
    return [Paragraph(t, bullet, bulletText="\u2022") for t in items]


def code(lines):
    return Paragraph("<br/>".join(lines.strip().split("\n")), mono)


def fig(name, width_mm, caption):
    from PIL import Image as PILImage
    path = FIGS / f"{name}.png"
    w, h = PILImage.open(path).size
    width = min(width_mm * mm, COL_W)
    return KeepTogether([Image(str(path), width=width, height=width * h / w,
                               hAlign="CENTER"),
                         Paragraph(caption, cap)])


def box(title, text, *, tone="info"):
    """A callout: reasoning that would interrupt the flow if left inline."""
    bg, edge = (SOFT_ACCENT, ACCENT) if tone == "info" else (WARN_BG, WARN_EDGE)
    inner = [Paragraph(f"<b>{title}</b>", ParagraphStyle(
        "ct", fontName="Times-Bold", fontSize=10.5, leading=13.5,
        textColor=edge, spaceAfter=3)),
        Paragraph(text, callout)]
    t = Table([[inner]], colWidths=[COL_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 2.2, edge),
        ("BOX", (0, 0), (-1, -1), 0.4, edge),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    return [Spacer(1, 3), t, Spacer(1, 10)]


def table(rows, widths, *, size=9.2, header=True, zebra=True):
    cs = ParagraphStyle("cs", fontName="Times", fontSize=size, leading=size + 3.2)
    hs = ParagraphStyle("hs", fontName="Times-Bold", fontSize=size, leading=size + 3.2,
                        textColor=HexColor("#ffffff"))
    data = [[Paragraph(c, hs if (header and i == 0) else cs) for c in row]
            for i, row in enumerate(rows)]
    total = sum(widths)
    t = Table(data, colWidths=[w / total * COL_W for w in widths],
              repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, RULE),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                  ("LINEBELOW", (0, 0), (-1, 0), 0.6, ACCENT)]
    if zebra:
        for r in range(1, len(rows)):
            if r % 2 == 0:
                style.append(("BACKGROUND", (0, r), (-1, r), SOFT))
    t.setStyle(TableStyle(style))
    return [Spacer(1, 3), t, Spacer(1, 11)]


# The running header names the section the page belongs to. It cannot be set
# while the story is built, because every flowable is constructed before any
# page is rendered - doing so left every page headed "16. Limitations". The
# chapter's starting page is instead recorded on a first pass and read back on
# a second.
CHAPTER_PAGES: dict[int, tuple[int, str]] = {}
PASS = {"recording": True}


class ChapterMark(Spacer):
    """Records which page a section starts on, for the running header."""

    def __init__(self, number, title):
        super().__init__(1, 0)
        self.number = number
        self.title = title

    def draw(self):
        if PASS["recording"]:
            page = self.canv.getPageNumber()
            CHAPTER_PAGES[page] = (self.number, self.title)


def header_for(page):
    """The most recent section to have started at or before this page."""
    best = None
    for start in sorted(CHAPTER_PAGES):
        if start <= page:
            best = CHAPTER_PAGES[start]
    return best


def chapter(number, title, standfirst=None):
    out = [ChapterMark(number, title),
           Paragraph(f"SECTION {number}", h1n), Paragraph(title, h1),
           Spacer(1, 2),
           Table([[""]], colWidths=[COL_W], rowHeights=[1.4],
                 style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), ACCENT)])),
           Spacer(1, 10)]
    if standfirst:
        out.append(Paragraph(standfirst, lead))
    return out


def running(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times", 8.5)
    canvas.setFillColor(HexColor("#7b848f"))
    canvas.drawString(LM, PAGE_H - 40, "PROJECT VITRUVIAN  \u00b7  COMPREHENSIVE TECHNICAL DOCUMENT")
    current = header_for(canvas.getPageNumber())
    if current:
        number, title = current
        label = title if len(title) < 52 else title[:49] + "…"
        canvas.drawRightString(PAGE_W - RM, PAGE_H - 40, f"{number}. {label}")
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.4)
    canvas.line(LM, PAGE_H - 46, PAGE_W - RM, PAGE_H - 46)
    canvas.line(LM, 40, PAGE_W - RM, 40)
    canvas.setFont("Times", 9)
    canvas.setFillColor(HexColor("#5a6472"))
    canvas.drawRightString(PAGE_W - RM, 28, str(canvas.getPageNumber() - 1))
    canvas.restoreState()


def title_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(ACCENT)
    canvas.rect(0, PAGE_H - 250, PAGE_W, 250, stroke=0, fill=1)
    canvas.setFillColor(HexColor("#ffffff"))
    canvas.setFont("Times-Bold", 34)
    canvas.drawString(LM, PAGE_H - 150, "Project Vitruvian")
    canvas.setFont("Times", 15)
    canvas.drawString(LM, PAGE_H - 178, "Comprehensive Technical Document")
    canvas.setFont("Times-Italic", 11)
    canvas.drawString(LM, PAGE_H - 202,
                      "Measurement-driven 3D body and garment modelling for "
                      "explainable clothing fit")
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.5)
    canvas.line(LM, 96, PAGE_W - RM, 96)
    canvas.setFillColor(HexColor("#5a6472"))
    canvas.setFont("Times", 9.5)
    canvas.drawString(LM, 80, "Rahul Anand  \u00b7  B.Tech. Computer Science and Engineering")
    canvas.drawString(LM, 66, "September 2026  \u00b7  Prototype build 329fe12")
    canvas.restoreState()
