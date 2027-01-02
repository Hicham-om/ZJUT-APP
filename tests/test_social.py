import io
import tempfile
import time
import unittest
from datetime import timedelta
from unittest.mock import patch

from PIL import Image

from app import create_app, today
from sample_data import CLASSROOM_FOUNDER, CLASSROOM_PASSWORD, CLASSROOM_STUDENTS


class SocialTest(unittest.TestCase):
    def post(self, client, path, **data):
        return client.post("/api/" + path, data=data, headers={"X-ZJUT-Request": "1"})

    def login(self, client, username):
        self.assertEqual(self.post(client, "account/login", username=username,
                                   password=CLASSROOM_PASSWORD).status_code, 200)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = create_app(folder.name, classroom=True)
        self.app.testing = True
        self.founder, self.lin, self.maya = [self.app.test_client() for _ in range(3)]
        for client, username in (
            (self.founder, CLASSROOM_FOUNDER),
            (self.lin, CLASSROOM_STUDENTS[0][0]),
            (self.maya, CLASSROOM_STUDENTS[1][0]),
        ):
            self.login(client, username)

    def test_social_profiles_follow_comments_and_two_way_chat(self):
        self.assertEqual(self.post(self.founder, "social/posts", body="Needs a profile").status_code, 403)
        self.assertEqual(self.post(self.founder, "social/profile", username="LINWEI").status_code, 409)
        own = self.post(self.founder, "social/profile", username="CampusHost").json["profile"]
        self.assertEqual(own["username"], "campushost")
        self.assertEqual(own["student_id"], CLASSROOM_FOUNDER)
        search = self.lin.get("/api/social/users?q=campushost").json["users"]
        self.assertEqual(len(search), 1)
        self.assertNotIn("student_id", search[0])
        path = "/api/social/users/campushost"
        self.assertNotIn("student_id", self.lin.get(path).json["profile"])
        self.post(self.founder, "social/privacy", enabled="1")
        self.assertEqual(self.lin.get(path).json["profile"]["student_id"], CLASSROOM_FOUNDER)
        self.assertEqual(self.post(self.founder, "social/posts", body="Campus lab is open").status_code, 201)
        self.assertTrue(self.post(self.lin, "social/users/campushost/follow", enabled="1").json["profile"]["followed"])
        feed = self.lin.get("/api/social/feed?scope=following").json["posts"]
        item, = [post for post in feed if post["username"] == "campushost"]
        post_path = f"social/posts/{item['id']}"
        for _ in range(2):
            self.assertEqual(self.post(self.lin, post_path + "/like", enabled="1").json["likes"], 1)
        self.assertEqual(self.post(self.lin, post_path + "/comments", body="Thanks for the update").status_code, 200)
        self.assertEqual(self.founder.get("/api/" + post_path + "/comments").json["count"], 1)
        room = self.post(self.lin, "social/users/campushost/message").json["id"]
        self.assertEqual(self.post(self.founder, "social/users/linwei/message").json["id"], room)
        self.assertEqual(self.post(self.lin, f"rooms/{room}", body="Are you bringing your laptop?").status_code, 200)
        reopened = self.app.test_client()
        self.login(reopened, CLASSROOM_FOUNDER)
        self.assertTrue(any(entry["id"] == room and entry["unread"]
                            for entry in reopened.get("/api/hub").json["rooms"]))
        self.assertEqual(reopened.get(f"/api/rooms/{room}").json["messages"][0]["body"],
                         "Are you bringing your laptop?")
        self.assertEqual(self.maya.get(f"/api/rooms/{room}").status_code, 403)

    def test_staff_removal_and_timed_publishing_pause(self):
        game = {
            "sport": "Football", "campus": "Pingfeng", "level": "Any level",
            "date": (today() + timedelta(days=1)).isoformat(), "start": "17:00",
            "finish": "18:00", "location": "Field 1", "initial": "9", "capacity": "10",
        }
        host_game = self.post(self.founder, "schedule/game", **game).json["id"]
        removed_game = self.post(self.lin, "schedule/game", **(game | {"start": "19:00", "finish": "20:00"})).json["id"]
        listing = {"title": "Textbook", "category": "Books", "campus": "Pingfeng",
                   "description": "Used book", "condition": "Good", "price": "20"}
        listing_id = self.post(self.lin, "listings", **listing).json["id"]
        lost = {"title": "Notebook", "kind": "Lost", "category": "Books", "campus": "Pingfeng",
                "location": "Library", "description": "Test report", "event_date": today().isoformat()}
        lost_id = self.post(self.lin, "posts", **lost).json["id"]
        image = io.BytesIO()
        Image.new("RGB", (30, 20), "white").save(image, "PNG")
        image.seek(0)
        self.assertEqual(self.post(self.lin, "social/posts", photo=(image, "fixture.png")).status_code, 201)
        social_id = self.lin.get("/api/social/feed").json["posts"][0]["id"]
        self.assertEqual(self.maya.get(f"/api/social/posts/{social_id}/photo").mimetype, "image/webp")
        for kind, target in (("listing", listing_id), ("game", removed_game),
                             ("social", social_id), ("post", lost_id)):
            for _ in range(2):
                response = self.post(self.maya, f"reports/{kind}/{target}", category="Spam")
                self.assertEqual(response.status_code, 200)
        queue = self.founder.get("/api/admin/reports").json["reports"]
        self.assertEqual(len(queue), 4)
        photo_url = f"/api/admin/reports/{queue[2]['id']}/photo"
        self.assertEqual(self.founder.get(photo_url).mimetype, "image/webp")
        self.assertEqual(self.maya.get(photo_url).status_code, 403)
        self.assertEqual(self.maya.get("/api/admin/reports").status_code, 403)
        details = {"category": "Inappropriate content", "reason": "Classroom policy test"}
        self.assertEqual(self.post(self.maya, f"admin/content/post/{lost_id}", operation="remove", **details).status_code, 403)
        with patch("limits.time") as clock:
            started = int(time.time())
            clock.time.return_value = started
            response = self.post(self.founder, f"admin/content/post/{lost_id}", operation="both",
                                 duration="5", unit="minutes", **details)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.maya.get(f"/api/posts/{lost_id}").status_code, 404)
            self.assertEqual(self.post(self.lin, "listings", **listing).status_code, 403)
            self.assertEqual(self.post(self.lin, f"listings/{listing_id}", **listing).status_code, 403)
            self.assertEqual(self.post(self.lin, "schedule/game", **(game | {"start": "21:00", "finish": "22:00"})).status_code, 403)
            self.assertEqual(self.post(self.lin, "social/posts", body="While restricted").status_code, 403)
            self.assertEqual(self.post(self.lin, f"social/posts/{social_id}/comments", body="While restricted").status_code, 403)
            self.assertEqual(self.post(self.lin, f"games/{host_game}/join").status_code, 200)
            hub = self.lin.get("/api/hub").json
            self.assertIn("Classroom policy test", hub["user"]["publishing_pause"]["reason"])
            self.assertTrue(any(row["id"] == host_game and row["joined"] for row in hub["games"]))
            room = next(row["id"] for row in hub["rooms"] if row["kind"] == "team" and row["target"] == host_game)
            self.assertEqual(self.post(self.lin, f"rooms/{room}", body="I can still play.").status_code, 200)
            for kind, target in (("listing", listing_id), ("game", removed_game), ("social", social_id)):
                self.assertEqual(self.post(self.founder, f"admin/content/{kind}/{target}",
                                           operation="remove", **details).status_code, 200)
            self.assertEqual(self.maya.get(f"/api/social/posts/{social_id}/photo").status_code, 404)
            hub = self.maya.get("/api/hub").json
            self.assertFalse(any(row["id"] == removed_game for row in hub["games"]))
            self.assertFalse(any(row["id"] == listing_id for row in hub["listings"]))
            clock.time.return_value += 301
            self.assertEqual(self.post(self.lin, "social/posts", body="Publishing has resumed").status_code, 201)

        self.assertEqual(self.founder.get("/api/admin/reports").json["reports"], [])

    def test_study_access_and_private_coursework(self):
        self.assertEqual(self.lin.get("/api/study").status_code, 403)
        self.assertEqual(self.lin.get("/api/study/SE201/slides").status_code, 403)
        self.assertEqual(self.post(self.lin, "study/help", body="Question").status_code, 403)
        self.assertEqual(self.post(self.lin, "admin/action", username=CLASSROOM_STUDENTS[0][0],
                                   action="Verify account").status_code, 403)
        data = self.founder.get("/api/study").json
        self.assertEqual(data["major"], "Software Engineering")
        self.assertEqual(len(data["courses"]), 4)
        self.assertEqual(self.founder.get("/api/study/AC801/slides").status_code, 403)
        with self.founder.get("/api/study/SE201/slides") as response:
            self.assertTrue(response.data.startswith(b"PK"))
        path = "study/SE201/work"
        self.post(self.founder, path, operation="draft", answer="First draft")
        self.post(self.founder, path, operation="quiz", choice="1")
        saved = self.founder.get("/api/study").json["courses"][0]
        self.assertTrue(saved["passed"])
        self.assertEqual(saved["answer"], "First draft")
        self.post(self.founder, path, operation="submit", answer="Final")
        self.assertEqual(self.post(self.founder, path, operation="draft", answer="Edited").status_code, 409)
        self.assertEqual(self.post(self.founder, "admin/action", username=CLASSROOM_STUDENTS[0][0],
                                   action="Verify account").status_code, 200)
        self.assertNotIn("Final", self.lin.get("/api/study").get_data(as_text=True))
        self.post(self.founder, "study/help", body="What is a primary key?")
        computing = self.lin.get("/api/study/help?field=Computing&degree=Bachelor").json["threads"]
        item, = [thread for thread in computing if not thread["demo"]]
        business = self.lin.get("/api/study/help?field=Business").json["threads"]
        self.assertEqual(len(business), 3)
        self.assertTrue(all(thread["demo"] and thread["replies"] for thread in business))
        self.post(self.lin, "study/help", parent=item["id"], body="It identifies a row.")
        reply, = self.founder.get("/api/study/help").json["threads"][0]["replies"]
        self.assertEqual(reply["body"], "It identifies a row.")

    def test_report_notifies_staff_and_can_be_dismissed(self):
        self.post(self.founder, "admin/action", username=CLASSROOM_STUDENTS[1][0], action="Make admin")
        post = next(p for p in self.lin.get("/api/social/feed").json["posts"] if not p["mine"])
        self.post(self.lin, f"reports/social/{post['id']}", category="Other", detail="Review")
        for staff in (self.founder, self.maya):
            alerts = staff.get("/api/hub").json["alerts"]
            alert, = [a for a in alerts if a["kind"] == "flag"]
            self.assertEqual(alert["event"], "Post reported")
        path = f"admin/reports/{alert['target']}/dismiss"
        self.assertEqual(self.post(self.lin, path).status_code, 403)
        self.assertEqual(self.post(self.maya, path).status_code, 200)
        self.assertFalse(self.founder.get("/api/admin/reports").json["reports"])

    def test_sample_photos_and_discussions_survive_reopening_once(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for _ in range(2):
            app = create_app(folder.name, classroom=True)
            client = app.test_client()
            self.login(client, CLASSROOM_STUDENTS[0][0])
            posts = client.get("/api/social/feed").json["posts"]
            photos = [p for p in posts if p["demo"] and p["has_photo"]]
            self.assertEqual(len(photos), 4)
            for post in photos:
                with client.get(f"/api/social/posts/{post['id']}/photo") as picture:
                    self.assertEqual(picture.mimetype, "image/webp")
                    self.assertEqual(picture.data[:4], b"RIFF")
            self.assertEqual(self.post(client, f"social/users/{photos[0]['username']}/message").status_code, 403)
            founder = app.test_client()
            self.login(founder, CLASSROOM_FOUNDER)
            self.assertEqual(founder.get("/api/admin").json["total"], len(CLASSROOM_STUDENTS) + 1)
            self.assertEqual(len(founder.get("/api/study/help").json["threads"]), 6)
