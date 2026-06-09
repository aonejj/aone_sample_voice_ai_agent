import sqlite3
import hashlib
import secrets
import time
from typing import Optional

DB_PATH = "voice_agent.db"
TOKEN_EXPIRE_SECONDS = 60 * 60 * 24  # 24시간

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    print("init_db")
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS tokens (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
    """)
    conn.commit()
    conn.close()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username: str, password: str) -> dict:
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, hash_password(password), int(time.time()))
        )
        conn.commit()
        return {"ok": True}
    except sqlite3.IntegrityError:
        return {"ok": False, "error": "이미 존재하는 사용자입니다"}
    finally:
        conn.close()

def login_user(username: str, password: str) -> dict:
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id FROM users WHERE username=? AND password_hash=?",
            (username, hash_password(password))
        ).fetchone()
        if not row:
            return {"ok": False, "error": "아이디 또는 비밀번호가 틀렸습니다"}
        
        token = secrets.token_hex(32)
        expires_at = int(time.time()) + TOKEN_EXPIRE_SECONDS
        conn.execute(
            "INSERT INTO tokens (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, row["id"], expires_at)
        )
        conn.commit()
        return {"ok": True, "token": token, "username": username}
    finally:
        conn.close()

def verify_token(token: str) -> Optional[dict]:
    conn = get_db()
    try:
        row = conn.execute(
            """SELECT t.user_id, u.username FROM tokens t
               JOIN users u ON u.id = t.user_id
               WHERE t.token=? AND t.expires_at > ?""",
            (token, int(time.time()))
        ).fetchone()
        if not row:
            return None
        return {"user_id": row["user_id"], "username": row["username"]}
    finally:
        conn.close()

def save_chat(user_id: int, role: str, content: str):
    conn = get_db()
    conn.execute(
        "INSERT INTO chat_history (user_id, role, content, created_at) VALUES (?, ?, ?, ?)",
        (user_id, role, content, int(time.time()))
    )
    conn.commit()
    conn.close()

def get_chat_history(user_id: int) -> list:
    conn = get_db()
    rows = conn.execute(
        "SELECT role, content, created_at FROM chat_history WHERE user_id=? ORDER BY created_at ASC",
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
