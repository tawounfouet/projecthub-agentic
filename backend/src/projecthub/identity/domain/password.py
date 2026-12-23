"""Règles minimales des mots de passe (le hachage est un port, voir application/ports.py)."""

from projecthub.identity.domain.errors import WeakPasswordError

MIN_LENGTH = 10
MAX_LENGTH = 256


def check_password_policy(password: str) -> None:
    """Longueur avant tout : une phrase de passe vaut mieux qu'un mélange court de symboles."""
    if len(password) < MIN_LENGTH:
        raise WeakPasswordError(f"Le mot de passe doit contenir au moins {MIN_LENGTH} caractères.")
    if len(password) > MAX_LENGTH:
        raise WeakPasswordError(f"Le mot de passe doit contenir au plus {MAX_LENGTH} caractères.")
    if password.strip() != password or not password.strip():
        raise WeakPasswordError("Le mot de passe ne doit pas commencer ni finir par un espace.")
