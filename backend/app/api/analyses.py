from flask import Blueprint
from flask_jwt_extended import jwt_required

from ..errors import not_implemented

bp = Blueprint("analyses", __name__, url_prefix="/api/analyses")


@bp.get("")
@jwt_required()
def list_analyses():
    not_implemented("Istoric analize (F14)")
