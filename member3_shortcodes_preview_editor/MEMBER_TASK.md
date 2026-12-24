# Member 3 — Shortcode engine, Live Preview, Smart Editor + App theme

**Python lines (test shoho): ~1087**

Tumi *notun syntax-er brain* banaccho: `[note]`, `[tip]`, `[compare]`, `[toc]`… text theke HTML, live preview (scroll sync shoho), ar VS Code-er moto `/` + Tab suggestion editor.

## Folder-er file

- `shortcodes.py`
- `preview.py`
- `editor_assist.py`
- `theme.py`
- `tests/test_shortcodes.py`
- `tests/test_preview.py`
- `tests/test_editor_assist.py`

## Ki ki kaj kore

| File / part | Ki kore |
|---|---|
| `shortcodes.py` | `render(text, target)`: code protect → block shortcode regex → placeholder → markdown → placeholder replace. Boxes, compare, toc, pagebreak, highlight, sup/sub, date, `[m]`. `add_line_marks()` = scroll-sync marker. |
| `preview.py` | `PREVIEW_CSS`, `render_markdown_html()`, `PreviewMixin` (QtWebEngine-e HTML dekhano, `sync_scroll_with_cursor`). |
| `theme.py` | `APP_QSS` — pura app-er stylesheet (button, input, combo, menu, scrollbar, dialog). |
| `editor_assist.py` | `MarkdownEditor`: `/` popup completer, Tab insert, `SNIPPETS` (`§` = cursor jaygay), `WRAPPERS`, list auto-continue, image drag&drop/paste. |

## Main function / class

- `shortcodes.py`: `esc`, `today_text`, `add_line_marks`, `render`
- `preview.py`: `render_markdown_html`, `PreviewMixin`
- `editor_assist.py`: `MarkdownEditor`
- `theme.py`: 

## Onno member-er sathe connection

Member 2 (diagrams.py, mathfmt.py) ar Member 1 (images.py) er function use kore.

## Chalano / test

Project root theke (`research-paper-organizer/` folder):

```
python main.py          # pura app
python run_tests.py 3      # sudhu tomar part-er test
python run_tests.py        # shob test
```

## Checklist

- [ ] Nijer file gulo porba, shob function-er kaj bujhba
- [ ] Test chalie dekhba pass
- [ ] Ekta chhoto change korba ar test-o add korba
- [ ] Viva prosno-r uttor ready rakhba

## Viva prosno

- Placeholder (`SCPH0X`) keno use korechi?
- Code block-er bhetor shortcode keno render hoy na?
- Preview scroll sync kivabe kaj kore? (srcln marker + interpolation)
- `§` cursor marker ki kaj kore?
