import tempfile
import unittest
from pathlib import Path

from app import create_app


class DashboardStatusBadgeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "dashboard-status-test", "DATABASE": str(Path(self.temp_dir.name) / "db.sqlite")})
        self.client = self.app.test_client()
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["_csrf_token"]
        self.client.post("/register", data={"csrf_token": token, "name": "Priya", "email": "priya@example.com", "password": "securepass123"})

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_dashboard_uses_textual_status_badge_for_each_listing(self):
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["_csrf_token"]
        self.client.post("/items/new", data={"csrf_token": token, "title": "Dashboard Status Book", "category": "Books"})
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'class="status-badge status-available"', response.data)
        self.assertIn(b">Available</span>", response.data)


if __name__ == "__main__":
    unittest.main()
