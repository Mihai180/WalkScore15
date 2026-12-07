from flask import Blueprint
from flask_jwt_extended import jwt_required

from ..errors import not_implemented

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    not_implemented("Înregistrare (F11)")


@bp.post("/login")
def login():
    not_implemented("Autentificare (F12)")


@bp.get("/me")
@jwt_required()
def me():
    not_implemented("Utilizator curent (F12)")
