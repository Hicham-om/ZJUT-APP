"""Fictional posts and optional classroom accounts."""
import secrets
import time
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash


CLASSROOM_PASSWORD = "ZjutDemo-704!"
CLASSROOM_FOUNDER = "D31282400000"
CLASSROOM_STUDENTS = (
    ("D31282400001", "Lin Wei", "Pingfeng"),
    ("D31282400002", "Maya Chen", "Zhaohui"),
    ("D31282400003", "Sami Noor", "Moganshan"),
)


def seed_classroom(db):
    """Seed a separate demonstration database once, preserving later edits."""
    if not db.execute("INSERT OR IGNORE INTO versions VALUES ('classroom')").rowcount:
        return
    accounts = ((CLASSROOM_FOUNDER, "Demo Founder", "Pingfeng"), *CLASSROOM_STUDENTS)
    for username, name, campus in accounts:
        owner = secrets.token_hex(24)
        role = "Founder" if username == CLASSROOM_FOUNDER else "Student"
        db.execute(
            "INSERT INTO accounts VALUES (?, ?, ?)",
            (owner, username, generate_password_hash(CLASSROOM_PASSWORD)),
        )
        db.execute("INSERT INTO profiles VALUES (?, ?, ?)", (owner, name, campus))
        db.execute("INSERT INTO access_control(owner,role) VALUES (?, ?)", (owner, role))

    disputed_id = CLASSROOM_STUDENTS[-1][0]
    db.execute(
        """INSERT INTO support(student,contact,detail,created,target)
           SELECT username, 'Classroom demo', 'Please correct this sample account ID.', ?, owner
           FROM accounts WHERE username=?""",
        (int(time.time()), disputed_id),
    )


def seed_review_examples(db, zone):
    """Add labeled examples only to the preconfigured fictional student accounts."""
    students = []
    for username, name, campus in CLASSROOM_STUDENTS[:2]:
        row = db.execute(
            """SELECT owner FROM accounts JOIN profiles USING(owner)
               WHERE username=? AND name IN (?,?)""",
            (username, name, "Demo - " + name),
        ).fetchone()
        if not row:
            return False
        students.append((row[0], campus))
    if not db.execute(
        "INSERT OR IGNORE INTO versions VALUES ('classroom-reviews')"
    ).rowcount:
        return False

    current = int(time.time())
    yesterday = datetime.now(zone).replace(hour=17, minute=0, second=0, microsecond=0) - timedelta(days=1)
    start = int(yesterday.timestamp())
    examples = (
        ("Football", "Bicycle", "Bikes", 5, "Clear instructions and a friendly game.",
         "The item matched the description and the pickup was easy."),
        ("Volleyball", "Desk lamp", "Dorm", 1, "The meeting point was unclear and the game started late.",
         "The condition and pickup details needed a clearer description."),
    )
    for i, (sport, item, category, rating, host_comment, seller_comment) in enumerate(examples):
        host, campus = students[i]
        reviewer, _ = students[1 - i]
        game = db.execute(
            """INSERT INTO games(host,sport,campus,location,start,finish,level,initial,capacity,notes)
               VALUES (?, ?, ?, 'Demo court', ?, ?, 'Any level', 1, 10,
                       'Fictional classroom game for demonstrating reviews.')""",
            (host, sport, campus, start, start + 3600),
        ).lastrowid
        db.execute("INSERT INTO players VALUES (?,?)", (game, reviewer))
        db.execute(
            "INSERT INTO rooms(kind,target,title,a,b) VALUES('team',?,?,'','')",
            (game, sport),
        )
        sale = db.execute(
            """INSERT INTO listings(seller,title,category,campus,price_fen,condition,description,created,sold)
               VALUES (?,?,?,?,3900,'Good','Fictional classroom sale.',?,1)""",
            (host, "Demo sale · " + item, category, campus, start),
        ).lastrowid
        room = db.execute(
            "INSERT INTO rooms(kind,target,title,a,b) VALUES('listing',?,?,?,?)",
            (sale, "Demo sale · " + item, reviewer, host),
        ).lastrowid
        db.executemany(
            "INSERT INTO messages(room,author,body,created) VALUES(?,?,?,?)",
            (
                (room, reviewer, "Demo message: Is this available?", start),
                (room, host, "Demo reply: Yes. We can arrange a campus pickup.", start + 60),
            ),
        )
        db.execute(
            """INSERT INTO listings(seller,title,category,campus,price_fen,condition,description,created)
               VALUES (?,?,?,?,3900,'Good','Fictional listing for demonstrating seller reviews.',?)""",
            (host, "Demo · " + item, category, campus, current),
        )
        db.executemany(
            """INSERT INTO reviews(kind,target,reviewer,recipient,rating,comment,updated,demo)
               VALUES (?,?,?,?,?,?,?,1)""",
            (
                ("game", game, reviewer, host, rating, host_comment, current),
                ("listing", sale, reviewer, host, rating, seller_comment, current),
            ),
        )
    return True


