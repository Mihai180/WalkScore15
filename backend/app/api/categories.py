from flask import Blueprint, jsonify

from ..db import query

bp = Blueprint("categories", __name__, url_prefix="/api/categories")


@bp.get("")
def list_categories():
    """Categoriile de servicii, cu ponderea, pragul și numărul de puncte de interes (F19)."""
    rows = query("""
        SELECT c.id, c.name, c.weight, c.target_count, COUNT(p.id)::int AS poi_count
        FROM categories c LEFT JOIN points_of_interest p ON p.category_id = c.id
        GROUP BY c.id
        ORDER BY c.id
    """)
    return jsonify([
        {**r, "weight": float(r["weight"])} for r in rows
    ])
