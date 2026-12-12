import json
import hashlib
import secrets
import sqlite3
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from urllib.parse import urlparse

import db

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(APP_DIR)
PUBLIC_DIR = os.environ.get("PUBLIC_DIR", os.path.join(PROJECT_DIR, "public"))
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
COOKIE_NAME = "session"


def hash_password(password):
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 100000)
    return "pbkdf2_sha256$100000$" + salt + "$" + dk.hex()


def verify_password(password, stored):
    try:
        _algo, iters, salt, hash_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iters))
        return secrets.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


class Handler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        pass

    def _send_json(self, status, payload, extra_headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _session_token(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        m = cookie.get(COOKIE_NAME)
        return m.value if m else None

    def _current_user(self):
        token = self._session_token()
        if not token:
            return None
        with db.get_conn() as conn:
            row = conn.execute(
                "SELECT u.id, u.email, u.name, u.role FROM sessions s "
                "JOIN users u ON u.id = s.user_id WHERE s.token = ?",
                (token,),
            ).fetchone()
        return dict(row) if row else None

    def _issue_session(self, user_id):
        token = secrets.token_urlsafe(32)
        with db.get_conn() as conn:
            conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
            row = conn.execute("SELECT id, email, name, role FROM users WHERE id = ?", (user_id,)).fetchone()
        cookie = COOKIE_NAME + "=" + token + "; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"
        self._send_json(200, {"user": dict(row)}, {"Set-Cookie": cookie})

    def _serve_file(self, path):
        safe = os.path.normpath(os.path.join(PUBLIC_DIR, path.lstrip("/")))
        if not safe.startswith(PUBLIC_DIR) or not os.path.isfile(safe):
            self.send_error(404, "Not found")
            return
        ext = os.path.splitext(safe)[1].lower()
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".ico": "image/x-icon",
        }.get(ext, "application/octet-stream")
        with open(safe, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/me":
            user = self._current_user()
            if not user:
                return self._send_json(401, {"error": "not_authenticated"})
            with db.get_conn() as conn:
                prof = conn.execute(
                    "SELECT subject, bio, hourly_rate, grade_level, contacts "
                    "FROM profiles WHERE user_id = ?", (user["id"],)
                ).fetchone()
            user["profile"] = dict(prof) if prof else {}
            return self._send_json(200, {"user": user})
        if path in ("", "/"):
            path = "/index.html"
        self._serve_file(path)

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/register":
            self._handle_register()
        elif path == "/api/login":
            self._handle_login()
        elif path == "/api/logout":
            self._handle_logout()
        elif path == "/api/profile":
            self._handle_profile()
        else:
            self.send_error(404, "Not found")

    def _handle_register(self):
        data = self._read_json()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        name = (data.get("name") or "").strip()
        role = data.get("role") or "student"
        if "@" not in email or len(email) < 5:
            return self._send_json(400, {"error": "invalid_email"})
        if len(password) < 6:
            return self._send_json(400, {"error": "password_too_short"})
        if not name:
            return self._send_json(400, {"error": "invalid_name"})
        if role not in ("student", "tutor"):
            return self._send_json(400, {"error": "invalid_role"})
        try:
            with db.get_conn() as conn:
                cur = conn.execute(
                    "INSERT INTO users (email, password_hash, name, role) VALUES (?, ?, ?, ?)",
                    (email, hash_password(password), name, role),
                )
                uid = cur.lastrowid
                conn.execute("INSERT INTO profiles (user_id) VALUES (?)", (uid,))
        except sqlite3.IntegrityError:
            return self._send_json(409, {"error": "email_taken"})
        self._issue_session(uid)

    def _handle_login(self):
        data = self._read_json()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        with db.get_conn() as conn:
            row = conn.execute(
                "SELECT id, password_hash FROM users WHERE email = ?", (email,)
            ).fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            return self._send_json(401, {"error": "invalid_credentials"})
        self._issue_session(row["id"])

    def _handle_logout(self):
        token = self._session_token()
        if token:
            with db.get_conn() as conn:
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        cookie = COOKIE_NAME + "=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
        self._send_json(200, {"ok": True}, {"Set-Cookie": cookie})

    def _handle_profile(self):
        user = self._current_user()
        if not user:
            return self._send_json(401, {"error": "not_authenticated"})
        data = self._read_json()
        subject = (data.get("subject") or "")[:200]
        bio = (data.get("bio") or "")[:2000]
        grade = (data.get("grade_level") or "")[:100]
        contacts = (data.get("contacts") or "")[:300]
        try:
            rate = int(data.get("hourly_rate") or 0)
        except (TypeError, ValueError):
            rate = 0
        with db.get_conn() as conn:
            conn.execute(
                "UPDATE profiles SET subject=?, bio=?, hourly_rate=?, grade_level=?, contacts=? "
                "WHERE user_id=?",
                (subject, bio, rate, grade, contacts, user["id"]),
            )
        self._send_json(200, {"ok": True})


def main():
    db.init_db()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("Альма Тьютор запущен: http://" + HOST + ":" + str(PORT))
    print("Статика: " + PUBLIC_DIR)
    print("БД: " + db.DB_PATH)
    print("Остановить: Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Остановлено.")


if __name__ == "__main__":
    main()
