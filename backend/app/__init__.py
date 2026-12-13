from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from . import db
from .config import Config
from .errors import register_error_handlers, register_jwt_error_handlers


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.ensure_ascii = False  # diacritice în răspunsurile JSON

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    register_jwt_error_handlers(JWTManager(app))
    db.init_app(app)
    register_error_handlers(app)

    from .api import register_blueprints
    register_blueprints(app)
    return app
