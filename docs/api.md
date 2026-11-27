# Контракт API: «Тропа»

Договор фронта и бэкенда. Фронт и бэкенд делаются по нему независимо. Меняется только архитектором и с согласия владельца продукта (`architecture.md` §8.4).

## 0. Соглашения

- База: `https://<адрес API>/api/v1`. Формат JSON, UTF-8, поля `snake_case`.
- Суммы — целые рубли числом (`1500`), даты — `YYYY-MM-DD`, моменты времени — ISO 8601 с часовым поясом (`2026-12-05T10:00:00+05:00`).
- Гостевые операции — без авторизации. Админские — с сессией в cookie `tropa_session` (httpOnly, Secure, SameSite=Lax).
- Пагинация: `page` с 1, `per_page` всегда 20 (ФТ-9). Сортировка: `sort=price|rating|nearest_date`, по умолчанию `price` (ФТ-8).
- Форматирование («1 500 ₽», «05.12.2026», «10:00 (местное время)») делает фронт; API отдаёт числа и ISO-строки (НФТ-5).
- Ошибки — единый формат:

```json
{"error": {"code": "validation_failed", "message": "Проверьте параметры",
  "fields": [{"field": "price_from", "message": "Укажите целое число больше 0"}]}}
```

| HTTP | `code` | Когда |
|---|---|---|
| 400 | `validation_failed` | неверные параметры или поля формы |
| 401 | `unauthorized` | нет сессии или она истекла: «Сессия завершена. Войдите снова» |
| 401 | `invalid_credentials` | «Неверный email или пароль» |
| 403 | `forbidden` | нет прав |
| 404 | `not_found` | объект не найден |
| 404 | `excursion_unavailable` | «Экскурсия недоступна» (ФТ-31) |
| 409 | `publication_blocked` | «Публикация невозможна: заполните обязательные поля» (ФТ-25) |
| 423 | `locked` | «Вход заблокирован на 15 минут» (ФТ-1) |
| 429 | `rate_limited` | слишком много запросов |

## 1. Операции

| Операция | Закрывает | Что отдаёт | Ошибки |
|---|---|---|---|
| `GET /geo/countries` | ФТ-2 | список стран | — |
| `GET /geo/cities?country_id=` | ФТ-2 | города страны с часовым поясом | 400 |
| `GET /geo/places?city_id=` | ФТ-2 | места города | 400 |
| `GET /agencies` | ФТ-5 | агентства для фильтра | — |
| `GET /excursions` | ФТ-2–ФТ-11 | страница опубликованных экскурсий | 400 |
| `GET /excursions/compare?ids=` | ФТ-20–ФТ-22 | данные для таблицы и список снятых с публикации | 400 |
| `GET /excursions/{id}` | ФТ-12–ФТ-16, ФТ-31, ФТ-32 | карточка экскурсии | 404 |
| `POST /events` | ФТ-33 | 204, событие записано | 400 |
| `POST /admin/session` | ФТ-1, ФТ-29 | 200 + cookie сессии | 400, 401, 423, 429 |
| `GET /admin/session` | ФТ-29 | текущий администратор или 401 | 401 |
| `DELETE /admin/session` | ФТ-29 | 204 | 401 |
| `GET /admin/excursions` | ФТ-25, ФТ-27 | список со статусами и черновиками | 401 |
| `POST /admin/excursions` | ФТ-25, ФТ-26, ФТ-28 | созданная экскурсия (черновик) | 400, 401 |
| `PATCH /admin/excursions/{id}` | ФТ-25, ФТ-26, ФТ-28 | обновлённая экскурсия | 400, 401, 404 |
| `POST /admin/excursions/{id}/publish` | ФТ-25 | статус `published` | 401, 404, 409 |
| `POST /admin/excursions/{id}/unpublish` | ФТ-27 | статус `draft` | 401, 404 |
| `POST /admin/excursions/{id}/photos` | ФТ-14, ФТ-25 | `{id, url}` загруженного фото | 400, 401, 404 |
| `GET /admin/agencies` | ФТ-23 | агентства | 401 |
| `POST /admin/agencies` | ФТ-23 | созданное агентство | 400, 401 |
| `PATCH /admin/agencies/{id}` | ФТ-23 | обновлённое агентство | 400, 401, 404 |
| `GET /admin/countries`, `POST /admin/countries`, `PATCH /admin/countries/{id}` | ФТ-24 | справочник стран | 400, 401, 404 |
| `GET /admin/cities`, `POST /admin/cities`, `PATCH /admin/cities/{id}` | ФТ-24 | города с часовым поясом | 400, 401, 404 |
| `GET /admin/places`, `POST /admin/places`, `PATCH /admin/places/{id}` | ФТ-24 | места | 400, 401, 404 |
| `GET /admin/audit` | ФТ-30 | журнал действий администратора | 401 |

### 1.1. Что не требует API

