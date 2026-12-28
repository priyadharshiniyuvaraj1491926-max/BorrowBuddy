import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PaginationAccessibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = str(Path(self.temp_dir.name) / "pagination.sqlite")
        self.app = create_app({"TESTING": True, "SECRET_KEY": "pagination-test", "DATABASE": self.database})
        self.client = self.app.test_client()
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["_csrf_token"]
        self.client.post("/register", data={"csrf_token": token, "name": "Priya", "email": "priya@example.com", "password": "securepass123"})
        with sqlite3.connect(self.database) as db:
            db.executemany("INSERT INTO items (owner_id, title, category) VALUES (1, ?, 'Books')", [(f"Book {i}",) for i in range(10)])

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_current_page_is_identified_for_assistive_technology(self):
        response = self.client.get("/items")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'aria-current="page"', response.data)
        self.assertIn(b"Page 1 of 2", response.data)


if __name__ == "__main__":
    unittest.main()
