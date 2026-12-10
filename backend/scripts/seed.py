"""Наполнение каталога тестовыми данными (T-012, С-8).

Создаёт ≥ 30 опубликованных экскурсий от ≥ 5 агентств в ≥ 3 странах
(М-3, `docs/design.md` 2.5). Даты — в будущем относительно момента запуска.

Запуск (Windows, cmd), из каталога `backend/`:

    set "DATABASE_URL=postgresql+psycopg://tropa:<пароль>@localhost:5434/tropa"
    .venv\\Scripts\\python scripts\\seed.py

Скрипт сначала очищает таблицы каталога и журналов, затем наполняет их заново.
Все данные вымышленные.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta

from app.db.models import (
    Agency,
    City,
    Country,
    Excursion,
    ExcursionDate,
    ExcursionPlace,
    Photo,
    Place,
    Review,
)
from app.db.session import SessionLocal
from sqlalchemy import text

SECTION = "Что включено и что оплачивается отдельно"

COUNTRIES = [
    ("Россия", [("Екатеринбург", "Asia/Yekaterinburg")]),
    ("Беларусь", [("Минск", "Europe/Minsk")]),
    ("Грузия", [("Тбилиси", "Asia/Tbilisi")]),
]

AGENCIES = [
    ("Уральские маршруты", "+7 (900) 000-11-22", "info@ural-demo.ru", "https://ural-demo.ru"),
    ("Городские истории", "+7 (900) 000-33-44", "hello@city-demo.ru", "https://city-demo.ru"),
    ("БелТур", "+375 (29) 100-20-30", "info@beltur-demo.by", "https://beltur-demo.by"),
    ("Кавказ Трэвел", "+995 (32) 200-30-40", "hello@caucasus-demo.ge", "https://caucasus-demo.ge"),
    ("Тропа-Тур", "+7 (900) 000-55-66", "mail@tropa-demo.ru", "https://tropa-demo.ru"),
]

PLACES_BY_CITY = {
    "Екатеринбург": ["Озеро Шарташ", "Исторический центр Екатеринбурга", "Граница Европы и Азии"],
    "Минск": ["Верхний город", "Национальная библиотека", "Троицкое предместье"],
    "Тбилиси": ["Старый город", "Крепость Нарикала", "Серные бани"],
}

TITLES = [
    "Прогулка вокруг Шарташа",
    "Знакомство с Екатеринбургом",
    "Путешествие к границе Европы и Азии",
    "Вечерний Екатеринбург",
    "Обзорная экскурсия по Минску",
    "Старый город Тбилиси",
    "Легенды Верхнего города",
    "Национальная библиотека изнутри",
    "Троицкое предместье",
    "Крепость Нарикала на рассвете",
    "Серные бани и водопады",
    "Уральские ремёсла",
    "Ночной Минск",
    "Кухня Грузии: гастрономический тур",
    "Каменный пояс Урала",
    "Тайны исторического центра",
    "По следам купцов",
    "Зимний Минск",
    "Винные погреба Кахетии",
    "Горные панорамы Тбилиси",
]


def _truncate(session) -> None:  # type: ignore[no-untyped-def]
    session.execute(
        text(
            "TRUNCATE guest_event, admin_audit, excursion_place, excursion_date, "
            "photo, review, excursion, place, city, country, agency "
            "RESTART IDENTITY CASCADE"
        )
    )


def main() -> int:
    now = datetime.now(UTC)
    session = SessionLocal()
    try:
        _truncate(session)

        cities: list[City] = []
        for country_name, city_list in COUNTRIES:
            country = Country(name=country_name)
            session.add(country)
            session.flush()
            for city_name, timezone in city_list:
                city = City(country_id=country.id, name=city_name, timezone=timezone)
                session.add(city)
                session.flush()
                cities.append(city)
                for place_name in PLACES_BY_CITY[city_name]:
                    session.add(Place(city_id=city.id, name=place_name))

        agencies = [
            Agency(name=name, phone=phone, email=email, website=website)
            for name, phone, email, website in AGENCIES
        ]
        session.add_all(agencies)
        session.flush()

        places = session.query(Place).all()
        created = 0
        for index in range(30):
            base_title = TITLES[index % len(TITLES)]
            suffix = "" if index < len(TITLES) else f" {index // len(TITLES) + 1}"
            title = base_title + suffix
            agency = agencies[index % len(agencies)]
            city_places = [p for p in places if p.city_id == cities[index % len(cities)].id]
            chosen = [city_places[index % len(city_places)]]

            excursion = Excursion(
                agency_id=agency.id,
                title=title,
                description=f"Текст экскурсии. {SECTION}: входной билет не входит.",
                price_rub=1000 + index * 150,
                duration_hours=2 + index % 4,
                has_meal=index % 3 == 0,
                status="published",
                created_at=now,
                updated_at=now,
                published_at=now,
            )
            session.add(excursion)
            session.flush()

            for position, place in enumerate(chosen, start=1):
                session.add(
                    ExcursionPlace(
                        excursion_id=excursion.id, place_id=place.id, position=position
                    )
                )
            for day_offset in (index % 30 + 1, index % 30 + 15):
                session.add(
                    ExcursionDate(
                        excursion_id=excursion.id,
                        starts_at=now + timedelta(days=day_offset, hours=5),
                    )
                )
            session.add(
                Photo(
                    excursion_id=excursion.id,
                    url=f"https://picsum.photos/seed/tropa{excursion.id}/800/600",
                    alt=title,
                    position=1,
                )
            )
            if index % 4 != 3:
                for score in ([5] * (index % 7) + [4] * 5):
                    session.add(
                        Review(
                            excursion_id=excursion.id,
                            score=score,
                            text=None,
                            is_demo=True,
                            created_at=now,
                        )
                    )
            created += 1

        session.commit()
        print(f"Seed готов: {created} экскурсий, {len(agencies)} агентств, {len(COUNTRIES)} стран.")
        return 0
    except Exception as exc:  # noqa: BLE001
        session.rollback()
        print(f"Ошибка seed: {exc}", file=sys.stderr)
        return 1
    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
