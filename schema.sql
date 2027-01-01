PRAGMA journal_mode = WAL;

-- An anonymous poster has a random owner key in their signed session.
-- Registration transfers their posts and bookmarks to a fresh account key.
CREATE TABLE IF NOT EXISTS accounts (
    owner TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS password_attempts (
    username TEXT PRIMARY KEY COLLATE NOCASE,
    failures INTEGER NOT NULL,
    expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS password_attempts_expiry ON password_attempts(expires);

CREATE TABLE IF NOT EXISTS submitted_requests (
    owner TEXT NOT NULL REFERENCES accounts(owner),
    request_id TEXT NOT NULL,
    PRIMARY KEY (owner, request_id)
);

CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('Lost', 'Found')),
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    campus TEXT NOT NULL,
    location TEXT NOT NULL,
    event_date TEXT NOT NULL,
    description TEXT NOT NULL,
    contact TEXT NOT NULL,
    created INTEGER NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0 CHECK (resolved IN (0, 1)),
    sample INTEGER UNIQUE,
    photo BLOB
);
CREATE INDEX IF NOT EXISTS board ON posts(resolved, created DESC);
CREATE INDEX IF NOT EXISTS by_owner ON posts(owner, created DESC);

CREATE TABLE IF NOT EXISTS bookmarks (
    owner TEXT NOT NULL,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    PRIMARY KEY(owner, post_id)
);
