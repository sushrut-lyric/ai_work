# Tests for passphrase.py: no database.
from api import passphrase


def test_matches_only_the_exact_passphrase() -> None:
    assert passphrase.matches("open sesame", "open sesame")
    assert not passphrase.matches("open sesame ", "open sesame")
    assert not passphrase.matches("", "open sesame")


def test_an_empty_secret_never_matches() -> None:
    assert not passphrase.matches("", "")
    assert not passphrase.session_valid(passphrase.session_token(""), "")


def test_session_cookie_is_valid_for_its_own_secret_only() -> None:
    token = passphrase.session_token("one")
    assert passphrase.session_valid(token, "one")
    assert not passphrase.session_valid(token, "two")
    assert not passphrase.session_valid(None, "one")
    assert not passphrase.session_valid("not a token", "one")
