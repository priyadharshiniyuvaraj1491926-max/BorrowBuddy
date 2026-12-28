import tempfile
import unittest
from pathlib import Path

from app import create_app


class CancelBorrowRequestTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "cancel-test", "DATABASE": str(Path(self.temp_dir.name) / "cancel.sqlite")})
        self.owner = self.app.test_client()
        self.borrower = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def token(self, client):
        client.get("/")
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def post_form(self, client, path, **data):
        return client.post(path, data={"csrf_token": self.token(client), **data})

    def create_pending_request(self):
        self.post_form(self.owner, "/register", name="Owner", email="owner@example.com", password="securepass123")
        self.post_form(self.owner, "/items/new", title="Tripod", category="Electronics")
        self.post_form(self.borrower, "/register", name="Borrower", email="borrower@example.com", password="securepass123")
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            item_id = db.execute("SELECT id FROM items").fetchone()[0]
            db.close()
        self.post_form(self.borrower, f"/items/{item_id}/request")
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            request_id = db.execute("SELECT id FROM borrow_requests").fetchone()[0]
            db.close()
        return request_id

    def test_borrower_can_cancel_own_pending_request(self):
        request_id = self.create_pending_request()
        response = self.post_form(self.borrower, f"/requests/{request_id}/cancel")
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            count = db.execute("SELECT COUNT(*) FROM borrow_requests WHERE id=?", (request_id,)).fetchone()[0]
            db.close()
        self.assertEqual(count, 0)

    def test_owner_cannot_cancel_borrower_request(self):
        request_id = self.create_pending_request()
        response = self.post_form(self.owner, f"/requests/{request_id}/cancel")
        self.assertEqual(response.status_code, 403)

if __name__ == "__main__":
    unittest.main()
