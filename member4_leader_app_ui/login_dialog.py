"""Login window (PyQt6): Sign in / Create account, with a brand panel on the left.

    dialog = LoginDialog(AuthManager(db))
    if dialog.exec():
        user = dialog.user          # {"id": .., "username": .., "display_name": ..}
"""
from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QProgressBar,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from auth import AuthError, password_strength

_STRENGTH = [("", "#e5e7eb"), ("Too weak", "#ef4444"), ("Okay", "#f59e0b"), ("Good", "#10b981"), ("Strong", "#059669")]

_QSS = """
QDialog#login { background: #ffffff; }
QFrame#brandPanel {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4338ca, stop:1 #7c3aed);
}
QFrame#brandPanel QLabel { background: transparent; color: #ffffff; }
QLabel#bigBrand { font-size: 22pt; font-weight: 700; }
QLabel#tagline { font-size: 10.5pt; color: #e0e7ff; }
QLabel#perk { font-size: 10pt; color: #eef2ff; padding: 3px 0; }
QLabel#logo { font-size: 30pt; }
QLabel#formTitle { font-size: 19pt; font-weight: 700; color: #111827; }
QLabel#formHint { color: #6b7280; font-size: 10pt; }
QLabel#fieldLabel { color: #374151; font-weight: 600; font-size: 9pt; padding-top: 6px; }
QLabel#error { color: #b91c1c; background: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; padding: 7px 10px; }
QLabel#okay { color: #047857; background: #ecfdf5; border: 1px solid #a7f3d0; border-radius: 8px; padding: 7px 10px; }
QLabel#strengthText { font-size: 8.5pt; color: #6b7280; }
QDialog#login QLineEdit { min-height: 24px; padding: 7px 10px; border: 1px solid #d1d5db; border-radius: 9px; background: #ffffff; }
QDialog#login QLineEdit:focus { border: 1px solid #6366f1; }
QPushButton#linkButton { background: transparent; border: none; color: #4f46e5; font-weight: 600; padding: 4px 2px; }
QPushButton#linkButton:hover { color: #3730a3; text-decoration: underline; }
QProgressBar { background: #e5e7eb; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }
QCheckBox { color: #4b5563; }
"""


