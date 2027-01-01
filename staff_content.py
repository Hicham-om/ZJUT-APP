"""Staff content removal and time-limited publishing restrictions."""

import time

from flask import abort, request, session

from campus import alert, value
from moderation import access, active, record


CONTENT = {
    "post": ("posts", "owner", "Remove Lost & Found post"),
    "game": ("games", "host", "Remove game"),
    "listing": ("listings", "seller", "Remove marketplace listing"),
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