- ФТ-17, ФТ-18, ФТ-19, ФТ-21 — работа со списком сравнения в браузере (`localStorage`), серверного хранения нет (БП-5).
- ФТ-22 — хранение в браузере + проверка актуальности через `GET /excursions/compare`.
- ФТ-30 — запись журнала делает сервер внутри админских операций; отдельный вызов из фронта не нужен.

## 2. Пример: `GET /excursions`

Параметры: `place_id` (обязателен), `date` (необязателен, `YYYY-MM-DD`), `agency_id`, `price_from`, `price_to`, `sort`, `page`.

```http
GET /api/v1/excursions?place_id=3&date=2026-12-05&sort=price&page=1
```

```json
{
  "query": {"place_id": 3, "date": "2026-12-05", "agency_id": null,
            "price_from": null, "price_to": null, "sort": "price", "page": 1},
  "total": 3,
  "page": 1,
  "per_page": 20,
  "items": [
    {
      "id": 1,
      "title": "Прогулка вокруг Шарташа",
      "agency": {"id": 1, "name": "Уральские маршруты"},
      "price_rub": 1500,
      "duration_hours": 2,
      "has_meal": false,
      "rating": {"value": 4.8, "reviews_count": 24},
      "nearest_date": {"starts_at": "2026-12-05T10:00:00+05:00", "timezone": "Asia/Yekaterinburg"},
      "photo_url": "https://storage.example/excursions/1/cover.jpg"
    }
  ]
}
```

Правила:
- В выдачу попадают только `published` с будущей датой по часовому поясу города (БП-2, ФТ-2–ФТ-4).
- `price_from` > `price_to` → 400, поле `price_to`, текст «От не может быть больше До» (ФТ-6).
- Нецелое или ≤ 0 → 400, поле, текст «Укажите целое число больше 0» (ФТ-6).
- `page` < 1 или не число → 400; страница за последней → пустой `items` и `total`.
- Пустой результат — 200 с `items: []`; текст «Ничего не найдено» показывает фронт (ФТ-11).

## 3. Пример: `GET /excursions/{id}`

```json
{
  "id": 1,
  "title": "Прогулка вокруг Шарташа",
  "status": "published",
  "agency": {"id": 1, "name": "Уральские маршруты",
             "contacts": {"phone": "+7 (900) 000-11-22", "email": "info@ural-demo.ru", "website": "https://ural-demo.ru"}},
  "description": "Текст экскурсии. Что включено и что оплачивается отдельно: …",
  "price_rub": 1500,
  "duration_hours": 2,
  "has_meal": false,
  "places": [{"id": 7, "name": "Озеро Шарташ", "position": 1}],
  "dates": [{"starts_at": "2026-12-05T10:00:00+05:00", "timezone": "Asia/Yekaterinburg"}],
  "photos": [{"id": 10, "url": "https://storage.example/excursions/1/1.jpg", "alt": "Озеро Шарташ"}],
  "rating": {"value": 4.8, "reviews_count": 24},
  "reviews": {"demo": true, "items": [{"score": 5, "text": "Отличная прогулка", "created_at": "2026-11-01T12:00:00+05:00"}]}
}
```

- `reviews.demo = true` — фронт показывает плашку «Демонстрационные данные» (ФТ-32, БП-12).
- Места идут по `position` (ФТ-13); контакты — только заполненные (ФТ-16, БП-9).
- Черновик или неизвестный `id` → 404 `excursion_unavailable`, «Экскурсия недоступна» (ФТ-31).

## 4. Пример: `GET /excursions/compare?ids=1,2,4`

```json
{
  "items": [
    {"id": 1, "title": "Прогулка вокруг Шарташа", "price_rub": 1500, "duration_hours": 2,
     "has_meal": false, "places": ["Озеро Шарташ"], "rating": {"value": 4.8, "reviews_count": 24},
     "nearest_date": {"starts_at": "2026-12-05T10:00:00+05:00", "timezone": "Asia/Yekaterinburg"}},
    {"id": 2, "title": "Знакомство с Екатеринбургом", "price_rub": 2000, "duration_hours": 3,
     "has_meal": true, "places": ["Исторический центр Екатеринбурга"], "rating": {"value": 4.6, "reviews_count": 18},
     "nearest_date": {"starts_at": "2026-12-06T11:00:00+05:00", "timezone": "Asia/Yekaterinburg"}}
  ],
  "removed": [
    {"id": 4, "reason": "draft", "message": "Экскурсия снята с публикации и убрана из сравнения"}
  ]
}
```

- `ids` — 2–4 целых числа (БП-5); иначе 400.
- Снятые с публикации и несуществующие `id` не попадают в `items`, а возвращаются в `removed` с текстом из `design.md` 2.4 (ФТ-22).
- Если после удаления осталось меньше двух, фронт скрывает таблицу и показывает «Добавьте ещё хотя бы одну экскурсию» (ФТ-21).

