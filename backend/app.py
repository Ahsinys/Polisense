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
    )
    if config:
        app.config.update(config)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    # Other modules register their blueprints here, one line each, e.g.
    # from backend.auth import auth_bp; app.register_blueprint(auth_bp)

    return app
