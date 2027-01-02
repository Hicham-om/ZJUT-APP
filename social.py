"""Student-only social profiles, feed, follows and direct chat."""

import io
import re
import sqlite3
import time

from flask import abort, request, send_file, session

from campus import value
from limits import require_can_publish, reserve_publication
from submissions import claim_submission


HANDLE = re.compile(r"[a-z0-9_]{3,24}")
PAGE_SIZE = 20


def register(app, db, upload):
    def me():
        return session["owner"]

    def person(where, key):
        return db().execute(
            """SELECT s.*, p.name, a.username student,
                      s.owner IN (SELECT owner FROM verified_students) verified,
                      EXISTS(SELECT 1 FROM social_follows WHERE follower=? AND followed=s.owner) followed,
                      (SELECT COUNT(*) FROM social_follows WHERE followed=s.owner
                         AND follower NOT IN (SELECT owner FROM hidden_authors)) followers,
                      (SELECT COUNT(*) FROM social_follows WHERE follower=s.owner
                         AND followed NOT IN (SELECT owner FROM hidden_authors)) following
               FROM social_profiles s JOIN profiles p USING(owner) JOIN accounts a USING(owner)
               WHERE """ + where + " AND s.owner NOT IN (SELECT owner FROM hidden_authors)",
            (me(), key),
        ).fetchone()

    def profile_json(row):
        data = dict(row)
        own = data.pop("owner") == me()
        student = data.pop("student")
        sharing = data.pop("share_student_id")
        if own or sharing:
            data["student_id"] = student
        if own:
            data["share_student_id"] = bool(sharing)
        data["mine"] = own
        data["demo"] = row["owner"].startswith("example:")
        return data

    def require_profile():
        if not db().execute(
            """SELECT 1 FROM social_profiles WHERE owner=?
               AND owner NOT IN (SELECT owner FROM hidden_authors)""",
            (me(),),
        ).fetchone():
            abort(403, "Create a social account first")

    def find_handle(handle):
        row = person("s.username=?", handle)
        if not row:
            abort(404)
        return row

    def post_target(post_id):
        post = db().execute(
            """SELECT * FROM social_posts
               WHERE id=? AND owner NOT IN (SELECT owner FROM hidden_authors)""",
            (post_id,),
        ).fetchone()
        if not post:
            abort(404)
        return post

    def enabled():
        option = request.form.get("enabled")
        if option not in ("0", "1"):
            abort(400, "Invalid fields")
        return option == "1"

    @app.route("/api/social/profile", methods=["GET", "POST"])
    def social_profile():
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            if not HANDLE.fullmatch(username):
                abort(400, "Use 3–24 letters, digits or underscores")
            conn = db()
            try:
                with conn:
                    conn.execute("BEGIN IMMEDIATE")
                    if person("s.owner=?", me()):
                        abort(409, "You already have a social account")
                    conn.execute("INSERT INTO social_profiles(owner,username) VALUES (?,?)", (me(), username))
            except sqlite3.IntegrityError:
                abort(409, "Username is already taken")
        account = person("s.owner=?", me())
        return {"profile": profile_json(account) if account else None}

    @app.post("/api/social/privacy")
    def social_privacy():
        with db() as conn:
            require_profile()
            conn.execute(
                "UPDATE social_profiles SET share_student_id=? WHERE owner=?",
                (int(enabled()), me()),
            )
        return {"profile": profile_json(person("s.owner=?", me()))}

    @app.get("/api/social/users")
    def social_search():
        require_profile()
        query = request.args.get("q", "")[:24].strip().lower().lstrip("@")
        if not query:
            return {"users": []}
        rows = db().execute(
            """SELECT s.username,p.name, s.owner= ? mine,
                      s.owner IN (SELECT owner FROM verified_students) verified
               FROM social_profiles s JOIN profiles p USING(owner)
               WHERE instr(s.username,?)>0 AND s.owner NOT IN (SELECT owner FROM hidden_authors)
               ORDER BY s.username=? COLLATE NOCASE DESC,s.username LIMIT 20""",
            (me(), query, query),
        )
        return {"users": [dict(row) for row in rows]}

    @app.get("/api/social/users/<handle>")
    def social_person(handle):
        require_profile()
        return {"profile": profile_json(find_handle(handle))}

    @app.post("/api/social/users/<handle>/follow")
    def social_follow(handle):
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_profile()
            target = find_handle(handle)
            if target["owner"] == me():
                abort(403)
            pair = (me(), target["owner"])
            if enabled():
                conn.execute("INSERT OR IGNORE INTO social_follows VALUES (?,?)", pair)
            else:
                conn.execute("DELETE FROM social_follows WHERE follower=? AND followed=?", pair)
        return {"profile": profile_json(find_handle(handle))}

    @app.post("/api/social/users/<handle>/message")
    def social_message(handle):
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_profile()
            recipient = find_handle(handle)["owner"]
            if recipient == me() or recipient.startswith("example:"):
                abort(403)
            first, second = sorted((me(), recipient))
            conn.execute(
                "INSERT OR IGNORE INTO rooms(kind,target,title,a,b) VALUES('social',0,'Direct message',?,?)",
                (first, second),
            )
            room = conn.execute(
                "SELECT id FROM rooms WHERE kind='social' AND target=0 AND a=? AND b=?",
                (first, second),
            ).fetchone()
        return {"id": room["id"]}

    @app.get("/api/social/feed")
    def social_feed():
        require_profile()
        scope = request.args.get("scope", "all")
        before = request.args.get("before", 2**63 - 1, type=int)
        params = {"viewer": me(), "before": min(max(0, before), 2**63 - 1), "limit": PAGE_SIZE + 1}
        where = ""
        if scope == "following":
            where = """AND (sp.owner=:viewer OR EXISTS(
                         SELECT 1 FROM social_follows WHERE follower=:viewer AND followed=sp.owner))"""
        elif scope == "profile":
            params["author"] = find_handle(request.args.get("username", ""))["owner"]
            where = "AND sp.owner=:author"
        elif scope != "all":
            abort(400, "Invalid fields")
        rows = db().execute(
            """SELECT sp.id,sp.body,sp.created,sp.demo,s.username,p.name,sp.photo IS NOT NULL has_photo,
                      sp.owner=:viewer mine, sp.owner IN (SELECT owner FROM verified_students) verified,
                      EXISTS(SELECT 1 FROM social_likes WHERE post=sp.id AND owner=:viewer) liked,
                      (SELECT COUNT(*) FROM social_likes WHERE post=sp.id
                         AND owner NOT IN (SELECT owner FROM hidden_authors)) likes,
                      (SELECT COUNT(*) FROM social_comments WHERE post=sp.id
                         AND owner NOT IN (SELECT owner FROM hidden_authors)) comments
               FROM social_posts sp JOIN social_profiles s USING(owner) JOIN profiles p USING(owner)
               WHERE sp.id<:before AND sp.owner NOT IN (SELECT owner FROM hidden_authors) """
            + where + " ORDER BY sp.id DESC LIMIT :limit",
            params,
        ).fetchall()
        return {
            "posts": [dict(row) for row in rows[:PAGE_SIZE]],
            "next": rows[PAGE_SIZE - 1]["id"] if len(rows) > PAGE_SIZE else None,
        }

    @app.post("/api/social/posts")
    def social_publish():
        body = value("body", 600, optional=True)
        photo = upload()
        if not body and not photo:
            abort(400, "Add text or a photo")
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_profile()
            claim_submission(conn, me())
            reserve_publication(conn, me())
            conn.execute(
                "INSERT INTO social_posts(owner,body,photo,created) VALUES (?,?,?,?)",
                (me(), body, photo, int(time.time())),
            )
        return {"ok": True}, 201

    @app.get("/api/social/posts/<int:post_id>/photo")
    def social_photo(post_id):
        require_profile()
        photo = post_target(post_id)["photo"]
        if not photo:
            abort(404)
        return send_file(io.BytesIO(photo), mimetype="image/webp")

    @app.post("/api/social/posts/<int:post_id>/delete")
    def social_delete(post_id):
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_profile()
            if post_target(post_id)["owner"] != me():
                abort(403)
            conn.execute("DELETE FROM social_posts WHERE id=?", (post_id,))
        return {"ok": True}

    @app.post("/api/social/posts/<int:post_id>/like")
    def social_like(post_id):
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            require_profile()
            post_target(post_id)
            if enabled():
                conn.execute("INSERT OR IGNORE INTO social_likes VALUES (?,?)", (post_id, me()))
            else:
                conn.execute("DELETE FROM social_likes WHERE post=? AND owner=?", (post_id, me()))
            count = conn.execute(
                "SELECT COUNT(*) FROM social_likes WHERE post=? AND owner NOT IN (SELECT owner FROM hidden_authors)",
                (post_id,),
            ).fetchone()[0]
        return {"likes": count}

    @app.route("/api/social/posts/<int:post_id>/comments", methods=["GET", "POST"])
    def social_comments(post_id):
        with db() as conn:
            writing = request.method == "POST"
            conn.execute("BEGIN IMMEDIATE" if writing else "BEGIN")
            require_profile()
            post_target(post_id)
            if writing:
                require_can_publish(conn, me())
                claim_submission(conn, me())
                conn.execute(
                    "INSERT INTO social_comments(post,owner,body,created) VALUES (?,?,?,?)",
                    (post_id, me(), value("body", 400), int(time.time())),
                )
            count = conn.execute(
                "SELECT COUNT(*) FROM social_comments WHERE post=? AND owner NOT IN (SELECT owner FROM hidden_authors)",
                (post_id,),
            ).fetchone()[0]
            rows = conn.execute(
                """SELECT c.id,c.body,c.created,s.username,p.name,
                          c.owner IN (SELECT owner FROM verified_students) verified
                   FROM social_comments c JOIN social_profiles s USING(owner) JOIN profiles p USING(owner)
                   WHERE c.post=? AND c.owner NOT IN (SELECT owner FROM hidden_authors)
                   ORDER BY c.id DESC LIMIT 40""",
                (post_id,),
            ).fetchall()
        return {"comments": [dict(row) for row in reversed(rows)], "count": count}
