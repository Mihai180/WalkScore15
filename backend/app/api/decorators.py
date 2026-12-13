"""Autorizare bazată pe roluri (RBAC). Rolul este pus în claim-ul `role` al tokenului JWT."""
from functools import wraps

from flask_jwt_extended import get_jwt, verify_jwt_in_request

from ..errors import APIError


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        if get_jwt().get("role") != "admin":
            raise APIError("Acces interzis", 403)
        return fn(*args, **kwargs)
    return wrapper
