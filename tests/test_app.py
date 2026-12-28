import tempfile
import unittest
from pathlib import Path

from app import create_app


class BorrowBuddyTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = str(Path(self.temp_dir.name) / "test.sqlite")
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "DATABASE": database})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def token(self, client=None):
        client = client or self.client
        client.get("/")
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def register(self, name, email):
        return self.client.post("/register", data={
            "csrf_token": self.token(), "name": name, "email": email, "password": "securepass123"
        }, follow_redirects=True)

    def test_register_login_and_password_hash(self):
        response = self.register("Priya", "priya@example.com")
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            stored = db.execute("SELECT password_hash FROM users").fetchone()[0]
            db.close()
        self.assertNotEqual(stored, "securepass123")
        self.client.post("/logout", data={"csrf_token": self.token()})
        response = self.client.post("/login", data={
            "csrf_token": self.token(), "email": "priya@example.com", "password": "securepass123"
        }, follow_redirects=True)
        self.assertIn(b"Your listed items", response.data)

    def test_duplicate_email_is_rejected(self):
        self.register("Priya", "priya@example.com")
        response = self.client.post("/register", data={
            "csrf_token": self.token(), "name": "Another", "email": "PRIYA@example.com",
            "password": "securepass123"
        })
        self.assertIn(b"already exists", response.data)

    def test_listing_requires_login_and_owner_can_edit(self):
        response = self.client.get("/items/new")
        self.assertEqual(response.status_code, 302)
        self.register("Priya", "priya@example.com")
        response = self.client.post("/items/new", data={
            "csrf_token": self.token(), "title": "Physics book", "category": "Books",
            "description": "Semester reference"
        }, follow_redirects=True)
        self.assertIn(b"Physics book", response.data)
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            item_id = db.execute("SELECT id FROM items").fetchone()[0]
            db.close()
        response = self.client.post(f"/items/{item_id}/edit", data={
            "csrf_token": self.token(), "title": "Updated physics book", "category": "Books",
            "description": "Updated"
        }, follow_redirects=True)
        self.assertIn(b"Updated physics book", response.data)

    def test_other_user_cannot_edit_listing(self):
        self.register("Priya", "priya@example.com")
        self.client.post("/items/new", data={
            "csrf_token": self.token(), "title": "Calculator", "category": "Electronics"
        })
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            item_id = db.execute("SELECT id FROM items").fetchone()[0]
            db.close()
        other = self.app.test_client()
        other.post("/register", data={
            "csrf_token": self.token(other), "name": "Ashwini", "email": "ashwini@example.com",
            "password": "securepass123"
        })
        response = other.get(f"/items/{item_id}/edit")
        self.assertEqual(response.status_code, 403)

    def test_borrow_request_accept_and_return(self):
        self.register("Owner", "owner@example.com")
        self.client.post("/items/new", data={
            "csrf_token": self.token(), "title": "Cricket bat", "category": "Sports"
        })
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            item_id = db.execute("SELECT id FROM items").fetchone()[0]
            db.close()
        borrower = self.app.test_client()
        borrower.post("/register", data={
            "csrf_token": self.token(borrower), "name": "Borrower", "email": "borrower@example.com",
            "password": "securepass123"
        })
        borrower.post(f"/items/{item_id}/request", data={"csrf_token": self.token(borrower)})
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            request_id = db.execute("SELECT id FROM borrow_requests").fetchone()[0]
            db.close()
        response = self.client.post(f"/requests/{request_id}/accept", data={
            "csrf_token": self.token()
        }, follow_redirects=True)
        self.assertIn(b"Accepted", response.data)
        response = borrower.post(f"/requests/{request_id}/return", data={
            "csrf_token": self.token(borrower)
        }, follow_redirects=True)
        self.assertIn(b"Returned", response.data)

    def test_post_without_csrf_token_is_rejected(self):
        response = self.client.post("/register", data={"name": "Bad", "email": "bad@example.com", "password": "password123"})
        self.assertEqual(response.status_code, 400)

    def test_rejected_borrow_request_can_be_submitted_again(self):
        self.register("Owner", "owner@example.com")
        self.client.post("/items/new", data={
            "csrf_token": self.token(), "title": "Desk lamp", "category": "Home"
        })
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            item_id = db.execute("SELECT id FROM items").fetchone()[0]
            db.close()
        borrower = self.app.test_client()
        borrower.post("/register", data={
            "csrf_token": self.token(borrower), "name": "Borrower", "email": "borrower@example.com",
            "password": "securepass123"
        })
        borrower.post(f"/items/{item_id}/request", data={"csrf_token": self.token(borrower)})
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            request_id = db.execute("SELECT id FROM borrow_requests").fetchone()[0]
            db.close()
        self.client.post(f"/requests/{request_id}/reject", data={"csrf_token": self.token()})
        response = borrower.post(f"/items/{item_id}/request", data={
            "csrf_token": self.token(borrower)
        }, follow_redirects=True)
        self.assertIn(b"Your borrow request has been sent", response.data)
        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            count = db.execute("SELECT COUNT(*) FROM borrow_requests WHERE borrower_id=2").fetchone()[0]
            db.close()
        self.assertEqual(count, 2)


if __name__ == "__main__":
    unittest.main()
