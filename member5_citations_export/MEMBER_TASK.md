# Member 5 — APA Citations + PDF/DOCX Export

**Python lines (test shoho): ~1006**

Tumi *academic* part banaccho: APA 7 reference format ar citation database, ar note-ke PDF / Word file-e export (chobi, chart, box shoho).

## Folder-er file

- `citations.py`
- `exporter.py`
- `tests/test_citations.py`
- `tests/test_exporter.py`

## Ki ki kaj kore

| File / part | Ki kore |
|---|---|
| `citations.py` | `format_apa()`, `format_in_text()`, `validate()`, `parse_authors()`, `CitationManager` (citations table, note delete hole cascade). |
| `exporter.py — PDF` | `build_export_html()`, `export_pdf()` (QtWebEngine `printToPdf`, print CSS). |
| `exporter.py — DOCX` | `export_docx()` + `_DocxBuilder(HTMLParser)`: heading, list, table, image + Figure caption, callout box, highlight, sup/sub, page break. `svg_to_png()`. |

## Main function / class

- `citations.py`: `format_apa`, `format_in_text`, `validate`, `parse_authors`, `CitationManager`
- `exporter.py`: `compose_markdown`, `add_figure_captions`, `build_export_html`, `export_pdf`, `svg_to_png`, `export_docx`

## Onno member-er sathe connection

Member 4-er `citation_dialog.py` tomar `citations.py` use kore. exporter.py: shortcodes.py + preview.py (Member 3), images.py (Member 1). Citation test: database.py (Member 1).

## Chalano / test

Project root theke (`research-paper-organizer/` folder):

```
python main.py          # pura app
python run_tests.py 5      # sudhu tomar part-er test
python run_tests.py        # shob test
```

## Checklist

- [ ] Nijer file gulo porba, shob function-er kaj bujhba
- [ ] Test chalie dekhba pass
- [ ] Ekta chhoto change korba ar test-o add korba
- [ ] Viva prosno-r uttor ready rakhba

## Viva prosno

- APA 7 in-text rule ki? (Smith, 2023 / Smith & Lee, 2023 / Smith et al., 2023)
- PDF kivabe banao? (HTML → printToPdf)
- DOCX-e HTML kivabe convert hoy? (HTMLParser + python-docx)
- Chart Word-e kivabe jay? (SVG → QSvgRenderer → PNG)
