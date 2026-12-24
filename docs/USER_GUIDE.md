# User Guide — Research Paper Organizer

## 0. Login and accounts

* First start: the window **Create account** opens. Choose a user name (3-20 letters, numbers, `_` or `.`) and a password (at least 6 characters; the bar shows how strong it is). Notes you made before the login system moved into this first account.
* Next starts: **Sign in** opens. Tick *Remember my user name* to skip typing it.
* Every account sees only its own notes. Use **Log out** (bottom of the left panel) to switch user, **Password** to change your password.
* Passwords are never saved as text, only as a salted PBKDF2-SHA256 hash. After 5 wrong passwords the account waits 30 seconds.
* Forgot the password? There is no recovery e-mail (the app is offline). Create a new account; old notes stay in `research_notes.db`.

## 1. Notes
| Action | How |
|---|---|
| New note | **+ New note** or `Ctrl+N` |
| Save | **Save** or `Ctrl+S` (a title is required) |
| Open | Click a note in the left list |
| Delete | Select a note → **Delete note** (its references are deleted too) |
| Search | Type in the search box — looks in title, content **and keywords** |

If you have unsaved changes the app asks before discarding them (also when you close the window).

## 2. Writing (Markdown + smart editor)
- **Toolbar** above the editor: bold, italic, headings, lists, quote, code, link, table, line. Select text first to wrap it.
- **Shortcuts:** `Ctrl+B` bold · `Ctrl+I` italic · `Ctrl+K` link.
- **Suggestions:** type `/` and a word — e.g. `/h1`, `/h2`, `/bold`, `/list`, `/numbered`, `/quote`, `/code`, `/codeblock`, `/link`, `/image`, `/line`, `/table`, `/flow`, `/math`, `/graph`, `/plot`, `/circle`, `/angle`, `/triangle`, `/shape`, `/note`, `/tip`, `/warning`, `/definition`, `/abstract`, `/compare`, `/toc`, `/pagebreak`, `/highlight`, `/sup`, `/sub`, `/date` — then press **Tab** (or Enter) to insert; **Esc** closes the popup.
- **Lists:** press Enter after `- item` or `1. item` to get the next item; Enter on an empty item ends the list.

| You type | You get |
|---|---|
| `# Title` / `## Section` | headings |
| `**bold**`, `*italic*`, `` `code` `` | formatting |
| `- item`, `1. item` | lists |
| `> text` | quote |
| `---` | horizontal line |
| `[text](https://…)` | link |
| `[flow]step one<br>step two[/flow]` | flow diagram with arrows |
| `[math]E = mc/2[/math]` | fraction (`a/b` is drawn as numerator over denominator) |

## 2b. Shortcodes (graphs, shapes, boxes, math)

Type `/` + name and press **Tab**, or use the **Insert ▾** menu above the editor.
Everything shows in the live preview and is exported to PDF and Word
(pictures become real images with "Figure N" captions).

| Write | Result |
|---|---|
| `[graph type=bar title="Sales"]` newline `Jan: 10` newline `Feb: 15` newline `[/graph]` | Bar chart. `type=` bar, line, pie, scatter. Several series: first line `series: A, B`, then `Jan: 10, 12` |
| `[graph type=scatter trend=yes]` newline `1, 2` newline `2, 4` newline `[/graph]` | Scatter plot with trend line |
| `[plot x=-5..5]y = x^2[/plot]` | Function graph (sin, cos, tan, sqrt, log, abs, pi, e ...) |
| `[circle radius=5][/circle]` | Circle (also `diameter=`, `label=`, `show=area`) |
| `[angle]60[/angle]` | Angle with arc |
| `[triangle a=3 b=4 c=5][/triangle]` | Triangle from 3 sides, or `a=3 b=4 C=50` (two sides + angle), `right=yes` |
| `[shape]rectangle w=6 h=4[/shape]` | rectangle, square, ellipse, `polygon sides=6` |
| `[note]..[/note]` `[tip]..[/tip]` `[warning]..[/warning]` | Coloured boxes |
| `[definition]Term \| meaning[/definition]` | Definition box |
| `[abstract]..[/abstract]` | Abstract box |
| `[compare]` A lines, a line `\|\|\|`, B lines `[/compare]` | Side-by-side columns |
| `[math]x^2 + sqrt(y) = a/b[/math]`, inline `[m]x_i^2[/m]` | Formulas: powers `^`, indices `_`, `sqrt()`, fractions `/`, `sum_(i=1)^n`, Greek names (`alpha`, `pi` ...) |
| `[highlight]..[/highlight]`, `[sup]2[/sup]`, `[sub]i[/sub]` | Highlight, superscript, subscript |
| `[toc]` | Table of contents from headings |
| `[pagebreak]` | New page in PDF / Word |
| `[date]` | Today's date |

Shortcodes inside `code` or code blocks stay as written. A wrong shortcode shows a red hint instead of breaking the note.

Preview auto-scrolls to the place where your cursor is in the editor (it also follows when you click or type in a chart, box or paragraph).

## 3. Keywords
Click **Suggest keywords** — the app finds the most important words and phrases of the note and adds them to the *Keywords* box. You can edit the list (comma separated). Keywords are saved with the note, are searchable and are included in exports.

## 4. Images
- **Insert image** → choose a file (PNG, JPG, GIF, BMP), **or** drag & drop files into the editor, **or** paste a screenshot (`Ctrl+V`).
- The image is copied to the `images/` folder and inserted as `![caption](images/name.png)`. Change the text in the brackets to change the caption.
- The preview and the exports show **Figure 1: caption** under each image.

## 5. Citations (APA 7)
1. Save the note, then click **Citations**.
2. Choose the source type (journal article, book, website) and fill in the form. Authors: one per line as `Last, F. M.` (e.g. `Smith, J. A.`). The formatted APA reference appears live.
3. **Save reference.** All references of the note appear automatically as a **References** list at the end of the preview and of the exports (alphabetical, APA style).
4. **Insert in-text citation** puts `(Smith & Lee, 2023)` at the cursor in the editor.

## 6. Export
**Export ▾** → *Export as PDF* or *Export as Word (DOCX)*. The file contains the title, keywords, the note (images with captions, tables, lists, code) and the References list.
- In Word files `[flow]` becomes `Step one → Step two` and `[math]` becomes plain text such as `E = (mc) / (2)`.
- The PDF looks like the live preview.

## 7. Where is my data?
`research_notes.db` and the `images/` folder beside the program (see README → Data Storage). Copy both to back up your notes.

## 8. Troubleshooting
| Problem | Fix |
|---|---|
| Image does not show in the preview | Use *Insert image* so the file is copied to `images/`; keep the path `images/<name>` |
| "Save the note first" when opening Citations | References belong to a saved note — give the note a title and save it |
| Export fails | Close the target file if it is open in Word/PDF viewer and try again |
