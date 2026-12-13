"""Transformarea adreselor în coordonate geografice prin ArcGIS Geocoding (F04)."""
from flask import Blueprint, current_app, jsonify, request

from ..errors import APIError
from ..services import arcgis

bp = Blueprint("geocode", __name__, url_prefix="/api/geocode")

MIN_SCORE = 80  # scorul de potrivire ArcGIS (0-100) sub care rezultatul e considerat nesigur


def in_bucharest(lon: float, lat: float) -> bool:
    min_lon, min_lat, max_lon, max_lat = current_app.config["BUCHAREST_BBOX"]
    return min_lon <= lon <= max_lon and min_lat <= lat <= max_lat


@bp.get("")
def geocode_address():
    """?address=Piața Romană -> candidații din București, ordonați după scor."""
    address = (request.args.get("address") or "").strip()
    if len(address) < 3:
        raise APIError("Introduceți o adresă (minimum 3 caractere)", 400)
    if len(address) > 255:
        raise APIError("Adresa este prea lungă (maximum 255 de caractere)", 400)

    candidates, seen = [], set()
    for c in arcgis.geocode(f"{address}, București", max_results=8):
        if c["score"] >= MIN_SCORE and in_bucharest(c["lon"], c["lat"]) and c["address"] not in seen:
            seen.add(c["address"])  # ArcGIS poate întoarce aceeași adresă de mai multe ori
            candidates.append(c)
    if not candidates:
        raise APIError("Adresa nu a fost găsită în București", 404)
    return jsonify(candidates[:5])
