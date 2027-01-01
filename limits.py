"""A rolling posting limit shared by the public campus sections."""

import time

from werkzeug.exceptions import Forbidden, TooManyRequests


MAX_PUBLICATIONS = 5
PUBLICATION_WINDOW = 600


class PublishingPaused(Forbidden):
    def __init__(self, until, reason):
        super().__init__("Publishing is paused")
        self.until = until
        self.reason = reason


def publishing_status(conn, owner):
    return conn.execute(
        "SELECT until,reason FROM publishing_pauses WHERE owner=? AND until>?",
        (owner, int(time.time())),
    ).fetchone()


def require_can_publish(conn, owner):
    status = publishing_status(conn, owner)
    if status:
        raise PublishingPaused(status["until"], status["reason"])


def reserve_publication(conn, owner, *, public=True):
    """Use inside the write transaction that creates the post."""
    now = int(time.time())
    if public:
        require_can_publish(conn, owner)
    cutoff = now - PUBLICATION_WINDOW
    count, oldest = conn.execute(
        "SELECT count(*), min(created) FROM publication_attempts WHERE owner=? AND created>?",
        (owner, cutoff),
    ).fetchone()
    if count >= MAX_PUBLICATIONS:
        raise TooManyRequests(
            "Posting limit reached. Try again in {seconds}s.",
            retry_after=oldest + PUBLICATION_WINDOW - now,
        )
    conn.execute("DELETE FROM publication_attempts WHERE created<=?", (cutoff,))
    conn.execute("INSERT INTO publication_attempts VALUES (?,?)", (owner, now))
