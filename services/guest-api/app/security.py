"""API-key and webhook-signature checks. Pure functions, no framework imports."""

import hashlib
import hmac
import time


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def api_key_valid(key_hashes: dict[str, str], hotel_id: str, presented: str | None) -> bool:
    """True only if `presented` is the key for exactly this hotel.

    An unknown hotel and a wrong key give the same answer, so callers can't
    enumerate which hotel IDs exist. compare_digest avoids timing leaks.
    """
    expected = key_hashes.get(hotel_id)
    if not presented or expected is None:
        return False
    return hmac.compare_digest(hash_key(presented), expected)


def sign_webhook(secret: str, timestamp: str, body: bytes) -> str:
    mac = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256)
    return "sha256=" + mac.hexdigest()


def webhook_valid(
    secret: str,
    timestamp: str | None,
    signature: str | None,
    body: bytes,
    max_skew_s: int = 300,
    now: float | None = None,
) -> bool:
    """HMAC over "<timestamp>.<body>". The timestamp window blocks replayed requests."""
    if not secret or not timestamp or not signature:
        return False
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    current = time.time() if now is None else now
    if abs(current - ts) > max_skew_s:
        return False
    return hmac.compare_digest(sign_webhook(secret, timestamp, body), signature)
