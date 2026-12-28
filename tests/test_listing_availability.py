import tempfile
import unittest
from pathlib import Path

from app import create_app


class ListingAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "availability-test", "DATABASE": str(Path(self.temp_dir.name) / "availability.sqlite")})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def token(self, client=None):
        client = client or self.client
        client.get("/")
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def register(self, client, name, email):
        return client.post("/register", data={"csrf_token": self.token(client), "name": name, "email": email, "password": "securepass123"})

    def create_listing(self):
        self.register(self.client, "Owner", "owner@example.com")
        self.client.post("/items/new", data={"csrf_token": self.token(), "title": "Study lamp", "category": "Home"})
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            item_id = db.execute("SELECT id FROM items").fetchone()[0]
            db.close()
        return item_id

    def test_owner_can_pause_and_resume_listing(self):
        item_id = self.create_listing()
        self.client.post(f"/items/{item_id}/availability", data={"csrf_token": self.token()})
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            status = db.execute("SELECT status FROM items WHERE id=?", (item_id,)).fetchone()[0]
            db.close()
        self.assertEqual(status, "unavailable")
        self.client.post(f"/items/{item_id}/availability", data={"csrf_token": self.token()})
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            status = db.execute("SELECT status FROM items WHERE id=?", (item_id,)).fetchone()[0]
            db.close()
        self.assertEqual(status, "available")

    def test_other_member_cannot_change_listing_availability(self):
        item_id = self.create_listing()
        other = self.app.test_client()
        self.register(other, "Other", "other@example.com")
        response = other.post(f"/items/{item_id}/availability", data={"csrf_token": self.token(other)})
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
