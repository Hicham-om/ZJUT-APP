"""Verified students' local academic workspace and discussion threads."""

import time

from flask import abort, request, send_file, session

from campus import value
from limits import reserve_publication
from moderation import active
from submissions import claim_submission


PROGRAMS = {
    "Computing": {
        "Software Engineering": ["SE201", "CS210", "CS230"],
        "Computer Science": ["CS220", "CS210", "CS230"],
        "Data Science": ["DS210", "CS210", "CS220"],
    },
    "Business": {
        "Business Administration": ["BA210", "EC210", "MK210"],
        "Marketing": ["MK210", "BA210", "DS210"],
        "International Trade": ["EC210", "MK210", "DS210"],
    },
}
MAJORS = {major: codes for group in PROGRAMS.values() for major, codes in group.items()}
DEGREES = ["Bachelor", "Master", "PhD"]


def lesson(title, concept, example, homework, question, choices, correct):
    return dict(title=title, concept=concept, example=example, homework=homework,
                question=question, choices=choices, correct=correct)


LESSONS = {
    "SE201": lesson(
        "Software Design",
        "An acceptance criterion describes a result a user can observe. Specify the starting state, the action and the expected outcome.",
        "A game has one place left. Two players confirm at once. Only one confirmation succeeds and the roster stays within capacity.",
        "Write three acceptance criteria for a campus booking system. Include a conflict and a cancellation.",
        "Which condition can a tester verify directly?",
        ["The app feels modern", "A full game rejects a new booking", "The app is excellent"], 1),
    "CS210": lesson(
        "Database Systems",
        "A primary key identifies a single row. A foreign key links it to a row in another table.",
        "A course has many students. An enrollment row stores the course ID and student ID together. A unique pair prevents duplicate enrollment.",
        "Design tables for students, courses and enrollments. Explain how to prevent a duplicate registration.",
        "Which key links an enrollment to an existing student?",
        ["Foreign key", "Display name", "Row count"], 0),
    "CS230": lesson(
        "Computer Networks",
        "A client sends a request and a server returns a response. The HTTP status code tells the client how the operation ended.",
        "A student asks for a course that does not exist. The service returns 404 and the client offers a way back to the course list.",
        "Describe the request and response for opening a timetable. Include one failed request and its status code.",
        "Which HTTP status means the resource was not found?", ["200", "201", "404"], 2),
    "CS220": lesson(
        "Algorithms",
        "Binary search halves the remaining search range after each comparison. It requires sorted input.",
        "To find 7 in [1, 3, 5, 7, 9], compare with 5 first. Only the two values to its right can still match.",
        "Trace binary search for 13 in the odd numbers from 1 to 21. Show the remaining range after each step.",
        "What does binary search require?", ["Duplicates", "Sorted data", "An even length"], 1),
    "DS210": lesson(
        "Data Analysis",
        "The mean uses every observation. The median is the middle of a sorted sample and is less sensitive to extreme values.",
        "For delivery times of 3, 4, 5, 6 and 42 minutes, the median is 5 minutes and the mean is 12 minutes.",
        "Compare the mean and median of 4, 5, 5, 6 and 30. Explain which one best represents a typical wait.",
        "What is the median of 2, 8 and 17?", ["2", "8", "9"], 1),
    "BA210": lesson(
        "Operations Management",
        "The slowest stage limits the output of a serial process. Increasing capacity elsewhere may leave total output unchanged.",
        "A cafe takes 40 orders per hour but prepares only 25 drinks. With one drink per order, it serves at most 25 orders per hour.",
        "Map a campus cafe workflow. Estimate the hourly capacity at each stage and suggest a change to the bottleneck.",
        "Two stages process 50 and 30 orders per hour. What limits total output?", ["30 per hour", "50 per hour", "80 per hour"], 0),
    "EC210": lesson(
        "International Economics",
        "An opportunity cost measures the next best alternative given up when choosing an activity.",
        "A team can make two models or six posters in one hour. Making one model costs three posters at a constant production rate.",
        "Create an example with two producers and two goods. Compare their opportunity costs.",
        "One hour makes four books or eight cards. What does one book cost?", ["One card", "Four cards", "Two cards"], 2),
    "MK210": lesson(
        "Market Research",
        "A sample should represent the population behind the research question. Convenience sampling can overrepresent one group.",
        "A survey at the sports hall may miss students who exercise elsewhere. Recruiting across campuses and times improves coverage.",
        "Design a student survey about campus transport. Identify two sources of bias and how to reduce them.",
        "Which sample covers a university more broadly?", ["One class", "Multiple campuses and programs", "One club"], 1),
    "AC101": lesson(
        "Academic Writing",
        "A focused claim gives a paragraph direction. Evidence supports it and reasoning explains the connection.",
        "A class timetable shows two overlapping sessions. Quoting both start and end times supports a request to change one slot.",
        "Write one paragraph proposing a timetable improvement. State the claim, evidence and reasoning.",
        "What connects evidence to a claim?", ["Reasoning", "Font size", "A longer title"], 0),
    "AC501": lesson(
        "Research Methods",
        "A research question should identify the population, the variables and a measurable outcome.",
        "Compare the median wait at two library desks during the same hours on five weekdays. Record the number of visitors too.",
        "Draft a research question about library use and describe how you would measure each variable.",
        "Which result is measurable?", ["A nicer library", "A better mood", "Median wait in minutes"], 2),
    "AC801": lesson(
        "Doctoral Seminar",
        "A literature review should compare methods and findings and identify an unanswered question.",
        "Two studies measure attendance with different definitions. A new study can apply both definitions to the same sample.",
        "Compare two methods in your field and propose a study that tests where their results diverge.",
        "What makes a research gap actionable?", ["A longer bibliography", "A question that can be investigated", "A broader title"], 1),
}

