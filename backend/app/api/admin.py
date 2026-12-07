from flask import Blueprint

from ..errors import not_implemented
from .decorators import admin_required

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@bp.post("/pois")
@admin_required
def create_poi():
    not_implemented("Adăugare POI (F29)")


@bp.put("/pois/<int:poi_id>")
@admin_required
def update_poi(poi_id):
    not_implemented("Modificare POI (F29)")


@bp.delete("/pois/<int:poi_id>")
@admin_required
def delete_poi(poi_id):
    not_implemented("Ștergere POI (F29)")