def seed_social_examples(db):
    """Seed a small feed for the fictional classroom students."""
    names = ("linwei", "mayachen", "saminoor")
    owners = []
    for (student_id, name, _), handle in zip(CLASSROOM_STUDENTS, names):
        row = db.execute(
            """SELECT owner FROM accounts JOIN profiles USING(owner)
               WHERE username=? AND name IN (?,?)""",
            (student_id, name, "Demo - " + name),
        ).fetchone()
        if not row:
            return False
        owners.append((row[0], handle))
    if not db.execute(
        "INSERT OR IGNORE INTO versions VALUES ('classroom-social')"
    ).rowcount:
        return False

    for owner, handle in owners:
        if db.execute("SELECT 1 FROM social_profiles WHERE owner=?", (owner,)).fetchone():
            continue
        suffix = 0
        candidate = handle
        while db.execute("SELECT 1 FROM social_profiles WHERE username=?", (candidate,)).fetchone():
            suffix += 1
            candidate = f"{handle}_demo{suffix}"
        db.execute("INSERT INTO social_profiles(owner,username) VALUES (?,?)", (owner, candidate))

    lin, maya, sami = [owner for owner, _ in owners]
    now = int(time.time())
    examples = (
        (sami, "Small progress still counts, especially on days nobody sees it.", 135),
        (maya, "Quiet study tip: the library is usually calmer right after lunch. I finally finished my data structures notes there today.", 90),
        (lin, "Anyone up for a relaxed football session at Pingfeng after class? Beginners welcome.", 45),
        (sami, "I’m looking for a study partner to go through SQL joins this week. Send me a message if you’re working on them too.", 20),
    )
    posts = []
    for owner, body, minutes_ago in examples:
        posts.append(db.execute(
            "INSERT INTO social_posts(owner,body,created,demo) VALUES (?,?,?,1)",
            (owner, body, now - minutes_ago * 60),
        ).lastrowid)
    db.executemany(
        "INSERT OR IGNORE INTO social_follows VALUES (?,?)",
        ((lin, maya), (maya, sami), (sami, lin)),
    )
    db.executemany(
        "INSERT OR IGNORE INTO social_likes VALUES (?,?)",
        ((posts[0], lin), (posts[1], sami), (posts[2], maya), (posts[2], sami)),
    )
    db.executemany(
        "INSERT INTO social_comments(post,owner,body,created) VALUES (?,?,?,?)",
        (
            (posts[2], maya, "I can join after 5. Which field are you thinking?", now - 1800),
            (posts[3], lin, "I’m reviewing them too. Let’s start with a few examples from the lab.", now - 600),
        ),
    )
    return True


