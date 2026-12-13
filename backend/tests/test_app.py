import pytest

from app import create_app
from app.config import TestConfig


@pytest.fixture
def client():
    return create_app(TestConfig).test_client()


def test_health_responds(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["api"] == "ok"


@pytest.mark.parametrize("method,path", [
    ("get", "/api/analyses"),
    ("get", "/api/favorites"),
    ("get", "/api/auth/me"),
    ("post", "/api/admin/pois"),
])
def test_protected_endpoints_require_jwt(client, method, path):
    res = getattr(client, method)(path)
    assert res.status_code == 401


def test_admin_requires_admin_role(client):
    from flask_jwt_extended import create_access_token
    with client.application.app_context():
        token = create_access_token(identity="u1", additional_claims={"role": "user"})
    res = client.post("/api/admin/pois", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 403
    assert res.get_json()["error"]["code"] == "forbidden"


def test_unknown_route_returns_json_404(client):
    res = client.get("/api/nu-exista")
    assert res.status_code == 404
    assert "error" in res.get_json()


def test_skeleton_endpoint_returns_501(client):
    res = client.get("/api/neighborhoods")
    assert res.status_code == 501
