# Member 4 (Team Leader) — Main App, UI, Integration, Docs

**Python lines (test shoho): ~983**

Tumi leader: shob part ek jaygay jora lagao. Main window, layout, citation window, button wiring, save/load/search flow, ar root-er `main.py`, `run_tests.py`, README, docs. Onno 4 jon-er code tomar `app.py` theke call hoy.

## Folder-er file

- `app.py`
- `ui_builder.py`
- `citation_dialog.py`
- `tests/test_app_smoke.py`

## Ki ki kaj kore

| File / part | Ki kore |
|---|---|
| `app.py` | `ResearchApp` (QMainWindow): note save/load/delete/search, dirty-flag, keywords suggest, image insert, citations dialog, PDF/DOCX export menu. `main()`. Shob mixin ekhane jora. |
| `ui_builder.py` | `UIBuilderMixin`: 3-panel layout (notes list | editor | preview), toolbar, **Insert ▾** menu, footer buttons. |
| `citation_dialog.py` | `CitationDialog`: citation window (form, live APA preview, Save/Delete/Insert in-text button). Member 5-er `citations.py` use kore. |
| `tests/test_app_smoke.py` | Pura window offscreen-e end-to-end test. |
| `root files` | `main.py`, `run_tests.py`, `README.md`, `docs/USER_GUIDE.md`, bat/spec files, roadmap — leader-er responsibility. |

## Main function / class

- `app.py`: `ResearchApp`
- `ui_builder.py`: `UIBuilderMixin`
- `citation_dialog.py`: `CitationDialog`

## Onno member-er sathe connection

Shob member-er file (tumi integrator).

## Chalano / test

Project root theke (`research-paper-organizer/` folder):

```
python main.py          # pura app
python run_tests.py 4      # sudhu tomar part-er test
python run_tests.py        # shob test
```

## Checklist

- [ ] Nijer file gulo porba, shob function-er kaj bujhba
- [ ] Test chalie dekhba pass
- [ ] Ekta chhoto change korba ar test-o add korba
- [ ] Viva prosno-r uttor ready rakhba

## Viva prosno

- Mixin architecture keno?
- Signal/slot ki? Ekta example dao.
- Dirty flag ki kaj kore?
- Pura flow: type → preview → save → export.
