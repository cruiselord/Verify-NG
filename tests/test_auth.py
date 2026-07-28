import hashlib

from api.middleware.auth import hash_api_key, generate_api_key, verify_api_key


def test_hash_is_consistent():
    key = "vng_test_abc123"
    h1 = hash_api_key(key)
    h2 = hash_api_key(key)
    assert h1 == h2


def test_hash_is_deterministic():
    key = "vng_test_abc123"
    h = hash_api_key(key)
    assert isinstance(h, str)
    assert len(h) == 64  # sha256 hex


def test_generate_api_key_format():
    raw, hashed = generate_api_key("live")
    assert raw.startswith("vng_live_")
    assert len(raw) > 20
    assert hashed == hashlib.sha256(raw.encode()).hexdigest()


def test_generate_api_key_test_env():
    raw, hashed = generate_api_key("test")
    assert raw.startswith("vng_test_")


def test_verify_valid_key():
    raw, hashed = generate_api_key("live")
    assert verify_api_key(raw, hashed) is True


def test_verify_invalid_key():
    _, hashed = generate_api_key("live")
    assert verify_api_key("wrong_key", hashed) is False
