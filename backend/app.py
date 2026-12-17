from __future__ import annotations

import logging
from typing import Any

from flask import Flask, jsonify

try:
    from backend.config import Config
    from backend.notifications import build_publisher
    from backend.auth import create_auth_blueprint
    from backend.orders import create_orders_blueprint
    from backend.restaurants import create_restaurants_blueprint
    from backend.storage import build_repository
except ModuleNotFoundError:
    from config import Config
    from notifications import build_publisher
    from auth import create_auth_blueprint
    from orders import create_orders_blueprint
    from restaurants import create_restaurants_blueprint
    from storage import build_repository


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    logging.basicConfig(level=logging.INFO)
    repository = build_repository(app.config)
    publisher = build_publisher(app.config)
    app.extensions["foodflow_repository"] = repository
    app.extensions["foodflow_publisher"] = publisher

    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, OPTIONS"
        return response

    @app.get("/")
    def api_index():
        return jsonify(
            {
                "service": "FoodFlow API",
                "phase": 1,
                "mode": "mock" if app.config["USE_MOCK_DB"] else "aws",
                "docs": "See README.md for endpoint and setup commands",
            }
        )

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "foodflow-api", "mode": "mock" if app.config["USE_MOCK_DB"] else "aws"})

    @app.get("/api/health")
    def api_health():
        return health()

    @app.post("/api/reset-demo")
    def reset_demo():
        resetter = getattr(repository, "reset_demo_data", None)
        if not app.config["USE_MOCK_DB"] or not callable(resetter):
            return jsonify({"error": "Demo reset is available only in local mock mode"}), 409
        counts = resetter()
        if hasattr(publisher, "events"):
            publisher.events.clear()
        return jsonify({"status": "reset", "counts": counts})

    app.register_error_handler(404, lambda _error: (jsonify({"error": "Route not found", "code": "ROUTE_NOT_FOUND"}), 404))

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # Keep the deployment diagnosable while the API is in mock mode. This
        # includes the exception type and message, but never a traceback or
        # password/token values.
        app.logger.exception("FoodFlow API error: %s", error)
        return jsonify(
            {
                "error": "Internal server error",
                "code": "INTERNAL_SERVER_ERROR",
                "detail": f"{type(error).__name__}: {error}",
            }
        ), 500

    app.register_blueprint(create_auth_blueprint(repository))
    app.register_blueprint(create_restaurants_blueprint(repository))
    app.register_blueprint(create_orders_blueprint(repository, publisher, app.config["MAX_ORDER_ITEMS"]))
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
