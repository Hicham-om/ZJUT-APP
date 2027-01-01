import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

from app import create_app, today


class CampusTest(unittest.TestCase):
    def send(self, user, route, **data):
        return user.post("/api/" + route, data=data, headers={"X-ZJUT-Request": "1"})

    def hub(self, user):
        return user.get("/api/hub").json

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = create_app(tmp.name, demo=False)
        self.app.testing = True
        self.a, self.b, self.c = [self.app.test_client() for _ in range(3)]
        for i, u in enumerate((self.a, self.b, self.c)):
            r = self.send(
                u,
                "account/register",
                username=f"202600{i}",
                name="Student " + str(i),
                campus="Pingfeng",
                password="classroom-demo",
            )
            self.assertEqual(r.status_code, 200)
        self.game = {
            "sport": "Football",
            "level": "Any level",
            "campus": "Pingfeng",
            "location": "Field 1",
            "date": (today() + timedelta(days=1)).isoformat(),
            "start": "17:00",
            "finish": "18:00",
            "initial": 9,
            "capacity": 10,
        }

    def test_support_and_fresh_founder(self):
        import hashlib

        from werkzeug.security import generate_password_hash

        self.app.config["FOUNDER"] = {
            "salt": "demo",
            "id": hashlib.sha256(b"demo|12345678").hexdigest(),
            "verifier": generate_password_hash("demo-foundation"),
            "name": "Lin",
            "campus": "Pingfeng",
        }
        staff = self.app.test_client()
        guest = self.app.test_client()
        login = {"username": "12345678", "password": "demo-foundation"}
        self.assertEqual(
            self.send(
                staff, "account/register", name="Fake", campus="Pingfeng", **login
            ).status_code,
            409,
        )
        self.assertEqual(self.send(staff, "account/login", **login).status_code, 200)
        self.assertEqual(self.hub(staff)["user"]["role"], "Founder")
        self.assertEqual(
            self.send(
                guest,
                "support",
                student="2026001",
                contact="example",
                detail="ID in use",
            ).status_code,
            200,
        )
        self.assertEqual(
            staff.get("/api/admin").json["tickets"][0]["holder"], "Student 1"
        )

        def update(who, new, verified="yes"):
            return self.send(
                who,
                "admin/support",
                ticket="1",
                action="Correct ID",
                verified=verified,
                new=new,
            ).status_code

        self.assertEqual(update(self.a, "9999"), 403)
        self.assertEqual(update(staff, "9999", "no"), 400)
        self.assertEqual(update(staff, "2026002"), 409)
        self.assertEqual(update(staff, "12345678"), 409)
        room = self.send(
            staff, "admin/support", ticket="1", action="Contact holder"
        ).json["id"]
        route = "rooms/" + str(room)
        self.assertEqual(
            self.send(staff, route, body="Please verify in person.").status_code, 200
        )
        self.assertEqual(self.a.get("/api/" + route).status_code, 403)
        self.assertEqual(update(staff, "9999"), 200)
        self.assertFalse(self.hub(self.b)["user"])
        self.assertEqual(
            self.send(
                self.b, "account/login", username="9999", password="classroom-demo"
            ).status_code,
            200,
        )
        self.assertEqual(
            self.b.get("/api/" + route).json["messages"][0]["body"],
            "Please verify in person.",
        )
        self.assertEqual(
            self.send(
                guest,
                "account/register",
                username="2026001",
                password="new-user-demo",
                name="New user",
                campus="Pingfeng",
            ).status_code,
            200,
        )
        self.assertEqual(guest.get("/api/" + route).status_code, 403)
        self.assertEqual(update(staff, "8888"), 404)
        self.assertFalse(staff.get("/api/admin").json["tickets"])

    def test_native_matches_reference(self):
        import random
        from unittest.mock import patch

        import matchmaking

        rng = random.Random(324)
        busy = [(rng.randrange(9), x, x + rng.randrange(1, 20)) for x in range(200)]
        games = [
            {"person": rng.randrange(11), "start": x, "finish": x + 1}
            for x in range(400)
        ]
        result = matchmaking.conflicts(games, busy)
        with patch.object(matchmaking, "native", None):
            self.assertEqual(result, matchmaking.conflicts(games, busy))

    def test_permissions(self):
        import hashlib

        from werkzeug.security import generate_password_hash

        self.app.config["FOUNDER"] = {
            "salt": "demo",
            "id": hashlib.sha256(b"demo|2026000").hexdigest(),
            "verifier": generate_password_hash("classroom-demo"),
            "name": "Lin",
            "campus": "Pingfeng",
        }

        def change(user, act, n=2, reason="Test"):
            return self.send(
                user, "admin/action", action=act, username=f"202600{n}", reason=reason
            ).status_code

        self.assertEqual(self.a.get("/api/admin").status_code, 403)
        self.assertEqual(change(self.b, "Ban"), 403)
        self.send(self.a, "account/logout")
        self.assertEqual(
            self.send(
                self.a, "account/login", username="2026000", password="wrong-pass"
            ).status_code,
            401,
        )
        self.assertEqual(
            self.send(
                self.a, "account/login", username="2026000", password="classroom-demo"
            ).status_code,
            200,
        )
        self.assertEqual(change(self.a, "Ban", 0), 403)
        self.assertEqual(change(self.a, "Make admin", 1), 200)
        self.assertEqual(self.hub(self.b)["user"]["role"], "Admin")
        self.assertEqual(change(self.b, "Make admin"), 403)
        self.assertEqual(change(self.b, "Ban", 0), 403)
        self.assertEqual(change(self.b, "Ban", 1), 403)
        self.assertEqual(change(self.b, "Ban", reason=" "), 400)
        self.assertEqual(change(self.b, "Ban"), 200)
        self.assertEqual(change(self.a, "Make admin"), 403)
        guest = self.app.test_client()
        login = {"username": "2026002", "password": "classroom-demo"}
        self.assertEqual(self.send(guest, "account/login", **login).status_code, 403)
        self.assertEqual(change(self.b, "Unban"), 200)
        self.assertFalse(self.hub(self.c)["user"])
        self.assertEqual(self.send(guest, "account/login", **login).status_code, 200)
        self.assertEqual(change(self.a, "Remove admin", 1), 200)
        self.assertEqual(change(self.b, "Ban"), 403)
        log = self.a.get("/api/admin")
        self.assertNotIn(b"password_hash", log.data)
        self.assertEqual(len(log.json["history"]), 5)

    def test_password_rotation(self):
        other = self.app.test_client()
        login = {"username": "2026000", "password": "classroom-demo"}
        self.send(other, "account/login", **login)
        self.assertEqual(
            self.send(
                self.a, "password", current="oops", new="new-password"
            ).status_code,
            403,
        )
        self.assertEqual(
            self.send(
                self.a, "password", current="classroom-demo", new="new-password"
            ).status_code,
            200,
        )
        self.assertFalse(self.hub(other)["user"])
        self.assertTrue(self.hub(self.a)["user"])
        self.assertEqual(self.send(other, "account/login", **login).status_code, 401)

    def test_match_before_and_after_and_capacity(self):
        self.send(self.b, "schedule/solo", **self.game)
        self.send(self.a, "schedule/game", **self.game)
        self.send(self.c, "schedule/solo", **self.game)
        for u in [self.b, self.c]:
            self.assertTrue(self.hub(u)["games"][0]["matched"])
            self.assertEqual(self.hub(u)["alerts"][0]["event"], "Match found")
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(
                pool.map(
                    lambda u: self.send(u, "games/1/join").status_code, [self.b, self.c]
                )
            )
        self.assertEqual(sorted(outcomes), [200, 409])
        self.assertEqual(self.hub(self.a)["games"][0]["occupied"], 10)
        self.assertEqual(self.hub(self.a)["alerts"][0]["event"], "Team complete")
        winner = [self.b, self.c][outcomes.index(200)]
        self.assertFalse(self.hub(winner)["requests"])
        self.send(winner, "games/1/leave")
        self.assertEqual(self.hub(self.a)["games"][0]["occupied"], 9)

    def test_confirmed_game_blocks_overlapping_searches_across_activities(self):
        football = self.send(self.a, "schedule/game", **self.game).json["id"]
        chess = self.game | {"sport": "Chess", "start": "17:30", "finish": "18:30"}
        chess_game = self.send(self.c, "schedule/game", **chess).json["id"]
        self.assertEqual(self.send(self.b, "schedule/solo", **self.game).status_code, 200)
        self.assertEqual(self.send(self.b, "schedule/solo", **chess).status_code, 200)
        self.assertEqual(len(self.hub(self.b)["alerts"]), 2)
        self.assertEqual(self.send(self.b, f"games/{football}/join").status_code, 200)
        self.assertFalse(self.hub(self.b)["requests"])
        self.assertNotIn("Match found", [a["event"] for a in self.hub(self.b)["alerts"]])
        self.assertEqual(self.send(self.b, "schedule/solo", **chess).status_code, 409)
        self.assertEqual(self.send(self.b, f"games/{chess_game}/join").status_code, 409)
        after = chess | {"start": "18:00"}
        self.assertEqual(self.send(self.b, "schedule/solo", **after).status_code, 200)
        self.assertEqual(self.send(self.b, f"games/{football}/leave").status_code, 200)
        self.assertEqual(self.send(self.b, "schedule/solo", **chess).status_code, 200)

    def test_matching_constraints(self):
        self.send(self.a, "schedule/game", **(self.game | {"level": "Advanced"}))
        for kw in [
            {"campus": "Moganshan"},
            {"sport": "Chess"},
            {"level": "Beginner"},
            {"start": "17:30"},
        ]:
            self.send(self.b, "schedule/solo", **(self.game | kw))
        self.assertFalse(self.hub(self.b)["alerts"])
        self.assertEqual(self.send(self.b, "games/1/cancel").status_code, 403)
        self.send(self.b, "games/1/join")
        self.assertEqual(
            self.send(self.b, "schedule/game", **self.game).status_code, 409
        )
        self.send(self.a, "games/1/cancel")
        self.assertTrue(self.hub(self.b)["games"][0]["cancelled"])

    def test_private_and_team_chat(self):
        self.send(self.a, "schedule/game", **self.game)
        rid = self.send(self.b, "contact/game/1").json["id"]
        self.send(self.b, "rooms/" + str(rid), body="你好")
        self.assertEqual(
            self.a.get("/api/rooms/" + str(rid)).json["messages"][0]["body"], "你好"
        )
        self.assertEqual(self.c.get("/api/rooms/" + str(rid)).status_code, 403)
        self.assertEqual(self.b.get("/api/rooms/1").status_code, 403)
        self.send(self.b, "games/1/join")
        self.assertEqual(self.send(self.b, "rooms/1", body="مرحبا").status_code, 200)
        self.send(self.b, "games/1/leave")
        self.assertEqual(self.b.get("/api/rooms/1").status_code, 403)
        self.assertNotIn("2026001", str(self.hub(self.a)))

    def test_content_retries_are_saved_once(self):
        def submit(user, path, key, fields):
            return user.post(
                "/api/" + path, data=fields,
                headers={"X-ZJUT-Request": "1", "X-ZJUT-Request-ID": key},
            )

        post = {
            "kind": "Lost", "title": "Calculator", "campus": "Pingfeng",
            "location": "Library", "event_date": today().isoformat(),
            "category": "Electronics", "description": "Left on a table",
        }
        listing = {
            "title": "Test book", "price": "20", "description": "Course",
            "category": "Books", "campus": "Pingfeng", "condition": "Good",
        }
        post_key, listing_key, message_key = (str(uuid4()) for _ in range(3))
        self.assertEqual(submit(self.a, "posts", post_key, post).status_code, 201)
        self.assertEqual(submit(self.a, "posts", post_key, post).status_code, 409)
        self.assertEqual(len(self.a.get("/api/posts").json["posts"]), 1)
        self.assertEqual(
            submit(self.a, "listings", listing_key, listing | {"price": "mistake"}).status_code, 400
        )
        sale = submit(self.a, "listings", listing_key, listing)
        self.assertEqual(sale.status_code, 200)
        self.assertEqual(submit(self.a, "listings", listing_key, listing).status_code, 409)
        self.assertEqual(len(self.hub(self.a)["listings"]), 1)
        room = self.send(self.b, "contact/listing/" + str(sale.json["id"])).json["id"]
        path = f"rooms/{room}"
        message = {"body": "Is this available?"}
        self.assertEqual(submit(self.b, path, message_key, message).status_code, 200)
        self.assertEqual(submit(self.b, path, message_key, message).status_code, 409)
        self.assertEqual(len(self.a.get("/api/" + path).json["messages"]), 1)
        self.assertEqual(submit(self.b, path, str(uuid4()), message).status_code, 200)
        self.assertEqual(len(self.a.get("/api/" + path).json["messages"]), 2)

    def test_market(self):
        sale = {
            "title": "Test book",
            "price": "39.90",
            "description": "Course",
            "category": "Books",
            "campus": "Moganshan",
            "condition": "Good",
        }
        for price in ["1.234", "-1", "nan", "€45"]:
            self.assertEqual(
                self.send(self.a, "listings", **(sale | {"price": price})).status_code,
                400,
            )
        self.send(self.a, "listings", **sale)
        self.assertEqual(self.hub(self.b)["listings"][0]["price_fen"], 3990)
        self.assertFalse(self.hub(self.app.test_client())["listings"])
        self.assertEqual(self.send(self.b, "listings/1/delete").status_code, 403)
        self.send(self.b, "listings/1/save")
        self.assertEqual(self.send(self.b, "contact/listing/1").status_code, 200)
        self.send(self.a, "listings/1/sold")
        self.assertTrue(self.hub(self.b)["listings"][0]["sold"])
        self.assertFalse(self.hub(self.c)["listings"])
        self.send(self.a, "listings/1/reopen")
        self.assertTrue(self.hub(self.c)["listings"])
        self.send(self.a, "listings/1/delete")
        self.assertFalse(self.hub(self.b)["listings"])

    def test_lost_matches(self):
        p = {
            "title": "Bag",
            "kind": "Lost",
            "description": "black",
            "location": "Gate",
            "campus": "Pingfeng",
            "event_date": today().isoformat(),
            "category": "Bags",
            "contact": "Gate",
        }
        self.send(self.a, "posts", **p)
        self.send(self.b, "posts", **(p | {"kind": "Found"}))
        self.assertEqual(self.hub(self.a)["alerts"][0]["target"], 2)
        self.assertEqual(self.hub(self.b)["alerts"][0]["target"], 1)
        self.assertFalse(self.hub(self.c)["alerts"])

    def test_item_messages_are_private_and_scoped_to_each_post(self):
        for kind in ("Lost", "Found"):
            post_id = self.send(
                self.a,
                "posts",
                title="Keys",
                kind=kind,
                category="Keys",
                campus="Pingfeng",
                location="Field",
                event_date=today().isoformat(),
                description="Blue ring",
            ).json["id"]
            post = self.b.get(f"/api/posts/{post_id}").json
            self.assertEqual(post["name"], "Student 0")
            self.assertEqual(post["contact"], "")
            self.check_private_chat(f"post/{post_id}", "report_kind", kind)
        sale = self.send(
            self.a,
            "listings",
            title="Lamp",
            price="39.90",
            description="Green",
            category="Dorm",
            campus="Pingfeng",
            condition="Good",
        )
        self.check_private_chat(f"listing/{sale.json['id']}", "price_fen", 3990)
        self.assertEqual(len(self.hub(self.a)["rooms"]), 3)

    def check_private_chat(self, target, field, value):
        route = "contact/" + target
        self.assertEqual(self.send(self.a, route).status_code, 403)
        rid = self.send(self.b, route).json["id"]
        self.assertEqual(self.send(self.b, route).json["id"], rid)
        self.assertNotIn(rid, [r["id"] for r in self.hub(self.a)["rooms"]])
        path = f"rooms/{rid}"
        self.assertEqual(self.send(self.b, path, body="Hello").status_code, 200)
        recipient = self.hub(self.a)["rooms"][0]
        self.assertEqual(recipient[field], value)
        self.assertTrue(recipient["unread"])
        self.assertFalse(self.hub(self.c)["rooms"])
        self.assertEqual(self.c.get("/api/" + path).status_code, 403)
        self.assertEqual(self.send(self.c, path, body="Other").status_code, 403)
        self.send(self.a, path, body="你好")
        conversation = self.b.get("/api/" + path).json["messages"]
        self.assertEqual([m["body"] for m in conversation], ["Hello", "你好"])
        self.assertEqual([m["mine"] for m in conversation], [1, 0])
