"""US-16 / POLI-24: secure admin login (backend).

Rules (SRS v1.1, Section 5.3, US-16):
  * email + password required: '[Field Name] is required'
  * wrong email OR wrong password: 'Invalid credentials' (never say which one)
  * 5 failed attempts lock the account for 15 minutes
  * sessions expire after 30 minutes idle; logout button
  * cookies HttpOnly + SameSite (+ Secure in production); CSRF token on state changes
  * passwords hashed with bcrypt; secrets from environment variables
"""
from __future__ import annotations

import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
from flask import Blueprint, current_app, jsonify, request, session

MAX_FAILED = 5
LOCK_MINUTES = 15
IDLE_MINUTES = 30

SCHEMA = """
CREATE TABLE IF NOT EXISTS admins (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    email           TEXT    NOT NULL UNIQUE,
    password_hash   TEXT    NOT NULL,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    TEXT
);
"""

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _now() -> datetime:  # separate function so tests can replace it
    return datetime.now(timezone.utc)


def init_auth_table(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


# ---------- validation and hashing ----------------------------------------
def validate_login_input(email: str | None, password: str | None) -> dict:
    """Return {field: message}. Empty dict means the input is acceptable."""
    errors = {}
    if not (email or "").strip():
        errors["email"] = "Email is required"
    elif not EMAIL_RE.match(email.strip()):
        errors["email"] = "Enter a valid email"
    if not password:
        errors["password"] = "Password is required"
    return errors


def check_password_policy(password: str) -> None:
    """8-20 characters with upper, lower, digit and special character."""
    problems = []
    if not 8 <= len(password) <= 20:
        problems.append("8 to 20 characters")
    if not re.search(r"[A-Z]", password):
        problems.append("an uppercase letter")
    if not re.search(r"[a-z]", password):
        problems.append("a lowercase letter")
    if not re.search(r"\d", password):
        problems.append("a digit")
    if not re.search(r"[^A-Za-z0-9]", password):
        problems.append("a special character")
    if problems:
        raise ValueError("Password needs " + ", ".join(problems))


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("password is required")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def create_admin(conn: sqlite3.Connection, email: str, password: str) -> int:
    check_password_policy(password)
    try:
        cur = conn.execute(
            "INSERT INTO admins (email, password_hash) VALUES (?, ?)",
            (email.strip().lower(), hash_password(password)),
        )
    except sqlite3.IntegrityError as exc:
        raise ValueError("an admin with this email already exists") from exc
    conn.commit()
    return cur.lastrowid


# ---------- login with lockout --------------------------------------------
def verify_admin_login(conn: sqlite3.Connection, email: str, password: str):
    """Return (admin_id, None) on success or (None, message) on failure."""
    if not isinstance(email or "", str) or not isinstance(password or "", str):
        return None, "Invalid credentials"
    errors = validate_login_input(email, password)
    if errors:
        return None, next(iter(errors.values()))
    row = conn.execute(
        "SELECT id, password_hash, failed_attempts, locked_until FROM admins WHERE email = ?",
        (email.strip().lower(),),
    ).fetchone()
    # bcrypt cannot check more than 72 bytes, and no valid password is that long
    if row is None or len(password.encode()) > 72:
        return None, "Invalid credentials"
    admin_id, pw_hash, failed, locked_until = row
    now = _now()
    if locked_until and datetime.fromisoformat(locked_until) > now:
        return None, "Account locked. Try again in 15 minutes."
    if bcrypt.checkpw(password.encode(), pw_hash.encode()):
        conn.execute("UPDATE admins SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (admin_id,))
        conn.commit()
        return admin_id, None
    failed += 1
    lock = None
    if failed >= MAX_FAILED:
        lock = (now + timedelta(minutes=LOCK_MINUTES)).isoformat()
        failed = 0
    conn.execute("UPDATE admins SET failed_attempts = ?, locked_until = ? WHERE id = ?", (failed, lock, admin_id))
    conn.commit()
    return None, "Invalid credentials"


# ---------- Flask part ------------------------------------------------------
auth_bp = Blueprint("auth", __name__, url_prefix="/api/admin")


def _conn() -> sqlite3.Connection:
    return sqlite3.connect(current_app.config["DATABASE"])


def require_admin(view):
    """Server-side check on every privileged endpoint: 401 without a live session."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        admin_id = session.get("admin_id")
        last_seen = session.get("last_seen")
        if not admin_id or not last_seen:
            return jsonify(error="Authentication required"), 401
        if _now() - datetime.fromisoformat(last_seen) > timedelta(minutes=IDLE_MINUTES):
            session.clear()
            return jsonify(error="Session expired"), 401
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            if request.headers.get("X-CSRF-Token") != session.get("csrf"):
                return jsonify(error="Invalid CSRF token"), 403
        session["last_seen"] = _now().isoformat()
        return view(*args, **kwargs)
    return wrapper


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    conn = _conn()
    try:
        admin_id, message = verify_admin_login(conn, data.get("email"), data.get("password"))
    finally:
        conn.close()
    if admin_id is None:
        return jsonify(error=message), 401
    session.clear()
    session["admin_id"] = admin_id
    session["last_seen"] = _now().isoformat()
    session["csrf"] = secrets.token_urlsafe(24)
    return jsonify(ok=True, csrf=session["csrf"])


@auth_bp.post("/logout")
@require_admin
def logout():
    session.clear()
    return jsonify(ok=True)


@auth_bp.get("/me")
@require_admin
def me():
    return jsonify(admin_id=session["admin_id"], csrf=session["csrf"])
