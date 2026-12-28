import tempfile
import unittest
from pathlib import Path

from app import create_app


class BorrowRequestStatusBadgeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "request-badge-test", "DATABASE": str(Path(self.temp_dir.name) / "db.sqlite")})
        self.owner = self.app.test_client()
        self.borrower = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def register(self, client, name, email):
        client.get("/")
        with client.session_transaction() as session:
            token = session["_csrf_token"]
        client.post("/register", data={"csrf_token": token, "name": name, "email": email, "password": "securepass123"})

    def token(self, client):
        client.get("/")
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def test_pending_request_uses_textual_status_badge(self):
        self.register(self.owner, "Owner", "owner@example.com")
        token = self.token(self.owner)
        self.owner.post("/items/new", data={"csrf_token": token, "title": "Shared Camera", "category": "Electronics"})
        self.register(self.borrower, "Borrower", "borrower@example.com")
        self.borrower.post("/items/1/request", data={"csrf_token": self.token(self.borrower)})
        response = self.owner.get("/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'class="status-badge status-pending"', response.data)
        self.assertIn(b">Pending</span>", response.data)


if __name__ == "__main__":
    unittest.main()
