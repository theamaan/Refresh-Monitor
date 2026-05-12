"""
cache.py — POST /api/pbi/cache

Power Automate calls this endpoint every 30 minutes with the latest
dataset refresh data.  A shared secret in the X-Cache-Secret header
prevents arbitrary third-party writes.
"""

import os
from flask import Blueprint, request, jsonify
from utils.data_store import set_items

cache_bp = Blueprint("cache", __name__)


@cache_bp.route("/api/pbi/cache", methods=["POST"])
def receive_cache():
    # Validate shared secret
    expected = os.environ.get("CACHE_SECRET", "")
    received = request.headers.get("X-Cache-Secret", "")
    if not expected or received != expected:
        return jsonify({"error": "Unauthorized"}), 401

    payload = request.get_json(silent=True)
    if not payload or "items" not in payload:
        return jsonify({"error": "Invalid payload — expected { items: [...] }"}), 400

    set_items(payload["items"])
    return "", 204
