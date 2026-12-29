"""Teste T18: locațiile favorite (baza de date simulată)."""
import uuid
from datetime import datetime

import psycopg
import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.api import favorites as favorites_api
from app.config import TestConfig

ANA, DAN = str(uuid.uuid4()), str(uuid.uuid4())
BODY = {"name": " Acasă ", "lon": 26.1025, "lat": 44.4355, "address": "Piața Universității"}


@pytest.fixture
def app():
    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth(app):
    def headers(user_id):
        with app.app_context():
            return {"Authorization": f"Bearer {create_access_token(identity=user_id)}"}
    return headers


@pytest.fixture
def table(monkeypatch):
    """Tabela favorites simulată în memorie (duplicat = aceleași coordonate)."""
    rows: list[dict] = []

    def fake_query(sql, params=None, one=False):
        if "INSERT INTO favorites" in sql:
            lon, lat, user_id, name, address, _, _ = params
            if any(r["user_id"] == user_id and (r["lon"], r["lat"]) == (lon, lat) for r in rows):
                return None
            rows.append({"id": uuid.uuid4(), "user_id": user_id, "name": name, "address": address,
                         "lon": lon, "lat": lat, "created_at": datetime(2026, 12, 29, 10, 0)})
            return rows[-1]
        if sql.startswith("DELETE"):
            found = next((r for r in rows if r["id"] == params[0] and r["user_id"] == params[1]), None)
            if found:
                rows.remove(found)
            return found
        return [r for r in rows if r["user_id"] == params[0]]

    monkeypatch.setattr(favorites_api, "query", fake_query)
    return rows


def test_add_list_and_delete(client, auth, table):
    res = client.post("/api/favorites", json=BODY, headers=auth(ANA))
    assert res.status_code == 201
    created = res.get_json()
    assert created["name"] == "Acasă"
    assert (created["lon"], created["lat"]) == (26.1025, 44.4355)
    assert created["created_at"] == "2026-12-29T10:00:00Z"
    assert "user_id" not in created

    assert client.get("/api/favorites", headers=auth(ANA)).get_json() == [created]
    assert client.delete(f"/api/favorites/{created['id']}", headers=auth(ANA)).status_code == 204
    assert client.get("/api/favorites", headers=auth(ANA)).get_json() == []


def test_users_only_access_their_own_favorites(client, auth, table):
    fav = client.post("/api/favorites", json=BODY, headers=auth(ANA)).get_json()
    assert client.get("/api/favorites", headers=auth(DAN)).get_json() == []
    assert client.delete(f"/api/favorites/{fav['id']}", headers=auth(DAN)).status_code == 404
    assert len(table) == 1
    assert client.post("/api/favorites", json=BODY, headers=auth(DAN)).status_code == 201


def test_duplicate_location_returns_409(client, auth, table):
    client.post("/api/favorites", json=BODY, headers=auth(ANA))
    res = client.post("/api/favorites", json={**BODY, "name": "Altfel"}, headers=auth(ANA))
    assert res.status_code == 409


@pytest.mark.parametrize("change", [
    {"name": "  "}, {"name": "x" * 101}, {"address": "x" * 256},
    {"lon": None}, {"lon": 23.6, "lat": 46.77},
])
def test_invalid_data_returns_400(client, auth, table, change):
    assert client.post("/api/favorites", json={**BODY, **change}, headers=auth(ANA)).status_code == 400
    assert table == []


def test_deleted_account_returns_401(client, auth, monkeypatch):
    def fail(*_args, **_kwargs):
        raise psycopg.errors.ForeignKeyViolation("user_id")
    monkeypatch.setattr(favorites_api, "query", fail)
    assert client.post("/api/favorites", json=BODY, headers=auth(ANA)).status_code == 401


def test_invalid_id_returns_404(client, auth, table):
    assert client.delete("/api/favorites/abc", headers=auth(ANA)).status_code == 404


def test_requires_authentication(client):
    assert client.post("/api/favorites", json=BODY).status_code == 401
    assert client.delete(f"/api/favorites/{uuid.uuid4()}").status_code == 401
