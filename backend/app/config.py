import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class Config:
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-secret")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_EXPIRES_MINUTES", "120")))
    ARCGIS_API_KEY = os.getenv("ARCGIS_API_KEY", "")
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:4200").split(",") if o.strip()]

    # Parametrii analizei (documentație: ArcGIS Service Area, Walking Time, 15 minute)
    WALK_MINUTES = 15
    # Încadrarea aproximativă a municipiului București (validare coordonate)
    BUCHAREST_BBOX = (25.96, 44.33, 26.24, 44.55)  # (min_lon, min_lat, max_lon, max_lat)
    # Limita maximă acceptată pentru /api/pois?limit=
    POI_MAX_LIMIT = 20000


class TestConfig(Config):
    TESTING = True
    JWT_SECRET_KEY = "test-secret-key-for-pytest-only-0123456789"
