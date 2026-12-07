"""Verifică accesul la serviciile ArcGIS folosite de WalkScore15 (M1 / T02).

Rulare (din folderul backend):  python -m scripts.check_gis
Necesită ARCGIS_API_KEY în backend/.env.
"""
import sys

from app import create_app
from app.errors import APIError
from app.services import arcgis

TEST_ADDRESS = "Piața Universității, București"


def main() -> int:
    app = create_app()
    ok = True
    with app.app_context():
        try:
            candidates = arcgis.geocode(TEST_ADDRESS, max_results=1)
            c = candidates[0]
            print(f"[OK] Geocoding: '{TEST_ADDRESS}' -> {c['address']} ({c['lon']:.5f}, {c['lat']:.5f})")
        except (APIError, IndexError) as exc:
            print(f"[FAIL] Geocoding: {getattr(exc, 'message', exc)} {getattr(exc, 'details', '') or ''}")
            return 1
        try:
            geom = arcgis.service_area(c["lon"], c["lat"])
            n = sum(len(r) for r in geom.get("rings", []))
            print(f"[OK] Service Area (Walking Time, 15 min): poligon cu {n} vârfuri")
        except APIError as exc:
            print(f"[FAIL] Service Area: {exc.message} {exc.details or ''}")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
