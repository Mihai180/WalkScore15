import json

from flask import Blueprint, current_app, jsonify, request

from ..db import query
from ..errors import APIError

bp = Blueprint("pois", __name__, url_prefix="/api/pois")


def parse_category_ids(raw: str | None) -> list[int] | None:
    """?category=1,3 -> [1, 3]"""
    if not raw:
        return None
    try:
        ids = [int(x) for x in raw.split(",") if x.strip()]
    except ValueError as exc:
        raise APIError("Parametrul 'category' trebuie să conțină ID-uri numerice separate prin virgulă", 400) from exc
    if any(i <= 0 for i in ids):
        raise APIError("Parametrul 'category' trebuie să conțină ID-uri pozitive", 400)
    return ids or None


def parse_bbox(raw: str | None) -> tuple[float, float, float, float] | None:
    """?bbox=min_lon,min_lat,max_lon,max_lat (WGS 84) – zona vizibilă a hărții."""
    if not raw:
        return None
    try:
        values = tuple(float(x) for x in raw.split(","))
    except ValueError as exc:
        raise APIError("Parametrul 'bbox' trebuie să fie de forma min_lon,min_lat,max_lon,max_lat", 400) from exc
    if len(values) != 4:
        raise APIError("Parametrul 'bbox' trebuie să aibă exact 4 valori: min_lon,min_lat,max_lon,max_lat", 400)
    min_lon, min_lat, max_lon, max_lat = values
    if not (-180 <= min_lon < max_lon <= 180 and -90 <= min_lat < max_lat <= 90):
        raise APIError("Parametrul 'bbox' conține coordonate invalide", 400)
    return values


def parse_limit(raw: str | None) -> int | None:
    if raw is None:
        return None
    max_limit = current_app.config["POI_MAX_LIMIT"]
    try:
        limit = int(raw)
    except ValueError as exc:
        raise APIError("Parametrul 'limit' trebuie să fie un număr întreg", 400) from exc
    if not 1 <= limit <= max_limit:
        raise APIError(f"Parametrul 'limit' trebuie să fie între 1 și {max_limit}", 400)
    return limit


@bp.get("")
def list_pois():
    """Punctele de interes ca GeoJSON FeatureCollection (F20).

    Filtre opționale, combinabile:
      ?category=1,3                         categorii
      ?bbox=min_lon,min_lat,max_lon,max_lat  doar punctele din dreptunghi (index GiST)
      ?limit=500                            număr maxim de rezultate
    """
    categories = parse_category_ids(request.args.get("category"))
    bbox = parse_bbox(request.args.get("bbox"))
    limit = parse_limit(request.args.get("limit"))

    sql = """
        SELECT p.id, p.name, p.address, p.source, p.category_id, c.name AS category,
               ST_AsGeoJSON(p.location, 6) AS geometry
        FROM points_of_interest p JOIN categories c ON c.id = p.category_id
    """
    where: list[str] = []
    params: list = []
    if categories:
        where.append("p.category_id = ANY(%s)")
        params.append(categories)
    if bbox:
        where.append("p.location && ST_MakeEnvelope(%s, %s, %s, %s, 4326)")
        params.extend(bbox)
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY p.id"
    if limit:
        sql += " LIMIT %s"
        params.append(limit)

    features = [
        {
            "type": "Feature",
            "id": r["id"],
            "geometry": json.loads(r.pop("geometry")),
            "properties": r,
        }
        for r in query(sql, params)
    ]
    return jsonify({"type": "FeatureCollection", "features": features})
