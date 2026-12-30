"""Local, account-scoped access control for the desktop demonstration."""

import hashlib
import hmac
import json
import re
import time
from pathlib import Path

from flask import abort, g, request, session
from werkzeug.security import check_password_hash, generate_password_hash


def reserved(config, username):
    return bool(config) and hmac.compare_digest(
        hashlib.sha256((config["salt"] + "|" + username.lower()).encode()).hexdigest(),
        config["id"],
    )


def founder_login(conn, config, username, password, owner, row):
    # A local password change overrides the portable verifier on this installation.
    if row and access(conn, row["owner"])["role"] == "Founder":
        return row
    if not check_password_hash(config["verifier"], password):
        abort(401)
    if row and not check_password_hash(row["password_hash"], password):
        abort(403)
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if not vacant(conn):
            abort(403)
        if row:
            owner = row["owner"]
        else:
            conn.execute(
                "INSERT INTO accounts VALUES(?,?,?)",
                (owner, username, generate_password_hash(password)),
            )
            conn.execute(
                "INSERT INTO profiles VALUES(?,?,?)",
                (owner, config["name"], config["campus"]),
            )
        conn.execute(
            """INSERT INTO access_control(owner,role,epoch) VALUES(?,'Founder',1)
            ON CONFLICT(owner) DO UPDATE SET role='Founder',epoch=epoch+1,banned=0""",
            (owner,),
        )
        record(conn, owner, owner, "Activate founder")
    return conn.execute("SELECT * FROM accounts WHERE owner=?", (owner,)).fetchone()


def access(conn, owner):
    return conn.execute(
        """SELECT username, COALESCE(role,'Student') role,
      COALESCE(epoch,0) epoch,COALESCE(banned,0) banned FROM accounts
      LEFT JOIN access_control USING(owner) WHERE owner=?""",
        (owner,),
    ).fetchone()


def active(conn):
    row = access(conn, session.get("owner"))
    return (
        row
        if row and not row["banned"] and row["epoch"] == session.get("epoch", 0)
        else None
    )


def vacant(conn):
    return not conn.execute(
        "SELECT 1 FROM access_control WHERE role='Founder'"
    ).fetchone()


def record(conn, actor, target, action, reason=""):
    conn.execute(
        "INSERT INTO admin_events(actor,target,action,reason,created) VALUES(?,?,?,?,?)",
        (actor, target, action, reason, int(time.time())),
    )


