"""Window layout.

Builds the 3-panel window: sidebar (notes list + search), editor (formatting
toolbar, Markdown editor, keywords, action buttons) and the live preview.
Used by ResearchApp as a mixin, so every `self.xxx` widget is created here.
"""
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QListWidget, QPushButton, QLabel,
    QLineEdit, QSplitter, QFrame, QMenu,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWebEngineWidgets import QWebEngineView

from editor_assist import MarkdownEditor, SNIPPETS, SNIPPET_GROUPS


class UIBuilderMixin:
    def init_ui(self):
        root = QWidget()
        root.setObjectName("root")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(16, 16, 16, 14)
        root_layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(14)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._build_sidebar())
        splitter.addWidget(self._build_editor_panel())
        splitter.addWidget(self._build_preview_panel())
        splitter.setSizes([260, 580, 520])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 1)
        root_layout.addWidget(splitter)
        self.setCentralWidget(root)

        self.status_info = QLabel()
        self.status_info.setObjectName("subtle")
        self.statusBar().addPermanentWidget(self.status_info)

        self.setup_initial_preview_html()

    def init_shortcuts(self):
        save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        save_shortcut.activated.connect(self.save_note)
        new_shortcut = QShortcut(QKeySequence("Ctrl+N"), self)
        new_shortcut.activated.connect(self.create_new_note)

    def _make_card(self):
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)
        return card, layout

    def _section_label(self, text):
        label = QLabel(text.upper())
        label.setObjectName("sectionTitle")
        return label

    def _tool_button(self, text, tooltip, handler=None):
        button = QPushButton(text)
        button.setObjectName("tool")
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        if handler:
            button.clicked.connect(handler)
        return button

    def _build_sidebar(self):
        card, layout = self._make_card()

        brand = QLabel("Research Notes")
        brand.setObjectName("brand")
        layout.addWidget(brand)

        self.btn_new_note = QPushButton("+  New note")
        self.btn_new_note.setObjectName("primary")
        self.btn_new_note.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new_note.clicked.connect(self.create_new_note)
        layout.addWidget(self.btn_new_note)

        layout.addSpacing(6)
        layout.addWidget(self._section_label("Saved notes"))

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search title, content or keywords…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.load_notes_list)
        layout.addWidget(self.search_input)

        self.notes_list = QListWidget()
        self.notes_list.setObjectName("notesList")
        self.notes_list.itemClicked.connect(self.on_note_selected)
        layout.addWidget(self.notes_list, stretch=1)

        self.btn_delete_note = QPushButton("Delete note")
        self.btn_delete_note.setObjectName("danger")
        self.btn_delete_note.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete_note.clicked.connect(self.delete_current_note)
        layout.addWidget(self.btn_delete_note)

        if self.user:
            layout.addSpacing(4)
            line = QFrame()
            line.setFrameShape(QFrame.Shape.HLine)
            line.setStyleSheet("color: #e5e7eb; background: #e5e7eb; max-height: 1px; border: none;")
            layout.addWidget(line)
            who = QLabel(f"👤  {self.user['display_name']}")
            who.setObjectName("userName")
            who.setToolTip(f"Signed in as {self.user['username']}")
            layout.addWidget(who)
            row = QHBoxLayout()
            self.btn_password = self._tool_button("Password", "Change your password", self.change_password)
            self.btn_logout = self._tool_button("Log out", "Sign out and return to the login window", self.log_out)
            row.addWidget(self.btn_password)
            row.addWidget(self.btn_logout)
            layout.addLayout(row)

        return card

    def _build_format_toolbar(self):
        """Button row: each button inserts a Markdown snippet (see editor_assist.SNIPPETS)."""
        row = QHBoxLayout()
        row.setSpacing(4)
        buttons = [
            ("B", "bold", "Bold (Ctrl+B)"), ("I", "italic", "Italic (Ctrl+I)"),
            ("H1", "h1", "Heading 1"), ("H2", "h2", "Heading 2"),
            ("•", "list", "Bullet list"), ("1.", "numbered", "Numbered list"),
            ("❝", "quote", "Quote"), ("</>", "code", "Inline code"),
            ("Link", "link", "Link (Ctrl+K)"), ("Table", "table", "Table"),
        ]
        for text, key, tip in buttons:
            btn = QPushButton(text)
            btn.setToolTip(tip)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(28)
            btn.setMinimumWidth(32)
            btn.setStyleSheet("padding: 2px 8px;")
            btn.clicked.connect(lambda _checked=False, k=key: self.editor.insert_snippet(k))
            row.addWidget(btn)

        insert_btn = QPushButton("Insert ▾")
        insert_btn.setToolTip("Charts, shapes, boxes, math, page break ...")
        insert_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        insert_btn.setFixedHeight(28)
        insert_btn.setStyleSheet("padding: 2px 8px;")
        menu = QMenu(insert_btn)
        for title, keys in SNIPPET_GROUPS:
            sub = menu.addMenu(title)
            for key in keys:
                action = sub.addAction(f"{SNIPPETS[key][0]}   (/{key})")
                action.triggered.connect(lambda _c=False, k=key: self.editor.insert_snippet(k))
        insert_btn.setMenu(menu)
        row.addWidget(insert_btn)
        row.addStretch()
        return row

    def _build_editor_panel(self):
        card, layout = self._make_card()

        layout.addWidget(self._section_label("Title"))
        self.title_input = QLineEdit()
        self.title_input.setObjectName("titleInput")
        self.title_input.setPlaceholderText("Untitled research note")
        self.title_input.textChanged.connect(lambda _text: self._set_dirty(True))
        layout.addWidget(self.title_input)

        header = QHBoxLayout()
        header.addWidget(self._section_label("Markdown"))
        header.addStretch()
        self.word_count_label = QLabel("0 words")
        self.word_count_label.setObjectName("subtle")
        header.addWidget(self.word_count_label)
        layout.addLayout(header)

        layout.addLayout(self._build_format_toolbar())

        self.editor = MarkdownEditor()
        self.editor.setObjectName("editor")
        self.editor.setPlaceholderText(
            "Write your research notes in Markdown…\n\n"
            "Tip: type  /  for suggestions (Tab to insert)  -  /h1  /table  /flow  /math\n"
            "You can also drag & drop or paste images here.\n"
            "Shortcodes: [flow]step one<br>step two[/flow]  and  [math]E = mc/2[/math]"
        )
        self.editor.textChanged.connect(self.on_content_changed)
        self.editor.cursorPositionChanged.connect(self.sync_scroll_with_cursor)
        self.editor.image_files_dropped.connect(self.img_on_files_dropped)
        self.editor.image_pasted.connect(self.img_on_image_pasted)
        layout.addWidget(self.editor, stretch=1)

        layout.addWidget(self._section_label("Keywords"))
        self.keywords_input = QLineEdit()
        self.keywords_input.setPlaceholderText("Comma separated, e.g. machine learning, dataset, bias")
        self.keywords_input.textChanged.connect(lambda _text: self._set_dirty(True))
        layout.addWidget(self.keywords_input)

        footer = QHBoxLayout()
        footer.setSpacing(6)
        self.btn_keywords = self._tool_button(
            "Suggest keywords", "Find keywords automatically from this note", self.kw_suggest_keywords)
        self.btn_image = self._tool_button(
            "Insert image", "Insert an image at the cursor", self.img_insert_image)
        self.btn_citations = self._tool_button(
            "Citations", "Manage APA references of this note", self.cit_open_dialog)
        self.btn_export = self._tool_button("Export", "Export this note as PDF or Word")
        export_menu = QMenu(self.btn_export)
        export_menu.addAction("Export as PDF…", self.exp_export_pdf)
        export_menu.addAction("Export as Word (DOCX)…", self.exp_export_docx)
        self.btn_export.setMenu(export_menu)
        for button in (self.btn_keywords, self.btn_image, self.btn_citations, self.btn_export):
            footer.addWidget(button)
        footer.addStretch()
        self.btn_save = QPushButton("Save  (Ctrl+S)")
        self.btn_save.setObjectName("primary")
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_note)
        footer.addWidget(self.btn_save)
        layout.addLayout(footer)

        return card

    def _build_preview_panel(self):
        card, layout = self._make_card()
        layout.addWidget(self._section_label("Live preview"))
        self.preview_view = QWebEngineView()
        layout.addWidget(self.preview_view, stretch=1)
        return card
