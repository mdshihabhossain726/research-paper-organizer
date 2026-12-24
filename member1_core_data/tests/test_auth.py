import os
import tempfile
import unittest

import auth
from auth import AuthError, AuthManager
from database import DatabaseManager


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = DatabaseManager(os.path.join(self.tmp.name, "n.db"))
        self.now = [1000.0]
        self.auth = AuthManager(self.db, clock=lambda: self.now[0])

    def test_register_and_sign_in(self):
        user = self.auth.register("Rahim_01", "secret1", "secret1", "Rahim")
        self.assertEqual(user["display_name"], "Rahim")
        again = self.auth.authenticate("rahim_01", "secret1")       # user name is not case sensitive
        self.assertEqual(again["id"], user["id"])

    def test_password_is_not_stored_in_plain_text(self):
        self.auth.register("alice", "my-password", "my-password")
        conn = self.db.get_connection()
        row = conn.execute("SELECT password_hash, salt FROM users").fetchone()
        conn.close()
        self.assertNotIn("my-password", row[0] + row[1])
        self.assertEqual(len(row[0]), 64)

    def test_same_password_gets_different_salt(self):
        a = auth.hash_password("abcdef")
        b = auth.hash_password("abcdef")
        self.assertNotEqual(a, b)
        self.assertEqual(auth.hash_password("abcdef", a[1])[0], a[0])

    def test_validation_messages(self):
        for name, pw, conf in (("ab", "secret1", "secret1"), ("bad name!", "secret1", "secret1"),
                               ("alice", "123", "123"), ("alice", "secret1", "other")):
            with self.assertRaises(AuthError):
                self.auth.register(name, pw, conf)

    def test_duplicate_user_name(self):
        self.auth.register("alice", "secret1", "secret1")
        with self.assertRaisesRegex(AuthError, "already taken"):
            self.auth.register("ALICE", "secret2", "secret2")

    def test_wrong_password_and_unknown_user_look_the_same(self):
        self.auth.register("alice", "secret1", "secret1")
        with self.assertRaises(AuthError) as one:
            self.auth.authenticate("alice", "nope-nope")
        with self.assertRaises(AuthError) as two:
            self.auth.authenticate("ghost", "nope-nope")
        self.assertEqual(str(one.exception), str(two.exception))

    def test_lock_after_five_failures_then_unlock(self):
        self.auth.register("alice", "secret1", "secret1")
        for _ in range(auth.MAX_FAILED):
            with self.assertRaises(AuthError):
                self.auth.authenticate("alice", "wrong-pw")
        with self.assertRaisesRegex(AuthError, "Too many"):
            self.auth.authenticate("alice", "secret1")              # even the right password waits
        self.now[0] += auth.LOCK_SECONDS + 1
        self.assertEqual(self.auth.authenticate("alice", "secret1")["username"], "alice")

    def test_change_password(self):
        user = self.auth.register("alice", "secret1", "secret1")
        with self.assertRaises(AuthError):
            self.auth.change_password(user["id"], "wrong-old", "newsecret", "newsecret")
        self.auth.change_password(user["id"], "secret1", "newsecret", "newsecret")
        with self.assertRaises(AuthError):
            self.auth.authenticate("alice", "secret1")
        self.assertTrue(self.auth.authenticate("alice", "newsecret"))

    def test_password_strength(self):
        self.assertEqual(auth.password_strength(""), 0)
        self.assertLess(auth.password_strength("abcdef"), auth.password_strength("Abcdef12345!"))

    def test_notes_are_private_per_user(self):
        a = self.auth.register("alice", "secret1", "secret1")["id"]
        b = self.auth.register("bob", "secret2", "secret2")["id"]
        note = self.db.add_note("Alice note", "text", "", a)
        self.db.add_note("Bob note", "text", "", b)
        self.assertEqual([t for _i, t in self.db.get_all_notes("", a)], ["Alice note"])
        self.assertIsNone(self.db.get_note(note, b))                # Bob cannot open Alice's note
        self.db.delete_note(note, b)                                # ... or delete it
        self.assertIsNotNone(self.db.get_note(note, a))
        self.db.update_note(note, "Hacked", "x", "", b)
        self.assertEqual(self.db.get_note(note, a)[0], "Alice note")

    def test_old_notes_move_to_first_account(self):
        old = self.db.add_note("Old note", "from before login")
        user = self.auth.register("alice", "secret1", "secret1")
        self.assertEqual(self.db.claim_unowned_notes(user["id"]), 1)
        self.assertIsNotNone(self.db.get_note(old, user["id"]))


if __name__ == "__main__":
    unittest.main()
