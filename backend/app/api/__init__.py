"""Blueprint-urile REST API (documentație: "Endpoint-uri REST API propuse")."""


def register_blueprints(app):
    from .health import bp as health_bp
    from .auth import bp as auth_bp
    from .categories import bp as categories_bp
    from .pois import bp as pois_bp
    from .neighborhoods import bp as neighborhoods_bp
    from .geocode import bp as geocode_bp
    from .accessibility import bp as accessibility_bp
    from .analyses import bp as analyses_bp
    from .favorites import bp as favorites_bp
    from .admin import bp as admin_bp

    for bp in (health_bp, auth_bp, categories_bp, pois_bp, neighborhoods_bp, geocode_bp,
               accessibility_bp, analyses_bp, favorites_bp, admin_bp):
        app.register_blueprint(bp)
