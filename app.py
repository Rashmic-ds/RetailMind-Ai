"""
RetailMind AI — Main Flask Application Entry Point.
"Think Smarter. Predict Better. Retail Smarter."
"""
from __future__ import annotations

from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from backend.config import Config
from backend.db import get_db_info, init_engine
from backend.routes.assistant_routes import bp as assistant_bp
from backend.routes.auth_routes import bp as auth_bp
from backend.routes.customer_routes import bp as customer_bp
from backend.routes.dashboard_routes import bp as dashboard_bp
from backend.routes.discovery_routes import bp as discovery_bp
from backend.routes.forecast_routes import bp as forecast_bp
from backend.routes.inventory_routes import bp as inventory_bp
from backend.routes.pricing_routes import bp as pricing_bp
from backend.routes.recommendation_routes import bp as recommendation_bp
from backend.routes.report_routes import bp as report_bp
from backend.routes.risk_routes import bp as risk_bp
from backend.routes.sales_routes import bp as sales_bp
from backend.routes.settings_routes import bp as settings_bp
from backend.routes.simulator_routes import bp as simulator_bp


def create_app() -> Flask:
    frontend_dir = Path(Config.FRONTEND_DIR)
    app = Flask(__name__, static_folder=str(frontend_dir), static_url_path="")
    app.config["JSON_SORT_KEYS"] = False
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    init_engine()

    for blueprint in [
        auth_bp, dashboard_bp, sales_bp, forecast_bp, inventory_bp,
        customer_bp, pricing_bp, discovery_bp, risk_bp, assistant_bp,
        simulator_bp, recommendation_bp, report_bp, settings_bp,
    ]:
        app.register_blueprint(blueprint)

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "app": "RetailMind AI",
            "database": get_db_info(),
            "gemini_configured": Config.gemini_configured(),
        })

    @app.errorhandler(404)
    def handle_404(err):
        from flask import request
        if request.path.startswith("/api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        return send_from_directory(app.static_folder, "index.html")

    @app.errorhandler(500)
    def handle_500(err):
        return jsonify({"error": "Internal server error occurred. Please check server logs."}), 500

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    return app


app = create_app()

if __name__ == "__main__":
    info = get_db_info()
    print(f"============================================================")
    print(f"  RetailMind AI — Starting on http://127.0.0.1:{Config.PORT}")
    print(f"  Database : {info['engine_label']}")
    print(f"  Gemini   : {'Configured (' + Config.GEMINI_MODEL + ')' if Config.gemini_configured() else 'Not configured (Local Semantic Fallback active)'}")
    print(f"============================================================")
    app.run(host="127.0.0.1", port=Config.PORT, debug=(Config.FLASK_ENV == "development"))
