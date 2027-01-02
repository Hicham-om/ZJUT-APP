"""Campus games, matchmaking, marketplace and messaging."""

import io
import re
import time
from datetime import datetime, timedelta

from flask import abort, g, request, send_file, session

import matchmaking
from limits import publishing_status, require_can_publish, reserve_publication
from submissions import claim_submission

SPORTS = [
    "Football",
    "Basketball",
    "Badminton",
    "Table tennis",
    "Volleyball",
    "Chess",
    "Running",
    "Gaming",
]
LEVELS = ["Any level", "Beginner", "Intermediate", "Advanced"]
GOODS = ["Bikes", "Books", "Electronics", "Dorm", "Sports", "Clothing", "Other"]
QUALITY = ["Like new", "Good", "Fair"]


def now():
    return int(time.time())


def initialize(conn, root, demo, zone):
    conn.executescript((root / "campus.sql").read_text())
    if (
        not conn.execute("INSERT OR IGNORE INTO versions VALUES ('campus')").rowcount
        or not demo
    ):
        return
    first = datetime.now(zone).replace(hour=17, minute=0, second=0, microsecond=0)
    if first.timestamp() < now() + 3600:
        first += timedelta(days=1)
    for i, (place, count, capacity) in enumerate(
        [
            ("South football field", 9, 10),
            ("Outdoor court 2", 3, 6),
            ("Sports hall", 2, 4),
            ("Student center", 1, 2),
            ("North court", 5, 8),
            ("Library lounge", 1, 2),
        ]
    ):
        start = int((first + timedelta(days=i // 3, hours=i % 3)).timestamp())
        conn.execute(
            """INSERT INTO games(host,sport,campus,location,start,finish,level,initial,capacity,notes,sample)
          VALUES ('demo',?,?,?,?,?,?,?,?,'',?)""",
            (
                SPORTS[i],
                ["Pingfeng", "Zhaohui", "Pingfeng", "Moganshan"][i % 4],
                place,
                start,
                start + 3600,
                LEVELS[[0, 2, 1, 0, 0, 0][i]],
                count,
                capacity,
                i + 1,
            ),
        )
    for i, (title, cat, price) in enumerate(
        [
            ("City bicycle", 0, 260),
            ("Course textbooks", 1, 38),
            ("Desk lamp", 3, 30),
            ("Keyboard", 2, 65),
            ("Backpack", 4, 55),
            ("Yoga mat", 4, 0),
        ]
    ):
        conn.execute(
            """INSERT INTO listings(seller,title,category,campus,price_fen,condition,description,created,sample)
          VALUES ('demo',?,?,?,?,?,'',?,?)""",
            (
                title,
                GOODS[cat],
                ["Pingfeng", "Zhaohui", "Moganshan"][i % 3],
                price * 100,
                QUALITY[i % 3],
                now() - 3600 * i,
                i + 7,
            ),
        )


def value(key, maxlen=80, choices=None, optional=False):
    s = request.form.get(key, "").strip()
    if len(s) > maxlen or (not s and not optional) or (choices and s not in choices):
        abort(400, "Invalid fields")
    return s


def alert(conn, owner, event, kind, target, label):
    conn.execute(
        "INSERT INTO alerts(owner,event,kind,target,label,created) VALUES(?,?,?,?,?,?)",
        (owner, event, kind, target, label, now()),
    )


def match(conn):
    rows = conn.execute(
        """
       SELECT r.id rid,r.owner,g.id gid,g.sport,a.rowid person,g.start,g.finish FROM requests r JOIN accounts a ON a.owner=r.owner JOIN games g
         ON g.campus=r.campus AND lower(r.sport)=lower(g.sport)
         AND (r.level=g.level OR r.level='Any level' OR g.level='Any level')
         AND r.start<=g.start AND r.finish>=g.finish
       WHERE NOT g.cancelled AND g.start>? AND g.host!=r.owner AND g.sample IS NULL
         AND g.host NOT IN (SELECT owner FROM hidden_authors)
         AND r.owner NOT IN (SELECT owner FROM hidden_authors)
         AND NOT EXISTS(SELECT 1 FROM declined_invites d WHERE d.owner=r.owner AND d.game=g.id)
         AND g.initial+(SELECT count(*) FROM players WHERE game=g.id)<g.capacity
       """,
        (now(),),
    ).fetchall()
    if not rows:
        return
    busy = conn.execute(
        """SELECT a.rowid, g.start, g.finish FROM games g
        JOIN accounts a ON a.owner=g.host WHERE NOT g.cancelled AND g.finish>?
        UNION ALL SELECT a.rowid,g.start,g.finish FROM players p JOIN games g ON g.id=p.game
        JOIN accounts a ON a.owner=p.owner WHERE NOT g.cancelled AND g.finish>?""",
        (now(), now()),
    ).fetchall()
    for r, blocked in zip(rows, matchmaking.conflicts(rows, busy)):
        if blocked:
            continue
        if conn.execute(
            "INSERT OR IGNORE INTO invites VALUES(?,?)", (r["rid"], r["gid"])
        ).rowcount:
            alert(conn, r["owner"], "Match found", "game", r["gid"], r["sport"])


def related_posts(conn, pid):
    p = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
    if p["resolved"]:
        return
    for q in conn.execute(
        """SELECT id,owner,title FROM posts WHERE NOT resolved AND kind!=?
           AND campus=? AND category=? AND owner!=? AND sample IS NULL
           AND owner NOT IN (SELECT owner FROM hidden_authors)
           AND abs(julianday(event_date)-julianday(?))<=7""",
        (p["kind"], p["campus"], p["category"], p["owner"], p["event_date"]),
    ):
        for owner, other in [(p["owner"], q), (q["owner"], p)]:
            if not conn.execute(
                "SELECT 1 FROM alerts WHERE owner=? AND kind='post' AND target=?",
                (owner, other["id"]),
            ).fetchone():
                alert(
                    conn,
                    owner,
                    "Possible item match",
                    "post",
                    other["id"],
                    other["title"],
                )


def register(app, db, upload, campuses, zone):
    def me():
        return session["owner"]

    def rows(query, args=()):
        return [dict(r) for r in db().execute(query, args)]

    def one(query, args=()):
        row = db().execute(query, args).fetchone()
        if not row:
            abort(404, "No longer available")
        return row

    def members(gid):
        return {
            x[0]
            for x in db().execute(
                "SELECT host FROM games WHERE id=? UNION SELECT owner FROM players WHERE game=?",
                (gid, gid),
            )
        }

    def accessible(room):
        if room["kind"] == "team":
            return me() in members(room["target"]) and db().execute(
                """SELECT 1 FROM games WHERE id=?
                   AND host NOT IN (SELECT owner FROM hidden_authors)""",
                (room["target"],),
            ).fetchone() is not None
        return me() in (room["a"], room["b"]) and not db().execute(
            "SELECT 1 FROM hidden_authors WHERE owner IN (?,?)", (room["a"], room["b"])
        ).fetchone()

    def conflict(start, finish):
        if (
            db()
            .execute(
                """SELECT 1 FROM games g LEFT JOIN players p ON p.game=g.id
              WHERE NOT cancelled AND (host=? OR p.owner=?) AND start<? AND finish>?""",
                (me(), me(), finish, start),
            )
            .fetchone()
        ):
            abort(409, "Time conflict")

    def clear_overlapping_requests(start, finish):
        db().execute(
            "DELETE FROM requests WHERE owner=? AND start<? AND finish>?",
            (me(), finish, start),
        )

    @app.get("/api/hub")
    def hub():
        user = None
        mine = session.get("username")
        if mine:
            user = dict(one(
                """SELECT p.name,p.campus,COALESCE(v.status,'unverified') verification,
                          p.owner IN (SELECT owner FROM verified_students) verified
                   FROM profiles p JOIN accounts a ON a.owner=p.owner
                   LEFT JOIN student_verifications v ON v.owner=a.owner AND v.student=a.username
                   WHERE p.owner=?""",
                (me(),),
            ))
            user["student"] = mine
            user["role"] = g.role
            pause = publishing_status(db(), me())
            user["publishing_pause"] = dict(pause) if pause else None
        games = rows(
            """SELECT g.id,sport,g.campus,location,start,finish,level,capacity,notes,sample,cancelled,
             host=? mine,name, host IN (SELECT owner FROM verified_students) verified,
             initial+(SELECT count(*) FROM players WHERE game=g.id) AS occupied,
             EXISTS(SELECT 1 FROM players WHERE game=g.id AND owner=?) joined,
             EXISTS(SELECT 1 FROM invites i JOIN requests r ON r.id=i.request WHERE i.game=g.id AND r.owner=?) matched
             FROM games g LEFT JOIN profiles ON host=profiles.owner
             WHERE host NOT IN (SELECT owner FROM hidden_authors)
               AND (sample IS NOT NULL OR ?) AND ((start>? AND NOT cancelled) OR host=? OR joined OR sample IS NOT NULL
                     OR EXISTS(SELECT 1 FROM alerts a WHERE a.owner=? AND a.kind='game' AND a.target=g.id))
             ORDER BY sample IS NOT NULL, start""",
            (me(), me(), me(), bool(mine), now(), me(), me()),
        )
        # Keep explicitly fictional examples useful after the initial installation.
        for game in games:
            if game["sample"] and game["start"] <= now():
                days = (now() - game["start"]) // 86400 + 1
                for key in ("start", "finish"):
                    game[key] += days * 86400
        games.sort(key=lambda x: (bool(x["sample"]), x["start"]))
        listings = rows(
            """SELECT l.id,title,category,l.campus,price_fen,condition,description,created,
               sample,sold,photo IS NOT NULL has_photo,seller=? mine,name,
               seller IN (SELECT owner FROM verified_students) verified,
               EXISTS(SELECT 1 FROM stars WHERE listing=l.id AND owner=?) saved
               FROM listings l LEFT JOIN profiles ON seller=profiles.owner
               WHERE seller NOT IN (SELECT owner FROM hidden_authors)
                 AND (sample IS NOT NULL OR ?) AND (NOT sold OR seller=? OR saved)
               ORDER BY created DESC,l.id DESC""",
            (me(), me(), bool(mine), me()),
        )
        rooms = []
        if user:
            for r in rows(
                """SELECT t.id,t.a,t.b,t.target,t.kind,p.name,
                   p.owner IN (SELECT owner FROM verified_students) verified,
                   coalesce(l.title,f.title,t.title) title,
                   l.price_fen, l.sold, f.kind AS report_kind, f.resolved,
                   t.a=? AS initiator,
                   (SELECT body FROM messages WHERE room=t.id
                    AND author NOT IN (SELECT owner FROM hidden_authors) ORDER BY id DESC LIMIT 1) preview,
                   (SELECT max(id) FROM messages WHERE room=t.id
                    AND author NOT IN (SELECT owner FROM hidden_authors)) latest,
                   EXISTS(SELECT 1 FROM messages WHERE room=t.id AND author!=?
                     AND author NOT IN (SELECT owner FROM hidden_authors) AND id>
                     coalesce((SELECT last_id FROM reads WHERE room=t.id AND owner=?),0)) unread
                   FROM rooms t LEFT JOIN profiles p ON p.owner=CASE WHEN t.a=? THEN t.b ELSE t.a END
                   LEFT JOIN listings l ON t.kind='listing' AND l.id=t.target
                   LEFT JOIN posts f ON t.kind='post' AND f.id=t.target
                   WHERE t.a=? OR (t.b=? AND (t.kind='social' OR EXISTS (SELECT 1 FROM messages WHERE room=t.id)))
                         OR t.kind='team' ORDER BY latest DESC""",
                (me(),) * 6,
            ):
                if accessible(r):
                    rooms.append({k: v for k, v in r.items() if k not in ("a", "b")})
        return {
            "user": user,
            "visibility_revision": db().execute(
                """SELECT COALESCE(MAX(id),0) FROM admin_events
                   WHERE action IN ('Ban','Unban','Remove Lost & Found post','Remove marketplace listing',
                                    'Remove game','Remove social post')"""
            ).fetchone()[0],
            "games": games,
            "listings": listings,
            "rooms": rooms,
            "requests": rows(
                "SELECT id,sport,campus,start,finish,level FROM requests WHERE owner=? AND finish>?",
                (me(), now()),
            ),
            "alerts": rows(
                """SELECT a.id,event,kind,target,label,created,seen FROM alerts a
                   WHERE a.owner=?
                     AND (a.kind!='flag' OR EXISTS (
                       SELECT 1 FROM access_control WHERE owner=a.owner AND role IN ('Founder','Admin')))
                     AND NOT EXISTS (SELECT 1 FROM games g JOIN hidden_authors h ON h.owner=g.host
                                     WHERE a.kind='game' AND g.id=a.target)
                     AND NOT EXISTS (SELECT 1 FROM posts p JOIN hidden_authors h ON h.owner=p.owner
                                     WHERE a.kind='post' AND p.id=a.target)
                     AND (a.event!='Match found' OR EXISTS (
                       SELECT 1 FROM invites i JOIN requests r ON r.id=i.request
                       JOIN games g ON g.id=i.game
                       WHERE i.game=a.target AND r.owner=a.owner
                         AND NOT g.cancelled AND g.start>?
                         AND g.initial+(SELECT count(*) FROM players WHERE game=g.id)<g.capacity
                   ))
                   ORDER BY a.id DESC LIMIT 100""",
                (me(), now()),
            ),
        }

    @app.post("/api/profile")
    def profile():
        with db():
            db().execute(
                "UPDATE profiles SET name=?,campus=? WHERE owner=?",
                (value("name", 40), value("campus", choices=campuses), me()),
            )
        return {"ok": True}

    @app.post("/api/seen")
    def seen():
        with db():
            db().execute(
                "UPDATE alerts SET seen=1 WHERE owner=? AND id<=?",
                (me(), value("last")),
            )
        return {"ok": True}

    @app.post("/api/schedule/<mode>")
    def schedule(mode):
        if mode not in ("game", "solo"):
            abort(404)
        sport, campus, level = (
            value("sport", 40),
            value("campus", choices=campuses),
            value("level", choices=LEVELS),
        )
        try:
            start, finish = [
                int(
                    datetime.strptime(value("date") + " " + value(k), "%Y-%m-%d %H:%M")
                    .replace(tzinfo=zone)
                    .timestamp()
                )
                for k in ["start", "finish"]
            ]
            if (
                finish <= start
                or finish <= now()
                or (mode == "game" and start <= now())
            ):
                abort(400, "Invalid time")
            if mode == "game":
                initial, capacity = int(value("initial")), int(value("capacity"))
                if not 1 <= initial < capacity <= 100:
                    abort(400, "Invalid capacity")
        except (ValueError, OverflowError):
            abort(400, "Invalid fields")
        with db():
            db().execute("BEGIN IMMEDIATE")
            conflict(start, finish)
            fields = (me(), sport, campus, start, finish, level)
            if mode == "game":
                reserve_publication(db(), me())
                gid = (
                    db()
                    .execute(
                        """INSERT INTO games(host,sport,campus,start,finish,level,location,initial,capacity,notes)
                  VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        fields
                        + (
                            value("location"),
                            initial,
                            capacity,
                            value("notes", 500, optional=True),
                        ),
                    )
                    .lastrowid
                )
                db().execute(
                    "INSERT INTO rooms(kind,target,title,a,b) VALUES('team',?,?,'','')",
                    (gid, sport),
                )
                clear_overlapping_requests(start, finish)
            else:
                if (
                    db()
                    .execute(
                        """SELECT 1 FROM requests WHERE owner=? AND sport=? AND campus=?
                       AND start=? AND finish=? AND level=?""",
                        fields,
                    )
                    .fetchone()
                ):
                    abort(409, "Already posted")
                reserve_publication(db(), me(), public=False)
                gid = (
                    db()
                    .execute(
                        "INSERT INTO requests(owner,sport,campus,start,finish,level) VALUES(?,?,?,?,?,?)",
                        fields,
                    )
                    .lastrowid
                )
            match(db())
        return {"id": gid}

    @app.post("/api/requests/<int:rid>/stop")
    def stop(rid):
        with db():
            db().execute("DELETE FROM requests WHERE owner=? AND id=?", (me(), rid))
        return {"ok": True}

    @app.post("/api/games/<int:gid>/<action>")
    def game_action(gid, action):
        with db():
            db().execute("BEGIN IMMEDIATE")
            game = one(
                """SELECT * FROM games WHERE id=? AND sample IS NULL AND NOT cancelled
                   AND host NOT IN (SELECT owner FROM hidden_authors)""",
                (gid,),
            )
            team = members(gid)
            host = game["host"]
            if action == "cancel" and me() == host:
                db().execute("UPDATE games SET cancelled=1 WHERE id=?", (gid,))
                for u in team - {host}:
                    alert(db(), u, "Game cancelled", "game", gid, game["sport"])
            elif action == "leave" and me() != host and me() in team:
                db().execute(
                    "DELETE FROM players WHERE game=? AND owner=?", (gid, me())
                )
                alert(db(), host, "Player left", "game", gid, game["sport"])
            elif action == "decline" and me() not in team:
                if not db().execute(
                    """DELETE FROM invites WHERE game=? AND request IN
                       (SELECT id FROM requests WHERE owner=?)""",
                    (gid, me()),
                ).rowcount:
                    abort(409, "No longer available")
                db().execute("INSERT OR IGNORE INTO declined_invites VALUES (?,?)", (me(), gid))
            elif action == "join" and me() not in team:
                filled = game["initial"] + len(team) - 1
                if filled >= game["capacity"] or game["start"] <= now():
                    abort(409, "No longer available")
                conflict(game["start"], game["finish"])
                db().execute("INSERT INTO players VALUES (?,?)", (gid, me()))
                clear_overlapping_requests(game["start"], game["finish"])
                alert(db(), host, "Player joined", "game", gid, game["sport"])
                if filled + 1 == game["capacity"]:
                    for u in team | {me()}:
                        alert(db(), u, "Team complete", "game", gid, game["sport"])
            else:
                abort(403, "Not allowed")
            match(db())
        return {"ok": True}

    @app.get("/api/listings/<int:lid>/photo")
    def listing_photo(lid):
        pic = one(
            """SELECT photo FROM listings WHERE id=? AND photo IS NOT NULL
               AND seller NOT IN (SELECT owner FROM hidden_authors)""", (lid,)
        )[0]
        return send_file(io.BytesIO(pic), mimetype="image/webp")

    @app.post("/api/listings")
    @app.post("/api/listings/<int:lid>")
    def listing(lid=None):
        raw = value("price", 12)
        if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", raw):
            abort(400, "Invalid price")
        yuan, _, fen = raw.partition(".")
        fields = (
            value("title", 70),
            value("category", choices=GOODS),
            value("campus", choices=campuses),
            int(yuan) * 100 + int(fen.ljust(2, "0")),
            value("condition", choices=QUALITY),
            value("description", 1000),
            upload(),
        )
        with db():
            if lid:
                db().execute("BEGIN IMMEDIATE")
                require_can_publish(db(), me())
                if (
                    not db()
                    .execute(
                        """UPDATE listings SET title=?,category=?,campus=?,price_fen=?,condition=?,
                       description=?,photo=coalesce(?,photo) WHERE id=? AND seller=?""",
                        fields + (lid, me()),
                    )
                    .rowcount
                ):
                    abort(403, "Not allowed")
            else:
                db().execute("BEGIN IMMEDIATE")
                claim_submission(db(), me())
                reserve_publication(db(), me())
                lid = (
                    db()
                    .execute(
                        """INSERT INTO listings(title,category,campus,price_fen,condition,description,photo,seller,created)
                     VALUES(?,?,?,?,?,?,?,?,?)""",
                        fields + (me(), now()),
                    )
                    .lastrowid
                )
        return {"id": lid}

    @app.post("/api/listings/<int:lid>/<action>")
    def sale_action(lid, action):
        with db():
            x = one(
                "SELECT seller FROM listings WHERE id=? AND seller NOT IN (SELECT owner FROM hidden_authors)",
                (lid,),
            )
            if action == "save":
                db().execute("INSERT OR IGNORE INTO stars VALUES(?,?)", (me(), lid))
            elif action == "unsave":
                db().execute(
                    "DELETE FROM stars WHERE owner=? AND listing=?", (me(), lid)
                )
            elif x["seller"] != me():
                abort(403, "Not allowed")
            elif action == "delete":
                db().execute("DELETE FROM listings WHERE id=?", (lid,))
            elif action in ("sold", "reopen"):
                db().execute(
                    "UPDATE listings SET sold=? WHERE id=?", (action == "sold", lid)
                )
            else:
                abort(404)
        return {"ok": True}

    @app.post("/api/contact/<kind>/<int:target>")
    def contact(kind, target):
        sql = {
            "game": "SELECT host,sport FROM games WHERE id=? AND NOT cancelled",
            "listing": "SELECT seller,title FROM listings WHERE id=? AND NOT sold",
            "post": "SELECT owner,title FROM posts WHERE id=? AND NOT resolved",
        }
        if kind not in sql:
            abort(404)
        with db():
            db().execute("BEGIN IMMEDIATE")
            other, title = one(sql[kind], (target,))
            if other in (me(), "demo") or db().execute(
                "SELECT 1 FROM hidden_authors WHERE owner=?", (other,)
            ).fetchone():
                abort(403, "Not allowed")
            one("SELECT 1 FROM profiles WHERE owner=?", (other,))
            args = (kind, target, me(), other)
            db().execute(
                "INSERT OR IGNORE INTO rooms(kind,target,a,b,title) VALUES(?,?,?,?,?)",
                args + (title,),
            )
            rid = one(
                "SELECT id FROM rooms WHERE kind=? AND target=? AND a=? AND b=?", args
            )[0]
        return {"id": rid}

    @app.route("/api/rooms/<int:rid>", methods=["GET", "POST"])
    def conversation(rid):
        with db():
            db().execute("BEGIN IMMEDIATE" if request.method == "POST" else "BEGIN")
            room = one("SELECT * FROM rooms WHERE id=?", (rid,))
            if not accessible(room):
                abort(403, "Not allowed")
            if request.method == "POST":
                if "body" in request.form:
                    claim_submission(db(), me())
                    db().execute(
                        "INSERT INTO messages(room,author,body,created) VALUES(?,?,?,?)",
                        (rid, me(), value("body", 1500), now()),
                    )
                if "seen" in request.form:
                    seen = request.form.get("seen", type=int)
                    if (
                        not seen
                        or not db()
                        .execute(
                            "SELECT 1 FROM messages WHERE id=? AND room=?", (seen, rid)
                        )
                        .fetchone()
                    ):
                        abort(400, "Invalid fields")
                    db().execute(
                        """INSERT INTO reads VALUES(?,?,?) ON CONFLICT(room,owner)
                                 DO UPDATE SET last_id=max(last_id,excluded.last_id)""",
                        (rid, me(), seen),
                    )
            history = rows(
                """SELECT m.id,author=? mine,name,body,created,
                          author IN (SELECT owner FROM verified_students) verified
                   FROM messages m JOIN profiles ON owner=author WHERE room=?
                     AND author NOT IN (SELECT owner FROM hidden_authors) ORDER BY m.id""",
                (me(), rid),
            )
        return {"messages": history}
