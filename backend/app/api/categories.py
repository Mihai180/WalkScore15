from flask import Blueprint, jsonify

from ..db import query

bp = Blueprint("categories", __name__, url_prefix="/api/categories")


@bp.get("")
def list_categories():
    rows = query("SELECT id, name, weight, target_count FROM categories ORDER BY id")
    return jsonify([
        {**r, "weight": float(r["weight"])} for r in rows
    ])
