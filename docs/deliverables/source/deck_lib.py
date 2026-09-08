"""Slide-building helpers for the Vitruvian presentation.

One visual system throughout: a deep navy for title and section dividers, white
for content, a single accent, and Cambria/Calibri which both ship with Office
and render true-to-width. Every slide carries one idea.
"""

from __future__ import annotations

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

W, H = Inches(13.333), Inches(7.5)
M = Inches(0.72)

NAVY = RGBColor(0x14, 0x24, 0x3B)
INK = RGBColor(0x1A, 0x1F, 0x27)
BODY = RGBColor(0x3D, 0x46, 0x50)
MUTED = RGBColor(0x74, 0x7E, 0x8A)
ACCENT = RGBColor(0x1F, 0x6F, 0xB8)
ACCENT_DK = RGBColor(0x1F, 0x4E, 0x79)
SOFT = RGBColor(0xF2, 0xF5, 0xF8)
LINE = RGBColor(0xD8, 0xDF, 0xE6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GOOD = RGBColor(0x1E, 0x8E, 0x5A)
WARN = RGBColor(0xB4, 0x7A, 0x1E)
BAD = RGBColor(0xC0, 0x39, 0x35)

HEAD = "Cambria"
TEXT = "Calibri"


def deck():
    p = Presentation()
    p.slide_width, p.slide_height = W, H
    return p


def _blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _tf(shape, size, colour, font=TEXT, bold=False, align=PP_ALIGN.LEFT,
        space=0, line=1.0):
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p0 = tf.paragraphs[0]
    p0.alignment = align
    p0.space_after = Pt(space)
    p0.line_spacing = line
    return tf


def text(slide, x, y, w, h, s, *, size=16, colour=BODY, font=TEXT, bold=False,
         align=PP_ALIGN.LEFT, italic=False, line=1.15, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = s.split("\n")
    for i, chunk in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.line_spacing = line
        run = para.add_run()
        run.text = chunk
        run.font.size = Pt(size)
        run.font.color.rgb = colour
        run.font.name = font
        run.font.bold = bold
        run.font.italic = italic
    return box


def bullets(slide, x, y, w, h, items, *, size=15, colour=BODY, gap=9, line=1.2):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.space_after = Pt(gap)
        para.line_spacing = line
        bold_lead = None
        rest = item
        if item.startswith("**"):
            bold_lead, rest = item[2:].split("**", 1)
        dot = para.add_run()
        dot.text = "•   "
        dot.font.size = Pt(size)
        dot.font.color.rgb = ACCENT
        dot.font.name = TEXT
        if bold_lead:
            r = para.add_run()
            r.text = bold_lead
            r.font.size = Pt(size)
            r.font.bold = True
            r.font.color.rgb = INK
            r.font.name = TEXT
        r = para.add_run()
        r.text = rest
        r.font.size = Pt(size)
        r.font.color.rgb = colour
        r.font.name = TEXT
    return box


def rect(slide, x, y, w, h, fill, *, line=None, width=Pt(1)):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = width
    sh.shadow.inherit = False
    return sh


def card(slide, x, y, w, h, title, body_text, *, size=13, title_size=15,
         fill=SOFT, edge=LINE, title_colour=ACCENT_DK):
    rect(slide, x, y, w, h, fill, line=edge)
    pad = Inches(0.22)
    text(slide, x + pad, y + pad, w - 2 * pad, Inches(0.34), title,
         size=title_size, colour=title_colour, font=HEAD, bold=True)
    text(slide, x + pad, y + pad + Inches(0.38), w - 2 * pad, h - Inches(0.72),
         body_text, size=size, colour=BODY, line=1.18)


def stat(slide, x, y, w, value, label, *, colour=ACCENT_DK, size=40):
    text(slide, x, y, w, Inches(0.66), value, size=size, colour=colour,
         font=HEAD, bold=True)
    text(slide, x, y + Inches(0.62), w, Inches(0.6), label, size=11.5, colour=MUTED)


def title_slide(prs, kicker, title, subtitle, footer, image=None):
    s = _blank(prs)
    rect(s, 0, 0, W, H, NAVY)
    if image:
        s.shapes.add_picture(str(image), Inches(8.5), Inches(0.1),
                             height=Inches(7.3))
    text(s, M, Inches(1.9), Inches(8.0), Inches(0.4), kicker,
         size=13, colour=RGBColor(0x8F, 0xB6, 0xE0), font=TEXT, bold=True)
    text(s, M, Inches(2.35), Inches(8.0), Inches(2.0), title,
         size=44, colour=WHITE, font=HEAD, bold=True, line=1.03)
    rect(s, M, Inches(4.35), Inches(1.1), Pt(3), ACCENT)
    text(s, M, Inches(4.72), Inches(7.4), Inches(1.0), subtitle,
         size=17, colour=RGBColor(0xC4, 0xD3, 0xE4), line=1.25)
    text(s, M, Inches(6.55), Inches(8.0), Inches(0.6), footer,
         size=12, colour=RGBColor(0x8A, 0x9C, 0xB2))
    return s


def section_slide(prs, number, title, standfirst):
    s = _blank(prs)
    rect(s, 0, 0, W, H, NAVY)
    text(s, M, Inches(2.55), Inches(2.0), Inches(0.5), number,
         size=15, colour=ACCENT, font=HEAD, bold=True)
    text(s, M, Inches(3.0), Inches(10.5), Inches(1.1), title,
         size=36, colour=WHITE, font=HEAD, bold=True, line=1.05)
    rect(s, M, Inches(4.3), Inches(0.9), Pt(3), ACCENT)
    text(s, M, Inches(4.62), Inches(9.0), Inches(1.0), standfirst,
         size=15, colour=RGBColor(0xB9, 0xC9, 0xDC), italic=True, line=1.3)
    return s


def content_slide(prs, title, *, kicker=None, footnote=None, number=None):
    s = _blank(prs)
    rect(s, 0, 0, W, H, WHITE)
    y = Inches(0.5)
    if kicker:
        text(s, M, y, Inches(9.0), Inches(0.3), kicker.upper(),
             size=11, colour=ACCENT, font=TEXT, bold=True)
        y = Inches(0.82)
    text(s, M, y, Inches(11.9), Inches(0.7), title,
         size=28, colour=INK, font=HEAD, bold=True, line=1.05)
    if footnote:
        text(s, M, Inches(6.86), Inches(11.9), Inches(0.4), footnote,
             size=10.5, colour=MUTED, italic=True)
    if number is not None:
        text(s, Inches(12.3), Inches(6.86), Inches(0.6), Inches(0.3), str(number),
             size=10.5, colour=MUTED, align=PP_ALIGN.RIGHT)
    return s


def picture(slide, path, x, y, *, width=None, height=None, caption=None,
            frame=True):
    if width is not None:
        pic = slide.shapes.add_picture(str(path), x, y, width=width)
    else:
        pic = slide.shapes.add_picture(str(path), x, y, height=height)
    if frame:
        edge = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y,
                                      pic.width, pic.height)
        edge.fill.background()
        edge.line.color.rgb = LINE
        edge.line.width = Pt(0.75)
        edge.shadow.inherit = False
    if caption:
        text(slide, x, y + pic.height + Inches(0.09), pic.width, Inches(0.3),
             caption, size=10.5, colour=MUTED, italic=True, align=PP_ALIGN.CENTER)
    return pic


def fit_picture(slide, path, x, y, max_w, max_h, *, caption=None, frame=False,
                centre=True):
    """Place an image scaled to fit inside a box, never overflowing it.

    Sizing by width alone silently overflowed the slide whenever a diagram was
    taller than it was wide - the architecture figure ran 0.4 inches off the
    bottom before this existed.
    """
    from PIL import Image as PILImage
    iw, ih = PILImage.open(str(path)).size
    scale = min(max_w / iw, max_h / ih)
    w, h = int(iw * scale), int(ih * scale)
    px = x + (max_w - w) // 2 if centre else x
    py = y + (max_h - h) // 2 if centre else y
    pic = slide.shapes.add_picture(str(path), px, py, width=w, height=h)
    if frame:
        edge = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, px, py, w, h)
        edge.fill.background()
        edge.line.color.rgb = LINE
        edge.line.width = Pt(0.75)
        edge.shadow.inherit = False
    if caption:
        text(slide, px, py + h + Inches(0.08), w, Inches(0.28), caption,
             size=10.5, colour=MUTED, italic=True, align=PP_ALIGN.CENTER)
    return pic


def table(slide, x, y, w, rows, col_w, *, size=12, header=True, row_h=Inches(0.36)):
    n_r, n_c = len(rows), len(rows[0])
    shape = slide.shapes.add_table(n_r, n_c, x, y, w, row_h * n_r)
    tbl = shape.table
    total = sum(col_w)
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Emu(int(w * cw / total))
    for r, row in enumerate(rows):
        tbl.rows[r].height = row_h
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = ""
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            para = cell.text_frame.paragraphs[0]
            run = para.add_run()
            run.text = value
            run.font.size = Pt(size)
            run.font.name = TEXT
            is_head = header and r == 0
            run.font.bold = is_head
            run.font.color.rgb = WHITE if is_head else BODY
            cell.fill.solid()
            if is_head:
                cell.fill.fore_color.rgb = ACCENT_DK
            elif r % 2 == 0:
                cell.fill.fore_color.rgb = SOFT
            else:
                cell.fill.fore_color.rgb = WHITE
    return shape


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s.strip()
