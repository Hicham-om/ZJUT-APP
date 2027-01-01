"""Participant reviews for game hosts and marketplace sellers."""

import time

from flask import abort, request, session
from limits import require_can_publish


def review_subject(conn, kind, target, viewer):
    if kind == "game":
        subject = conn.execute(
            """SELECT g.host recipient,p.name,g.finish,g.cancelled,
               EXISTS(SELECT 1 FROM players WHERE game=g.id AND owner=?) joined
               FROM games g JOIN profiles p ON p.owner=g.host
               WHERE g.id=? AND g.sample IS NULL
                 AND g.host NOT IN (SELECT owner FROM hidden_authors)""",
            (viewer, target),
        ).fetchone()
        if not subject:
            abort(404)
        eligible = subject["joined"] and not subject["cancelled"] and subject["finish"] <= time.time()
    elif kind == "listing":
        subject = conn.execute(
            """SELECT l.seller recipient,p.name,l.sold,
               EXISTS(SELECT 1 FROM stars WHERE listing=l.id AND owner=?) saved,
               EXISTS(SELECT 1 FROM rooms r WHERE r.kind='listing' AND r.target=l.id
                      AND r.a=? AND r.b=l.seller) contacted,
               EXISTS(SELECT 1 FROM rooms r WHERE r.kind='listing' AND r.target=l.id
                      AND r.a=? AND r.b=l.seller
                      AND EXISTS(SELECT 1 FROM messages WHERE room=r.id AND author=r.a)
                      AND EXISTS(SELECT 1 FROM messages WHERE room=r.id AND author=r.b)) exchanged
               FROM listings l JOIN profiles p ON p.owner=l.seller
               WHERE l.id=? AND l.sample IS NULL
                 AND l.seller NOT IN (SELECT owner FROM hidden_authors)""",
            (viewer, viewer, viewer, target),
        ).fetchone()
        if not subject or (
            subject["sold"] and subject["recipient"] != viewer
            and not (subject["saved"] or subject["contacted"])
        ):
            abort(404)
        eligible = subject["sold"] and subject["exchanged"]
    else:
        abort(404)
    return subject, bool(eligible and subject["recipient"] != viewer)


def register(app, db):
    @app.route("/api/reviews/<kind>/<int:target>", methods=["GET", "POST"])
    def reviews(kind, target):
        viewer = session["owner"]
        conn = db()
        with conn:
            conn.execute("BEGIN IMMEDIATE" if request.method == "POST" else "BEGIN")
            subject, eligible = review_subject(conn, kind, target, viewer)
            recipient = subject["recipient"]
            if request.method == "POST":
                if not eligible:
                    abort(403)
                require_can_publish(conn, viewer)
                rating = request.form.get("rating", "")
                comment = request.form.get("comment", "").strip()
                if rating not in ("1", "2", "3", "4", "5") or len(comment) > 500:
                    abort(400, "Invalid fields")
                conn.execute(
                    """INSERT INTO reviews(kind,target,reviewer,recipient,rating,comment,updated)
                       VALUES (?,?,?,?,?,?,?)
                       ON CONFLICT(kind,target,reviewer) DO UPDATE SET
                         rating=excluded.rating,comment=excluded.comment,
                         updated=excluded.updated""",
                    (kind, target, viewer, recipient, int(rating), comment, int(time.time())),
                )
            summary = conn.execute(
                """SELECT COUNT(*) count, AVG(rating) average FROM reviews
                   WHERE recipient=? AND kind=?
                     AND reviewer NOT IN (SELECT owner FROM hidden_authors)""",
                (recipient, kind),
            ).fetchone()
            entries = conn.execute(
                """SELECT r.rating,r.comment,r.updated,r.demo,p.name,
                          r.reviewer IN (SELECT owner FROM verified_students) verified FROM reviews r
                   JOIN profiles p ON p.owner=r.reviewer WHERE r.recipient=? AND r.kind=?
                     AND r.reviewer NOT IN (SELECT owner FROM hidden_authors)
                   ORDER BY r.updated DESC,r.rowid DESC LIMIT 25""",
                (recipient, kind),
            ).fetchall()
            own = conn.execute(
                "SELECT rating,comment FROM reviews WHERE kind=? AND target=? AND reviewer=?",
                (kind, target, viewer),
            ).fetchone()
        return {
            **dict(summary),
            "name": subject["name"],
            "self": viewer == recipient,
            "eligible": eligible,
            "entries": [dict(entry) for entry in entries],
            "own": dict(own) if own else None,
        }
