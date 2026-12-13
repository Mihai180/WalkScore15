"""Teste T07: înregistrare, autentificare JWT, utilizatorul curent (baza de date simulată)."""
import bcrypt
import psycopg
import pytest

from app import create_app
from app.api import auth as auth_api
from app.config import TestConfig

USER_ID = "7d6f1a52-3c1e-4a57-9d9a-111111111111"


@pytest.fixture
def client():
    return create_app(TestConfig).test_client()


@pytest.fixture
def fake_users(monkeypatch):
    """Tabela users simulată în memorie (înlocuiește app.api.auth.query)."""
    users: dict[str, dict] = {}

    def fake_query(sql, params=None, one=False):
        if sql.lstrip().startswith("INSERT INTO users"):
            name, email, password_hash = params
            if email in users:
                raise psycopg.errors.UniqueViolation("duplicate key")
            users[email] = {"id": USER_ID, "name": name, "email": email, "role": "user",
                            "password_hash": password_hash}
            return users[email]
        if "WHERE email" in sql:
            return users.get(params[0])
        if "WHERE id" in sql:
            return next((u for u in users.values() if u["id"] == params[0]), None)
        raise AssertionError(f"SQL neașteptat: {sql}")

    monkeypatch.setattr(auth_api, "query", fake_query)
    return users


def _register(client, **overrides):
    body = {"name": "Ana Popescu", "email": "Ana@Example.com", "password": "parola123", **overrides}
    return client.post("/api/auth/register", json=body)


def test_register_creates_user_with_bcrypt_hash_and_returns_token(client, fake_users):
    res = _register(client)
    assert res.status_code == 201
    body = res.get_json()
    assert body["access_token"]
    assert body["user"] == {"id": USER_ID, "name": "Ana Popescu", "email": "ana@example.com", "role": "user"}
    stored = fake_users["ana@example.com"]["password_hash"]
    assert stored != "parola123" and bcrypt.checkpw(b"parola123", stored.encode())


@pytest.mark.parametrize("field,value", [
    ("name", "A"),
    ("email", "nu-e-email"),
    ("password", "scurt1"),
    ("password", "faracifre"),
])
def test_register_validation_errors(client, fake_users, field, value):
    res = _register(client, **{field: value})
    assert res.status_code == 400
    assert field in res.get_json()["error"]["details"]


def test_register_duplicate_email_returns_409(client, fake_users):
    assert _register(client).status_code == 201
    res = _register(client, email="ana@example.com")
    assert res.status_code == 409


def test_login_success_and_me(client, fake_users):
    _register(client)
    res = client.post("/api/auth/login", json={"email": "ana@example.com", "password": "parola123"})
    assert res.status_code == 200
    token = res.get_json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["email"] == "ana@example.com"


@pytest.mark.parametrize("email,password", [
    ("ana@example.com", "gresita123"),
    ("altcineva@example.com", "parola123"),
])
def test_login_wrong_credentials_returns_401(client, fake_users, email, password):
    _register(client)
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 401
    assert res.get_json()["error"]["message"] == "Date de autentificare incorecte"


def test_login_missing_fields_returns_400(client, fake_users):
    assert client.post("/api/auth/login", json={"email": ""}).status_code == 400
    assert client.post("/api/auth/login", data="nu e json").status_code == 400


def test_token_contains_role_claim(client, fake_users):
    from flask_jwt_extended import decode_token
    token = _register(client).get_json()["access_token"]
    with client.application.app_context():
        claims = decode_token(token)
    assert claims["sub"] == USER_ID and claims["role"] == "user"
