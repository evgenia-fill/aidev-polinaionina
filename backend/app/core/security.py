"""Хэширование паролей администратора.

Реализация использует argon2id (`argon2-cffi`). Пароль в открытом виде
не сохраняется и не возвращается.
"""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Вернуть argon2id-хэш пароля."""
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Проверить пароль против хэша."""
    try:
        _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    return True
