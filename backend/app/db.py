"""Conexiune PostgreSQL (Psycopg 3), câte una per request, închisă la teardown."""
import psycopg
from psycopg.rows import dict_row
from flask import current_app, g

from .errors import APIError


def get_db() -> psycopg.Connection:
    if "db" not in g:
        url = current_app.config["DATABASE_URL"]
        if not url:
            raise APIError("DATABASE_URL nu este configurat", 503)
        try:
            g.db = psycopg.connect(url, row_factory=dict_row, connect_timeout=5)
        except psycopg.OperationalError as exc:
            current_app.logger.error("DB connection failed: %s", exc)
            raise APIError("Baza de date este temporar indisponibilă", 503) from exc
    return g.db


def query(sql: str, params=None, one: bool = False):
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall() if cur.description else []
    return (rows[0] if rows else None) if one else rows


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        if _exc is None:
            db.commit()
        else:
            db.rollback()
        db.close()


def init_app(app):
    app.teardown_appcontext(close_db)
