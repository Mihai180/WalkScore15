"""Client minimal pentru serviciile ArcGIS folosite de WalkScore15.

- Geocoding:    findAddressCandidates
- Service Area: solveServiceArea (Walking Time, 15 minute)
"""
import requests
from flask import current_app

from ..errors import APIError

GEOCODE_URL = (
    "https://geocode-api.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates"
)
SERVICE_AREA_URL = (
    "https://route-api.arcgis.com/arcgis/rest/services/World/ServiceAreas/NAServer/"
    "ServiceArea_World/solveServiceArea"
)
TRAVEL_MODES_URL = (
    "https://route-api.arcgis.com/arcgis/rest/services/World/Utilities/GPServer/GetTravelModes/execute"
)
TIMEOUT = 20
_travel_mode_cache: dict[str, str] = {}


def _api_key() -> str:
    key = current_app.config.get("ARCGIS_API_KEY")
    if not key:
        raise APIError("ARCGIS_API_KEY nu este configurat", 503)
    return key


def _call(url: str, params: dict) -> dict:
    try:
        resp = requests.get(url, params={**params, "f": "json", "token": _api_key()}, timeout=TIMEOUT)
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise APIError("Serviciul GIS extern este indisponibil", 503) from exc
    if "error" in data:
        current_app.logger.error("ArcGIS error: %s", data["error"])
        raise APIError("Serviciul GIS extern a returnat o eroare", 503, details=data["error"].get("message"))
    return data


def geocode(address: str, max_results: int = 5) -> list[dict]:
    data = _call(GEOCODE_URL, {
        "SingleLine": address,
        "countryCode": "ROU",
        "location": "26.1025,44.4268",  # centrul Bucureștiului, pentru prioritizare
        "maxLocations": max_results,
        "outFields": "Match_addr,Addr_type,City",
    })
    return [
        {
            "address": c["address"],
            "score": c["score"],
            "lon": c["location"]["x"],
            "lat": c["location"]["y"],
            "city": c.get("attributes", {}).get("City"),
        }
        for c in data.get("candidates", [])
    ]


def walking_time_mode() -> str:
    """Obiectul JSON al modului de deplasare "Walking Time" (cerut de solveServiceArea)."""
    if "walk" not in _travel_mode_cache:
        data = _call(TRAVEL_MODES_URL, {})
        for result in data.get("results", []):
            if result.get("paramName") != "supportedTravelModes":
                continue
            for feat in result["value"]["features"]:
                attrs = feat["attributes"]
                if attrs.get("Name") == "Walking Time":
                    _travel_mode_cache["walk"] = attrs["TravelMode"]
        if "walk" not in _travel_mode_cache:
            raise APIError("Modul de deplasare 'Walking Time' nu este disponibil", 503)
    return _travel_mode_cache["walk"]


def service_area(lon: float, lat: float, minutes: int | None = None) -> dict:
    """Returnează primul poligon de zonă accesibilă (format ArcGIS JSON, WGS84)."""
    minutes = minutes or current_app.config["WALK_MINUTES"]
    data = _call(SERVICE_AREA_URL, {
        "facilities": f"{lon},{lat}",
        "travelMode": walking_time_mode(),
        "defaultBreaks": str(minutes),
        "outSR": 4326,
        "outputPolygons": "esriNAOutputPolygonSimplified",
    })
    features = data.get("saPolygons", {}).get("features", [])
    if not features:
        raise APIError("Nu a putut fi generată zona accesibilă", 503)
    return features[0]["geometry"]
