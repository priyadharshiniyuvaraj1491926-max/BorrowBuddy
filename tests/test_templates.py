import tempfile
import unittest
from pathlib import Path

from app import create_app


class BorrowBuddyTemplateTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "template-test-secret",
            "DATABASE": str(Path(self.temp_dir.name) / "ui-tests.sqlite"),
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf(self, client=None):
        client = client or self.client
        client.get("/")
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def register(self, client=None, name="Priya", email="priya@example.com"):
        client = client or self.client
        return client.post("/register", data={
            "csrf_token": self.csrf(client),
            "name": name,
            "email": email,
            "password": "securepass123",
        }, follow_redirects=True)

    def add_item(self, title, category, description="Community item"):
        return self.client.post("/items/new", data={
            "csrf_token": self.csrf(),
            "title": title,
            "category": category,
            "description": description,
        }, follow_redirects=True)

    def test_public_pages_render_successfully(self):
        for path in ("/", "/items", "/login", "/register"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"BorrowBuddy", response.data)

    def test_homepage_shows_empty_state_then_real_database_listing(self):
        empty = self.client.get("/")
        self.assertIn(b"Be the first to share something", empty.data)
        self.register()
        self.add_item("Real Physics Book", "Books", "Semester reference")
        response = self.client.get("/")
        self.assertIn(b"Real Physics Book", response.data)
        self.assertIn(b"Shared by", response.data)
        self.assertIn(b"/members/1", response.data)
        self.assertIn(b">Priya</a>", response.data)
        self.assertNotIn(b"Sample Item", response.data)

    def test_home_and_explore_cards_link_to_server_rendered_item_details(self):
        self.register()
        self.add_item("Linked Study Guide", "Books")
        home = self.client.get("/")
        explore = self.client.get("/items")
        self.assertIn(b'href="/items/1"', home.data)
        self.assertIn(b'href="/items/1"', explore.data)
        detail = self.client.get("/items/1")
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"Linked Study Guide", detail.data)

    def test_item_detail_keeps_explore_search_and_category_context(self):
        self.register()
        self.add_item("Physics Context Guide", "Books")
        response = self.client.get("/items?q=Physics&category=Books")
        self.assertIn(b"/items/1?q=Physics&amp;category=Books", response.data)
        detail = self.client.get("/items/1?q=Physics&category=Books")
        self.assertIn(b'href="/items?q=Physics&amp;category=Books"', detail.data)

    def test_member_profile_shows_join_date(self):
        self.register()
        response = self.client.get("/members/1")
        self.assertIn(b"Member since", response.data)
        self.assertRegex(response.data, rb"Member since [0-9]{4}-[0-9]{2}-[0-9]{2}")

    def test_member_profile_listings_link_to_item_details(self):
        self.register()
        self.add_item("Profile Linked Book", "Books")
        response = self.client.get("/members/1")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/items/1"', response.data)
        self.assertIn(b"Profile Linked Book", response.data)

    def test_item_detail_displays_a_semantic_availability_badge(self):
        self.register()
        self.add_item("Availability Badge Item", "Books")
        response = self.client.get("/items/1")
        self.assertIn(b'class="status-badge status-available"', response.data)
        self.assertIn(b">Available</span>", response.data)

    def test_item_detail_links_to_the_owners_public_profile(self):
        self.register()
        self.add_item("Owner Profile Test Item", "Books")
        response = self.client.get("/items/1")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/members/1"', response.data)
        self.assertIn(b"Priya", response.data)

    def test_item_search_and_category_filter_render_matching_records(self):
        self.register()
        self.add_item("Physics Reference Book", "Books", "First year notes")
        self.add_item("Scientific Calculator", "Electronics", "Solar calculator")
        response = self.client.get("/items?q=Physics&category=Books")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Physics Reference Book", response.data)
        self.assertNotIn(b"Scientific Calculator", response.data)

    def test_filtered_explore_page_offers_a_clear_filters_link(self):
        self.register()
        self.add_item("Physics Guide", "Books")
        response = self.client.get("/items?q=Physics&category=Books")
        self.assertIn(b"Clear filters", response.data)
        self.assertIn(b'href="/items"', response.data)
        clean = self.client.get("/items")
        self.assertNotIn(b"Clear filters", clean.data)

    def test_dashboard_shows_real_listing_and_empty_request_state(self):
        self.register()
        self.add_item("Borrowable Drawing Kit", "Art")
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Borrowable Drawing Kit", response.data)
        self.assertIn(b'href="/items/1"', response.data)
        self.assertIn(b"No borrow requests yet", response.data)

    def test_signed_out_dashboard_redirects_to_login(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_registration_password_guidance_matches_server_validation(self):
        response = self.client.get("/register")
        self.assertIn(b'minlength="12"', response.data)
        self.assertIn(b'maxlength="128"', response.data)
        self.assertIn(b"12", response.data)
        login = self.client.get("/login")
        self.assertNotIn(b"12-128 characters", login.data)

    def test_navigation_and_forms_use_regular_page_routes(self):
        response = self.client.get("/")
        self.assertIn(b'href="/items"', response.data)
        login = self.client.get("/login")
        self.assertIn(b'method="post"', login.data)
        self.assertIn(b'name="csrf_token"', login.data)
        self.assertIn(b'name="email"', login.data)

    def test_shared_layout_has_skip_link_and_semantic_landmarks(self):
        response = self.client.get("/")
        self.assertIn(b'href="#main-content"', response.data)
        self.assertIn(b'aria-label="Main navigation"', response.data)
        self.assertIn(b'<main id="main-content">', response.data)

    def test_styles_include_mobile_layout_and_keyboard_focus_support(self):
        css = Path(__file__).resolve().parents[1] / "static" / "style.css"
        content = css.read_text(encoding="utf-8")
        self.assertIn("@media(max-width:760px)", content)
        self.assertIn(":focus-visible", content)
        self.assertIn("prefers-reduced-motion", content)
        self.assertIn(".pagination{", content)
        self.assertIn("min-height:44px", content)


if __name__ == "__main__":
    unittest.main()
