import tempfile
import unittest
from pathlib import Path

from app import create_app


class ProfileListingCountTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "profile-count-test", "DATABASE": str(Path(self.temp_dir.name) / "db.sqlite")})
        self.client = self.app.test_client()
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["_csrf_token"]
        self.client.post("/register", data={"csrf_token": token, "name": "Priya", "email": "priya@example.com", "password": "securepass123"})

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_profile_listing_count_tracks_available_items(self):
        empty = self.client.get("/members/1")
        self.assertIn(b"Available listings", empty.data)
        self.assertIn(b"(0)", empty.data)
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["_csrf_token"]
        self.client.post("/items/new", data={"csrf_token": token, "title": "Counted Book", "category": "Books"})
        populated = self.client.get("/members/1")
        self.assertIn(b"Available listings", populated.data)
        self.assertIn(b"(1)", populated.data)


if __name__ == "__main__":
    unittest.main()
