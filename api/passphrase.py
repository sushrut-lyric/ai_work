# The shared passphrase: check what was typed, and sign and check the session cookie.
import hashlib
import hmac


def matches(typed: str, secret: str) -> bool:
    # An empty secret never matches: an app with no passphrase set is closed, not open.
    return bool(secret) and hmac.compare_digest(typed.encode(), secret.encode())


def session_token(secret: str) -> str:
    return hmac.new(secret.encode(), b"nct-session", hashlib.sha256).hexdigest()


def session_valid(cookie: str | None, secret: str) -> bool:
    if not secret or not cookie:
        return False
    return hmac.compare_digest(cookie, session_token(secret))
