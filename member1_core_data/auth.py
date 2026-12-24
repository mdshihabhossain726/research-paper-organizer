"""Login system: accounts, safe password storage and sign-in checks (no GUI).

* Passwords are never stored. We keep a random salt + a PBKDF2-HMAC-SHA256 hash
  (200 000 rounds), the same idea big websites use.
* Hashes are compared with hmac.compare_digest (no timing leak).
* After 5 wrong passwords the account is locked for 30 seconds.
* Error messages never tell WHICH part was wrong (user name or password).
"""
import datetime
import hashlib
import hmac
import re
import secrets
import time

ITERATIONS = 200_000
MAX_FAILED = 5
LOCK_SECONDS = 30
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,20}$")
MIN_PASSWORD = 6


class AuthError(ValueError):
    """Shown to the user as-is, so the text is written for people."""


def hash_password(password, salt=None, iterations=ITERATIONS):
    """Return (hash_hex, salt_hex)."""
    salt_bytes = bytes.fromhex(salt) if salt else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, iterations)
    return digest.hex(), salt_bytes.hex()


def validate_username(username):
    username = (username or "").strip()
    if not USERNAME_RE.match(username):
        raise AuthError("User name must be 3-20 characters: letters, numbers, _ or .")
    return username


def validate_password(password, confirm=None):
    if len(password or "") < MIN_PASSWORD:
        raise AuthError(f"Password must be at least {MIN_PASSWORD} characters.")
    if confirm is not None and password != confirm:
        raise AuthError("The two passwords do not match.")
    return password


def password_strength(password):
    """0 (empty) .. 4 (strong): length plus mix of lower/upper/digit/symbol."""
    if not password:
        return 0
    kinds = sum(bool(re.search(p, password)) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]"))
    score = (len(password) >= 6) + (len(password) >= 10) + (kinds >= 2) + (kinds >= 3)
    return min(score, 4)


class AuthManager:
    """Accounts stored in the `users` table of a DatabaseManager."""

    def __init__(self, db, clock=time.time):
        self.db = db
        self._clock = clock

    # -- helpers
    @staticmethod
    def _user(row):
        return {"id": row[0], "username": row[1], "display_name": row[2]}

    def user_count(self):
        conn = self.db.get_connection()
        try:
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        finally:
            conn.close()

    def has_users(self):
        return self.user_count() > 0

    # -- register
    def register(self, username, password, confirm=None, display_name=""):
        username = validate_username(username)
        validate_password(password, confirm)
        display_name = (display_name or "").strip() or username
        pw_hash, salt = hash_password(password)
        conn = self.db.get_connection()
        try:
            with conn:
                try:
                    cursor = conn.execute(
                        "INSERT INTO users (username, display_name, password_hash, salt, iterations, created_at) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (username, display_name, pw_hash, salt, ITERATIONS,
                         datetime.datetime.now().isoformat(timespec="seconds")),
                    )
                except Exception as error:      # sqlite3.IntegrityError: UNIQUE username
                    if "UNIQUE" in str(error).upper():
                        raise AuthError("This user name is already taken.") from None
                    raise
                return {"id": cursor.lastrowid, "username": username, "display_name": display_name}
        finally:
            conn.close()

    # -- sign in
    def authenticate(self, username, password):
        """Return the user dict, or raise AuthError."""
        generic = AuthError("Wrong user name or password.")
        username = (username or "").strip()
        if not username or not password:
            raise AuthError("Enter your user name and password.")
        conn = self.db.get_connection()
        try:
            row = conn.execute(
                "SELECT id, username, display_name, password_hash, salt, iterations, failed_attempts, locked_until "
                "FROM users WHERE username = ?", (username,)).fetchone()
            if row is None:
                hash_password(password)             # same work as a real check (hides which names exist)
                raise generic
            now = self._clock()
            if row[7] > now:
                wait = int(row[7] - now) + 1
                raise AuthError(f"Too many wrong passwords. Try again in {wait} seconds.")
            expected, _ = hash_password(password, row[4], row[5])
            if not hmac.compare_digest(expected, row[3]):
                failed = row[6] + 1
                locked = now + LOCK_SECONDS if failed >= MAX_FAILED else 0
                with conn:
                    conn.execute("UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                                 (0 if locked else failed, locked, row[0]))
                if locked:
                    raise AuthError(f"Too many wrong passwords. Try again in {LOCK_SECONDS} seconds.")
                raise generic
            with conn:
                conn.execute("UPDATE users SET failed_attempts = 0, locked_until = 0 WHERE id = ?", (row[0],))
            return self._user(row)
        finally:
            conn.close()

    # -- change password
    def change_password(self, user_id, old_password, new_password, confirm=None):
        validate_password(new_password, confirm)
        conn = self.db.get_connection()
        try:
            row = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
        finally:
            conn.close()
        if row is None:
            raise AuthError("Account not found.")
        self.authenticate(row[0], old_password)
        pw_hash, salt = hash_password(new_password)
        conn = self.db.get_connection()
        try:
            with conn:
                conn.execute("UPDATE users SET password_hash = ?, salt = ?, iterations = ? WHERE id = ?",
                             (pw_hash, salt, ITERATIONS, user_id))
        finally:
            conn.close()
