"""Erorile JWT ies ca 401 în formatul general {"error": {...}}, ca frontend-ul să delogheze utilizatorul."""
from datetime import timedelta

import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.config import TestConfig


@pytest.fixture
def app():
    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()


def _assert_401(res):
    assert res.status_code == 401
    body = res.get_json()
    assert body["error"]["status"] == 401
    assert body["error"]["code"] == "unauthorized"
    assert body["error"]["message"]


def _token(app, **kw):
    with app.app_context():
        return create_access_token(identity="1", additional_claims={"role": "user"}, **kw)


def test_missing_token(client):
    _assert_401(client.get("/api/analyses"))


def test_malformed_token(client):
    _assert_401(client.get("/api/analyses", headers={"Authorization": "Bearer abc.def.ghi"}))


def test_token_signed_with_other_secret():
    other = create_app(type("Other", (TestConfig,), {"JWT_SECRET_KEY": "alt-secret-0123456789-abcdefghijkl"}))
    token = _token(other)
    _assert_401(create_app(TestConfig).test_client().get(
        "/api/analyses", headers={"Authorization": f"Bearer {token}"}))


def test_expired_token(app, client):
    token = _token(app, expires_delta=timedelta(seconds=-1))
    _assert_401(client.get("/api/analyses", headers={"Authorization": f"Bearer {token}"}))


def test_bad_authorization_header(client):
    _assert_401(client.get("/api/analyses", headers={"Authorization": "Token xyz"}))
