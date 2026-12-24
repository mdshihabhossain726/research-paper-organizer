<div align="center">

<img src="banner.svg" alt="Research Paper Organizer banner" width="100%">

<br>

**A clean, local-first desktop app for writing, searching, citing, and exporting your research notes.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-Desktop%20UI-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Local%20Storage-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Markdown](https://img.shields.io/badge/Markdown-Notes-000000?style=for-the-badge&logo=markdown&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![Status](https://img.shields.io/badge/Status-Complete-brightgreen?style=for-the-badge)

<br>

![Research Paper Organizer application screenshot](app-preview.PNG)

</div>

---

## 📖 About

**Research Paper Organizer** is a Python desktop application for organizing research notes. Write in Markdown, see a live preview, let the app suggest keywords, add images, manage **APA 7** references and export the finished note as **PDF** or **Word (DOCX)** — everything stays on your own computer.

---

## ✨ Features

| | Feature | Description |
|---|---|---|
| 📝 | **Note management** | Create, save, update, delete notes; unsaved-changes warning |
| 🔐 | **Login system** | Create accounts, sign in/out, change password; salted PBKDF2 password hashes, lock after 5 wrong tries, every user sees only their own notes |
| 💾 | **Local storage** | SQLite database on your machine, no internet needed |
| 🔍 | **Search** | Find notes by title, content **or keywords** |
| ✍️ | **Markdown editing** | Headings, lists, tables, code blocks, links, quotes |
| 👁️ | **Live preview** | See the formatted note while you type, with `[flow]`, `[math]`, charts (`[graph]`, `[plot]`), shapes (`[circle]`, `[angle]`, `[triangle]`, `[shape]`) and note/tip/warning boxes |
| ⌨️ | **Smart editor** | Type `/` for suggestions and press **Tab** (e.g. `/table`, `/graph`, `/note`, `/toc`), **Insert ▾** menu, formatting toolbar, `Ctrl+B / I / K`, list auto-continue |
| 🏷️ | **Automatic keywords** | *Suggest keywords* finds the important words and phrases; edit them freely |
| 🖼️ | **Images** | Insert, drag & drop or paste images; figure captions are added automatically |
| 📑 | **APA 7 citations** | Journal, book and website references, in-text citations, automatic *References* list |
| 📤 | **Export** | PDF and Word (DOCX) with images, captions, keywords and references |

See [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) for a step-by-step guide.

---

## 🧰 Tech Stack

| Technology | Purpose |
|---|---|
| **Python 3.10+** | Core language |
| **PyQt6** | Desktop user interface |
| **Qt WebEngine** | Markdown preview and PDF printing |
| **SQLite** | Local database (notes, keywords, citations) |
| **Python-Markdown** | Markdown to HTML conversion |
| **python-docx** | DOCX export |

---

## 🚀 Getting Started (Windows)

1. **Install Python 3.10 or later** (64-bit recommended).
2. **Download** this project and open the folder.
3. Double-click **`run_windows.bat`** — it creates a virtual environment, installs the packages and starts the app.

Or from a terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

---

## 🧪 Run the tests

```powershell
python run_tests.py
```

The tests cover the database, keyword extraction, images, APA formatting, the preview, both exporters, the smart editor and complete flows through the window.

---

## 📦 Build a Portable Windows App

Double-click **`build_portable.bat`** (or run `python -m PyInstaller --noconfirm --clean ResearchPaperOrganizer.spec`).
The app is created in `dist/ResearchPaperOrganizer/`.

> ⚠️ Copy the **entire folder**, not only the `.exe`, to another Windows computer. Test the build on your own PC before sharing it.

---

## 🗄️ Data Storage

| What | Where |
|---|---|
| Notes, keywords, citations | `research_notes.db` |
| Inserted images | `images/` folder next to the database |

| Run mode | Location |
|---|---|
| **From source** | Beside `main.py` |
| **Packaged build** | Beside the executable |
| **Fallback** (folder not writable) | `%LOCALAPPDATA%\ResearchPaperOrganizer` |

> 🔒 Do not commit your personal database or `images/` folder to GitHub — `.gitignore` excludes them. Databases from the earlier prototype are upgraded automatically.

---

## 👥 Team & Project Structure

The code is divided into five folders, one per team member. `main.py` (start the app) and `run_tests.py` (run tests) are in the root.

| Folder | Member | Part | Files | Python lines |
|---|---|---|---|---|
| `member1_core_data/` | Member 1 | Core Data & Security: Database, Login/Auth, Images, Keywords, Math formatter | `database.py`, `auth.py`, `images.py`, `keywords.py`, `mathfmt.py` | ~1114 |
| `member2_visuals/` | Member 2 | Visuals: Charts, Plots, Geometry shapes (SVG) + Citation window | `diagrams.py`, `geometry.py`, `citation_dialog.py` | ~1077 |
| `member3_shortcodes_preview_editor/` | Member 3 | Shortcode engine, Live Preview, Smart Editor + App theme | `shortcodes.py`, `preview.py`, `editor_assist.py`, `theme.py` | ~1087 |
| `member4_leader_app_ui/` | Member 4 (Team Leader) | Main App, UI, Integration, Docs | `app.py`, `ui_builder.py`, `login_dialog.py` | ~1166 |
| `member5_citations_export/` | Member 5 | APA Citations + PDF/DOCX Export | `citations.py`, `exporter.py` | ~1006 |

Every folder has a `MEMBER_TASK.md` that explains the part, its main functions and the viva questions. Tests of each member are inside that member's `tests/` folder (`python run_tests.py 2` runs only Member 2's tests).

---|---|
| `app.py` | Application core: state, note actions, keywords, images, citations, export |
| `ui_builder.py`, `theme.py` | Window layout, colors and stylesheet |
| `editor_assist.py` | Smart Markdown editor |
| `preview.py` | Markdown → HTML live preview |
| `database.py` | SQLite storage and data folder logic |
| `keywords.py` | Keyword extraction |
| `images.py` | Copying images into the project |
| `citations.py`, `citation_dialog.py` | APA formatting, storage and the citation window |
| `exporter.py` | PDF and DOCX export |
| `tests/` | Automated tests |

---

## 📌 Scope

LaTeX document generation and BibTeX citation output are not part of this project; citations are formatted in **APA 7** and exported to **PDF** and **DOCX**.

---

## 🤝 Connect With Me

<div align="center">

[![GitHub](https://img.shields.io/badge/GitHub-mdshihabhossain726-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/mdshihabhossain726)
[![Email](https://img.shields.io/badge/Email-mdshihabhossain726%40gmail.com-D14836?style=for-the-badge&logo=gmail&logoColor=white)](mailto:mdshihabhossain726@gmail.com)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Md%20Shihab%20Hossain-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/mdshihabhossain726/)
[![Website](https://img.shields.io/badge/Website-Visit%20Anytime-4285F4?style=for-the-badge&logo=googlechrome&logoColor=white)](https://mdshihabhossain726.github.io/)

<br>

⭐ If you find this project useful, consider giving it a star!

</div>
