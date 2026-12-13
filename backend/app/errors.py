"""Mecanismul general de tratare a erorilor: toate erorile ies ca JSON {"error": {...}}."""
from flask import jsonify
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    def __init__(self, message: str, status: int = 400, code: str | None = None, details=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code or {
            400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found",
            409: "conflict", 500: "internal_error", 501: "not_implemented", 503: "service_unavailable",
        }.get(status, "error")
        self.details = details


def _payload(status, code, message, details=None):
    body = {"error": {"status": status, "code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return jsonify(body), status


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        return _payload(err.status, err.code, err.message, err.details)

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        return _payload(err.code, err.name.lower().replace(" ", "_"), err.description)

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        app.logger.exception("Unhandled error")
        return _payload(500, "internal_error", "Eroare internă a serverului")


def register_jwt_error_handlers(jwt):
    """Erorile flask-jwt-extended (implicit 401/422 cu {"msg": ...}) ies ca 401 în formatul general,
    ca frontend-ul să delogheze utilizatorul la orice token lipsă, invalid sau expirat."""
    def unauthorized(message):
        return _payload(401, "unauthorized", message)

    jwt.unauthorized_loader(lambda _reason: unauthorized("Autentificare necesară"))
    jwt.invalid_token_loader(lambda _reason: unauthorized("Token de autentificare invalid"))
    jwt.expired_token_loader(lambda _header, _payload_: unauthorized("Sesiunea a expirat"))


def not_implemented(feature: str):
    """Folosit de endpoint-urile schelet până la implementarea din M2."""
    raise APIError(f"{feature} - în curs de implementare (M2)", 501)
