from flask import Blueprint, current_app, jsonify

from ..db import query

bp = Blueprint("health", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    """Verifică starea API-ului, a bazei de date (PostGIS) și configurarea ArcGIS."""
    status = {"api": "ok", "database": "unknown", "postgis": None,
              "arcgis_key_configured": bool(current_app.config.get("ARCGIS_API_KEY"))}
    try:
        row = query("SELECT postgis_lib_version() AS v", one=True)
        status["database"] = "ok"
        status["postgis"] = row["v"]
    except Exception as exc:  # noqa: BLE001 - raportăm orice eroare de conectare
        status["database"] = f"error: {getattr(exc, 'message', str(exc))}"
    return jsonify(status)
