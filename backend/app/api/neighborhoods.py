from flask import Blueprint

from ..errors import not_implemented

bp = Blueprint("neighborhoods", __name__, url_prefix="/api/neighborhoods")


@bp.get("")
def list_neighborhoods():
    not_implemented("Cartiere (F24)")
