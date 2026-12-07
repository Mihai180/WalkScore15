from flask import Blueprint

from ..errors import not_implemented

bp = Blueprint("accessibility", __name__, url_prefix="/api/accessibility")


@bp.post("/analyze")
def analyze():
    not_implemented("Analiză accesibilitate (F06-F08)")
