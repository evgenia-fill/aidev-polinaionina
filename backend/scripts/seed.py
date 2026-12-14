"""Наполнение каталога тестовыми данными (T-012, С-8).

Создаёт ≥ 30 опубликованных экскурсий от ≥ 5 агентств в ≥ 3 странах
(М-3, `docs/design.md` 2.5). Даты — в будущем относительно момента запуска.
Названия экскурсий соответствуют городу выбранного места.

Фотографии не ссылаются на внешние сервисы: seed сохраняет локальный
placeholder в `uploads/excursions/<id>/seed.png` и записывает относительный
URL в `photo.url`. При повторном запуске seed таблицы очищаются, а старые
файлы остаются (каталог `uploads/excursions/` очищается при необходимости
вручную).

Запуск (Windows, cmd), из каталога `backend/`:

    set "DATABASE_URL=postgresql+psycopg://tropa:<пароль>@localhost:5434/tropa"
    .venv\\Scripts\\python scripts\\seed.py

Все данные вымышленные.
"""

from __future__ import annotations

import base64
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.core.config import get_settings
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

DESCRIPTION_TEMPLATES = [
    (
        "Прогулка познакомит вас с главными достопримечательностями и скрытыми уголками маршрута. "
        "Гид расскажет об истории, архитектуре и современной жизни места."
    ),
    (
        "Неспешная прогулка для тех, кто хочет увидеть город по-настоящему. "
        "Маршрут проходит через парки, набережные и исторические кварталы."
    ),
    (
        "Атмосферная экскурсия с остановками для фотографий и небольшими "
        "рассказами о местных легендах. Подходит для семей с детьми и небольших компаний."
    ),
    (
        "Познавательный маршрут, во время которого вы узнаете, как развивался "
        "этот край и какие события сформировали его облик."
    ),
    (
        "Лёгкая прогулка с комфортным темпом и живым рассказом гида. "
        "В конце маршрута — время на вопросы и рекомендации по местам для самостоятельных прогулок."
    ),
]

NOT_INCLUDED = [
    "входные билеты в музеи и достопримечательности",
    "транспорт до места начала экскурсии",
    "питание и напитки в кафе",
    "сувениры и личные покупки",
    "дополнительные услуги по желанию",
]


def build_description(index: int) -> str:
    base = DESCRIPTION_TEMPLATES[index % len(DESCRIPTION_TEMPLATES)]
    not_included = NOT_INCLUDED[index % len(NOT_INCLUDED)]
    return f"{base} {SECTION}: {not_included}."

# 1×1 px PNG, демонстрационное фото.
PLACEHOLDER_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)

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

TITLES_BY_CITY = {
    "Екатеринбург": [
        "Уральские ремёсла",
        "Каменный пояс Урала",
        "Тайны исторического центра",
        "По следам купцов",
        "Промышленная история Урала",
        "Высокий берег Исети",
        "Екатеринбург глазами местных",
        "Заводской район",
    ],
    "Минск": [
        "Обзорная экскурсия по Минску",
        "Ночной Минск",
        "Легенды Верхнего города",
        "Национальная библиотека изнутри",
        "Троицкое предместье",
        "Зимний Минск",
        "Минские ворота",
        "Кофе и истории столицы",
        "Минск вечером",
        "Парк Горького",
        "Мемориальная зала",
        "Белорусская кухня",
    ],
    "Тбилиси": [
        "Старый город Тбилиси",
        "Крепость Нарикала на рассвете",
        "Серные бани и водопады",
        "Кухня Грузии: гастрономический тур",
        "Винные погреба Кахетии",
        "Горные панорамы Тбилиси",
        "Легенды Кура",
        "Тбилисские дворики",
        "Мост Мира",
        "Тбилисский ботанический сад",
        "Кахетинская свадьба",
        "Грузинский хлеб",
    ],
}

# Первые экскурсии Екатеринбурга — как в `docs/design.md` 2.5.
EKB_HIGHLIGHTS: list[dict[str, object]] = [
    {
        "title": "Прогулка вокруг Шарташа",
        "agency_index": 0,
        "place_index": 0,
        "price_rub": 1500,
        "duration_hours": 2,
        "has_meal": False,
        "local_hour": 10,
        "reviews": [5] * 12 + [4] * 12,
    },
    {
        "title": "Знакомство с Екатеринбургом",
        "agency_index": 1,
        "place_index": 1,
        "price_rub": 2000,
        "duration_hours": 3,
        "has_meal": True,
        "local_hour": 11,
        "reviews": [5] * 3 + [4] * 15,
    },
    {
        "title": "Путешествие к границе Европы и Азии",
        "agency_index": 0,
        "place_index": 2,
        "price_rub": 2800,
        "duration_hours": 4,
        "has_meal": False,
        "local_hour": 9,
        "reviews": [],
    },
    {
        "title": "Вечерний Екатеринбург",
        "agency_index": 1,
        "place_index": 1,
        "price_rub": 1900,
        "duration_hours": 2,
        "has_meal": False,
        "local_hour": 18,
        "reviews": [4] * 5 + [5] * 4,
    },
]

