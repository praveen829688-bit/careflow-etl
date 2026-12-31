import hashlib
import os
import sqlite3
from datetime import datetime

DB_PATH = "careflow_warehouse.db"


def hash_password(password: str, salt: str = None) -> tuple[str, str]:
    if salt is None:
        salt = os.urandom(16).hex()
    hashed = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return hashed, salt


def init_auth_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS app_users (
            username TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    default_users = [
        ("admin", "Praveen P (Admin)", "admin", "admin123"),
        ("engineer", "Data Engineer", "data_engineer", "eng123"),
        ("analyst", "Hospital Analyst", "analyst", "analyst123"),
    ]
    for username, full_name, role, pwd in default_users:
        exists = conn.execute("SELECT 1 FROM app_users WHERE username = ?", (username,)).fetchone()
        if not exists:
            p_hash, salt = hash_password(pwd)
            conn.execute(
                "INSERT INTO app_users (username, full_name, role, password_hash, salt, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (username, full_name, role, p_hash, salt, now),
            )
    conn.commit()
    conn.close()


def verify_user(username: str, password: str) -> dict | None:
    init_auth_db()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT username, full_name, role, password_hash, salt FROM app_users WHERE username = ?",
        (username.strip().lower(),),
    ).fetchone()
    conn.close()
    if not row:
        return None
    u_name, full_name, role, stored_hash, salt = row
    calc_hash, _ = hash_password(password, salt)
    if calc_hash == stored_hash:
        return {"username": u_name, "full_name": full_name, "role": role}
    return None


def register_user(username: str, full_name: str, password: str, role: str = "analyst") -> tuple[bool, str]:
    init_auth_db()
    username = username.strip().lower()
    if not username or not password or not full_name.strip():
        return False, "All fields are required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    conn = sqlite3.connect(DB_PATH)
    if conn.execute("SELECT 1 FROM app_users WHERE username = ?", (username,)).fetchone():
        conn.close()
        return False, "Username already exists."
    p_hash, salt = hash_password(password)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO app_users (username, full_name, role, password_hash, salt, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (username, full_name.strip(), role, p_hash, salt, now),
    )
    conn.commit()
    conn.close()
    return True, "Account created! You can now sign in."
