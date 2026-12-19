from app.security import api_key_valid, hash_key, sign_webhook, webhook_valid

KEYS = {"hotel-a": hash_key("key-a"), "hotel-b": hash_key("key-b")}


def test_key_only_works_for_its_own_hotel():
    assert api_key_valid(KEYS, "hotel-a", "key-a")
    assert not api_key_valid(KEYS, "hotel-b", "key-a")


def test_unknown_hotel_and_missing_key_rejected():
    assert not api_key_valid(KEYS, "hotel-x", "key-a")
    assert not api_key_valid(KEYS, "hotel-a", None)


def test_webhook_signature_and_replay_window():
    body = b'{"x":1}'
    sig = sign_webhook("s3cret", "1000", body)
    assert webhook_valid("s3cret", "1000", sig, body, now=1100)
    assert not webhook_valid("s3cret", "1000", sig, body + b" ", now=1100)  # tampered
    assert not webhook_valid("s3cret", "1000", sig, body, now=2000)  # replayed late
    assert not webhook_valid("", "1000", sig, body, now=1100)  # secret not configured
