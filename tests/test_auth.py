import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import app
import manage_teachers


class TeacherAuthTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.activities = copy.deepcopy(app.activities)
        app.sessions.clear()
        salt = bytes.fromhex("a1" * 16)
        self.teachers = {
            "teacher": {
                "salt": salt.hex(),
                "password_hash": hashlib.pbkdf2_hmac("sha256", b"secret", salt, 600_000).hex(),
            }
        }

    def tearDown(self):
        app.activities.clear()
        app.activities.update(self.activities)
        app.sessions.clear()

    async def request(self, method, path, body=None, cookie=None, query=""):
        messages = []
        delivered = False
        headers = [(b"host", b"localhost"), (b"content-type", b"application/json")]
        if cookie:
            headers.append((b"cookie", cookie.encode()))
        scope = {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
            "query_string": query.encode(), "headers": headers, "server": ("localhost", 80),
            "client": ("localhost", 1234), "root_path": "",
        }

        async def receive():
            nonlocal delivered
            if delivered:
                return {"type": "http.disconnect"}
            delivered = True
            return {"type": "http.request", "body": json.dumps(body).encode() if body else b"", "more_body": False}

        async def send(message):
            messages.append(message)

        await app.app(scope, receive, send)
        return messages[0]

    async def login(self, password="secret"):
        with patch("pathlib.Path.read_text", return_value=json.dumps(self.teachers)):
            return await self.request("POST", "/auth/login", {"username": "teacher", "password": password})

    async def test_public_read_and_protected_mutations(self):
        self.assertEqual((await self.request("GET", "/activities"))["status"], 200)
        for method, path in [("POST", "/activities/Chess Club/signup"),
                             ("DELETE", "/activities/Chess Club/unregister")]:
            response = await self.request(method, path, query="email=michael%40mergington.edu")
            self.assertEqual(response["status"], 401)
        self.assertEqual(app.activities["Chess Club"]["participants"], self.activities["Chess Club"]["participants"])

    async def test_login_mutations_and_logout(self):
        self.assertEqual((await self.login("wrong"))["status"], 401)
        login = await self.login()
        self.assertEqual(login["status"], 200)
        header = next(value.decode() for key, value in login["headers"] if key == b"set-cookie")
        self.assertIn("HttpOnly", header)
        self.assertIn("SameSite=strict", header)
        cookie = header.split(";")[0]
        query = "email=test%40example.com"
        self.assertEqual((await self.request("POST", "/activities/Chess Club/signup", cookie=cookie, query=query))["status"], 200)
        self.assertEqual((await self.request("DELETE", "/activities/Chess Club/unregister", cookie=cookie, query=query))["status"], 200)
        self.assertEqual((await self.request("POST", "/auth/logout", cookie=cookie))["status"], 200)
        self.assertEqual((await self.request("POST", "/activities/Chess Club/signup", cookie=cookie, query=query))["status"], 401)

    async def test_expired_session_is_rejected(self):
        login = await self.login()
        cookie = next(value.decode().split(";")[0] for key, value in login["headers"] if key == b"set-cookie")
        app.sessions[cookie.split("=", 1)[1]] = 0
        response = await self.request("DELETE", "/activities/Chess Club/unregister", cookie=cookie, query="email=michael%40mergington.edu")
        self.assertEqual(response["status"], 401)

    async def test_invalid_configuration_fails_closed(self):
        with patch("pathlib.Path.read_text", return_value='{"teacher": {"salt": "aa", "password_hash": 1}}'):
            response = await self.request("POST", "/auth/login", {"username": "teacher", "password": "secret"})
        self.assertEqual(response["status"], 503)


class TeacherConfigurationTests(unittest.TestCase):
    def test_create_teacher_file_with_hashed_password(self):
        with tempfile.TemporaryDirectory() as directory:
            teachers_file = Path(directory) / "teachers.json"
            with patch.dict(os.environ, {"TEACHERS_FILE": str(teachers_file)}), \
                 patch.object(sys, "argv", ["manage_teachers.py", "teacher"]), \
                 patch("getpass.getpass", side_effect=["secret", "secret"]):
                manage_teachers.main()
            teachers = json.loads(teachers_file.read_text(encoding="utf-8"))
            teacher = teachers["teacher"]
            actual_hash = hashlib.pbkdf2_hmac("sha256", b"secret", bytes.fromhex(teacher["salt"]), 600_000).hex()
            self.assertEqual(teacher["password_hash"], actual_hash)
            self.assertNotIn("secret", teachers_file.read_text(encoding="utf-8"))
            self.assertEqual(teachers_file.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()