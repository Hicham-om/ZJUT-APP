"""Local, staff-reviewed verification of student cards."""

import io
import time

from flask import abort, request, send_file, session

from moderation import active, record


def verify_founder(conn):
    conn.execute(
        """INSERT INTO student_verifications(owner,student,status,updated)
           SELECT owner,username,'approved',unixepoch() FROM accounts
           JOIN access_control USING(owner) WHERE role='Founder'
           ON CONFLICT(owner) DO UPDATE SET status='approved',student=excluded.student,
             photo=NULL,updated=excluded.updated
           WHERE status!='approved' OR student!=excluded.student"""
    )


def register(app, db, upload):
    def staff(conn):
        member = active(conn)
        if not member or member["role"] not in ("Founder", "Admin"):
            abort(403)

    def pending(conn, ticket):
        row = conn.execute(
            """SELECT v.* FROM student_verifications v JOIN accounts a
               ON a.owner=v.owner AND a.username=v.student
               WHERE v.id=? AND v.status='pending'
                 AND v.owner NOT IN (SELECT owner FROM hidden_authors)""",
            (ticket,),
        ).fetchone()
        if not row:
            abort(404)
        return row

    @app.post("/api/verification/<action>")
    def submit_verification(action):
        if action not in ("submit", "withdraw"):
            abort(404)
        owner = session["owner"]
        photo = upload() if action == "submit" else None
        if action == "submit" and not photo:
            abort(400, "Choose a student card image")
        conn = db()
        conn.execute("PRAGMA secure_delete=ON")
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            member = active(conn)
            if not member:
                abort(403)
            current = conn.execute(
                "SELECT status FROM student_verifications WHERE owner=? AND student=?",
                (owner, member["username"]),
            ).fetchone()
            if action == "withdraw":
                if current and current["status"] == "pending":
                    conn.execute("DELETE FROM student_verifications WHERE owner=?", (owner,))
            else:
                if current and current["status"] in ("pending", "approved"):
                    abort(409, "A verification request already exists")
                conn.execute("DELETE FROM student_verifications WHERE owner=?", (owner,))
                conn.execute(
                    """INSERT INTO student_verifications(owner,student,status,photo,updated)
                       VALUES (?,?,'pending',?,?)""",
                    (owner, member["username"], photo, int(time.time())),
                )
        return {"ok": True}

    @app.get("/api/admin/verifications/<int:ticket>/photo")
    def verification_photo(ticket):
        conn = db()
        with conn:
            conn.execute("BEGIN")
            staff(conn)
            row = pending(conn, ticket)
            if row["owner"] == session["owner"]:
                abort(403)
            return send_file(io.BytesIO(row["photo"]), mimetype="image/webp")

    @app.post("/api/admin/verifications/<int:ticket>")
    def review_verification(ticket):
        decision = request.form.get("decision")
        if decision not in ("approve", "reject"):
            abort(400, "Invalid fields")
        conn = db()
        conn.execute("PRAGMA secure_delete=ON")
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            staff(conn)
            row = pending(conn, ticket)
            if row["owner"] == session["owner"]:
                abort(403)
            status = "approved" if decision == "approve" else "rejected"
            conn.execute(
                "UPDATE student_verifications SET status=?,photo=NULL,updated=? WHERE id=?",
                (status, int(time.time()), ticket),
            )
            event = "Approve verification" if decision == "approve" else "Reject verification"
            record(conn, session["owner"], row["owner"], event)
        return {"ok": True}
