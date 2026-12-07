from flask import Blueprint
from flask_jwt_extended import jwt_required

from ..errors import not_implemented

bp = Blueprint("favorites", __name__, url_prefix="/api/favorites")


@bp.get("")
@jwt_required()
def list_favorites():
    not_implemented("Locații favorite (F27)")


@bp.post("")
@jwt_required()
def add_favorite():
    not_implemented("Adăugare favorit (F27)")


@bp.delete("/<favorite_id>")
@jwt_required()
def delete_favorite(favorite_id):
    not_implemented("Ștergere favorit (F27)")
