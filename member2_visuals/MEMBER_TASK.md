# Member 2 — Visuals: Charts, Plots, Geometry shapes (SVG) + App theme

**Python lines (test shoho): ~950**

Tumi app-er *visual* part banaccho: `[graph]`, `[plot]`, `[circle]`, `[angle]`, `[triangle]`, `[shape]` — shob SVG chobi python code diye ankha hoy (kono library lage na) — ar pura app-er stylesheet (theme).

## Folder-er file

- `diagrams.py`
- `geometry.py`
- `theme.py`
- `tests/test_diagrams.py`

## Ki ki kaj kore

| File / part | Ki kore |
|---|---|
| `diagrams.py — helpers` | SVG helper (`_svg`, `_text`, `_line`), option parser `parse_options`, `nice_ticks()`, `DiagramError`. |
| `diagrams.py — graph` | `graph()` bar/line/pie/scatter, multi-series, trend line. |
| `diagrams.py — plot` | `plot()` function graph. `compile_formula()` = *safe* evaluator (AST whitelist, `eval` use hoy na). |
| `geometry.py` | `circle()`, `angle()`, `triangle()` (SSS ar SAS), `shape()` (rectangle/square/ellipse/polygon). |
| `theme.py` | `APP_QSS` — pura app-er stylesheet (button, input, combo, menu, scrollbar, dialog). |

## Main function / class

- `diagrams.py`: `DiagramError`, `esc`, `fmt`, `parse_options`, `nice_ticks`, `graph`, `compile_formula`, `plot`
- `geometry.py`: `circle`, `angle`, `triangle`, `shape`
- `theme.py`: 

## Onno member-er sathe connection

geometry.py, diagrams.py-er helper use kore. Member 3-er shortcode engine tomar function call kore, Member 4 `theme.APP_QSS` load kore.

## Chalano / test

Project root theke (`research-paper-organizer/` folder):

```
python main.py          # pura app
python run_tests.py 2      # sudhu tomar part-er test
python run_tests.py        # shob test
```

## Checklist

- [ ] Nijer file gulo porba, shob function-er kaj bujhba
- [ ] Test chalie dekhba pass
- [ ] Ekta chhoto change korba ar test-o add korba
- [ ] Viva prosno-r uttor ready rakhba

## Viva prosno

- `eval()` use korle ki problem? Tumi kivabe safe korechho? (AST whitelist)
- nice_ticks algorithm kivabe kaj kore?
- Triangle SSS-e kivabe angle ber koro? (cosine rule)
- SVG keno, PNG na?
