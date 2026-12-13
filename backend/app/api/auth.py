"""Înregistrare, autentificare JWT și utilizatorul curent (F11, F12)."""
import re

import bcrypt
import psycopg
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from ..db import query
from ..errors import APIError

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8
INVALID_CREDENTIALS = "Date de autentificare incorecte"


def _json_body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise APIError("Corpul cererii trebuie să fie un obiect JSON", 400)
    return data


def _public_user(row: dict) -> dict:
    return {"id": str(row["id"]), "name": row["name"], "email": row["email"], "role": row["role"]}


def _token_response(user: dict, status: int = 200):
    token = create_access_token(identity=user["id"], additional_claims={"role": user["role"]})
    return jsonify({"access_token": token, "user": user}), status


def validate_registration(data: dict) -> tuple[str, str, str]:
    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    errors = {}
    if not 2 <= len(name) <= 100:
        errors["name"] = "Numele trebuie să aibă între 2 și 100 de caractere"
    if not EMAIL_RE.match(email) or len(email) > 254:
        errors["email"] = "Adresa de e-mail nu este validă"
    if not isinstance(password, str) or not MIN_PASSWORD <= len(password) <= 72:
        errors["password"] = f"Parola trebuie să aibă între {MIN_PASSWORD} și 72 de caractere"
    elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        errors["password"] = "Parola trebuie să conțină cel puțin o literă și o cifră"
    if errors:
        raise APIError("Date de înregistrare invalide", 400, details=errors)
    return name, email, password


@bp.post("/register")
def register():
    name, email, password = validate_registration(_json_body())
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        row = query(
            """INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)
               RETURNING id, name, email, role""",
            (name, email, password_hash), one=True,
        )
    except psycopg.errors.UniqueViolation as exc:
        raise APIError("Există deja un cont cu această adresă de e-mail", 409,
                       details={"email": "Adresa de e-mail este deja folosită"}) from exc
    return _token_response(_public_user(row), 201)


@bp.post("/login")
def login():
    data = _json_body()
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not isinstance(password, str) or not password:
        raise APIError("Introduceți adresa de e-mail și parola", 400)

    row = query("SELECT id, name, email, role, password_hash FROM users WHERE email = %s", (email,), one=True)
    if not row or not bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
        raise APIError(INVALID_CREDENTIALS, 401)
    return _token_response(_public_user(row))


@bp.get("/me")
@jwt_required()
def me():
    row = query("SELECT id, name, email, role FROM users WHERE id = %s", (get_jwt_identity(),), one=True)
    if not row:
        raise APIError("Utilizatorul nu mai există", 401)
    return jsonify(_public_user(row))
