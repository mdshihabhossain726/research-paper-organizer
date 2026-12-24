"""Citation manager dialog (PyQt6): add / edit / delete the references of one note,
see the APA 7 result live, and insert an in-text citation into the editor."""
import re
from importlib import import_module

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QVBoxLayout, QFormLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QLineEdit, QPlainTextEdit, QComboBox, QMessageBox, QFrame,
    QScrollArea, QWidget, QSizePolicy,
)

# Resolve the sibling module dynamically to support both package imports and
# running this module directly, without a statically unresolved relative import.
if __package__:
    _citations = import_module(".citations", package=__package__)
else:
    _citations = import_module("citations")
SOURCE_TYPES = _citations.SOURCE_TYPES
SOURCE_LABELS = _citations.SOURCE_LABELS
format_apa = _citations.format_apa
format_in_text = _citations.format_in_text
validate = _citations.validate
parse_authors = _citations.parse_authors

# which optional fields each source type uses
_FIELDS_BY_TYPE = {
    "journal": {"container", "volume", "issue", "pages", "doi", "url"},
    "book": {"publisher", "doi", "url"},
    "website": {"container", "url"},
}
_CONTAINER_LABEL = {"journal": "Journal name", "website": "Website name"}


def _apa_html(text):
    """Turn the *italic* markers of format_apa(italics=True) into <i> tags (escaped)."""
    escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", escaped)