## 5. `POST /events`

```json
{"type": "contact_click", "excursion_id": 1}
```

- `type`: `card_open`, `contact_click`, `compare_open`.
- Никаких персональных данных: ни IP, ни cookie, ни email в теле и в записи (БП-13, ФТ-33).
- Ответ 204. Ошибка записи журнала не ломает сценарий: API отвечает 204, ошибка уходит в серверный лог.

## 6. Администратор: вход и сессия

```http
POST /api/v1/admin/session
{"email": "admin@excursions-demo.ru", "password": "…"}
```

- Успех: 200 `{"email": "admin@excursions-demo.ru"}`, cookie `tropa_session`.
- Неверные данные: 401 `invalid_credentials`, «Неверный email или пароль».
- 5 ошибок подряд: 423 `locked`, «Вход заблокирован на 15 минут» (ФТ-1, БП-10).
- Пароль короче 12 символов не создаётся при развёртывании (ФТ-29, БП-11).
- `GET /admin/session` возвращает администратора, если сессия жива; после 30 минут бездействия — 401 «Сессия завершена. Войдите снова» (ФТ-29).
- `DELETE /admin/session` завершает сессию.

## 7. Администратор: экскурсии

`POST /admin/excursions` и `PATCH /admin/excursions/{id}`:

```json
{
  "agency_id": 1,
  "title": "Прогулка вокруг Шарташа",
  "description": "Текст. Что включено и что оплачивается отдельно: …",
  "price_rub": 1500,
  "duration_hours": 2,
  "has_meal": false,
  "place_ids": [7, 8],
  "dates": ["2026-12-05T05:00:00Z", "2026-12-12T05:00:00Z"]
}
```

- Даты принимаются в UTC и сохраняются в UTC; отображение — по часовому поясу города (ФТ-26).
- `price_rub` ≤ 0 или нецелое → 400 «Цена должна быть больше 0» (ФТ-28, БП-1).
- `duration_hours` ≤ 0 → 400 «Длительность должна быть больше 0» (ФТ-28).
- Пустой `title` → 400 «Заполните название».
- Нет раздела «Что включено и что оплачивается отдельно» → 400 «Добавьте раздел „Что включено и что оплачивается отдельно“» (БП-3).
- Новая экскурсия всегда создаётся как `draft` (ФТ-25).

`POST /admin/excursions/{id}/publish`:
- Проверяет агентство, название, описание с разделом, цену, длительность, места, питание, хотя бы одно фото и контакт агентства (БП-3).
- Неполный набор → 409 `publication_blocked`, «Публикация невозможна: заполните обязательные поля», в `fields` — незаполненные поля.
- Нет фото → поле `photos`, «Добавьте хотя бы одно фото».

`POST /admin/excursions/{id}/unpublish`:
- Статус → `draft`; экскурсия исчезает из поиска, данные и отзывы сохраняются (ФТ-27).

`POST /admin/excursions/{id}/photos` — `multipart/form-data`, поле `file`:
- Допустимо: JPEG, PNG, WebP, до 10 МБ, до 10 фото на экскурсию.
- Ответ: `{"id": 10, "url": "https://storage.example/excursions/1/1.jpg"}`.
- Ошибка формата или размера → 400.

## 8. Администратор: агентства и справочник

- Агентство: `name` обязателен, хотя бы один из `phone`, `email`, `website` (ФТ-23, БП-9). Нет контакта → 400 «Укажите хотя бы один контакт».
- Город: `name`, `country_id`, `timezone` (IANA, например `Asia/Yekaterinburg`). Нет пояса → 400 «Укажите часовой пояс города» (ФТ-24).
- Место: `name`, `city_id`. Порядок мест в экскурсии задаётся `place_ids` (ФТ-13).
- Удаления нет: `DELETE` не реализуется (`spec.md` §6).

## 9. Журнал действий администратора

`GET /admin/audit?entity_type=excursion&page=1` → страница записей:

```json
{"items": [{"id": 15, "action": "publish", "entity_type": "excursion", "entity_id": 1,
            "admin_email": "admin@excursions-demo.ru", "created_at": "2026-11-22T18:00:00+05:00"}],
 "total": 1, "page": 1, "per_page": 20}
```

Записи только добавляются: API на изменение и удаление нет (ФТ-30).

## Проверка контракта

- [x] У каждой операции есть номер ФТ; у каждого ФТ, которому нужен бэкенд, — операция.
- [x] ФТ без API перечислены явно (ФТ-17–ФТ-19, ФТ-21, ФТ-30).
- [x] Ошибки и тексты совпадают с `spec.md` и `design.md` 2.4.
- [x] Пример ответа совпадает с тестовыми данными `design.md` 2.5: 1 500 ₽, 2 часа, 4,8 (24 отзыва), 10:00 по Asia/Yekaterinburg.
- [x] Ни в одном ответе нет пароля, хэша и персональных данных гостя.
