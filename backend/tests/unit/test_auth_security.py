"""Sprint 2.1 security utility tests."""

import pytest
from jose import JWTError

from app.core.security import (
    create_access_token_data,
    create_refresh_token_data,
    decode_access_token,
    decode_refresh_token,
    generate_csrf_token,
    get_int_claim,
    get_session_id,
    hash_token,
    verify_token_hash,
)


def test_hardened_access_token_contains_required_claims(user_id, session_id):
    token = create_access_token_data(
        user_id,
        ["user"],
        session_id,
        credential_version=3,
        session_version=2,
        email_verified=True,
    )

    payload = decode_access_token(token.token)

    assert payload["iss"]
    assert payload["aud"]
    assert payload["type"] == "access"
    assert payload["roles"] == ["user"]
    assert get_session_id(payload) == session_id
    assert get_int_claim(payload, "credential_version") == 3
    assert get_int_claim(payload, "session_version") == 2
    assert payload["email_verified"] is True


def test_hardened_refresh_token_contains_session_and_versions(user_id, session_id):
    token = create_refresh_token_data(
        user_id,
        session_id,
        credential_version=5,
        session_version=4,
        email_verified=False,
    )

    payload = decode_refresh_token(token.token)

    assert payload["type"] == "refresh"
    assert get_session_id(payload) == session_id
    assert get_int_claim(payload, "credential_version") == 5
    assert get_int_claim(payload, "session_version") == 4


def test_access_decoder_rejects_refresh_token(user_id, session_id):
    token = create_refresh_token_data(user_id, session_id)

    with pytest.raises(JWTError):
        decode_access_token(token.token)


def test_token_hash_verification_is_deterministic():
    raw = "secret-token"
    digest = hash_token(raw)

    assert verify_token_hash(raw, digest)
    assert not verify_token_hash("other-token", digest)


def test_csrf_tokens_are_random_and_hashable():
    first = generate_csrf_token()
    second = generate_csrf_token()

    assert first != second
    assert verify_token_hash(first, hash_token(first))