class LoginDialog(QDialog):
    def __init__(self, auth, parent=None, remember=True):
        super().__init__(parent)
        self.auth = auth
        self.user = None
        self._remember = remember
        self._settings = QSettings("ResearchPaperOrganizer", "Login") if remember else None

        self.setObjectName("login")
        self.setWindowTitle("Research Paper Organizer — Sign in")
        self.setModal(True)
        self.setFixedSize(860, 560)
        self.setStyleSheet(_QSS)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_brand_panel(), 0)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_sign_in())
        self.stack.addWidget(self._build_register())
        root.addWidget(self.stack, 1)

        last = self._settings.value("last_username", "") if self._settings else ""
        if last:
            self.in_user.setText(str(last))
            self.in_pass.setFocus()
        else:
            self.in_user.setFocus()
        if not self.auth.has_users():
            self._show_register(first_account=True)

    # ------------------------------------------------------------- pieces
    def _build_brand_panel(self):
        panel = QFrame()
        panel.setObjectName("brandPanel")
        panel.setFixedWidth(340)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(34, 44, 30, 36)
        logo = QLabel("📚")
        logo.setObjectName("logo")
        layout.addWidget(logo)
        title = QLabel("Research Paper\nOrganizer")
        title.setObjectName("bigBrand")
        layout.addWidget(title)
        tag = QLabel("Write, cite and export your research notes — all on your own computer.")
        tag.setObjectName("tagline")
        tag.setWordWrap(True)
        layout.addWidget(tag)
        layout.addSpacing(26)
        for text in ("✓  Markdown notes with live preview", "✓  Charts, shapes and formulas",
                     "✓  APA 7 citations", "✓  Export to PDF and Word", "✓  Your notes stay private to your account"):
            perk = QLabel(text)
            perk.setObjectName("perk")
            layout.addWidget(perk)
        layout.addStretch(1)
        return panel

    def _label(self, text):
        label = QLabel(text.upper())
        label.setObjectName("fieldLabel")
        return label

    def _password_field(self, placeholder):
        edit = QLineEdit()
        edit.setEchoMode(QLineEdit.EchoMode.Password)
        edit.setPlaceholderText(placeholder)
        return edit

    def _page(self, title, hint):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(52, 44, 52, 30)
        layout.setSpacing(4)
        heading = QLabel(title)
        heading.setObjectName("formTitle")
        layout.addWidget(heading)
        sub = QLabel(hint)
        sub.setObjectName("formHint")
        sub.setWordWrap(True)
        layout.addWidget(sub)
        layout.addSpacing(10)
        return page, layout, sub

    def _build_sign_in(self):
        page, layout, _hint = self._page("Welcome back", "Sign in to open your notes.")
        self.in_message = QLabel()
        self.in_message.hide()
        layout.addWidget(self.in_message)

        layout.addWidget(self._label("User name"))
        self.in_user = QLineEdit()
        self.in_user.setPlaceholderText("your user name")
        layout.addWidget(self.in_user)

        layout.addWidget(self._label("Password"))
        self.in_pass = self._password_field("your password")
        layout.addWidget(self.in_pass)

        row = QHBoxLayout()
        self.in_show = QCheckBox("Show password")
        self.in_show.toggled.connect(lambda on: self.in_pass.setEchoMode(
            QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        row.addWidget(self.in_show)
        row.addStretch(1)
        self.in_remember = QCheckBox("Remember my user name")
        self.in_remember.setChecked(True)
        self.in_remember.setVisible(self._remember)
        row.addWidget(self.in_remember)
        layout.addLayout(row)

        layout.addSpacing(8)
        self.btn_sign_in = QPushButton("Sign in")
        self.btn_sign_in.setObjectName("primary")
        self.btn_sign_in.setMinimumHeight(40)
        self.btn_sign_in.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sign_in.setDefault(True)
        self.btn_sign_in.clicked.connect(self._do_sign_in)
        layout.addWidget(self.btn_sign_in)
        for edit in (self.in_user, self.in_pass):
            edit.returnPressed.connect(self._do_sign_in)

        layout.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(QLabel("New here?"))
        self.btn_to_register = QPushButton("Create an account")
        self.btn_to_register.setObjectName("linkButton")
        self.btn_to_register.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_to_register.clicked.connect(lambda: self._show_register())
        row.addWidget(self.btn_to_register)
        row.addStretch(1)
        layout.addLayout(row)
        return page

    def _build_register(self):
        page, layout, self.reg_hint = self._page("Create account", "It takes ten seconds.")
        self.reg_message = QLabel()
        self.reg_message.hide()
        layout.addWidget(self.reg_message)

        layout.addWidget(self._label("Your name (optional)"))
        self.reg_name = QLineEdit()
        self.reg_name.setPlaceholderText("shown in the app, e.g. Shihab")
        layout.addWidget(self.reg_name)

        layout.addWidget(self._label("User name"))
        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText("3-20 letters, numbers, _ or .")
        layout.addWidget(self.reg_user)

        layout.addWidget(self._label("Password"))
        self.reg_pass = self._password_field("at least 6 characters")
        self.reg_pass.textChanged.connect(self._update_strength)
        layout.addWidget(self.reg_pass)
        strength_row = QHBoxLayout()
        self.reg_bar = QProgressBar()
        self.reg_bar.setRange(0, 4)
        self.reg_bar.setTextVisible(False)
        strength_row.addWidget(self.reg_bar, 1)
        self.reg_strength = QLabel("")
        self.reg_strength.setObjectName("strengthText")
        self.reg_strength.setMinimumWidth(64)
        strength_row.addWidget(self.reg_strength)
        layout.addLayout(strength_row)

        layout.addWidget(self._label("Confirm password"))
        self.reg_confirm = self._password_field("type it again")
        layout.addWidget(self.reg_confirm)

        self.reg_show = QCheckBox("Show passwords")
        self.reg_show.toggled.connect(self._toggle_reg_echo)
        layout.addWidget(self.reg_show)

        layout.addSpacing(6)
        self.btn_register = QPushButton("Create account")
        self.btn_register.setObjectName("primary")
        self.btn_register.setMinimumHeight(40)
        self.btn_register.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_register.clicked.connect(self._do_register)
        layout.addWidget(self.btn_register)
        for edit in (self.reg_name, self.reg_user, self.reg_pass, self.reg_confirm):
            edit.returnPressed.connect(self._do_register)

        layout.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        self.have_account = QLabel("Already have an account?")
        row.addWidget(self.have_account)
        self.btn_to_sign_in = QPushButton("Sign in")
        self.btn_to_sign_in.setObjectName("linkButton")
        self.btn_to_sign_in.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_to_sign_in.clicked.connect(self._show_sign_in)
        row.addWidget(self.btn_to_sign_in)
        row.addStretch(1)
        layout.addLayout(row)
        return page

    # ------------------------------------------------------------- behaviour
    @staticmethod
    def _flash(label, text, kind="error"):
        label.setObjectName(kind)
        label.setStyleSheet("")                      # re-apply the object-name based style
        label.style().unpolish(label)
        label.style().polish(label)
        label.setText(text)
        label.setVisible(bool(text))

    def _show_sign_in(self):
        self._flash(self.reg_message, "")
        self.stack.setCurrentIndex(0)
        (self.in_pass if self.in_user.text() else self.in_user).setFocus()

    def _show_register(self, first_account=False):
        self._flash(self.in_message, "")
        self.reg_hint.setText("Welcome! Create the first account. Notes made before the login system "
                              "will move into it." if first_account else "It takes ten seconds.")
        self.stack.setCurrentIndex(1)
        self.btn_to_sign_in.setVisible(not first_account)
        self.have_account.setVisible(not first_account)
        self.reg_name.setFocus()

    def _toggle_reg_echo(self, on):
        mode = QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password
        self.reg_pass.setEchoMode(mode)
        self.reg_confirm.setEchoMode(mode)

    def _update_strength(self, text):
        level = password_strength(text)
        label, color = _STRENGTH[level]
        self.reg_bar.setValue(level)
        self.reg_bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; border-radius: 3px; }}")
        self.reg_strength.setText(label)

    def _do_sign_in(self):
        try:
            user = self.auth.authenticate(self.in_user.text(), self.in_pass.text())
        except AuthError as error:
            self._flash(self.in_message, str(error))
            self.in_pass.clear()
            self.in_pass.setFocus()
            return
        if self._settings is not None:
            self._settings.setValue("last_username", user["username"] if self.in_remember.isChecked() else "")
        self.user = user
        self.accept()

    def _do_register(self):
        try:
            user = self.auth.register(self.reg_user.text(), self.reg_pass.text(),
                                      self.reg_confirm.text(), self.reg_name.text())
        except AuthError as error:
            self._flash(self.reg_message, str(error))
            return
        if self._settings is not None:
            self._settings.setValue("last_username", user["username"])
        self.user = user
        self.accept()
