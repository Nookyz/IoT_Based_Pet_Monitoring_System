import hashlib
import hmac
import secrets


def generate_token() -> str:
    """Create a random device token (256 bits)."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    # Tokens are random and long, so a plain SHA-256 is enough (no password-style KDF needed).
    return hashlib.sha256(token.encode()).hexdigest()


def tokens_match(candidate: str, expected: str) -> bool:
    """Constant-time comparison."""
    return hmac.compare_digest(candidate.encode(), expected.encode())


def verify_token(token: str, token_hash: str) -> bool:
    return tokens_match(hash_token(token), token_hash)
