import pytest

from projecthub.identity.domain.errors import WeakPasswordError
from projecthub.identity.domain.password import check_password_policy
from projecthub.identity.infrastructure.password_hasher import Argon2PasswordHasher


@pytest.mark.parametrize(
    "password", ["court", "x" * 9, "x" * 257, " espace-au-debut", "a" * 10 + " "]
)
def test_weak_passwords_are_refused(password):
    with pytest.raises(WeakPasswordError):
        check_password_policy(password)


def test_a_long_passphrase_is_accepted():
    check_password_policy("une phrase de passe assez longue")


def test_argon2_hash_verifies_only_the_right_password():
    hasher = Argon2PasswordHasher()
    password_hash = hasher.hash("une phrase de passe")
    assert password_hash.startswith("$argon2id$")
    assert hasher.verify(password_hash, "une phrase de passe")
    assert not hasher.verify(password_hash, "autre chose encore")
    assert not hasher.verify("pas-un-hash", "une phrase de passe")
