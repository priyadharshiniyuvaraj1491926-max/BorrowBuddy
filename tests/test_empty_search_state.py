import tempfile
import unittest
from pathlib import Path

from app import create_app


class EmptySearchStateTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "empty-search-test", "DATABASE": str(Path(self.temp_dir.name) / "db.sqlite")})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_filtered_empty_state_explains_search_and_offers_reset(self):
        response = self.client.get("/items?q=NoSuchItem&category=Books")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No available items match", response.data)
        self.assertIn(b"NoSuchItem", response.data)
        self.assertIn(b'href="/items"', response.data)
        self.assertIn(b"Clear filters", response.data)

    def test_unfiltered_empty_state_keeps_general_guidance(self):
        response = self.client.get("/items")
        self.assertIn(b"Try a different search or check back later", response.data)
        self.assertNotIn(b"Clear filters", response.data)


if __name__ == "__main__":
    unittest.main()
