import io
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from PIL import Image

from app import create_app, today


class BoardTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.app = create_app(self.folder, demo=False)
        self.app.testing = True
        self.a = self.app.test_client()
        self.b = self.app.test_client()
        self.creds = {
            "username": "2026001",
            "password": "classroom-test",
            "name": "Test",
            "campus": "Pingfeng",
        }
        self.send(self.a, "account/register", **self.creds)
        self.send(self.b, "account/register", **(self.creds | {"username": "2026002"}))
        self.fields = {
            "kind": "Lost",
            "title": "AirPods Pro",
            "category": "Electronics",
            "campus": "Pingfeng",
            "location": "图书馆 Library",
            "description": "White case",
            "contact": "Pickup desk",
            "event_date": today().isoformat(),
        }

    def send(self, client, path, **data):
        return client.post("/api/" + path, data=data, headers={"X-ZJUT-Request": "1"})

    def test_search_and_persistence(self):
        self.assertEqual(self.send(self.a, "posts", **self.fields).status_code, 201)
        other = create_app(self.folder).test_client()
        self.send(other, "account/login", **self.creds)
        rows = other.get(
            "/api/posts?q=图书馆+AIRPODS&kind=Lost&campus=Pingfeng&category=Electronics"
        ).json["posts"]
        self.assertEqual(len(rows), 1)
        self.assertNotIn("contact", rows[0])
        self.assertEqual(other.get("/api/posts?kind=Found").json["posts"], [])
        self.assertEqual(other.get("/api/posts?q=%25").json["posts"], [])
        self.assertEqual(other.get("/api/posts/1").json["contact"], "Pickup desk")

    def test_password_lockout_shared_by_concurrent_attempts_and_restarts(self):
        demo_id = "TestLockout"
        credentials = self.creds | {"username": demo_id}
        self.assertEqual(
            self.send(self.app.test_client(), "account/register", **credentials).status_code, 200
        )
        base_time = int(time.time())

        def failed_sign_in(index):
            client = self.app.test_client()
            username = demo_id.lower() if index % 2 else demo_id.upper()
            return self.send(client, "account/login", username=username, password="wrong-demo-pass")

        with patch("app.time") as clock:
            clock.time.return_value = base_time
            with ThreadPoolExecutor(6) as pool:
                failures = list(pool.map(failed_sign_in, range(6)))
            self.assertEqual(sorted(f.status_code for f in failures), [401] * 4 + [429] * 2)
            restarted = create_app(self.folder, demo=False).test_client()
            clock.time.return_value += 30
            blocked = self.send(restarted, "account/login", **credentials)
            self.assertEqual(blocked.status_code, 429)
            self.assertEqual(blocked.headers["Retry-After"], "30")
            self.assertEqual(
                self.send(self.app.test_client(), "account/login", **self.creds).status_code, 200
            )
            clock.time.return_value += 30
            self.assertEqual(self.send(restarted, "account/login", **credentials).status_code, 200)

    def test_ownership_and_return(self):
        self.send(self.a, "posts", **self.fields)
        for path in ("posts/1", "posts/1/resolve", "posts/1/delete", "posts/1/reopen"):
            self.assertEqual(self.send(self.b, path, **self.fields).status_code, 403)
        self.send(self.b, "posts/1/save")
        self.send(self.a, "posts/1/resolve")
        self.assertNotIn("contact", self.b.get("/api/posts/1").json)
        self.assertFalse(self.b.get("/api/posts").json["posts"])
        self.assertEqual(
            self.b.get("/api/posts?view=saved").json["posts"][0]["resolved"], 1
        )
        self.assertEqual(
            self.a.get("/api/posts?view=mine").json["posts"][0]["saved"], 0
        )
        self.send(self.a, "posts/1/reopen")
        self.assertTrue(self.b.get("/api/posts").json["posts"])
        self.send(self.a, "posts/1/delete")
        self.assertFalse(self.b.get("/api/posts?view=saved").json["posts"])
        self.assertEqual(self.b.get("/api/posts/1").status_code, 404)

    def test_account_transfer(self):
        creds = self.creds
        self.send(self.a, "posts", **self.fields)
        self.send(self.a, "posts/1/save")
        self.send(self.a, "account/logout")
        self.assertEqual(self.a.get("/api/posts/1").status_code, 401)
        self.send(self.b, "account/logout")
        self.assertEqual(
            self.send(self.b, "account/register", **creds).status_code, 409
        )
        self.assertEqual(
            self.send(
                self.b,
                "account/login",
                username=creds["username"],
                password="incorrect",
            ).status_code,
            401,
        )
        self.send(self.b, "account/login", **creds)
        self.assertTrue(self.b.get("/api/posts/1").json["mine"])
        self.assertEqual(self.b.get("/api/posts?view=saved").json["posts"][0]["id"], 1)

    def test_validation(self):
        self.assertEqual(self.a.post("/api/posts", data=self.fields).status_code, 403)
        for invalid in [
            {"title": " "},
            {"title": "x" * 71},
            {"event_date": "2999-01-01"},
            {"category": ""},
            {"kind": "Other"},
            {"campus": "Unknown"},
            {"photo": (io.BytesIO(b"not a picture"), "x.jpg")},
        ]:
            self.assertEqual(
                self.send(self.a, "posts", **(self.fields | invalid)).status_code, 400
            )
        self.assertFalse(self.a.get("/api/posts").json["posts"])

    def test_photo_and_edit(self):
        image = io.BytesIO()
        Image.new("RGB", (2000, 1000), "blue").save(image, format="PNG")
        image.seek(0)
        self.send(self.a, "posts", **self.fields, photo=(image, "test.png"))
        response = self.b.get("/api/posts/1/photo")
        self.assertEqual(response.mimetype, "image/webp")
        self.assertEqual(Image.open(io.BytesIO(response.data)).size, (1400, 700))
        self.fields["kind"] = "Found"
        self.send(self.a, "posts/1", **self.fields)
        self.assertTrue(self.b.get("/api/posts/1").json["has_photo"])
        self.send(self.a, "posts/1", **self.fields, remove="1")
        self.assertFalse(self.b.get("/api/posts/1").json["has_photo"])

    def test_remove_samples(self):
        with tempfile.TemporaryDirectory() as folder:
            demo = create_app(folder)
            client = demo.test_client()
            self.send(client, "account/register", **self.creds)
            self.send(client, "posts", **self.fields)
            self.assertEqual(len(client.get("/api/posts").json["posts"]), 10)
            result = demo.test_cli_runner().invoke(args=["remove-samples"])
            self.assertEqual(result.exit_code, 0)
            self.assertEqual(len(client.get("/api/posts").json["posts"]), 1)
