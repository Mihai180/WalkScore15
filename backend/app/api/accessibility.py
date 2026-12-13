"""Zona accesibilă pietonal în 15 minute și punctele de interes din ea (F06, F07).

Scorul WalkScore15 (F08) se adaugă în T06; salvarea în istoric (F14) în T08.
"""
import json

from flask import Blueprint, current_app, jsonify, request
from shapely.geometry import mapping

from ..db import query
from ..errors import APIError
from ..services import arcgis
from ..services.geometry import arcgis_rings_to_multipolygon
from .geocode import in_bucharest

bp = Blueprint("accessibility", __name__, url_prefix="/api/accessibility")


def parse_location(data: dict) -> tuple[float, float]:
    try:
        lon, lat = float(data["lon"]), float(data["lat"])
    except (KeyError, TypeError, ValueError) as exc:
        raise APIError("Locație invalidă: sunt necesare coordonatele 'lon' și 'lat'", 400) from exc
    if not in_bucharest(lon, lat):
        raise APIError("Locație invalidă: punctul selectat nu se află în București", 400)
    return lon, lat


def pois_in_area(area_geojson: str) -> list[dict]:
    """Interogare PostGIS: punctele de interes din interiorul zonei (index GiST pe location)."""
    return query(
        """
        WITH area AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326) AS g)
        SELECT p.id, p.name, p.address, p.category_id, c.name AS category,
               ST_AsGeoJSON(p.location, 6) AS geometry
        FROM points_of_interest p
        JOIN categories c ON c.id = p.category_id, area
        WHERE p.location && area.g AND ST_Intersects(p.location, area.g)
        ORDER BY p.category_id, p.name
        """,
        (area_geojson,),
    )


def category_statistics(rows: list[dict]) -> list[dict]:
    """Numărul de obiective pe categorii (toate categoriile, inclusiv cele cu 0)."""
    counts: dict[int, int] = {}
    for r in rows:
        counts[r["category_id"]] = counts.get(r["category_id"], 0) + 1
    categories = query("SELECT id, name, weight, target_count FROM categories ORDER BY id")
    return [
        {
            "category_id": c["id"],
            "category": c["name"],
            "count": counts.get(c["id"], 0),
            "target_count": c["target_count"],
            "weight": float(c["weight"]),
        }
        for c in categories
    ]


@bp.post("/analyze")
def analyze():
    """Corp: {"lon": 26.10, "lat": 44.43, "address": "opțional"}"""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise APIError("Corpul cererii trebuie să fie un obiect JSON", 400)
    lon, lat = parse_location(data)
    address = (str(data.get("address") or "").strip() or None)

    rings = arcgis.service_area(lon, lat).get("rings") or []
    area = arcgis_rings_to_multipolygon(rings)
    if area is None:
        raise APIError("Nu a putut fi generată zona accesibilă", 503)
    area_geojson = json.dumps(mapping(area))

    rows = pois_in_area(area_geojson)
    features = [
        {"type": "Feature", "id": r["id"], "geometry": json.loads(r.pop("geometry")), "properties": r}
        for r in rows
    ]
    return jsonify({
        "location": {"lon": lon, "lat": lat, "address": address},
        "walk_minutes": current_app.config["WALK_MINUTES"],
        "accessible_area": json.loads(area_geojson),
        "pois": {"type": "FeatureCollection", "features": features},
        "category_statistics": category_statistics(rows),
        "total_pois": len(features),
    })
