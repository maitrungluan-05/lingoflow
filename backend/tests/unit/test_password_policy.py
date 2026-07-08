"""Sprint 2.1 password policy tests."""

import pytest

from app.core.exceptions import ValidationError
from app.core.security import hash_password
from app.domains.auth.password_policy import PasswordPolicy


def test_password_policy_accepts_strong_password():
    PasswordPolicy(min_length=8).validate("Str0ng!Pass")


@pytest.mark.parametrize(
    "password",
    [
        "short!1A",
        "lowercase1!",
        "UPPERCASE1!",
        "NoNumber!",
        "NoSymbol1",
        " Leading1!",
        "Trailing1! ",
    ],
)
def test_password_policy_rejects_weak_passwords(password):
    with pytest.raises(ValidationError):
        PasswordPolicy(min_length=10).validate(password)


def test_password_policy_rejects_recently_used_password():
    policy = PasswordPolicy(min_length=8)
    previous_hash = hash_password("Str0ng!Pass")

    with pytest.raises(ValidationError, match="used recently"):
        policy.ensure_not_reused("Str0ng!Pass", [previous_hash])


def test_password_policy_allows_new_password():
    policy = PasswordPolicy(min_length=8)
    previous_hash = hash_password("OldStr0ng!Pass")

    policy.ensure_not_reused("NewStr0ng!Pass", [previous_hash])
