# Deliverables

Three documents, all describing the same build (`329fe12`). Where they differ
in depth they never differ in fact: every figure quoted was measured on the
running system, and the same numbers appear in all three.

| File | What it is | Extent |
|---|---|---|
| `PROJECT_VITRUVIAN_FINAL_PRESENTATION.pptx` | Viva and review presentation, with speaker notes on 28 of 32 slides | 32 slides |
| `PROJECT_VITRUVIAN_COMPREHENSIVE_TECHNICAL_DOCUMENT.pdf` | The deepest account of the system: architecture, mathematics, defects found and fixed, measured performance | 28 pages |
| `PROJECT_VITRUVIAN_UNIVERSITY_PROJECT_REPORT.pdf` | Formal Project-I report, formatted to the supplied BCSE497J reference | 19 pages |

## Before submitting the university report

Two fields are intentionally left as placeholders rather than invented:

- `[REGISTRATION NUMBER]` on the cover
- `[SUPERVISOR NAME]` on the cover

Edit `source/build_report.py` and re-run it.

## Rebuilding

All three are generated, not hand-assembled, so they can be regenerated after
any code change and will pick up new numbers.

```bash
# 1. Start the application, then capture fresh screenshots
node source/shots-final.mjs figures

# 2. Regenerate the diagrams
python source/diagrams.py figures

# 3. Build the documents
python source/build_deck.py    figures PROJECT_VITRUVIAN_FINAL_PRESENTATION.pptx
python source/tech_main.py     figures PROJECT_VITRUVIAN_COMPREHENSIVE_TECHNICAL_DOCUMENT.pdf
python source/build_report.py  figures PROJECT_VITRUVIAN_UNIVERSITY_PROJECT_REPORT.pdf
```

Requires `reportlab`, `matplotlib`, `python-pptx`, `pillow` and, for the
screenshots, `puppeteer-core` with Chrome installed.

## A note on what these documents claim

All three state plainly that the system's accuracy is **unknown**: no validation
study has been run, and the catalogue's 154 garment measurements are synthetic,
which is why the application honestly reports 0% garment-data confidence. No
accuracy, error or agreement figure is quoted anywhere in any of the three.