def seed_community(db, root):
    """One-time, interactive examples with reserved, non-login author identities."""
    if not db.execute(
        "INSERT OR IGNORE INTO versions VALUES ('community-photos-1')"
    ).rowcount:
        return

    now = int(time.time())
    authors = [
        ("Jia Wen", "Software Engineering", "Bachelor"),
        ("Alex Liu", "Computer Science", "Master"),
        ("Nora Kim", "Data Science", "PhD"),
        ("Omar Said", "Business Administration", "Bachelor"),
        ("Yuna Park", "Marketing", "Master"),
        ("Iris Chen", "International Trade", "PhD"),
    ]
    owners = []
    for name, major, degree in authors:
        # The colon and dot are outside the student ID and handle alphabets.
        owner = "example:" + name.lower().replace(" ", "_")
        owners.append(owner)
        db.execute("INSERT INTO accounts VALUES(?,?,?)", (owner, owner, "disabled"))
        db.execute("INSERT INTO profiles VALUES(?,?,?)", (owner, name, "Pingfeng"))
        db.execute("INSERT INTO social_profiles(owner,username) VALUES(?,?)",
                   (owner, owner.replace(":", ".")))
        db.execute("INSERT INTO study_profiles VALUES(?,?,?,?)", (owner, major, degree, now))

    for index, (author, photo, body, reply) in enumerate([
        (2, "food", "We tried making dumplings after class. How do you keep the wrappers from splitting?", "A little less filling worked for us. Seal the edges with water."),
        (4, "tea", "Matcha, two chapters and a window seat. Where do you go to read between classes?", "The seats upstairs in the library get great afternoon light."),
        (3, "court", "We have a ball and half a court. Anyone up for a casual game after the last lecture?", "Count me in. I can bring another ball."),
        (0, "lake", "A quiet morning at West Lake before the city woke up. Anyone want to join the next photo walk?", "Yes! Let's try the lakeside path at sunrise."),
    ]):
        created = now - (4 - index) * 3600
        image = (root / "static" / "study" / (photo + ".webp")).read_bytes()
        post = db.execute(
            "INSERT INTO social_posts(owner,body,photo,created,demo) VALUES(?,?,?,?,1)",
            (owners[author], body, image, created),
        ).lastrowid
        peer = owners[(author + 1) % len(owners)]
        db.execute("INSERT INTO social_likes VALUES(?,?)", (post, peer))
        db.execute("INSERT INTO social_comments(post,owner,body,created) VALUES(?,?,?,?)",
                   (post, peer, reply, created + 900))

    questions = [
        ("How do I test a booking system when two people try to take the last seat?",
         "Start with one free spot and submit both requests together. Check that only one succeeds and the final count equals capacity."),
        ("Why does my SQL query drop students who haven't registered for any courses?",
         "Start with students and LEFT JOIN the enrollment table. An INNER JOIN only keeps students who have a match."),
        ("A few very long waits are skewing our survey results. Should I report the mean or the median?",
         "Show both and include a small distribution plot. The median describes a typical wait, while the mean captures the cost of the delays."),
        ("Our cafe simulation still has a queue after we added a cashier. What should we measure next?",
         "Time each step separately. If making drinks takes longer than processing orders, another cashier can't increase the output."),
        ("Is a survey sent to our class group enough to estimate demand across the university?",
         "Try sampling students from different majors and campuses. Compare your response mix with the population you want to describe."),
        ("How do I compare two producers when one can make more of both goods?",
         "Calculate the units of one good each producer gives up for the other. The smaller opportunity cost determines comparative advantage."),
    ]
    for index in reversed(range(len(questions))):
        question, answer = questions[index]
        created = now - (index + 1) * 7200
        parent = db.execute(
            "INSERT INTO study_posts(owner,body,created) VALUES(?,?,?)",
            (owners[index], question, created),
        ).lastrowid
        peer = (index // 3) * 3 + (index + 1) % 3
        db.execute("INSERT INTO study_posts(owner,parent,body,created) VALUES(?,?,?,?)",
                   (owners[peer], parent, answer, created + 1200))



def seed(db, zone):
    # Photo number, minutes ago, kind, title, category, campus, location, details
    examples = [
        (1, 18, "Lost", "AirPods Pro", "Electronics", "Pingfeng", "Library, 2nd floor",
         "I left my white case with both earbuds near the study tables by the windows. I can show the serial number on my phone."),
        (2, 65, "Found", "Black backpack", "Bags", "Zhaohui", "East Gate",
         "There was a black backpack on a bench by the gate after lunch. I left it with the gate staff. Please describe what’s inside."),
        (3, 130, "Found", "Keys with duck keychain", "Keys", "Pingfeng", "Student Center",
         "I picked up three keys on the path beside the student center. Tell me what’s engraved on the back of the keyring."),
        (4, 220, "Lost", "Blue water bottle", "Bottles", "Moganshan", "Sports field",
         "I was sitting on the wall near the running track and forgot my bottle. It has a little dent near the base."),
        (5, 320, "Found", "Navy umbrella", "Accessories", "Pingfeng", "Teaching Building A",
         "I found this umbrella on the steps by the main entrance. It’s at the reception desk."),
        (6, 405, "Lost", "Brown leather wallet", "Wallets & cards", "Zhaohui", "Main canteen",
         "I think it slipped out of my pocket in the canteen. My campus card is inside and I can confirm the name."),
        (7, 740, "Lost", "Round glasses", "Accessories", "Pingfeng", "Reading room",
         "I might have left my black frames with a stack of books. Please get in touch if you saw them."),
        (8, 1640, "Found", "Canvas tote bag", "Bags", "Moganshan", "West Gate",
         "Found on a green bench near the bus stop. Please tell me which book you were carrying."),
        (9, 2900, "Lost", "Wireless headphones", "Electronics", "Zhaohui", "Shuttle bus",
         "I left my black over-ear headphones on the back seat of the shuttle. The left cushion has a small tear."),
    ]
    for number, minutes, kind, title, category, campus, location, details in examples:
        created = int(time.time()) - minutes * 60
        day = datetime.fromtimestamp(created, zone).date().isoformat()
        db.execute("""
            INSERT INTO posts (owner, sample, kind, title, category, campus,
                               location, description, contact, created, event_date)
            VALUES ('demo', ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
        """, (number, kind, title, category, campus, location, details, created, day))
