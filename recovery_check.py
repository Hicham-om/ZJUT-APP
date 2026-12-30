"""Run a snapshot and recovery drill using only temporary demonstration data."""

import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from time import perf_counter

from app import create_app


def snapshot(source, target):
    if target.exists() or not source.is_file():
        raise ValueError("Select an existing source and a fresh destination")
    with (
        closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original,
        closing(sqlite3.connect(target)) as backup,
    ):
        original.backup(backup)
        if backup.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise RuntimeError("SQLite integrity check failed")


def drill():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        app = create_app(folder / "live", demo=False)
        login = {"username": "20261111", "password": "offline-demo"}
        headers = {"X-ZJUT-Request": "1"}
        user = app.test_client()
        res = user.post(
            "/api/account/register",
            data=dict(login, name="Sam", campus="Pingfeng"),
            headers=headers,
        )
        assert res.status_code == 200
        snapshot(folder / "live" / "finds.sqlite3", folder / "snapshot.sqlite3")
        # Simulate the original path being unavailable. Reopen under a new
        # directory with a new signing key, so a fresh login is required.
        restored = folder / "restored"
        restored.mkdir()
        started = perf_counter()
        snapshot(folder / "snapshot.sqlite3", restored / "finds.sqlite3")
        client = create_app(restored, demo=False).test_client()
        res = client.post("/api/account/login", data=login, headers=headers)
        assert (
            res.status_code == 200
            and client.get("/api/hub").json["user"]["name"] == "Sam"
        )
        print(
            f"Verified restore, reinitialization and login in {perf_counter() - started:.3f} s"
        )


if __name__ == "__main__":
    drill()
