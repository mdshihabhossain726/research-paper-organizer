# Member 4 (Team Leader) — Main App, UI, Integration, Docs

**Python lines (test shoho): ~1166**

Tumi leader: shob part ek jaygay jora lagao. Main window, layout, login window, logout, button wiring, save/load/search flow, ar root-er `main.py`, `run_tests.py`, README, docs. Onno 4 jon-er code tomar `app.py` theke call hoy.

## Folder-er file

- `app.py`
- `ui_builder.py`
- `login_dialog.py`
- `tests/test_app_smoke.py`
- `tests/test_login_dialog.py`

## Ki ki kaj kore

| File / part | Ki kore |
|---|---|
| `app.py` | `ResearchApp(user)` (QMainWindow): per-user notes, `log_out()`, `change_password()`, note save/load/delete/search, dirty-flag, keywords suggest, image insert, citations dialog, PDF/DOCX export menu. `main()` = login → app → logout → login loop. Shob mixin ekhane jora. |
| `ui_builder.py` | `UIBuilderMixin`: 3-panel layout (notes list | editor | preview), toolbar, **Insert ▾** menu, footer buttons, sidebar-e user name + Password/Log out button. |
| `login_dialog.py` | **Login window**: Sign in / Create account (brand panel, password strength bar, show-password, remember user name, error box). `LoginDialog(AuthManager)` → `dialog.user`. |
| `tests/test_app_smoke.py` | Pura window offscreen-e end-to-end test. |
| `root files` | `main.py`, `run_tests.py`, `README.md`, `docs/USER_GUIDE.md`, bat/spec files, roadmap — leader-er responsibility. |

## Main function / class

- `app.py`: `ResearchApp`, `main`
- `ui_builder.py`: `UIBuilderMixin`
- `login_dialog.py`: `LoginDialog`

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
- Login flow: main() e login → ResearchApp(user) → logout kivabe abar login dekhay?
