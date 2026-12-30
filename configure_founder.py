"""Generate a local-only release configuration."""

import hashlib
import json
import secrets
from getpass import getpass
from pathlib import Path

from werkzeug.security import generate_password_hash


def configure(student, name, campus, password):
    if (
        not student.isascii()
        or not student.isalnum()
        or not 4 <= len(student) <= 24
        or not 8 <= len(password) <= 128
    ):
        raise ValueError("Invalid student ID or password length")
    salt = secrets.token_hex(16)
    target = Path(".dev/founder.json")
    target.parent.mkdir(exist_ok=True)
    target.write_text(
        json.dumps(
            {
                "salt": salt,
                "id": hashlib.sha256(
                    (salt + "|" + student.lower()).encode()
                ).hexdigest(),
                "verifier": generate_password_hash(password, method="scrypt:65536:8:1"),
                "name": name,
                "campus": campus,
            }
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    configure(
        input("Student ID ").strip(),
        input("Name ").strip(),
        "Pingfeng",
        getpass("Classroom app password "),
    )
