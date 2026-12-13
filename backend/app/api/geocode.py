from flask import Blueprint

from ..errors import not_implemented

bp = Blueprint("geocode", __name__, url_prefix="/api/geocode")


@bp.get("")
def geocode_address():
    not_implemented("Geocodificare (F04)")
