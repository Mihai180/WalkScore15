import json

from flask import Blueprint, jsonify, request

from ..db import query
from ..errors import APIError

bp = Blueprint("pois", __name__, url_prefix="/api/pois")


@bp.get("")
def list_pois():
    """Punctele de interes ca GeoJSON FeatureCollection. Filtru opțional: ?category=1,3"""
    sql = """
        SELECT p.id, p.name, p.address, p.source, p.category_id, c.name AS category,
               ST_AsGeoJSON(p.location) AS geometry
        FROM points_of_interest p JOIN categories c ON c.id = p.category_id
    """
    params: list = []
    if cat := request.args.get("category"):
        try:
            ids = [int(x) for x in cat.split(",") if x]
        except ValueError as exc:
            raise APIError("Parametrul 'category' trebuie să conțină ID-uri numerice", 400) from exc
        sql += " WHERE p.category_id = ANY(%s)"
        params.append(ids)
    sql += " ORDER BY p.id"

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