EXCURSIONS_PER_CITY = 12


def _truncate(session) -> None:  # type: ignore[no-untyped-def]
    session.execute(
        text(
            "TRUNCATE guest_event, admin_audit, excursion_place, excursion_date, "
            "photo, review, excursion, place, city, country, agency "
            "RESTART IDENTITY CASCADE"
        )
    )


def _utc_for_city(local_day_offset: int, local_hour: int, timezone: str) -> datetime:
    """Перевести локальную дату/час города в UTC.

    Для seed используется упрощённый сдвиг: Asia/Yekaterinburg +05:00,
    Europe/Minsk +03:00, Asia/Tbilisi +04:00.
    """
    offset_hours = {"Asia/Yekaterinburg": 5, "Europe/Minsk": 3, "Asia/Tbilisi": 4}[timezone]
    return datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(
        days=local_day_offset, hours=local_hour - offset_hours
    )


def _write_seed_photo(excursion_id: int, uploads_dir: Path) -> str:
    directory = uploads_dir / "excursions" / str(excursion_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "seed.png"
    path.write_bytes(PLACEHOLDER_PNG)
    return f"/uploads/excursions/{excursion_id}/seed.png"


def main() -> int:
    now = datetime.now(UTC)
    session = SessionLocal()
    settings = get_settings()
    uploads_dir = settings.uploads_dir
    try:
        _truncate(session)

        cities: list[City] = []
        city_by_name: dict[str, City] = {}
        for country_name, city_list in COUNTRIES:
            country = Country(name=country_name)
            session.add(country)
            session.flush()
            for city_name, timezone in city_list:
                city = City(country_id=country.id, name=city_name, timezone=timezone)
                session.add(city)
                session.flush()
                cities.append(city)
                city_by_name[city_name] = city
                for place_name in PLACES_BY_CITY[city_name]:
                    session.add(Place(city_id=city.id, name=place_name))

        agencies = [
            Agency(name=name, phone=phone, email=email, website=website)
            for name, phone, email, website in AGENCIES
        ]
        session.add_all(agencies)
        session.flush()

        places = session.query(Place).all()
        place_by_name: dict[str, Place] = {p.name: p for p in places}

        created = 0
        for city in cities:
            city_places = PLACES_BY_CITY[city.name]
            titles = TITLES_BY_CITY[city.name]
            highlights = EKB_HIGHLIGHTS if city.name == "Екатеринбург" else []

            for index in range(EXCURSIONS_PER_CITY):
                if index < len(highlights):
                    highlight = highlights[index]
                    title = str(highlight["title"])
                    agency = agencies[int(highlight["agency_index"])]
                    place = place_by_name[city_places[int(highlight["place_index"])]]
                    price_rub = int(highlight["price_rub"])
                    duration_hours = int(highlight["duration_hours"])
                    has_meal = bool(highlight["has_meal"])
                    starts_at = _utc_for_city(
                        local_day_offset=index + 1,
                        local_hour=int(highlight["local_hour"]),
                        timezone=city.timezone,
                    )
                    review_scores: list[int] = list(highlight["reviews"])  # type: ignore[arg-type]
                else:
                    generic_index = index - len(highlights)
                    title = titles[generic_index % len(titles)]
                    agency = agencies[(city.id + generic_index) % len(agencies)]
                    place = place_by_name[city_places[generic_index % len(city_places)]]
                    price_rub = 1000 + (city.id * 1000 + generic_index) * 150
                    duration_hours = 2 + generic_index % 4
                    has_meal = generic_index % 3 == 0
                    starts_at = now + timedelta(days=generic_index + 1, hours=5)
                    review_scores = (
                        [5] * (generic_index % 7) + [4] * 5 if generic_index % 4 != 3 else []
                    )

                excursion = Excursion(
                    agency_id=agency.id,
                    title=title,
                    description=build_description(created),
                    price_rub=price_rub,
                    duration_hours=duration_hours,
                    has_meal=has_meal,
                    status="published",
                    created_at=now,
                    updated_at=now,
                    published_at=now,
                )
                session.add(excursion)
                session.flush()

                session.add(
                    ExcursionPlace(
                        excursion_id=excursion.id, place_id=place.id, position=1
                    )
                )
                session.add(
                    ExcursionDate(
                        excursion_id=excursion.id,
                        starts_at=starts_at,
                    )
                )
                session.add(
                    Photo(
                        excursion_id=excursion.id,
                        url=_write_seed_photo(excursion.id, uploads_dir),
                        alt=title,
                        position=1,
                    )
                )
                for score in review_scores:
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
