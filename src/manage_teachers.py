import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import secrets


def main():
    parser = argparse.ArgumentParser(description="Add or update a teacher account")
    parser.add_argument("username")
    username = parser.parse_args().username
    password = getpass.getpass("Password: ")
    if not password or password != getpass.getpass("Confirm password: "):
        parser.error("Passwords must be nonempty and match")

    teachers_file = Path(os.environ.get("TEACHERS_FILE", Path(__file__).parent / "teachers.json"))
    teachers = json.loads(teachers_file.read_text(encoding="utf-8")) if teachers_file.exists() else {}
    salt = secrets.token_bytes(16)
    teachers[username] = {
        "salt": salt.hex(),
        "password_hash": hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000).hex(),
    }
    descriptor = os.open(teachers_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        os.chmod(teachers_file, 0o600)
        json.dump(teachers, file, indent=2)
        file.write("\n")
    print(f"Teacher account saved in {teachers_file}")


if __name__ == "__main__":
    main()