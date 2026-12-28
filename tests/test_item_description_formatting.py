import tempfile
import unittest
from pathlib import Path

from app import create_app


class ItemDescriptionFormattingTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "description-test", "DATABASE": str(Path(self.temp_dir.name) / "db.sqlite")})
        self.client = self.app.test_client()
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["_csrf_token"]
        self.client.post("/register", data={"csrf_token": token, "name": "Priya", "email": "priya@example.com", "password": "securepass123"})

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_item_detail_styles_preserve_description_line_breaks(self):
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["_csrf_token"]
        self.client.post("/items/new", data={"csrf_token": token, "title": "Formatted Notes", "category": "Books", "description": "First paragraph.\\nSecond paragraph."})
        response = self.client.get("/items/1")
        self.assertIn(b"First paragraph.", response.data)
        self.assertIn(b"Second paragraph.", response.data)
        css = Path(__file__).resolve().parents[1] / "static" / "style.css"
        self.assertIn("white-space:pre-line", css.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
