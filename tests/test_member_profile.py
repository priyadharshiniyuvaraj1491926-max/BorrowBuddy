import tempfile
import unittest
from pathlib import Path

from app import create_app


class MemberProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "profile-test", "DATABASE": str(Path(self.temp_dir.name) / "profile.sqlite")})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def token(self):
        self.client.get("/")
        with self.client.session_transaction() as session:
            return session["_csrf_token"]

    def test_profile_displays_public_name_and_available_items(self):
        self.client.post("/register", data={"csrf_token": self.token(), "name": "Community Owner", "email": "owner@example.com", "password": "securepass123"})
        self.client.post("/items/new", data={"csrf_token": self.token(), "title": "Garden tools", "category": "Home", "description": "Useful tools"})
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            member_id = db.execute("SELECT id FROM users").fetchone()[0]
            db.close()
        response = self.client.get(f"/members/{member_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Community Owner", response.data)
        self.assertIn(b"Garden tools", response.data)
        self.assertNotIn(b"owner@example.com", response.data)

    def test_unknown_member_profile_returns_404(self):
        self.assertEqual(self.client.get("/members/9999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
