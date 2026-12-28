import tempfile
import unittest
from pathlib import Path

from app import create_app


class RegistrationValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "validation-test", "DATABASE": str(Path(self.temp_dir.name) / "validation.sqlite")})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def token(self):
        self.client.get("/register")
        with self.client.session_transaction() as session:
            return session["_csrf_token"]

    def submit(self, name, email, password):
        return self.client.post("/register", data={
            "csrf_token": self.token(), "name": name, "email": email, "password": password,
        })

    def test_rejects_email_without_domain(self):
        response = self.submit("Valid Name", "person@localhost", "secure-password")
        self.assertIn(b"Enter a valid name and email", response.data)

    def test_rejects_whitespace_in_email(self):
        response = self.submit("Valid Name", "person @example.com", "secure-password")
        self.assertIn(b"Enter a valid name and email", response.data)

    def test_rejects_password_below_minimum_length(self):
        response = self.submit("Valid Name", "person@example.com", "shortpass")
        self.assertIn(b"between 12 and 128 characters", response.data)

    def test_rejects_overlong_display_name(self):
        response = self.submit("A" * 81, "person@example.com", "secure-password")
        self.assertIn(b"Enter a valid name and email", response.data)

    def test_accepts_valid_registration(self):
        response = self.submit("Valid Name", "person@example.com", "secure-password")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard", response.headers["Location"])


if __name__ == "__main__":
    unittest.main()