def register(app, db):
    bundle = Path(__file__).with_name("founder.json")
    app.config["FOUNDER"] = (
        json.loads(bundle.read_text(encoding="utf-8")) if bundle.exists() else None
    )

    @app.post("/api/password")
    def change_password():
        old = request.form.get("current", "")
        new = request.form.get("new", "")
        if not 8 <= len(new) <= 128 or new == old:
            abort(400, "Choose a different password")
        owner = session["owner"]
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            stored = conn.execute(
                "SELECT password_hash FROM accounts WHERE owner=?", (owner,)
            ).fetchone()
            if not active(conn) or not check_password_hash(stored[0], old):
                abort(403)
            conn.execute(
                "UPDATE accounts SET password_hash=? WHERE owner=?",
                (generate_password_hash(new), owner),
            )
            conn.execute(
                """INSERT INTO access_control(owner,epoch) VALUES(?,1)
              ON CONFLICT(owner) DO UPDATE SET epoch=epoch+1""",
                (owner,),
            )
            epoch = access(conn, owner)["epoch"]
        session["epoch"] = epoch
        return {"ok": True}

    @app.post("/api/support")
    def support():
        student = request.form.get("student", "").strip()
        contact = request.form.get("contact", "").strip()
        detail = request.form.get("detail", "").strip()
        if (
            not re.fullmatch("[a-zA-Z0-9]{4,24}", student)
            or not 1 <= len(contact) <= 100
            or not 1 <= len(detail) <= 400
        ):
            abort(400, "Invalid fields")
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """INSERT INTO support(student,contact,detail,created,target)
                VALUES (?,?,?,?, (SELECT owner FROM accounts WHERE username=?))""",
                (student, contact, detail, int(time.time()), student),
            )
        return {"ok": True}

    @app.post("/api/admin/support")
    def resolve():
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            actor = active(conn)
            if not actor or actor["role"] not in ("Founder", "Admin"):
                abort(403)
            ticket = conn.execute(
                "SELECT * FROM support WHERE id=? AND closed=0",
                (request.form.get("ticket"),),
            ).fetchone()
            if not ticket:
                abort(404)
            owner = ticket["target"]
            op = request.form.get("action")
            if op == "Close request":
                record(
                    conn,
                    session["owner"],
                    owner or session["owner"],
                    op,
                    "#" + str(ticket["id"]),
                )
            else:
                target = access(conn, owner)
                if (
                    not target
                    or target["role"] != "Student"
                    or target["username"].lower() != ticket["student"].lower()
                ):
                    abort(403)
                if op == "Contact holder":
                    args = (ticket["id"], session["owner"], owner)
                    conn.execute(
                        "INSERT OR IGNORE INTO rooms(kind,title,target,a,b) VALUES('support','Contact support',?,?,?)",
                        args,
                    )
                    return {
                        "id": conn.execute(
                            "SELECT id FROM rooms WHERE kind='support' AND target=? AND a=? AND b=?",
                            args,
                        ).fetchone()[0]
                    }
                new = request.form.get("new", "").strip()
                if (
                    op != "Correct ID"
                    or request.form.get("verified") != "yes"
                    or not re.fullmatch("[a-zA-Z0-9]{4,24}", new)
                ):
                    abort(400, "Invalid fields")
                if (
                    reserved(app.config["FOUNDER"], new)
                    or conn.execute(
                        "SELECT 1 FROM accounts WHERE username=?", (new,)
                    ).fetchone()
                ):
                    abort(409, "ID in use")
                conn.execute(
                    "UPDATE accounts SET username=? WHERE owner=?", (new, owner)
                )
                conn.execute(
                    """INSERT INTO access_control(owner,epoch) VALUES(?,1)
                  ON CONFLICT(owner) DO UPDATE SET epoch=epoch+1""",
                    (owner,),
                )
                record(
                    conn,
                    session["owner"],
                    owner,
                    op,
                    f"#{ticket['id']} · {ticket['student']} → {new}",
                )
            conn.execute(
                "UPDATE support SET closed=1,contact='',detail='' WHERE id=?",
                (ticket["id"],),
            )
        return {"ok": True}

    @app.get("/api/admin")
    def dashboard():
        if g.role not in ("Admin", "Founder"):
            abort(403)
        users = db().execute("""SELECT username,name,campus,COALESCE(role,'Student') role,COALESCE(banned,0) banned
            FROM accounts JOIN profiles USING(owner) LEFT JOIN access_control USING(owner)
            ORDER BY role='Founder' DESC,role='Admin' DESC,name COLLATE NOCASE""")
        history = db().execute("""SELECT a.username actor,b.username target,action,reason,created
            FROM admin_events e JOIN accounts a ON a.owner=e.actor JOIN accounts b ON b.owner=e.target
            ORDER BY e.id DESC LIMIT 40""")
        return {
            "users": [dict(r) for r in users],
            "history": [dict(r) for r in history],
            "tickets": [
                dict(r)
                for r in db().execute("""SELECT s.id,student,contact,detail,created,p.name holder FROM support s
              LEFT JOIN accounts a ON a.owner=s.target AND a.username=s.student
              LEFT JOIN access_control c ON c.owner=a.owner
              LEFT JOIN profiles p ON p.owner=a.owner AND COALESCE(c.role,'Student')='Student'
              WHERE closed=0 ORDER BY s.id""")
            ],
        }

    @app.post("/api/admin/action")
    def moderate():
        action = request.form.get("action")
        reason = request.form.get("reason", "").strip()
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            actor = active(conn)
            if not actor or actor["role"] not in ("Founder", "Admin"):
                abort(403)
            row = conn.execute(
                "SELECT owner FROM accounts WHERE username=?",
                (request.form.get("username"),),
            ).fetchone()
            if not row:
                abort(404)
            owner = row[0]
            target = access(conn, owner)
            if owner == session["owner"] or target["role"] == "Founder":
                abort(403)
            conn.execute(
                "INSERT OR IGNORE INTO access_control(owner) VALUES(?)", (owner,)
            )
            if action in ("Make admin", "Remove admin"):
                if actor["role"] != "Founder" or target["banned"]:
                    abort(403)
                if (action == "Make admin") != (target["role"] == "Student"):
                    abort(409, "Refresh the dashboard")
                conn.execute(
                    "UPDATE access_control SET role=? WHERE owner=?",
                    ("Admin" if action == "Make admin" else "Student", owner),
                )
                reason = ""
            elif action in ("Ban", "Unban"):
                if target["role"] != "Student":
                    abort(403)
                if not 1 <= len(reason) <= 160:
                    abort(400, "Reason required")
                if bool(target["banned"]) == (action == "Ban"):
                    abort(409, "Refresh the dashboard")
                conn.execute(
                    "UPDATE access_control SET banned=?,epoch=epoch+1 WHERE owner=?",
                    (int(action == "Ban"), owner),
                )
            else:
                abort(400, "Invalid fields")
            record(conn, session["owner"], owner, action, reason)
        return {"ok": True}
