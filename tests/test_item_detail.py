import tempfile
import unittest
from pathlib import Path

from app import create_app


class ItemDetailTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "DATABASE": str(Path(self.temp_dir.name) / "test.sqlite")})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def token(self):
        self.client.get("/")
        with self.client.session_transaction() as session:
            return session["_csrf_token"]

    def test_item_detail_page_displays_listing(self):
        self.client.post("/register", data={"csrf_token": self.token(), "name": "Owner", "email": "owner@example.com", "password": "securepass123"})
        self.client.post("/items/new", data={"csrf_token": self.token(), "title": "Digital camera", "category": "Electronics", "description": "Mirrorless camera"})
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            item_id = db.execute("SELECT id FROM items").fetchone()[0]
            db.close()
        response = self.client.get(f"/items/{item_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Digital camera", response.data)
        self.assertIn(b"Mirrorless camera", response.data)
        self.assertIn(b"Owner", response.data)

    def test_missing_item_detail_returns_404(self):
        self.assertEqual(self.client.get("/items/9999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
