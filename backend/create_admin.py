
import getpass
import sqlite3
from pathlib import Path

from backend.auth import hash_password

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"


def create_admin():
    username = input("Admin username: ").strip()
    email = input("Admin email: ").strip().lower()

    password = getpass.getpass("Admin password: ")
    confirm_password = getpass.getpass("Confirm password: ")

    if not username or not email or not password:
        print("All fields are required.")
        return

    if len(password) < 12:
        print("Password must be at least 12 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute(
            """
            INSERT INTO users (
                username, email, password_hash, role
            )
            VALUES (?, ?, ?, 'Admin')
            """,
            (username, email, hash_password(password))
        )

        conn.commit()
        print("Admin account created successfully.")

    except sqlite3.IntegrityError:
        print("Username or email already exists.")

    finally:
        conn.close()


if __name__ == "__main__":
    create_admin()
