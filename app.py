import os
import re
import secrets
import sqlite3
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "change-this-before-deploying"),
        DATABASE=os.environ.get("BORROWBUDDY_DATABASE", str(Path(app.instance_path) / "borrowbuddy.sqlite")),
    )
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'available'
                    CHECK(status IN ('available','borrowed','unavailable')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS borrow_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
                borrower_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending','accepted','rejected','returned')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)
        db.commit()

    with app.app_context():
        init_db()

    @app.after_request
    def add_security_headers(response):
        # Browser-side protections for the server-rendered application.
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response

    @app.before_request
    def protect_forms():
        if request.method == "POST":
            supplied = request.form.get("csrf_token", "")
            expected = session.get("_csrf_token", "")
            if not expected or not secrets.compare_digest(supplied, expected):
                abort(400, description="Your form session expired. Please reload and try again.")

    @app.context_processor
    def inject_template_values():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["_csrf_token"], "current_user": get_current_user()}

    def get_current_user():
        user_id = session.get("user_id")
        if not user_id:
            return None
        return get_db().execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,)).fetchone()

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not get_current_user():
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    @app.get("/")
    def index():
        featured = get_db().execute(
            """SELECT items.*, users.name AS owner_name FROM items
               JOIN users ON users.id = items.owner_id
               WHERE items.status = 'available' ORDER BY items.created_at DESC LIMIT 6"""
        ).fetchall()
        return render_template("index.html", featured=featured)

    @app.get("/members/<int:user_id>")
    def member_profile(user_id):
        member = get_db().execute(
            "SELECT id, name, created_at FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not member:
            abort(404)
        listings = get_db().execute(
            """SELECT id, title, description, category, status
               FROM items WHERE owner_id = ? AND status = 'available'
               ORDER BY created_at DESC""",
            (user_id,),
        ).fetchall()
        return render_template("member_profile.html", member=member, listings=listings)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            valid_email = bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email))
            if not 2 <= len(name) <= 80 or len(email) > 254 or not valid_email or not 12 <= len(password) <= 128:
                flash("Enter a valid name and email, and use a password between 12 and 128 characters.", "error")
            else:
                try:
                    db = get_db()
                    cursor = db.execute(
                        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                        (name, email, generate_password_hash(password)),
                    )
                    db.commit()
                    session.clear()
                    session["user_id"] = cursor.lastrowid
                    flash("Your account is ready. Welcome to BorrowBuddy!", "success")
                    return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError:
                    flash("An account with that email already exists.", "error")
        return render_template("auth.html", mode="register")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                flash("You are now logged in.", "success")
                return redirect(url_for("dashboard"))
            flash("Email or password is incorrect.", "error")
        return render_template("auth.html", mode="login")

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("index"))

    @app.get("/items")
    def items():
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        try:
            page = max(1, int(request.args.get("page", "1")))
        except ValueError:
            page = 1
        per_page = 9
        where = " FROM items WHERE status = 'available'"
        params = []
        if query:
            where += " AND (title LIKE ? OR description LIKE ?)"
            params.extend([f"%{query}%", f"%{query}%"])
        if category:
            where += " AND category = ?"
            params.append(category)
        db = get_db()
        total = db.execute("SELECT COUNT(*)" + where, params).fetchone()[0]
        total_pages = max(1, (total + per_page - 1) // per_page)
        page = min(page, total_pages)
        rows = db.execute(
            """SELECT items.*, users.name AS owner_name FROM items
               JOIN users ON users.id = items.owner_id
               WHERE items.status = 'available'
               AND (? = '' OR items.title LIKE ? OR items.description LIKE ?)
               AND (? = '' OR items.category = ?)
               ORDER BY items.created_at DESC, items.id DESC LIMIT ? OFFSET ?""",
            (query, f"%{query}%", f"%{query}%", category, category,
             per_page, (page - 1) * per_page),
        ).fetchall()
        categories = db.execute("SELECT DISTINCT category FROM items ORDER BY category").fetchall()
        return render_template(
            "items.html", items=rows, categories=categories, query=query,
            category=category, page=page, total_pages=total_pages, total_items=total,
        )

    @app.get("/items/<int:item_id>")
    def item_detail(item_id):
        item = get_db().execute(
            """SELECT items.*, users.name AS owner_name
               FROM items JOIN users ON users.id = items.owner_id
               WHERE items.id = ?""",
            (item_id,),
        ).fetchone()
        if not item:
            abort(404)
        return render_template("item_detail.html", item=item)

    @app.route("/items/new", methods=["GET", "POST"])
    @login_required
    def item_new():
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            category = request.form.get("category", "").strip()
            if len(title) < 2 or not category:
                flash("Item title and category are required.", "error")
            else:
                db = get_db()
                db.execute("INSERT INTO items (owner_id, title, description, category) VALUES (?, ?, ?, ?)",
                           (get_current_user()["id"], title, description, category))
                db.commit()
                flash("Your item has been listed.", "success")
                return redirect(url_for("dashboard"))
        return render_template("item_form.html", item=None)

    @app.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
    @login_required
    def item_edit(item_id):
        db = get_db()
        item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not item:
            abort(404)
        if item["owner_id"] != get_current_user()["id"]:
            abort(403)
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            category = request.form.get("category", "").strip()
            if len(title) < 2 or not category:
                flash("Item title and category are required.", "error")
            else:
                db.execute("UPDATE items SET title=?, description=?, category=? WHERE id=?",
                           (title, description, category, item_id))
                db.commit()
                flash("Your listing has been updated.", "success")
                return redirect(url_for("dashboard"))
        return render_template("item_form.html", item=item)

    @app.post("/items/<int:item_id>/delete")
    @login_required
    def item_delete(item_id):
        db = get_db()
        item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not item:
            abort(404)
        if item["owner_id"] != get_current_user()["id"]:
            abort(403)
        db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        db.commit()
        flash("The listing was removed.", "success")
        return redirect(url_for("dashboard"))

    @app.post("/items/<int:item_id>/availability")
    @login_required
    def item_availability(item_id):
        db = get_db()
        item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not item:
            abort(404)
        if item["owner_id"] != get_current_user()["id"]:
            abort(403)
        if item["status"] == "borrowed":
            flash("A borrowed item must be marked returned before changing availability.", "error")
        else:
            next_status = "unavailable" if item["status"] == "available" else "available"
            db.execute("UPDATE items SET status = ? WHERE id = ?", (next_status, item_id))
            db.commit()
            flash("Listing is now " + next_status + ".", "success")
        return redirect(url_for("dashboard"))

    @app.post("/items/<int:item_id>/request")
    @login_required
    def borrow_request(item_id):
        db = get_db()
        item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not item:
            abort(404)
        user_id = get_current_user()["id"]
        if item["owner_id"] == user_id:
            flash("You cannot request your own item.", "error")
        elif item["status"] != "available":
            flash("This item is no longer available.", "error")
        else:
            existing = db.execute(
                "SELECT id FROM borrow_requests WHERE item_id=? AND borrower_id=? AND status IN ('pending','accepted')",
                (item_id, user_id),
            ).fetchone()
            if existing:
                flash("You already have an active request for this item.", "error")
            else:
                db.execute("INSERT INTO borrow_requests (item_id, borrower_id) VALUES (?, ?)", (item_id, user_id))
                db.commit()
                flash("Your borrow request has been sent.", "success")
        return redirect(url_for("items"))

    @app.post("/requests/<int:request_id>/<action>")
    @login_required
    def request_action(request_id, action):
        if action not in {"accept", "reject", "return"}:
            abort(404)
        db = get_db()
        row = db.execute(
            """SELECT borrow_requests.*, items.owner_id, items.status AS item_status
               FROM borrow_requests JOIN items ON items.id=borrow_requests.item_id
               WHERE borrow_requests.id=?""", (request_id,)
        ).fetchone()
        if not row:
            abort(404)
        user_id = get_current_user()["id"]
        if action in {"accept", "reject"} and row["owner_id"] != user_id:
            abort(403)
        if action == "return" and row["borrower_id"] != user_id and row["owner_id"] != user_id:
            abort(403)
        if action == "accept":
            if row["status"] != "pending" or row["item_status"] != "available":
                flash("This request can no longer be accepted.", "error")
            else:
                db.execute("UPDATE borrow_requests SET status='rejected' WHERE item_id=? AND id<>? AND status='pending'",
                           (row["item_id"], request_id))
                db.execute("UPDATE borrow_requests SET status='accepted' WHERE id=?", (request_id,))
                db.execute("UPDATE items SET status='borrowed' WHERE id=?", (row["item_id"],))
                flash("Borrow request accepted.", "success")
        elif action == "reject":
            if row["status"] != "pending":
                flash("Only pending requests can be rejected.", "error")
            else:
                db.execute("UPDATE borrow_requests SET status='rejected' WHERE id=?", (request_id,))
                flash("Borrow request rejected.", "success")
        else:
            if row["status"] != "accepted":
                flash("Only accepted borrow requests can be marked returned.", "error")
            else:
                db.execute("UPDATE borrow_requests SET status='returned' WHERE id=?", (request_id,))
                db.execute("UPDATE items SET status='available' WHERE id=?", (row["item_id"],))
                flash("Item marked as returned.", "success")
        db.commit()
        return redirect(url_for("dashboard"))

    @app.post("/requests/<int:request_id>/cancel")
    @login_required
    def cancel_borrow_request(request_id):
        db = get_db()
        borrow_request = db.execute(
            "SELECT borrower_id, status FROM borrow_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if not borrow_request:
            abort(404)
        if borrow_request["borrower_id"] != get_current_user()["id"]:
            abort(403)
        if borrow_request["status"] != "pending":
            flash("Only pending requests can be cancelled.", "error")
        else:
            db.execute("DELETE FROM borrow_requests WHERE id = ?", (request_id,))
            db.commit()
            flash("Your pending borrow request was cancelled.", "success")
        return redirect(url_for("dashboard"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        user_id = get_current_user()["id"]
        db = get_db()
        listings = db.execute("SELECT * FROM items WHERE owner_id=? ORDER BY created_at DESC", (user_id,)).fetchall()
        requests = db.execute(
            """SELECT br.*, items.title AS item_title, items.owner_id, borrowers.name AS borrower_name,
                      owners.name AS owner_name
               FROM borrow_requests br JOIN items ON items.id=br.item_id
               JOIN users borrowers ON borrowers.id=br.borrower_id
               JOIN users owners ON owners.id=items.owner_id
               WHERE items.owner_id=? OR br.borrower_id=? ORDER BY br.created_at DESC""",
            (user_id, user_id),
        ).fetchall()
        return render_template("dashboard.html", listings=listings, requests=requests, user=get_current_user())

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def handle_error(error):
        return render_template("error.html", error=error), error.code

    return app
