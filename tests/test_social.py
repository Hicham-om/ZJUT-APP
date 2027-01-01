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
