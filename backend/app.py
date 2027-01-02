"""PoliSense Flask application factory.

Run locally:   flask --app backend.app run --debug
"""
import os
from flask import Flask, jsonify


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.environ.get("POLISENSE_DB", "polisense.sqlite3"),
        SECRET_KEY=os.environ.get("POLISENSE_SECRET", "dev-only-change-me"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # set POLISENSE_ENV=production on the server so the cookie is HTTPS-only
        SESSION_COOKIE_SECURE=os.environ.get("POLISENSE_ENV") == "production",
    )
    if config:
        app.config.update(config)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    # Other modules register their blueprints here, one line each, e.g.
    from backend.auth import auth_bp
    app.register_blueprint(auth_bp)
    from backend.defaults import defaults_bp
    app.register_blueprint(defaults_bp)

    from backend.predict import predict_bp
    app.register_blueprint(predict_bp)

    return app
