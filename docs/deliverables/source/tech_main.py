"""Assemble and render the comprehensive technical document."""

from reportlab.lib.pagesizes import A4
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate

import build_technical as B
import tech_part1
import tech_part2

PAGE_W, PAGE_H = A4


class Doc(BaseDocTemplate):
    def __init__(self, path):
        super().__init__(
            path, pagesize=A4,
            leftMargin=B.LM, rightMargin=B.RM, topMargin=B.TM, bottomMargin=B.BM,
            title="Project Vitruvian - Comprehensive Technical Document",
            author="Rahul Anand")
        frame = Frame(B.LM, B.BM, B.COL_W, PAGE_H - B.TM - B.BM, id="f",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="title", frames=[frame], onPage=B.title_page),
            PageTemplate(id="main", frames=[frame], onPage=B.running),
        ])


import io

# Pass one records where each section begins; pass two renders with the
# running headers that knowledge makes possible.
B.PASS["recording"] = True
Doc(io.BytesIO()).build(tech_part1.build() + tech_part2.build())

B.PASS["recording"] = False
Doc(str(B.OUT)).build(tech_part1.build() + tech_part2.build())
print(f"wrote {B.OUT}  ({len(B.CHAPTER_PAGES)} sections)")
