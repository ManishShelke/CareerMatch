"""Authentication, authorization, password reset, and account deletion tests."""

from __future__ import annotations


def test_register_login_me_logout(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "student@example.com", "password": "Password123", "full_name": "Priya Nair"},
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["user"]["email"] == "student@example.com"
    assert data["user"]["name"] == "Priya Nair"
    assert "access_token" in data

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"email": "student@example.com", "password": "Password123"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad = client.post(
        "/api/auth/login",
        json={"email": "student@example.com", "password": "WrongPassword9"},
    )
    assert bad.status_code == 401

    # Me works via session cookie
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "student@example.com"

    # Logout clears cookie
    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    me_after = client.get("/api/auth/me")
    assert me_after.status_code == 401


def test_password_validation(client):
    weak = client.post(
        "/api/auth/register",
        json={"email": "weak@example.com", "password": "onlyletters"},
    )
    assert weak.status_code == 422


def test_password_reset_flow(client):
    client.post(
        "/api/auth/register",
        json={"email": "resetme@example.com", "password": "OldPassword1"},
    )
    req = client.post("/api/auth/password-reset/request", json={"email": "resetme@example.com"})
    assert req.status_code == 200
    dev_token = req.json().get("dev_reset_token")
    assert dev_token is not None

    confirm = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": dev_token, "new_password": "NewPassword2"},
    )
    assert confirm.status_code == 200

    # Reusing same token fails
    reuse = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": dev_token, "new_password": "AnotherPassword3"},
    )
    assert reuse.status_code == 400

    # Login with new password succeeds
    login = client.post(
        "/api/auth/login",
        json={"email": "resetme@example.com", "password": "NewPassword2"},
    )
    assert login.status_code == 200


def test_account_deletion_removes_user(client):
    client.post(
        "/api/auth/register",
        json={"email": "delete@example.com", "password": "Password123"},
    )
    res = client.delete("/api/auth/account")
    assert res.status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    login = client.post(
        "/api/auth/login",
        json={"email": "delete@example.com", "password": "Password123"},
    )
    assert login.status_code == 401
