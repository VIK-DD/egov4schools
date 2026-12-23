"""Password hashing with argon2id, and the one rule we ask of a password."""
from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error

LUNGIME_MINIMA = 12
# Sign-in refuses anything longer, so a longer password could be set but never used.
LUNGIME_MAXIMA = 1024

_hasher = PasswordHasher()


def hash_parola(parola: str) -> str:
    return _hasher.hash(parola)


def verifica_parola(hash_stocat: str, parola: str) -> bool:
    """False for a wrong password and for a hash we cannot read; never raises."""
    try:
        return _hasher.verify(hash_stocat, parola)
    except (Argon2Error, ValueError, TypeError):
        return False


def parola_valida(parola: str) -> bool:
    return LUNGIME_MINIMA <= len(parola) <= LUNGIME_MAXIMA


# Verified against when the account does not exist, so answering takes the same time
# either way and the reply cannot be read as "this address is unknown".
HASH_FALS = hash_parola("parolă care nu deschide niciun cont")
