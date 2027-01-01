"""Keep a retry from creating a second copy of a student submission."""

from uuid import UUID

from flask import abort, request


def claim_submission(conn, owner):
    """Call inside the transaction that saves the content."""
    key = request.headers.get("X-ZJUT-Request-ID")
    if key is None:
        return
    try:
        if len(key) != 36:
            raise ValueError
        key = str(UUID(key))
    except ValueError:
        abort(400, "Invalid request ID")
    if not conn.execute(
        "INSERT OR IGNORE INTO submitted_requests(owner,request_id) VALUES(?,?)",
        (owner, key),
    ).rowcount:
        abort(409, "Already submitted")
