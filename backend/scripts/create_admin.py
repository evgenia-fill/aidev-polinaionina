"""CLI для создания учётной записи администратора.

Использование:
    python scripts/create_admin.py <email> <password>
"""

import argparse
import os
import sys

from argon2 import PasswordHasher
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.models import AdminUser  # noqa: E402

MIN_PASSWORD_LENGTH = 12


def main() -> None:
    parser = argparse.ArgumentParser(description="Создать администратора")
    parser.add_argument("email", help="Email администратора")
    parser.add_argument("password", help="Пароль (минимум 12 символов)")
    args = parser.parse_args()

    if len(args.password) < MIN_PASSWORD_LENGTH:
        print(
            f"Ошибка: пароль должен быть не короче {MIN_PASSWORD_LENGTH} символов",
            file=sys.stderr,
        )
        sys.exit(1)

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("Ошибка: задайте DATABASE_URL", file=sys.stderr)
        sys.exit(1)

    hasher = PasswordHasher()
    password_hash = hasher.hash(args.password)

    engine = create_engine(database_url)
    with Session(engine) as session:
        user = AdminUser(email=args.email, password_hash=password_hash)
        session.add(user)
        session.commit()
        print(f"Создан администратор: {args.email}")


if __name__ == "__main__":
    main()
