"""Fictional posts and optional classroom accounts."""
import secrets
import time
from datetime import datetime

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
