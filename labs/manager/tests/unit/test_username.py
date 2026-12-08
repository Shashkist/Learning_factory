import hashlib
import hmac

from app.auth import (
    id_hash,
    login_hash,
    normalize_username,
    username_hash,
    valid_username,
)
from app.teacher import check_lines, split_lines

SECRET = "unit-test-" + "secret"  # throwaway


def test_normalize_username_strips_and_lowercases_only():
    assert normalize_username("  Fake.User\t") == "fake.user"
    assert normalize_username("fake user") == "fake user"


def test_valid_username_edges():
    for ok in ("abc", "a" + "b" * 31, "a.-_9", " ABC "):
        assert valid_username(ok), ok
    for bad in ("ab", "a" * 33, "1abc", "-abc", "ab c", "ab\nc", "", "abc٣", "דנה"):
        assert not valid_username(bad), bad


def test_username_hash_is_keyed_and_prefixed():
    want = hmac.new(SECRET.encode(), b"u:fake.user", hashlib.sha256).hexdigest()
    assert username_hash(" Fake.User ", SECRET) == want
    assert username_hash("fake.user", SECRET + "x") != want
    assert username_hash("abc", SECRET) != id_hash("abc", SECRET)


def test_login_hash_by_shape():
    assert login_hash(" 00123 ", SECRET) == (id_hash("123", SECRET), "id")
    assert login_hash("Fake.User", SECRET) == (username_hash("fake.user", SECRET), "username")
    for neither in ("", "  ", "ab", "1abc", "0", "fake user"):
        assert login_hash(neither, SECRET) is None, neither


def _codes(text: str, signin: str) -> dict[int, str]:
    return {n: e["code"] for n, e in check_lines(split_lines(text), signin).items()}


def test_check_lines_username_class():
    text = "fake.one, A\n123456, B\nfake.two\nFAKE.ONE, C\nfake.three, D"
    assert _codes(text, "username") == {
        2: "invalid_username",
        3: "missing_name",
        4: "duplicate_in_paste",
    }


def test_check_lines_error_messages_never_repeat_the_username():
    errors = check_lines(split_lines("1fakename, A\nfake.one, B\nfake.one, C"), "username")
    assert errors and all("fake" not in e["message"] for e in errors.values())


def test_check_lines_id_class_refuses_usernames():
    assert _codes("fake.one, A\n123456, B", "id") == {1: "invalid_id"}
