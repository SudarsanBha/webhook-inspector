from app.core.webhook_security import (
    generate_webhook_token,
    hash_webhook_token,
    verify_webhook_token,
)


def test_generate_webhook_token_has_correct_prefix():
    token = generate_webhook_token()

    assert token.startswith("whsec_")


def test_generate_webhook_token_has_correct_length():
    token = generate_webhook_token()

    assert len(token) == 49


def test_generate_webhook_tokens_are_unique():
    token1 = generate_webhook_token()
    token2 = generate_webhook_token()

    assert token1 != token2


def test_hash_webhook_token_returns_64_characters():
    token = generate_webhook_token()
    hashed = hash_webhook_token(token)

    assert len(hashed) == 64


def test_same_token_produces_same_hash():
    token = generate_webhook_token()
    hash1 = hash_webhook_token(token)
    hash2 = hash_webhook_token(token)

    assert hash1 == hash2


def test_hash_differs_from_original_token():
    token = generate_webhook_token()
    hashed = hash_webhook_token(token)

    assert hashed != token


def test_verify_webhook_token_accepts_valid_token():
    token = generate_webhook_token()
    stored_hash = hash_webhook_token(token)

    assert verify_webhook_token(token, stored_hash)


def test_verify_webhook_token_rejects_invalid_token():
    token = generate_webhook_token()
    stored_hash = hash_webhook_token(token)
    wrong_token = generate_webhook_token()

    assert not verify_webhook_token(
        wrong_token,
        stored_hash,
    )


def test_verify_webhook_token_rejects_modified_token():
    token = generate_webhook_token()
    stored_hash = hash_webhook_token(token)
    modified_token = token + "A"

    assert not verify_webhook_token(
        modified_token,
        stored_hash,
    )
