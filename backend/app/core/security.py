"""Хэширование паролей администратора.

Реализация использует argon2id (`argon2-cffi`). Пароль в открытом виде
не сохраняется и не возвращается.
"""


def hash_password(password: str) -> str:
    """Вернуть argon2id-хэш пароля."""
    raise NotImplementedError


def verify_password(password: str, password_hash: str) -> bool:
    """Проверить пароль против хэша."""
    raise NotImplementedError
