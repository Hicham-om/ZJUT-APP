"""ZJUT APP. Run with python app.py for a local demonstration."""

import io
import re
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, abort, g, jsonify, render_template, request, send_file, session
from PIL import Image, ImageOps
from werkzeug.exceptions import HTTPException, TooManyRequests
from werkzeug.security import generate_password_hash

import campus
import moderation
import reputation
import social
import staff_content
import study
import verification
from limits import PublishingPaused, require_can_publish, reserve_publication
from sample_data import seed, seed_community, seed_classroom, seed_review_examples, seed_social_examples
from submissions import claim_submission

ROOT = Path(__file__).resolve().parent
CHINA = timezone(timedelta(hours=8))
CAMPUSES = ["Pingfeng", "Zhaohui", "Moganshan"]
CATEGORIES = [
    "Electronics",
    "Bags",
    "Keys",
    "Wallets & cards",
    "Bottles",
    "Accessories",
    "Clothing",
    "Books",
    "Other",
]


def today():
    return datetime.now(CHINA).date()


def db():
    if "db" not in g:
        g.db = sqlite3.connect(g.database, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def item(item_id, owner_only=False):
    row = db().execute(
        "SELECT * FROM posts WHERE id=? AND owner NOT IN (SELECT owner FROM hidden_authors)",
        (item_id,),
    ).fetchone()
    if not row:
        abort(404, "This post is no longer available.")
    if owner_only and row["owner"] != session["owner"]:
        abort(403, "Only the person who posted this item can change it.")
    return row


def uploaded_photo():
    incoming = request.files.get("photo")
    if not incoming:
        return None
    try:
        with Image.open(incoming.stream, formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > 24_000_000:
                abort(400, "Please choose a photo smaller than 24 megapixels.")
            image.thumbnail((1400, 1400))
            image = ImageOps.exif_transpose(image).convert("RGB")
            out = io.BytesIO()
            image.save(out, "WEBP", quality=85)
            return out.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError):
        abort(400, "Choose a readable JPEG, PNG or WebP photo.")


def fields():
    limits = {
        "kind": 5,
        "title": 70,
        "category": 40,
        "campus": 40,
        "location": 80,
        "event_date": 10,
        "description": 1000,
        "contact": 120,
    }
    data = {k: request.form.get(k, "").strip() for k in limits}
    if any((not v and k != "contact") or len(v) > limits[k] for k, v in data.items()):
        abort(400, "Fill in all required fields within their length limits.")
    if (
        data["kind"] not in ("Lost", "Found")
        or data["campus"] not in CAMPUSES
        or data["category"] not in CATEGORIES
    ):
        abort(400, "Choose a valid report type, campus and category.")
    try:
        day = date.fromisoformat(data["event_date"])
        if day > today() or day.isoformat() != data["event_date"]:
            raise ValueError
    except ValueError:
        abort(400, "Choose a valid date up to today in Hangzhou.")
    return data


def create_app(folder=None, demo=True, *, classroom=False):
    app = Flask(__name__)
    folder = Path(folder or ROOT / "instance")
    folder.mkdir(parents=True, exist_ok=True)
    key = folder / "session.key"
    if not key.exists():
        key.write_bytes(secrets.token_bytes(32))
    app.config.update(
        TRUSTED_HOSTS=["127.0.0.1", "localhost"],
        SECRET_KEY=key.read_bytes(),
        MAX_CONTENT_LENGTH=8 * 1024**2,
        SESSION_COOKIE_NAME="zjut_finds",
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_REFRESH_EACH_REQUEST=False,
        PERMANENT_SESSION_LIFETIME=timedelta(days=365),
    )
    database = folder / "finds.sqlite3"
    fresh = not database.exists()
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
        if fresh and demo:
            seed(connection, CHINA)
        campus.initialize(connection, ROOT, demo, CHINA)
        if classroom:
            seed_classroom(connection)
            seed_review_examples(connection, CHINA)
            seed_social_examples(connection)
        if demo:
            seed_community(connection, ROOT)
        connection.execute(
            "INSERT OR IGNORE INTO profiles SELECT owner,'Student','Pingfeng' FROM accounts"
        )
        verification.verify_founder(connection)
        for number, title, body in [
            (
                3,
                "Key ring",
                "Found a set of keys. Tell me how many keys are on the ring.",
            ),
            (4, "Blue bottles", "I left my blue bottles near the running track."),
            (5, "Dark umbrella", "Found by the entrance. Ask at the reception desk."),
            (
                7,
                "Reading glasses",
                "I left my glasses with a book in the reading room.",
            ),
            (
                8,
                "Canvas tote bag",
                "Found a canvas bag near the bus stop. Which book was inside?",
            ),
        ]:
            connection.execute(
                "UPDATE posts SET title=?,description=? WHERE sample=?",
                (title, body, number),
            )
    study.register(app, db, ROOT)
    campus.register(app, db, uploaded_photo, CAMPUSES, CHINA)
    moderation.register(app, db, use_private_founder=not classroom)
    reputation.register(app, db)
    verification.register(app, db, uploaded_photo)
    social.register(app, db, uploaded_photo)
    staff_content.register(app, db)

    @app.before_request
    def prepare():
        g.database = database
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and request.headers.get("X-ZJUT-Request") != "1"
        ):
            abort(403, "Refresh the board and try again.")
        g.role = None
        if session.get("username"):
            member = moderation.active(db())
            if member:
                g.role = member["role"]
            else:
                session.clear()
        if request.endpoint != "static" and "owner" not in session:
            session["owner"] = secrets.token_hex(24)
            session.permanent = True
        if (
            request.path.startswith("/api/")
            and not session.get("username")
            and request.endpoint
            not in ("account", "hub", "board", "details", "support")
        ):
            abort(401, "Sign in")

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' blob:; object-src 'none'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "private, no-store"
        return response

    @app.teardown_appcontext
    def close(_error):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    @app.errorhandler(HTTPException)
    def error(exc):
        message = exc.description
        if isinstance(exc, PublishingPaused):
            return jsonify(error=message, until=exc.until, reason=exc.reason), 403
        if isinstance(exc, TooManyRequests) and exc.retry_after is not None:
            return (
                jsonify(error=message, retry_after=exc.retry_after),
                429,
                {"Retry-After": str(exc.retry_after)},
            )
        if exc.code == 413 or "photo" in message:
            message = "Check the image (JPEG, PNG or WebP, up to 8 MB)."
        elif exc.code == 401 and request.endpoint == "account":
            message = moderation.SIGN_IN_ERROR
        elif exc.code == 409 and request.endpoint == "account":
            message = "ID in use"
        elif exc.code == 404:
            message = "No longer available"
        elif exc.code == 403:
            message = "Not allowed"
        elif exc.code == 400 and "." in message:
            message = "Invalid fields"
        return jsonify(error=message), exc.code

    @app.get("/")
    def index():
        return render_template("campus.html", classroom=classroom)

    @app.get("/api/posts")
    def board():
        args = request.args
        params = {"me": session["owner"]}
        conditions = [
            {"mine": "p.owner=:me", "saved": "b.post_id IS NOT NULL"}.get(
                args.get("view"), "p.resolved=0"
            ),
            "p.owner NOT IN (SELECT owner FROM hidden_authors)",
        ]
        if not session.get("username"):
            conditions.append("p.sample IS NOT NULL")
        for column in ("kind", "campus", "category"):
            if args.get(column):
                conditions.append(f"p.{column}=:{column}")
                params[column] = args[column]
        for i, word in enumerate(args.get("q", "")[:100].lower().split()):
            params[f"term{i}"] = word
            conditions.append(f"""instr(lower(p.title||' '||p.location||' '||p.campus
                               ||' '||p.category||' '||p.description), :term{i}) > 0""")
        order = "ASC" if args.get("sort") == "old" else "DESC"
        params["offset"] = min(2**63 - 1, max(0, args.get("offset", 0, type=int)))
        rows = (
            db()
            .execute(
                f"""
            SELECT p.id, kind, title, campus, location, created, resolved, sample,
                   photo IS NOT NULL AS has_photo, b.post_id IS NOT NULL AS saved
            FROM posts p LEFT JOIN bookmarks b ON p.id=b.post_id AND b.owner=:me
            WHERE {" AND ".join(conditions)}
            ORDER BY created {order}, p.id {order} LIMIT 25 OFFSET :offset
        """,
                params,
            )
            .fetchall()
        )
        return jsonify(posts=[dict(r) for r in rows[:24]], more=len(rows) > 24)

    @app.get("/api/posts/<int:post_id>")
    def details(post_id):
        row = item(post_id)
        if not row["sample"] and not session.get("username"):
            abort(401, "Sign in")
        data = dict(row)
        del data["owner"], data["photo"]
        profile = (
            db()
            .execute(
                """SELECT name, owner IN (SELECT owner FROM verified_students) verified
                   FROM profiles WHERE owner=?""",
                (row["owner"],),
            )
            .fetchone()
        )
        data.update(
            mine=row["owner"] == session["owner"],
            name=profile["name"] if profile else None,
            verified=profile["verified"] if profile else 0,
            has_photo=row["photo"] is not None,
        )
        if row["resolved"] and not data["mine"]:
            data.pop("contact")
        return jsonify(data)

    @app.get("/api/posts/<int:post_id>/photo")
    def photo(post_id):
        data = item(post_id)["photo"]
        if not data:
            abort(404)
        return send_file(io.BytesIO(data), mimetype="image/webp")

    @app.post("/api/posts")
    def publish():
        data = fields()
        data.update(
            owner=session["owner"], created=int(time.time()), photo=uploaded_photo()
        )
        with db():
            db().execute("BEGIN IMMEDIATE")
            claim_submission(db(), session["owner"])
            reserve_publication(db(), session["owner"])
            cursor = db().execute(
                """
                INSERT INTO posts (owner,kind,title,category,campus,location,event_date,
                                   description,contact,created,photo)
                VALUES (:owner,:kind,:title,:category,:campus,:location,:event_date,
                        :description,:contact,:created,:photo)
            """,
                data,
            )
            campus.related_posts(db(), cursor.lastrowid)
        return jsonify(id=cursor.lastrowid), 201

    @app.post("/api/posts/<int:post_id>")
    def update(post_id):
        item(post_id, owner_only=True)
        data = fields()
        data.update(
            id=post_id, photo=uploaded_photo(), remove=request.form.get("remove") == "1"
        )
        with db():
            db().execute("BEGIN IMMEDIATE")
            require_can_publish(db(), session["owner"])
            db().execute(
                """
                UPDATE posts SET kind=:kind, title=:title, category=:category,
                    campus=:campus, location=:location, event_date=:event_date,
                    description=:description, contact=:contact,
                    photo=CASE WHEN :remove THEN NULL ELSE coalesce(:photo, photo) END
                WHERE id=:id
            """,
                data,
            )
            campus.related_posts(db(), post_id)
        return jsonify(id=post_id)

    @app.post("/api/posts/<int:post_id>/<action>")
    def change(post_id, action):
        if action not in ("save", "unsave", "resolve", "reopen", "delete"):
            abort(404)
        item(post_id, owner_only=action not in ("save", "unsave"))
        pair = (session["owner"], post_id)
        with db():
            if action == "save":
                db().execute("INSERT OR IGNORE INTO bookmarks VALUES (?,?)", pair)
            elif action == "unsave":
                db().execute("DELETE FROM bookmarks WHERE owner=? AND post_id=?", pair)
            elif action == "delete":
                db().execute("DELETE FROM posts WHERE owner=? AND id=?", pair)
            else:
                db().execute(
                    "UPDATE posts SET resolved=? WHERE id=?",
                    (action == "resolve", post_id),
                )
        return jsonify(ok=True)

    @app.post("/api/account/<action>")
    def account(action):
        if action == "logout":
            session.clear()
            return jsonify(ok=True)
        if session.get("username") or action not in ("register", "login"):
            abort(400, "Refresh the page before changing accounts.")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[a-zA-Z0-9]{4,24}", username):
            abort(400, "Use 4–24 letters or digits for your student ID")
        if action == "register" and not 8 <= len(password) <= 128:
            abort(400, "Use 8–128 characters for your password")
        guest = session["owner"]
        owner = secrets.token_hex(24)
        config = app.config.get("FOUNDER")
        if action == "register" and moderation.reserved(config, username):
            abort(409)
        if action == "login":
            # Serialize the password check and counter update across concurrent requests.
            with db() as conn:
                conn.execute("BEGIN IMMEDIATE")
                wait = moderation.retry_after(conn, username, int(time.time()))
                if wait:
                    return moderation.timeout_response(wait)
                row = (
                    moderation.authenticate(conn, config, username, password, owner)
                    if 8 <= len(password) <= 128 else None
                )
                if not row:
                    wait = moderation.record_failure(conn, username, int(time.time()))
                    if wait:
                        return moderation.timeout_response(wait)
                    return {"error": moderation.SIGN_IN_ERROR}, 401
                owner, username = row["owner"], row["username"]
                member = moderation.access(conn, owner)
                if member["banned"]:
                    abort(403)
                if member["role"] == "Founder":
                    verification.verify_founder(conn)
                moderation.reset_attempts(conn, username)
        try:
            with db():
                if action == "register":
                    db().execute(
                        "INSERT INTO accounts VALUES (?,?,?)",
                        (owner, username, generate_password_hash(password)),
                    )
                    db().execute(
                        "INSERT INTO profiles VALUES (?,?,?)",
                        (
                            owner,
                            campus.value("name", 40),
                            campus.value("campus", choices=CAMPUSES),
                        ),
                    )
                db().execute("UPDATE posts SET owner=? WHERE owner=?", (owner, guest))
                db().execute(
                    "UPDATE OR IGNORE bookmarks SET owner=? WHERE owner=?",
                    (owner, guest),
                )
                db().execute("DELETE FROM bookmarks WHERE owner=?", (guest,))
        except sqlite3.IntegrityError:
            abort(409, "That username is taken. Try another one.")
        session.clear()
        session.update(
            owner=owner,
            username=username,
            epoch=member["epoch"] if action == "login" else 0,
        )
        session.permanent = True
        return jsonify(ok=True)

    @app.cli.command("remove-samples")
    def remove_samples():
        with closing(sqlite3.connect(database)) as conn, conn:
            conn.execute("PRAGMA foreign_keys=ON")
            count = conn.execute("DELETE FROM posts WHERE sample IS NOT NULL").rowcount
            count += conn.execute("DELETE FROM games WHERE sample IS NOT NULL").rowcount
            count += conn.execute(
                "DELETE FROM listings WHERE sample IS NOT NULL"
            ).rowcount
        print(f"Removed {count} sample posts.")

    return app


if __name__ == "__main__":
    import sys
    import webbrowser

    from waitress import create_server

    url = "http://127.0.0.1:5055/"
    server = create_server(create_app(), host="127.0.0.1", port=5055, threads=8)
    print(f"Open {url}   Press Ctrl+C to stop.", flush=True)
    if "--open" in sys.argv:
        webbrowser.open(url)
    server.run()
