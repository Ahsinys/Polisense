import sqlite3
from datetime import timedelta

import pytest

from backend import auth
from backend.app import create_app
from backend.auth import (
    auth_bp, check_password_policy, create_admin, hash_password, init_auth_table,
    validate_login_input, verify_admin_login,
)

GOOD = "Admin@1234"


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    init_auth_table(c)
    create_admin(c, "admin@polisense.pk", GOOD)
    yield c
    c.close()


# ---- validation ------------------------------------------------------------
def test_required_messages():
    assert validate_login_input("", "x") == {"email": "Email is required"}
    assert validate_login_input("a@b.com", "") == {"password": "Password is required"}
    assert validate_login_input("not-an-email", "x") == {"email": "Enter a valid email"}
    assert validate_login_input("a@b.com", "x") == {}


@pytest.mark.parametrize("pw", ["Sh1!", "nouppercase1!", "NOLOWERCASE1!", "NoDigits!!", "NoSpecial123", "A1!a" * 6])
def test_weak_passwords_rejected(pw):
    with pytest.raises(ValueError):
        check_password_policy(pw)


def test_hash_is_bcrypt_and_empty_rejected():
    h = hash_password(GOOD)
    assert h.startswith("$2") and len(h) == 60
    with pytest.raises(ValueError):
        hash_password("")


# ---- login -------------------------------------------------------------------
def test_valid_login(conn):
    admin_id, msg = verify_admin_login(conn, "admin@polisense.pk", GOOD)
    assert admin_id is not None and msg is None


def test_wrong_password_and_unknown_email_look_the_same(conn):
    assert verify_admin_login(conn, "admin@polisense.pk", "Wrong@1234") == (None, "Invalid credentials")
    assert verify_admin_login(conn, "nobody@polisense.pk", GOOD) == (None, "Invalid credentials")


def test_lockout_after_five_failures_then_unlocks(conn, monkeypatch):
    for _ in range(5):
        verify_admin_login(conn, "admin@polisense.pk", "Wrong@1234")
    admin_id, msg = verify_admin_login(conn, "admin@polisense.pk", GOOD)  # correct password, but locked
    assert admin_id is None and "locked" in msg.lower()
    later = auth._now() + timedelta(minutes=16)
    monkeypatch.setattr(auth, "_now", lambda: later)
    admin_id, msg = verify_admin_login(conn, "admin@polisense.pk", GOOD)
    assert admin_id is not None


# ---- HTTP layer ----------------------------------------------------------------
@pytest.fixture
def client(tmp_path):
    db = str(tmp_path / "t.sqlite3")
    app = create_app({"TESTING": True, "DATABASE": db, "SECRET_KEY": "test"})
    if "auth" not in app.blueprints:
        app.register_blueprint(auth_bp)
    c = sqlite3.connect(db)
    init_auth_table(c)
    create_admin(c, "admin@polisense.pk", GOOD)
    c.close()
    return app.test_client()


def _login(client):
    return client.post("/api/admin/login", json={"email": "admin@polisense.pk", "password": GOOD})


def test_me_without_session_is_401(client):
    assert client.get("/api/admin/me").status_code == 401


def test_login_then_me_then_logout(client):
    resp = _login(client)
    assert resp.status_code == 200
    csrf = resp.get_json()["csrf"]
    assert client.get("/api/admin/me").status_code == 200
    assert client.post("/api/admin/logout").status_code == 403          # no CSRF token
    assert client.post("/api/admin/logout", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert client.get("/api/admin/me").status_code == 401


def test_bad_login_is_401_with_message(client):
    resp = client.post("/api/admin/login", json={"email": "admin@polisense.pk", "password": "Nope@1234"})
    assert resp.status_code == 401 and resp.get_json()["error"] == "Invalid credentials"


def test_session_expires_after_30_minutes_idle(client, monkeypatch):
    _login(client)
    later = auth._now() + timedelta(minutes=31)
    monkeypatch.setattr(auth, "_now", lambda: later)
    assert client.get("/api/admin/me").status_code == 401


def test_very_long_or_non_text_input_is_rejected_cleanly(client):
    for body in ({"email": "admin@polisense.pk", "password": "A" * 100},
                 {"email": 123, "password": GOOD}):
        resp = client.post("/api/admin/login", json=body)
        assert resp.status_code == 401 and resp.get_json()["error"] == "Invalid credentials"


def test_session_cookie_is_protected_and_me_returns_the_csrf_token(client):
    resp = _login(client)
    cookie = resp.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert client.get("/api/admin/me").get_json()["csrf"] == resp.get_json()["csrf"]
