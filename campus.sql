CREATE TABLE IF NOT EXISTS support (
 id INTEGER PRIMARY KEY, student TEXT NOT NULL, contact TEXT NOT NULL,
 detail TEXT NOT NULL, created INTEGER NOT NULL, target TEXT REFERENCES accounts(owner),
 closed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS access_control (
 owner TEXT PRIMARY KEY REFERENCES accounts(owner),
 role TEXT NOT NULL DEFAULT 'Student' CHECK(role IN ('Student','Admin','Founder')),
 banned INTEGER NOT NULL DEFAULT 0 CHECK(banned IN (0,1)),
 epoch INTEGER NOT NULL DEFAULT 0,
 CHECK(role='Student' OR banned=0)
);
CREATE UNIQUE INDEX IF NOT EXISTS single_founder ON access_control(role) WHERE role='Founder';
CREATE TABLE IF NOT EXISTS admin_events (
 id INTEGER PRIMARY KEY, actor TEXT NOT NULL REFERENCES accounts(owner),
 target TEXT NOT NULL REFERENCES accounts(owner), action TEXT NOT NULL,
 reason TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS profiles (
 owner TEXT PRIMARY KEY REFERENCES accounts(owner),
 name TEXT NOT NULL, campus TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS games (
 id INTEGER PRIMARY KEY AUTOINCREMENT, host TEXT NOT NULL,
 sport TEXT NOT NULL, campus TEXT NOT NULL, location TEXT NOT NULL,
 start INTEGER NOT NULL, finish INTEGER NOT NULL, level TEXT NOT NULL,
 initial INTEGER NOT NULL, capacity INTEGER NOT NULL, notes TEXT NOT NULL,
 cancelled INTEGER NOT NULL DEFAULT 0, sample INTEGER UNIQUE,
 CHECK (start < finish AND initial >= 1 AND initial < capacity AND capacity <= 100)
);
CREATE TABLE IF NOT EXISTS players (
 game INTEGER REFERENCES games(id) ON DELETE CASCADE, owner TEXT NOT NULL,
 PRIMARY KEY(game,owner)
);
CREATE TABLE IF NOT EXISTS requests (
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT NOT NULL,
 sport TEXT NOT NULL, campus TEXT NOT NULL, start INTEGER NOT NULL, finish INTEGER NOT NULL,
 level TEXT NOT NULL, CHECK (start < finish)
);
CREATE TABLE IF NOT EXISTS invites (
 request INTEGER REFERENCES requests(id) ON DELETE CASCADE,
 game INTEGER REFERENCES games(id) ON DELETE CASCADE,
 PRIMARY KEY(request,game)
);
CREATE TABLE IF NOT EXISTS declined_invites (
 owner TEXT NOT NULL REFERENCES accounts(owner),
 game INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
 PRIMARY KEY (owner,game)
);
CREATE TABLE IF NOT EXISTS listings (
 id INTEGER PRIMARY KEY AUTOINCREMENT, seller TEXT NOT NULL,
 title TEXT NOT NULL, category TEXT NOT NULL, campus TEXT NOT NULL,
 price_fen INTEGER NOT NULL CHECK(price_fen >= 0), condition TEXT NOT NULL,
 description TEXT NOT NULL, created INTEGER NOT NULL, photo BLOB,
 sold INTEGER NOT NULL DEFAULT 0, sample INTEGER UNIQUE
);
CREATE TABLE IF NOT EXISTS stars (
 owner TEXT NOT NULL, listing INTEGER REFERENCES listings(id) ON DELETE CASCADE,
 PRIMARY KEY(owner, listing)
);
CREATE TABLE IF NOT EXISTS alerts (
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT NOT NULL, event TEXT NOT NULL,
 kind TEXT NOT NULL, target INTEGER NOT NULL, label TEXT NOT NULL, created INTEGER NOT NULL,
 seen INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS notifications ON alerts(owner,id);
CREATE TABLE IF NOT EXISTS rooms (
 id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, target INTEGER NOT NULL,
 title TEXT NOT NULL, a TEXT NOT NULL, b TEXT NOT NULL,
 UNIQUE(kind,target,a,b)
);
CREATE TABLE IF NOT EXISTS messages (
 id INTEGER PRIMARY KEY AUTOINCREMENT, room INTEGER REFERENCES rooms(id) ON DELETE CASCADE,
 author TEXT NOT NULL, body TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS timeline ON messages(room,id);
CREATE TABLE IF NOT EXISTS reads (
 room INTEGER REFERENCES rooms(id) ON DELETE CASCADE, owner TEXT NOT NULL,
 last_id INTEGER NOT NULL, PRIMARY KEY(room,owner)
);
CREATE TABLE IF NOT EXISTS versions (name TEXT PRIMARY KEY);

CREATE TABLE IF NOT EXISTS reviews (
 kind TEXT NOT NULL CHECK (kind IN ('game','listing')),
 target INTEGER NOT NULL,
 reviewer TEXT NOT NULL REFERENCES accounts(owner),
 recipient TEXT NOT NULL REFERENCES accounts(owner),
 rating INTEGER NOT NULL CHECK (rating IN (1,2,3,4,5)),
 comment TEXT NOT NULL DEFAULT '' CHECK (length(comment) <= 500),
 updated INTEGER NOT NULL,
 demo INTEGER NOT NULL DEFAULT 0 CHECK (demo IN (0,1)),
 PRIMARY KEY (kind,target,reviewer),
 CHECK (reviewer != recipient)
);
CREATE INDEX IF NOT EXISTS reviews_by_recipient ON reviews(recipient,kind,updated DESC);

CREATE TABLE IF NOT EXISTS student_verifications (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 owner TEXT NOT NULL UNIQUE REFERENCES accounts(owner),
 student TEXT NOT NULL,
 status TEXT NOT NULL CHECK (status IN ('pending','approved','rejected')),
 photo BLOB,
 updated INTEGER NOT NULL,
 CHECK ((status='pending') = (photo IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS verification_queue ON student_verifications(status,id);
CREATE VIEW IF NOT EXISTS verified_students AS
 SELECT v.owner FROM student_verifications v JOIN accounts a
 ON a.owner=v.owner AND a.username=v.student
 WHERE v.status='approved';
CREATE VIEW IF NOT EXISTS hidden_authors AS
 SELECT owner FROM access_control WHERE banned=1 AND owner IS NOT NULL;

CREATE TABLE IF NOT EXISTS publication_attempts (
 owner TEXT NOT NULL REFERENCES accounts(owner),
 created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS publications_by_author ON publication_attempts(owner,created);
CREATE INDEX IF NOT EXISTS publications_expiry ON publication_attempts(created);

CREATE TABLE IF NOT EXISTS social_profiles (
 owner TEXT PRIMARY KEY REFERENCES accounts(owner),
 username TEXT NOT NULL UNIQUE COLLATE NOCASE,
 share_student_id INTEGER NOT NULL DEFAULT 0 CHECK (share_student_id IN (0,1))
);
CREATE TABLE IF NOT EXISTS social_posts (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 owner TEXT NOT NULL REFERENCES social_profiles(owner),
 body TEXT NOT NULL CHECK (length(body) <= 600),
 photo BLOB,
 created INTEGER NOT NULL,
 demo INTEGER NOT NULL DEFAULT 0 CHECK (demo IN (0,1)),
 CHECK (length(body)>0 OR photo IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS social_posts_author ON social_posts(owner,id DESC);
CREATE TABLE IF NOT EXISTS social_follows (
 follower TEXT NOT NULL REFERENCES social_profiles(owner),
 followed TEXT NOT NULL REFERENCES social_profiles(owner),
 PRIMARY KEY (follower,followed),
 CHECK (follower != followed)
);
CREATE INDEX IF NOT EXISTS social_followers ON social_follows(followed,follower);
CREATE TABLE IF NOT EXISTS social_likes (
 post INTEGER NOT NULL REFERENCES social_posts(id) ON DELETE CASCADE,
 owner TEXT NOT NULL REFERENCES social_profiles(owner),
 PRIMARY KEY (post,owner)
);
CREATE TABLE IF NOT EXISTS social_comments (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 post INTEGER NOT NULL REFERENCES social_posts(id) ON DELETE CASCADE,
 owner TEXT NOT NULL REFERENCES social_profiles(owner),
 body TEXT NOT NULL CHECK (length(body) BETWEEN 1 AND 400),
 created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS social_post_comments ON social_comments(post,id);

CREATE TABLE IF NOT EXISTS content_reports (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 reporter TEXT NOT NULL REFERENCES accounts(owner),
 kind TEXT NOT NULL, target INTEGER NOT NULL,
 category TEXT NOT NULL, detail TEXT NOT NULL, created INTEGER NOT NULL,
 closed INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_report
 ON content_reports(kind,target,reporter) WHERE closed=0;
CREATE INDEX IF NOT EXISTS reports_by_date ON content_reports(closed,id);

CREATE TABLE IF NOT EXISTS study_profiles (
 owner TEXT PRIMARY KEY REFERENCES accounts(owner),
 major TEXT NOT NULL, degree TEXT NOT NULL, enrolled INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS study_work (
 owner TEXT NOT NULL REFERENCES study_profiles(owner),
 course TEXT NOT NULL, answer TEXT NOT NULL DEFAULT '',
 submitted INTEGER, choice INTEGER,
 PRIMARY KEY(owner, course)
);
CREATE TABLE IF NOT EXISTS study_posts (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 owner TEXT NOT NULL REFERENCES study_profiles(owner),
 parent INTEGER REFERENCES study_posts(id) ON DELETE CASCADE,
 body TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS study_threads ON study_posts(parent,id);

CREATE TABLE IF NOT EXISTS publishing_pauses (
 owner TEXT PRIMARY KEY REFERENCES accounts(owner),
 until INTEGER NOT NULL,
 reason TEXT NOT NULL
);
