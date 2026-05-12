"""
hmac_verify.py — verify the HMAC-SHA256 signature Teams attaches to every
Outgoing Webhook request.

Teams sends:  Authorization: HMAC <base64-encoded-signature>
The signature is computed over the raw request body bytes using the shared
secret that Teams shows you when you create the Outgoing Webhook.
"""

import base64
import hashlib
import hmac


def verify_hmac(raw_body: bytes, auth_header: str, secret: str) -> bool:
    """
    Return True if the HMAC signature in auth_header matches the expected
    signature computed from raw_body and secret.

    Uses hmac.compare_digest for constant-time comparison (prevents timing attacks).
    """
    if not auth_header or not auth_header.startswith("HMAC "):
        return False

    try:
        received_signature = base64.b64decode(auth_header[5:])  # strip "HMAC "
    except Exception:
        return False

    secret_bytes = base64.b64decode(secret)
    expected_signature = hmac.new(
        secret_bytes, msg=raw_body, digestmod=hashlib.sha256
    ).digest()

    return hmac.compare_digest(expected_signature, received_signature)
