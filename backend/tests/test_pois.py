"""Teste T14: validarea filtrelor /api/pois și prelucrarea datelor OSM (fără bază de date)."""
import pytest

from app import create_app
from app.config import TestConfig
from scripts import import_osm


@pytest.fixture
def client():
    return create_app(TestConfig).test_client()


@pytest.mark.parametrize("qs", [
    "category=abc",
    "category=0",
    "bbox=1,2,3",
    "bbox=a,b,c,d",
    "bbox=26.2,44.4,26.0,44.5",   # min_lon > max_lon
    "bbox=26.0,95,26.2,96",       # latitudine invalidă
    "limit=0",
    "limit=x",
    "limit=999999",
])
def test_pois_invalid_filters_return_400(client, qs):
    res = client.get(f"/api/pois?{qs}")
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "bad_request"


def _el(tags, **kw):
    base = {"type": "node", "id": kw.pop("id", 1), "lon": 26.1, "lat": 44.43, "tags": tags}
    base.update(kw)
    return base


def test_classify_maps_osm_tags_to_categories():
    assert import_osm.classify({"amenity": "school"}) == (1, "Școală")
    assert import_osm.classify({"shop": "supermarket"})[0] == 2
    assert import_osm.classify({"leisure": "park"})[0] == 3
    assert import_osm.classify({"amenity": "pharmacy"})[0] == 4
    assert import_osm.classify({"highway": "bus_stop"})[0] == 5
    assert import_osm.classify({"railway": "station", "station": "subway"})[0] == 5
    assert import_osm.classify({"amenity": "bench"}) is None


def test_classify_skips_private_and_unnamed_gardens():
    assert import_osm.classify({"amenity": "school", "access": "private"}) is None
    assert import_osm.classify({"leisure": "garden"}) is None
    assert import_osm.classify({"leisure": "garden", "name": "Grădina Icoanei"})[0] == 3


def test_to_features_uses_center_default_name_and_address():
    features = import_osm.to_features([
        _el({"amenity": "pharmacy", "addr:street": "Strada Lipscani", "addr:housenumber": "5"}),
        {"type": "way", "id": 7, "center": {"lon": 26.09, "lat": 44.44},
         "tags": {"leisure": "park", "name": "Parcul Izvor"}},
        {"type": "way", "id": 8, "tags": {"leisure": "park"}},  # fără coordonate -> ignorat
    ])
    assert len(features) == 2
    pharmacy, park = features
    assert pharmacy["properties"]["name"] == "Farmacie"
    assert pharmacy["properties"]["address"] == "Strada Lipscani 5"
    assert park["geometry"]["coordinates"] == [26.09, 44.44]
    assert park["properties"]["osm_id"] == "way/7"


def test_to_features_removes_close_duplicates_with_same_name():
    stop = {"highway": "bus_stop", "name": "Piața Romană"}
    features = import_osm.to_features([
        _el(stop, id=1),
        _el(stop, id=2, lon=26.1003),     # ~25 m, celălalt sens -> duplicat
        _el(stop, id=3, lon=26.12),       # ~1,6 km -> alt obiectiv
        _el({"highway": "bus_stop"}, id=4),  # fără nume -> păstrat
    ])
    assert [f["properties"]["osm_id"] for f in features] == ["node/1", "node/3", "node/4"]


def test_build_query_targets_bucharest_and_all_tags():
    q = import_osm.build_query()
    assert 'area["name"="București"]' in q
    for key, value, _, _ in import_osm.CATEGORY_TAGS:
        assert key in q and value in q
    assert "out center tags;" in q
