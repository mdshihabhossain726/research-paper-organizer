import os
import tempfile
import unittest

from PyQt6.QtWidgets import QApplication

import login_dialog
from auth import AuthManager
from database import DatabaseManager

_app = QApplication.instance() or QApplication(["test"])


class LoginDialogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.auth = AuthManager(DatabaseManager(os.path.join(self.tmp.name, "n.db")))

    def dialog(self):
        return login_dialog.LoginDialog(self.auth, remember=False)

    def test_first_run_opens_create_account(self):
        self.assertEqual(self.dialog().stack.currentIndex(), 1)

    def test_register_then_sign_in(self):
        d = self.dialog()
        d.reg_name.setText("Rahim")
        d.reg_user.setText("rahim")
        d.reg_pass.setText("secret1")
        d.reg_confirm.setText("secret1")
        d._do_register()
        self.assertEqual(d.user["display_name"], "Rahim")

        d2 = self.dialog()
        self.assertEqual(d2.stack.currentIndex(), 0)                # accounts exist -> sign in page
        d2.in_user.setText("rahim")
        d2.in_pass.setText("secret1")
        d2._do_sign_in()
        self.assertEqual(d2.user["username"], "rahim")

    def test_errors_are_shown_not_raised(self):
        self.auth.register("rahim", "secret1", "secret1")
        d = self.dialog()
        d.in_user.setText("rahim")
        d.in_pass.setText("wrong-pass")
        d._do_sign_in()
        self.assertIsNone(d.user)
        self.assertFalse(d.in_message.isHidden())
        self.assertIn("Wrong", d.in_message.text())
        self.assertEqual(d.in_pass.text(), "")

        d._show_register()
        d.reg_user.setText("x")
        d._do_register()
        self.assertFalse(d.reg_message.isHidden())

    def test_strength_meter(self):
        d = self.dialog()
        d.reg_pass.setText("abc")
        weak = d.reg_bar.value()
        d.reg_pass.setText("Abcdef12345!")
        self.assertGreater(d.reg_bar.value(), weak)


if __name__ == "__main__":
    unittest.main()
