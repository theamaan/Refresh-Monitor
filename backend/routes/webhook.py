"""
webhook.py — POST /api/webhook

Handles Teams Outgoing Webhook @mentions.
Teams signs every request with HMAC-SHA256 using the secret it shows you
when you create the Outgoing Webhook.  We verify this before responding.

Response: Adaptive Card table of all datasets + refresh status.
"""

import os
from flask import Blueprint, request, jsonify
from utils.hmac_verify import verify_hmac
from utils.data_store import get_items, get_last_updated
from utils.adaptive_card import build_refresh_card

webhook_bp = Blueprint("webhook", __name__)


@webhook_bp.route("/api/webhook", methods=["POST"])
def handle_webhook():
    raw_body = request.get_data()
    auth_header = request.headers.get("Authorization", "")
    secret = os.environ.get("WEBHOOK_HMAC_SECRET", "")

    if not secret or not verify_hmac(raw_body, auth_header, secret):
        return jsonify({"error": "Unauthorized"}), 401

    items = get_items()
    last_updated = get_last_updated()
    card_payload = build_refresh_card(items, last_updated)

    return jsonify(card_payload)