# Monday is day zero. Each tuple refers to a course in the enrolled student's list.
MEETINGS = [
    (0, 0, "08:00", "09:35", "A201"),
    (1, 1, "10:00", "11:35", "B304"),
    (2, 2, "13:30", "15:05", "A105"),
    (0, 3, "15:30", "17:05", "Lab 3"),
    (3, 4, "10:00", "11:35", "C402"),
]


def profile(conn):
    member = active(conn)
    owner = session["owner"]
    if not member or not conn.execute(
        "SELECT 1 FROM verified_students WHERE owner=?", (owner,)
    ).fetchone():
        abort(403)
    row = conn.execute("SELECT * FROM study_profiles WHERE owner=?", (owner,)).fetchone()
    if not row:
        # Synthetic enrollment stays with the internal account key after ID corrections.
        seed = sum(i * ord(c) for i, c in enumerate(member["username"], 1))
        major = list(MAJORS)[seed % len(MAJORS)]
        degree = DEGREES[(seed // len(MAJORS)) % len(DEGREES)]
        if member["role"] == "Founder":
            major, degree = "Software Engineering", "Bachelor"
        row = conn.execute(
            "INSERT INTO study_profiles VALUES(?,?,?,unixepoch()) RETURNING *",
            (owner, major, degree),
        ).fetchone()
    seminar = dict(zip(DEGREES, ["AC101", "AC501", "AC801"]))[row["degree"]]
    return row, [*MAJORS[row["major"]], seminar]


def register(app, db, root):
    @app.get("/api/study")
    def workspace():
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            student, codes = profile(conn)
            courses = []
            for index, code in enumerate(codes):
                course = LESSONS[code].copy()
                correct = course.pop("correct")
                work = conn.execute(
                    "SELECT answer,submitted,choice FROM study_work WHERE owner=? AND course=?",
                    (student["owner"], code),
                ).fetchone()
                course.update(code=code, due=student["enrolled"] + (index + 1) * 7 * 86400)
                if work:
                    course.update(dict(work))
                    if work["choice"] is not None:
                        course["passed"] = work["choice"] == correct
                courses.append(course)
            return dict(major=student["major"], degree=student["degree"], courses=courses,
                        meetings=MEETINGS, programs=PROGRAMS, degrees=DEGREES)

    @app.get("/api/study/<code>/slides")
    def slides(code):
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            _, courses = profile(conn)
            if code not in courses:
                abort(403)
        return send_file(root / "lessons" / (code + ".pptx"), as_attachment=True)

    @app.post("/api/study/<code>/work")
    def coursework(code):
        operation = value("operation", choices=("draft", "submit", "quiz"))
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            student, courses = profile(conn)
            if code not in courses:
                abort(403)
            key = (student["owner"], code)
            conn.execute("INSERT OR IGNORE INTO study_work(owner,course) VALUES(?,?)", key)
            if operation == "quiz":
                choice = request.form.get("choice", type=int)
                if choice not in range(len(LESSONS[code]["choices"])):
                    abort(400, "Invalid fields")
                conn.execute("UPDATE study_work SET choice=? WHERE owner=? AND course=?", (choice, *key))
            else:
                answer = value("answer", 6000, optional=operation == "draft")
                submitted = int(time.time()) if operation == "submit" else None
                if not conn.execute(
                    """UPDATE study_work SET answer=?,submitted=? WHERE owner=? AND course=?
                       AND submitted IS NULL""", (answer, submitted, *key)
                ).rowcount:
                    abort(409, "Already submitted")
        return {"ok": True}

    @app.route("/api/study/help", methods=["GET", "POST"])
    def study_help():
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            student, _ = profile(conn)
            if request.method == "POST":
                parent = request.form.get("parent")
                if parent and not conn.execute(
                    """SELECT 1 FROM study_posts WHERE id=? AND parent IS NULL
                       AND owner NOT IN (SELECT owner FROM hidden_authors)""", (parent,)
                ).fetchone():
                    abort(404)
                claim_submission(conn, student["owner"])
                reserve_publication(conn, student["owner"])
                conn.execute(
                    "INSERT INTO study_posts(owner,parent,body,created) VALUES(?,?,?,unixepoch())",
                    (student["owner"], parent or None, value("body", 1500)),
                )
                return {"ok": True}
            major = request.args.get("major", "")
            field = request.args.get("field", "")
            degree = request.args.get("degree", "")
            majors = PROGRAMS.get(field, MAJORS) if field else MAJORS
            allowed = [m for m in majors if not major or m == major]
            rows = conn.execute(
                """SELECT s.id,s.parent,s.body,s.created,p.name,a.major,a.degree,s.owner=? mine, s.owner LIKE 'example:%' demo
                   FROM study_posts s JOIN study_profiles a USING(owner) JOIN profiles p USING(owner)
                   WHERE s.owner NOT IN (SELECT owner FROM hidden_authors) ORDER BY s.id DESC""",
                (student["owner"],),
            ).fetchall()
            threads = {r["id"]: dict(r, replies=[]) for r in rows if not r["parent"]
                       and r["major"] in allowed and (not degree or r["degree"] == degree)}
            for row in reversed(rows):
                if row["parent"] in threads:
                    threads[row["parent"]]["replies"].append(dict(row))
            return {"threads": list(threads.values())}
