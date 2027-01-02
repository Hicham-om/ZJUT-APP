"""Staff content removal and time-limited publishing restrictions."""

import io
import time

from flask import abort, request, send_file, session

from campus import alert, value
from moderation import access, active, record


CONTENT = {
    "post": ("posts", "owner", "Remove Lost & Found post"),
    "game": ("games", "host", "Remove game"),
    "listing": ("listings", "seller", "Remove marketplace listing"),
    "study": ("study_posts", "owner", "Remove study post"),
    "social": ("social_posts", "owner", "Remove social post"),
}
REASONS = ("Spam", "Inappropriate content", "Harassment", "Scam", "Other")
MULTIPLIERS = {"minutes": 60, "hours": 3600, "days": 86400}


def register(app, db):
    def staff(conn):
        actor = active(conn)
        if not actor or actor["role"] not in ("Founder", "Admin"):
            abort(403)
        return actor

    def reason():
        return value("category", choices=REASONS) + " · " + value("reason", 160)

    def can_manage(conn, owner, actor, pause):
        target = access(conn, owner)
        if not target:
            abort(404)
        if pause and owner == session["owner"]:
            abort(403)
        if (
            actor["role"] != "Founder"
            and target["role"] in ("Founder", "Admin")
            and owner != session["owner"]
        ):
            abort(403)

    def pause_publishing(conn, owner, detail):
        amount = request.form.get("duration", type=int)
        unit = request.form.get("unit")
        if unit not in MULTIPLIERS or amount is None or not 1 <= amount <= 1_000_000:
            abort(400, "Enter a positive duration")
        until = int(time.time()) + amount * MULTIPLIERS[unit]
        conn.execute(
            """INSERT INTO publishing_pauses(owner,until,reason) VALUES (?,?,?)
               ON CONFLICT(owner) DO UPDATE SET until=excluded.until, reason=excluded.reason""",
            (owner, until, detail),
        )
        record(conn, session["owner"], owner, "Pause publishing", detail)

    def subject(conn, kind, target):
        if kind not in CONTENT:
            abort(404)
        table, author, _ = CONTENT[kind]
        fields = {
            "game": "sport title, c.campus || ' · ' || location || ' · ' || notes body, 0 photo",
            "listing": "title, description body, photo IS NOT NULL photo",
            "post": "title, description body, photo IS NOT NULL photo",
            "social": "'Social post' title, body, photo IS NOT NULL photo",
            "study": "'Study Help' title, body, 0 photo",
        }
        return conn.execute(
            f"""SELECT c.{author} author, p.name, {fields[kind]}
                FROM {table} c JOIN profiles p ON p.owner=c.{author} WHERE c.id=?""",
            (target,),
        ).fetchone()

    @app.post("/api/reports/<kind>/<int:target>")
    def report_content(kind, target):
        category = value("category", choices=REASONS)
        detail = value("detail", 300, optional=True)
        reporter = session["owner"]
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if not active(conn):
                abort(403)
            if kind == "study" and not conn.execute(
                "SELECT 1 FROM verified_students WHERE owner=?", (reporter,)
            ).fetchone():
                abort(403)
            post = subject(conn, kind, target)
            if not post or access(conn, post["author"])["banned"]:
                abort(404)
            if post["author"] == reporter:
                abort(403)
            if conn.execute(
                """SELECT 1 FROM content_reports WHERE kind=? AND target=?
                   AND reporter=? AND (closed=0 OR created>unixepoch()-600)""",
                (kind, target, reporter),
            ).fetchone():
                return {"ok": True}
            if conn.execute(
                "SELECT count(*) FROM content_reports WHERE reporter=? AND created>unixepoch()-600",
                (reporter,),
            ).fetchone()[0] >= 10:
                abort(429, "Please try again later")
            ticket = conn.execute(
                """INSERT INTO content_reports(reporter,kind,target,category,detail,created)
                   VALUES(?,?,?,?,?,unixepoch())""",
                (reporter, kind, target, category, detail),
            ).lastrowid
            for member in conn.execute(
                "SELECT owner FROM access_control WHERE role IN ('Founder','Admin') AND banned=0"
            ):
                alert(conn, member["owner"], "Post reported", "flag", ticket, category)
        return {"ok": True}

    @app.get("/api/admin/reports")
    def reports():
        with db() as conn:
            conn.execute("BEGIN")
            staff(conn)
            items = []
            for report in conn.execute(
                """SELECT id,kind,target,category,detail,created FROM content_reports
                   WHERE closed=0 ORDER BY id"""
            ):
                post = subject(conn, report["kind"], report["target"])
                item = dict(report)
                if post:
                    item.update({k: post[k] for k in ("title", "name", "body", "photo")})
                items.append(item)
            return {"reports": items}

    @app.get("/api/admin/reports/<int:ticket>/photo")
    def report_photo(ticket):
        with db() as conn:
            conn.execute("BEGIN")
            staff(conn)
            report = conn.execute(
                "SELECT kind,target FROM content_reports WHERE id=? AND closed=0", (ticket,)
            ).fetchone()
            if not report or report["kind"] not in ("social", "post", "listing"):
                abort(404)
            table = CONTENT[report["kind"]][0]
            row = conn.execute(
                f"SELECT photo FROM {table} WHERE id=?", (report["target"],)
            ).fetchone()
            if not row or not row["photo"]:
                abort(404)
            return send_file(io.BytesIO(row["photo"]), mimetype="image/webp")

    @app.post("/api/admin/reports/<int:ticket>/dismiss")
    def dismiss(ticket):
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            staff(conn)
            row = conn.execute(
                "SELECT * FROM content_reports WHERE id=? AND closed=0", (ticket,)
            ).fetchone()
            if not row:
                abort(404)
            conn.execute("UPDATE content_reports SET closed=1 WHERE id=?", (ticket,))
            record(conn, session["owner"], row["reporter"], "Dismiss report", f"#{ticket}")
        return {"ok": True}

    @app.post("/api/admin/content/<kind>/<int:target>")
    def moderate_content(kind, target):
        if kind not in CONTENT:
            abort(404)
        operation = value("operation", choices=("remove", "pause", "both"))
        detail = reason()
        table, owner_field, event = CONTENT[kind]
        with db() as conn:
            conn.execute("PRAGMA secure_delete=ON")
            conn.execute("BEGIN IMMEDIATE")
            actor = staff(conn)
            row = conn.execute(
                f"SELECT {owner_field} AS owner FROM {table} WHERE id=?", (target,)
            ).fetchone()
            if not row:
                abort(404)
            owner = row["owner"]
            conn.execute(
                "UPDATE content_reports SET closed=1 WHERE kind=? AND target=? AND closed=0",
                (kind, target),
            )
            can_manage(conn, owner, actor, pause=operation in ("pause", "both"))
            if operation in ("pause", "both"):
                pause_publishing(conn, owner, detail)
            if operation in ("remove", "both"):
                if kind == "game":
                    for player in conn.execute("SELECT owner FROM players WHERE game=?", (target,)).fetchall():
                        alert(conn, player["owner"], "Game removed by staff", "notice", target, "")
                    conn.execute("DELETE FROM reviews WHERE kind='game' AND target=?", (target,))
                if kind in ("post", "listing", "game"):
                    conn.execute(
                        "UPDATE rooms SET title='Removed post' WHERE kind=? AND target=?",
                        (kind, target),
                    )
                conn.execute(f"DELETE FROM {table} WHERE id=?", (target,))
                record(conn, session["owner"], owner, event, f"#{target} · {detail}")
        return {"ok": True}

    @app.post("/api/admin/publishing")
    def moderate_publishing():
        operation = value("operation", choices=("pause", "lift"))
        detail = reason()
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            actor = staff(conn)
            target = conn.execute(
                "SELECT owner FROM accounts WHERE username=?", (value("username", 24),)
            ).fetchone()
            if not target:
                abort(404)
            owner = target["owner"]
            can_manage(conn, owner, actor, pause=True)
            if operation == "pause":
                pause_publishing(conn, owner, detail)
            else:
                conn.execute("DELETE FROM publishing_pauses WHERE owner=?", (owner,))
                record(conn, session["owner"], owner, "Lift publishing pause", detail)
        return {"ok": True}
