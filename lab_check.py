"""Reproducible, in-process desktop lab check. Uses only temporary SQLite data."""

import sqlite3
import tempfile
import time
from pathlib import Path
from statistics import mean

from app import create_app
from matchmaking import native


def run():
    with tempfile.TemporaryDirectory() as folder:
        app = create_app(folder, demo=False)
        client = app.test_client()
        headers = {"X-ZJUT-Request": "1"}
        res = client.post(
            "/api/account/register",
            headers=headers,
            data={
                "username": "2026001",
                "name": "Sam",
                "password": "sample-demo",
                "campus": "Pingfeng",
            },
        )
        assert res.status_code == 200
        start = int(time.time()) + 86400
        with sqlite3.connect(Path(folder) / "finds.sqlite3") as db:
            db.execute("INSERT INTO accounts VALUES('host','2026002','demo-only')")
            db.execute("INSERT INTO profiles VALUES('host','Lin','Pingfeng')")
            db.executemany(
                """INSERT INTO games(host,sport,campus,location,start,finish,level,initial,capacity,notes)
              VALUES ('host','Football','Pingfeng','Field 1',?,?,'Any level',9,10,'')""",
                [(start + i * 7200, start + i * 7200 + 3600) for i in range(1000)],
            )
        db.close()
        elapsed = []
        for i in range(1, 1001):
            stamp = time.perf_counter()
            result = client.post(f"/api/games/{i}/join", headers=headers)
            elapsed.append(time.perf_counter() - stamp)
            assert result.status_code == 200
        with sqlite3.connect(Path(folder) / "finds.sqlite3") as db:
            assert db.execute("SELECT COUNT(*) FROM players").fetchone()[0] == 1000
        db.close()
        print(
            f"1000 sequential bookings in {sum(elapsed):.2f} s, mean {mean(elapsed) * 1000:.2f} ms, p95 {sorted(elapsed)[949] * 1000:.2f} ms"
        )
        samples = []
        for _ in range(20):
            stamp = time.perf_counter()
            assert client.get("/api/hub").status_code == 200
            samples.append(time.perf_counter() - stamp)
        print(
            f"20 hub reads, mean {mean(samples) * 1000:.2f} ms. Rust loaded: {native is not None}"
        )


if __name__ == "__main__":
    run()
