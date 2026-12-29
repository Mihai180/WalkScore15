"""Locațiile favorite ale utilizatorului autentificat (F27)."""
import psycopg
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from ..db import query
from ..errors import APIError
from .accessibility import parse_location

bp = Blueprint("favorites", __name__, url_prefix="/api/favorites")

# Două locații mai apropiate de atât sunt considerate aceeași locație
DUPLICATE_METERS = 10

COLUMNS = "id, name, address, ST_X(location) AS lon, ST_Y(location) AS lat, created_at"


def _public_favorite(row: dict) -> dict:
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "address": row["address"],
        "lon": row["lon"],
        "lat": row["lat"],
        "created_at": row["created_at"].isoformat() + "Z",  # baza de date folosește UTC
    }


def validate_favorite(data) -> tuple[str, str | None, float, float]:
    if not isinstance(data, dict):
        raise APIError("Corpul cererii trebuie să fie un obiect JSON", 400)
    lon, lat = parse_location(data)
    name = str(data.get("name") or "").strip()
    address = str(data.get("address") or "").strip() or None
    errors = {}
    if not 1 <= len(name) <= 100:
        errors["name"] = "Numele trebuie să aibă între 1 și 100 de caractere"
    if address and len(address) > 255:
        errors["address"] = "Adresa poate avea cel mult 255 de caractere"
    if errors:
        raise APIError("Date invalide pentru locația favorită", 400, details=errors)
    return name, address, lon, lat


@bp.get("")
@jwt_required()
def list_favorites():
    rows = query(
        f"SELECT {COLUMNS} FROM favorites WHERE user_id = %s ORDER BY created_at DESC",
        (get_jwt_identity(),),
    )
    return jsonify([_public_favorite(r) for r in rows])


@bp.post("")
@jwt_required()
def add_favorite():
    """Corp: {"name": "Acasă", "lon": 26.10, "lat": 44.43, "address": "opțional"}"""
    name, address, lon, lat = validate_favorite(request.get_json(silent=True))
    user_id = get_jwt_identity()
    try:
        row = query(
            f"""
            WITH new AS (SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326) AS g)
            INSERT INTO favorites (user_id, name, address, location)
            SELECT %s, %s, %s, new.g FROM new
            WHERE NOT EXISTS (
                SELECT 1 FROM favorites f
                WHERE f.user_id = %s AND ST_DWithin(f.location::geography, new.g::geography, %s)
            )
            RETURNING {COLUMNS}
            """,
            (lon, lat, user_id, name, address, user_id, DUPLICATE_METERS), one=True,
        )
    except psycopg.errors.ForeignKeyViolation as exc:
        raise APIError("Utilizatorul nu mai există", 401) from exc
    if not row:
        raise APIError("Locația este deja în lista de favorite", 409)
    return jsonify(_public_favorite(row)), 201


@bp.delete("/<uuid:favorite_id>")
@jwt_required()
def delete_favorite(favorite_id):
    # Favoritul altui utilizator dă tot 404, ca să nu se poată afla dacă id-ul există
    row = query(
        "DELETE FROM favorites WHERE id = %s AND user_id = %s RETURNING id",
        (favorite_id, get_jwt_identity()), one=True,
    )
    if not row:
        raise APIError("Locația favorită nu există", 404)
    return "", 204
