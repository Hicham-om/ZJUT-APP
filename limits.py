"""A rolling posting limit shared by the public campus sections."""

import time

from werkzeug.exceptions import TooManyRequests


MAX_PUBLICATIONS = 5
PUBLICATION_WINDOW = 600


def reserve_publication(conn, owner):
    """Use inside the write transaction that creates the post."""
    now = int(time.time())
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
