import secrets
import hashlib
import hmac

def generate_webhook_token() -> str:
    random_token = secrets.token_urlsafe(32)

    return f"whsec_{random_token}"


def hash_webhook_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def verify_webhook_token(token: str, stored_hash: str) -> bool:
    token_hash = hash_webhook_token(token)

    return hmac.compare_digest(
        token_hash,
        stored_hash,
    )