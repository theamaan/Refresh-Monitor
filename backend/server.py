"""
server.py — Flask application entry point for the Power BI Refresh Monitor.

Serves:
  POST /api/pbi/cache  — Power Automate pushes fresh dataset data here
  GET  /api/pbi/status — Tab + Webhook read enriched cached data
  POST /api/webhook    — Teams Outgoing Webhook HMAC-verified handler
  GET  /tab/*          — static HTML/JS/CSS for the Teams Tab

Usage:
  python server.py
"""

import os
import sys

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

# Load .env if present (ignored if env vars already set by the shell)
load_dotenv()

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app() -> Flask:
    # Static files are in ../tab relative to this file
    tab_folder = os.path.join(os.path.dirname(__file__), "..", "tab")
    tab_folder = os.path.abspath(tab_folder)

    app = Flask(__name__, static_folder=tab_folder, static_url_path="/tab")

    # Allow the Teams Tab (served from a different origin via ngrok) to call
    # /api/* endpoints without CORS errors.
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Register route blueprints
    from routes.cache import cache_bp
    from routes.status import status_bp
    from routes.webhook import webhook_bp

    app.register_blueprint(cache_bp)
    app.register_blueprint(status_bp)
    app.register_blueprint(webhook_bp)

    return app


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3978))
    app = create_app()

    print(f"[Refresh Monitor] Flask server starting on http://0.0.0.0:{port}")
    print(f"  Tab:     http://localhost:{port}/tab/index.html")
    print(f"  Status:  http://localhost:{port}/api/pbi/status")
    print(f"  Cache:   POST http://localhost:{port}/api/pbi/cache")
    print(f"  Webhook: POST http://localhost:{port}/api/webhook")

    # debug=False in production; set DEBUG=1 env var to enable Flask debugger
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("DEBUG") == "1")