class CitationDialog(QDialog):
    citations_changed = pyqtSignal()           # a citation was added / edited / deleted
    insert_requested = pyqtSignal(str)         # in-text citation text for the editor

    def __init__(self, manager, note_id, note_title, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.note_id = note_id
        self.current_id = None                 # citation being edited (None = new)
        self.setWindowTitle(f"Citations - {note_title or 'Untitled'}")
        self.resize(860, 620)
        self.setMinimumSize(720, 480)
        self._build()
        self._reload_list()
        self._new()

    # ------------------------------------------------------------- layout
    def _build(self):
        root = QHBoxLayout(self)
        root.setSpacing(16)
        root.setContentsMargins(16, 14, 16, 14)

        left = QVBoxLayout()
        title = QLabel("SAVED REFERENCES")
        title.setObjectName("sectionTitle")
        left.addWidget(title)
        self.list = QListWidget()
        self.list.setObjectName("refList")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setWordWrap(True)
        self.list.currentItemChanged.connect(self._on_select)
        left.addWidget(self.list, 1)
        self.btn_new = QPushButton("+  New reference")
        self.btn_new.clicked.connect(self._new)
        left.addWidget(self.btn_new)
        left_box = QWidget()
        left_box.setLayout(left)
        left_box.setMaximumWidth(250)
        left.setContentsMargins(0, 0, 0, 0)
        root.addWidget(left_box, 2)

        right = QVBoxLayout()
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setVerticalSpacing(6)
        form.setHorizontalSpacing(12)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.form = form

        self.type_box = QComboBox()
        for key in SOURCE_TYPES:
            self.type_box.addItem(SOURCE_LABELS[key], key)
        self.type_box.setMinimumHeight(32)
        self.type_box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.type_box.currentIndexChanged.connect(self._on_type_changed)
        form.addRow("Source type", self.type_box)

        self.authors = QPlainTextEdit()
        self.authors.setPlaceholderText("One author per line, format:  Last, F. M.\nSmith, J. A.\nLee, K.")
        self.authors.setFixedHeight(64)
        form.addRow("Authors", self.authors)

        self.edits = {}
        for key, label, placeholder in (
            ("year", "Year", "2023  (or n.d.)"),
            ("title", "Title", ""),
            ("container", "Journal name", ""),
            ("volume", "Volume", ""),
            ("issue", "Issue", ""),
            ("pages", "Pages", "45-60"),
            ("publisher", "Publisher", ""),
            ("doi", "DOI", "10.1234/abcd"),
            ("url", "URL", "https://"),
        ):
            edit = QLineEdit()
            edit.setPlaceholderText(placeholder)
            edit.setMinimumHeight(32)
            edit.textChanged.connect(self._update_preview)
            self.edits[key] = edit
            form.addRow(label, edit)
        self.authors.textChanged.connect(self._update_preview)
        # the form scrolls, so the dialog can stay small on any screen
        form_host = QWidget()
        form_host.setLayout(form)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(form_host)
        form_host.setObjectName("formHost")
        scroll.setStyleSheet("QScrollArea { background: #ffffff; border: none; } QWidget#formHost { background: #ffffff; }")
        viewport = scroll.viewport()
        if viewport is not None:
            viewport.setStyleSheet("background: #ffffff;")
        right.addWidget(scroll, 1)

        apa_box = QFrame()
        apa_box.setObjectName("apaBox")
        apa_layout = QVBoxLayout(apa_box)
        apa_layout.setContentsMargins(12, 8, 12, 10)
        apa_layout.setSpacing(4)
        cap = QLabel("APA 7 PREVIEW")
        cap.setObjectName("sectionTitle")
        apa_layout.addWidget(cap)
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        self.preview.setTextFormat(Qt.TextFormat.RichText)
        self.preview.setMinimumHeight(36)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignTop)
        apa_layout.addWidget(self.preview)
        self.in_text_label = QLabel()
        self.in_text_label.setObjectName("subtle")
        apa_layout.addWidget(self.in_text_label)
        right.addWidget(apa_box)

        buttons = QHBoxLayout()
        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setObjectName("danger")
        self.btn_delete.clicked.connect(self._delete)
        self.btn_insert = QPushButton("Insert in-text citation")
        self.btn_insert.clicked.connect(self._insert)
        self.btn_save = QPushButton("Save reference")
        self.btn_save.setObjectName("primary")
        self.btn_save.clicked.connect(self._save)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        buttons.addWidget(self.btn_delete)
        buttons.addStretch(1)
        buttons.addWidget(self.btn_insert)
        buttons.addWidget(self.btn_save)
        buttons.addWidget(close)
        right.addLayout(buttons)
        root.addLayout(right, 4)

    # ------------------------------------------------------- form <-> dict
    def _type(self):
        return self.type_box.currentData()

    def _collect(self):
        data = {key: edit.text().strip() for key, edit in self.edits.items()}
        data["source_type"] = self._type()
        data["authors"] = parse_authors(self.authors.toPlainText())
        return data

    def _fill(self, citation):
        self.type_box.blockSignals(True)
        self.type_box.setCurrentIndex(max(0, self.type_box.findData(citation.get("source_type", "journal"))))
        self.type_box.blockSignals(False)
        self.authors.setPlainText("\n".join(citation.get("authors", [])))
        for key, edit in self.edits.items():
            edit.setText(citation.get(key, ""))
        self._on_type_changed()

    def _on_type_changed(self):
        kind = self._type()
        used = _FIELDS_BY_TYPE[kind]
        for key in ("container", "volume", "issue", "pages", "publisher", "doi", "url"):
            self.form.setRowVisible(self.edits[key], key in used)
        label = self.form.labelForField(self.edits["container"])
        if isinstance(label, QLabel):
            label.setText(_CONTAINER_LABEL.get(kind, "Container"))
        self._update_preview()

    def _update_preview(self):
        citation = self._collect()
        if not (citation["title"] or citation["authors"]):
            self.preview.setText("<i>Fill in the form to see the reference.</i>")
            self.in_text_label.setText("")
            return
        self.preview.setText(_apa_html(format_apa(citation, italics=True)))
        self.in_text_label.setText("In-text:  " + format_in_text(citation))

    # ------------------------------------------------------------- actions
    def _reload_list(self, select_id=None):
        self.list.blockSignals(True)
        self.list.clear()
        for c in self.manager.list_for_note(self.note_id):
            item = QListWidgetItem(f"{format_in_text(c)}  {c['title']}")
            item.setData(Qt.ItemDataRole.UserRole, c["id"])
            self.list.addItem(item)
            if c["id"] == select_id:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)

    def _new(self):
        self.current_id = None
        self.list.clearSelection()
        self.list.setCurrentItem(None)
        self._fill({"source_type": "journal", "authors": []})
        self.btn_delete.setEnabled(False)

    def _on_select(self, item, _previous=None):
        if item is None:
            return
        citation = self.manager.get(item.data(Qt.ItemDataRole.UserRole))
        if citation:
            self.current_id = citation["id"]
            self._fill(citation)
            self.btn_delete.setEnabled(True)

    def _save(self):
        citation = self._collect()
        problems = validate(citation)
        if problems:
            QMessageBox.warning(self, "Check the reference", "\n".join(problems))
            return
        if self.current_id is None:
            self.current_id = self.manager.add(self.note_id, citation)
        else:
            self.manager.update(self.current_id, citation)
        self._reload_list(self.current_id)
        self.btn_delete.setEnabled(True)
        self.citations_changed.emit()

    def _delete(self):
        if self.current_id is None:
            return
        answer = QMessageBox.question(
            self, "Delete reference", "Delete this reference?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.manager.delete(self.current_id)
        self._reload_list()
        self._new()
        self.citations_changed.emit()

    def _insert(self):
        citation = self._collect()
        problems = validate(citation)
        if problems:
            QMessageBox.warning(self, "Check the reference", "\n".join(problems))
            return
        if self.current_id is None:            # make sure it is also in the reference list
            self._save()
        self.insert_requested.emit(format_in_text(citation))
