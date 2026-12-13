"""Teste T04/T05: geocodificare și analiza zonei accesibile (ArcGIS și baza de date simulate)."""
import pytest

from app import create_app
from app.api import accessibility as acc_api
from app.config import TestConfig
from app.services import arcgis
from app.services.geometry import arcgis_rings_to_multipolygon

# Pătrat ~1 km în centrul Bucureștiului, în sens orar (inel exterior ArcGIS), cu un gol în sens trigonometric
OUTER = [[26.095, 44.430], [26.095, 44.440], [26.110, 44.440], [26.110, 44.430], [26.095, 44.430]]
HOLE = [[26.100, 44.433], [26.103, 44.433], [26.103, 44.436], [26.100, 44.436], [26.100, 44.433]]


@pytest.fixture
def client():
    return create_app(TestConfig).test_client()


# ---------------------------------------------------------------- geometrie

def test_rings_to_multipolygon_handles_outer_ring_and_hole():
    geom = arcgis_rings_to_multipolygon([OUTER, HOLE])
    assert geom.geom_type == "MultiPolygon" and geom.is_valid
    assert len(geom.geoms) == 1 and len(geom.geoms[0].interiors) == 1


def test_rings_to_multipolygon_without_outer_ring_returns_none():
    assert arcgis_rings_to_multipolygon([HOLE]) is None
    assert arcgis_rings_to_multipolygon([]) is None


# ---------------------------------------------------------------- geocodificare

def test_geocode_keeps_only_good_matches_in_bucharest(client, monkeypatch):
    monkeypatch.setattr(arcgis, "geocode", lambda address, max_results=5: [
        {"address": "Piața Romană, București", "score": 100, "lon": 26.0965, "lat": 44.4466, "city": "București"},
        {"address": "Piața Romană, Brașov", "score": 95, "lon": 25.59, "lat": 45.65, "city": "Brașov"},
        {"address": "Romană", "score": 60, "lon": 26.10, "lat": 44.44, "city": "București"},
    ])
    res = client.get("/api/geocode?address=Piața Romană")
    assert res.status_code == 200
    assert [c["address"] for c in res.get_json()] == ["Piața Romană, București"]


def test_geocode_not_found_returns_404(client, monkeypatch):
    monkeypatch.setattr(arcgis, "geocode", lambda address, max_results=5: [])
    res = client.get("/api/geocode?address=Strada Inexistentă 999")
    assert res.status_code == 404


def test_geocode_requires_address(client):
    assert client.get("/api/geocode").status_code == 400
    assert client.get("/api/geocode?address=ab").status_code == 400


# ---------------------------------------------------------------- analiză

@pytest.mark.parametrize("body", [
    {},
    {"lon": "x", "lat": 44.43},
    {"lon": 25.59, "lat": 45.65},   # Brașov - în afara Bucureștiului
])
def test_analyze_rejects_invalid_location(client, body):
    res = client.post("/api/accessibility/analyze", json=body)
    assert res.status_code == 400
    assert "Locație invalidă" in res.get_json()["error"]["message"]


def test_analyze_returns_area_pois_and_statistics(client, monkeypatch):
    monkeypatch.setattr(arcgis, "service_area", lambda lon, lat, minutes=None: {"rings": [OUTER]})
    captured = {}

    def fake_query(sql, params=None, one=False):
        if "ST_Intersects" in sql:
            captured["area"] = params[0]
            return [
                {"id": 1, "name": "Farmacie", "address": None, "category_id": 4, "category": "Sănătate",
                 "geometry": '{"type":"Point","coordinates":[26.1,44.435]}'},
                {"id": 2, "name": "Universitate", "address": None, "category_id": 5,
                 "category": "Transport public", "geometry": '{"type":"Point","coordinates":[26.102,44.435]}'},
            ]
        return [{"id": i, "name": f"C{i}", "weight": 20, "target_count": 2} for i in range(1, 6)]

    monkeypatch.setattr(acc_api, "query", fake_query)
    res = client.post("/api/accessibility/analyze", json={"lon": 26.1025, "lat": 44.4355, "address": "Universitate"})
    assert res.status_code == 200
    body = res.get_json()
    assert body["accessible_area"]["type"] == "MultiPolygon"
    assert '"MultiPolygon"' in captured["area"]
    assert body["total_pois"] == 2 and len(body["pois"]["features"]) == 2
    counts = {s["category_id"]: s["count"] for s in body["category_statistics"]}
    assert counts == {1: 0, 2: 0, 3: 0, 4: 1, 5: 1}
    assert body["location"]["address"] == "Universitate"
