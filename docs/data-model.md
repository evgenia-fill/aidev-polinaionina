# Модель данных: «Тропа»

Модель построена из словаря `vision.md` §6 и требований `spec.md`. Каждая сущность словаря здесь либо хранится, либо помечена «не хранится, потому что…». Решение о хранении — [`adr/002-hranenie-dannyh.md`](adr/002-hranenie-dannyh.md).

## 1. Логическая модель

```mermaid
erDiagram
  COUNTRY ||--o{ CITY : "содержит"
  CITY ||--o{ PLACE : "содержит"
  AGENCY ||--o{ EXCURSION : "проводит"
  EXCURSION ||--o{ EXCURSION_PLACE : "включает"
  PLACE ||--o{ EXCURSION_PLACE : "входит в"
  EXCURSION ||--o{ EXCURSION_DATE : "проходит"
  EXCURSION ||--o{ PHOTO : "имеет"
  EXCURSION ||--o{ REVIEW : "получает"
  ADMIN_USER ||--o{ ADMIN_SESSION : "открывает"
  ADMIN_USER ||--o{ ADMIN_AUDIT : "пишет"
  EXCURSION ||--o{ GUEST_EVENT : "событие"

  COUNTRY {
    int id PK
    string name
  }
  CITY {
    int id PK
    int country_id FK
    string name
    string timezone "IANA, обязателен"
  }
  PLACE {
    int id PK
    int city_id FK
    string name
  }
  AGENCY {
    int id PK
    string name
    string phone "может быть пустым"
    string email "может быть пустым"
    string website "может быть пустым"
  }
  EXCURSION {
    int id PK
    int agency_id FK
    string title
    string description "с разделом о включённом"
    int price_rub "> 0"
    int duration_hours "> 0"
    bool has_meal
    string status "draft | published"
    datetime created_at
    datetime updated_at
    datetime published_at "может быть пустым"
  }
  EXCURSION_PLACE {
    int excursion_id FK
    int place_id FK
    int position "порядок задаёт админ"
  }
  EXCURSION_DATE {
    int id PK
    int excursion_id FK
    timestamptz starts_at "хранится в UTC"
  }
  PHOTO {
    int id PK
    int excursion_id FK
    string url "относительный путь /uploads/... или URL Object Storage"
    string alt "может быть пустым"
    int position
  }
  REVIEW {
    int id PK
    int excursion_id FK
    smallint score "1..5"
    string text "может быть пустым"
    bool is_demo "в MVP всегда true"
    datetime created_at
  }
  ADMIN_USER {
    int id PK
    string email "уникальный"
    string password_hash "argon2id"
    smallint failed_attempts
    timestamptz locked_until "может быть пустым"
    datetime created_at
  }
  ADMIN_SESSION {
    uuid id PK
    int admin_user_id FK
    timestamptz created_at
    timestamptz last_seen_at
    timestamptz expires_at "30 минут бездействия"
  }
  GUEST_EVENT {
    bigint id PK
    string type "card_open | contact_click | compare_open"
    int excursion_id FK "может быть пустым"
    timestamptz created_at
  }
  ADMIN_AUDIT {
    bigint id PK
    int admin_user_id FK
    string action
    string entity_type
    int entity_id
    jsonb payload "может быть пустым"
    timestamptz created_at
  }
```

## 2. Сущности словаря: что храним

| Сущность (`vision.md` §6) | Хранится? | Где / почему |
|---|---|---|
| Экскурсия | да | `EXCURSION` |
| Агентство | да | `AGENCY` |
| Страна | да | `COUNTRY` |
| Город | да | `CITY`, обязателен `timezone` (ФТ-24) |
| Место | да | `PLACE` |
| Дата проведения | да | `EXCURSION_DATE.starts_at` в UTC, отображение по поясу города (ФТ-26) |
| Ближайшая дата | **нет** | вычисляется: минимальный `starts_at` в будущем |
| Цена | да | поле `EXCURSION.price_rub` |
| Длительность | да | поле `EXCURSION.duration_hours` |
| Признак питания | да | поле `EXCURSION.has_meal` |
| Описание | да | поле `EXCURSION.description` |
| Статус | да | поле `EXCURSION.status`: `draft` / `published` |
| Оценка | да | `REVIEW.score` |
| Отзыв | да | `REVIEW`, в MVP только чтение |
| Рейтинг | **нет** | вычисляется как медиана оценок с одним знаком (БП-4) |
| Фильтр | **нет** | параметры запроса `GET /excursions` |
| Список экскурсий | **нет** | результат запроса, постранично по 20 (ФТ-9) |
| Список сравнения | **нет** | `localStorage` браузера (БП-5) |
| Таблица сравнения | **нет** | экран, собирается из ответа `GET /excursions/compare` |
| Карточка | **нет** | экран, собирается из ответа `GET /excursions/{id}` |
| Заглушка | **нет** | элемент интерфейса при ошибке фото (ФТ-14) |
| Фотография | да | `PHOTO.url`: в MVP — относительный путь к локально сохранённому файлу, в production может быть URL Object Storage; метаданные в БД |
| Журнал событий | да | `GUEST_EVENT`, без персональных данных (БП-13) |
| Журнал действий администратора | да | `ADMIN_AUDIT`, append-only (ФТ-30) |
| Гость | **нет** | аккаунтов гостя нет (`spec.md` §6) |
| Администратор / Учётная запись | да | `ADMIN_USER`; создаётся владельцем (БП-7) |
| Сессия | да | `ADMIN_SESSION`, 30 минут бездействия (БП-11) |
| Блокировка входа | да | `failed_attempts`, `locked_until` в `ADMIN_USER` (БП-10) |

## 3. Физическая модель (PostgreSQL 16)

Схема ведётся миграциями Alembic. Одна задача — одна миграция, затрагивающая только свои таблицы.

```sql
CREATE TABLE country (
  id   serial PRIMARY KEY,
  name text NOT NULL UNIQUE
);

CREATE TABLE city (
  id         serial PRIMARY KEY,
  country_id int NOT NULL REFERENCES country(id),
  name       text NOT NULL,
  timezone   text NOT NULL,                      -- IANA, ФТ-24
  UNIQUE (country_id, name)
);

CREATE TABLE place (
  id      serial PRIMARY KEY,
  city_id int NOT NULL REFERENCES city(id),
  name    text NOT NULL,
  UNIQUE (city_id, name)
);

CREATE TABLE agency (
  id      serial PRIMARY KEY,
  name    text NOT NULL,
  phone   text,
  email   text,
  website text,
  CHECK (phone IS NOT NULL OR email IS NOT NULL OR website IS NOT NULL)  -- БП-9
);

CREATE TABLE excursion (
  id             serial PRIMARY KEY,
  agency_id      int NOT NULL REFERENCES agency(id),
  title          text NOT NULL,
  description    text NOT NULL,
  price_rub      int NOT NULL CHECK (price_rub > 0),                     -- БП-1
  duration_hours int NOT NULL CHECK (duration_hours > 0),                -- ФТ-28
  has_meal       boolean NOT NULL,
  status         text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','published')),
  created_at     timestamptz NOT NULL DEFAULT now(),
  updated_at     timestamptz NOT NULL DEFAULT now(),
  published_at   timestamptz
);

CREATE TABLE excursion_place (
  excursion_id int NOT NULL REFERENCES excursion(id) ON DELETE CASCADE,
  place_id     int NOT NULL REFERENCES place(id),
  position     int NOT NULL CHECK (position > 0),
  PRIMARY KEY (excursion_id, place_id),
  UNIQUE (excursion_id, position)                                         -- порядок мест, ФТ-13
);

CREATE TABLE excursion_date (
  id           serial PRIMARY KEY,
  excursion_id int NOT NULL REFERENCES excursion(id) ON DELETE CASCADE,
  starts_at    timestamptz NOT NULL,                                      -- UTC, ФТ-26
  UNIQUE (excursion_id, starts_at)
);

CREATE TABLE photo (
  id           serial PRIMARY KEY,
  excursion_id int NOT NULL REFERENCES excursion(id) ON DELETE CASCADE,
  url          text NOT NULL,
  alt          text,
  position     int NOT NULL CHECK (position > 0),
  UNIQUE (excursion_id, position)
);

CREATE TABLE review (
  id           serial PRIMARY KEY,
  excursion_id int NOT NULL REFERENCES excursion(id) ON DELETE CASCADE,
  score        smallint NOT NULL CHECK (score BETWEEN 1 AND 5),           -- БП-4
  text         text,
  is_demo      boolean NOT NULL DEFAULT true,                             -- БП-12
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE admin_user (
  id              serial PRIMARY KEY,
  email           text NOT NULL,
  password_hash   text NOT NULL,                                          -- argon2id, НФТ-2
  failed_attempts smallint NOT NULL DEFAULT 0 CHECK (failed_attempts >= 0),
  locked_until    timestamptz,                                            -- БП-10
  created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX admin_user_email_lower_uniq ON admin_user (lower(email));
CREATE INDEX admin_user_locked_idx ON admin_user (locked_until);        -- проверка блокировки

CREATE TABLE admin_session (
  id            uuid PRIMARY KEY,                                         -- значение cookie tropa_session
  admin_user_id int NOT NULL REFERENCES admin_user(id) ON DELETE CASCADE,
  created_at    timestamptz NOT NULL DEFAULT now(),
  last_seen_at  timestamptz NOT NULL DEFAULT now(),
  expires_at    timestamptz NOT NULL                                      -- БП-11: last_seen_at + 30 мин
);
CREATE INDEX admin_session_expires_idx ON admin_session (expires_at);   -- очистка/проверка истёкших сессий

CREATE TABLE guest_event (
  id           bigserial PRIMARY KEY,
  type         text NOT NULL CHECK (type IN ('card_open','contact_click','compare_open')),
  excursion_id int REFERENCES excursion(id) ON DELETE SET NULL,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE admin_audit (
  id            bigserial PRIMARY KEY,
  admin_user_id int NOT NULL REFERENCES admin_user(id),
  action        text NOT NULL,
  entity_type   text NOT NULL,
  entity_id     int NOT NULL,
  payload       jsonb,
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX excursion_status_idx        ON excursion (status);
CREATE INDEX excursion_status_price_idx  ON excursion (status, price_rub);       -- сортировка поиска, ФТ-8
CREATE INDEX excursion_place_place_idx   ON excursion_place (place_id);
CREATE INDEX excursion_date_starts_idx   ON excursion_date (starts_at);          -- будущие даты, ФТ-2, ФТ-4
CREATE INDEX excursion_date_exc_starts_idx ON excursion_date (excursion_id, starts_at); -- ближайшая дата
CREATE INDEX review_excursion_idx        ON review (excursion_id);
CREATE INDEX guest_event_created_idx     ON guest_event (created_at);
CREATE INDEX admin_audit_created_idx     ON admin_audit (created_at);
```

### 3.1. Ограничения, которые нельзя обойти

- `price_rub > 0`, `duration_hours > 0` — БП-1, ФТ-28.
- `score BETWEEN 1 AND 5` — БП-4.
- `status IN ('draft','published')` — статус из словаря.
- У агентства хотя бы один контакт — БП-9.
- У города обязателен `timezone` — ФТ-24.
- Порядок мест уникален внутри экскурсии — ФТ-13.
- Публикация требует минимум одного фото и полного описания — проверяется в домене при `publish` (ФТ-25); БД гарантирует остальные поля.
- `admin_audit` и `guest_event` — только `INSERT`: у приложения нет прав `UPDATE`/`DELETE` на эти таблицы.
- Часовой пояс хранится один раз — в `city.timezone`. Изменение пояса города меняет отображение всех его дат; это осознанное решение: пояс — свойство города (ФТ-24), а не отдельной экскурсии.
- **Все места одной экскурсии принадлежат одному городу.** Иначе нельзя определить часовой пояс проведения для фильтра по дате (ФТ-3, ФТ-26). В БД это не выражается простым ограничением, поэтому инвариант проверяется в домене при сохранении и публикации экскурсии (блок Б-5); в ДЗ 7 проверка не реализуется. Нарушение — `400` с общим текстом «Проверьте параметры».

### 3.2. Вычисляемые значения

- **Рейтинг**: медиана `review.score`, округление до одного знака; при отсутствии оценок — `null` в API, «Нет оценок» на фронте (БП-4). Медиана целых оценок 1–5 даёт только значения с шагом 0,5.
- **Ближайшая дата**: `MIN(starts_at) WHERE starts_at > now()`.
- **Фильтр по календарной дате**: `(starts_at AT TIME ZONE city.timezone)::date = :date` (ФТ-3).
- **Будущая дата**: `starts_at > now()` — абсолютный момент, пояс нужен только для отображения и календарного фильтра (БП-2).

### 3.3. Что читает фича «Поиск и фильтры» (Б-1)

Фича не меняет модель и не пишет данные: «Фильтр» и «Список экскурсий» не хранятся (§2). Миграция ДЗ 7 создаёт таблицы чтения, которые в продукте ведёт администратор (Б-5); новых сущностей фича не добавляет.

| Что нужно запросу | Откуда | Условие |
|---|---|---|
| иерархия «страна → город → место» | `COUNTRY` → `CITY` → `PLACE` | `city.country_id`, `place.city_id` |
| выбранное место | `EXCURSION_PLACE` | структурная связь `place_id = :place_id` (ФТ-2) |
| опубликованность | `EXCURSION.status` | `status = 'published'` (ФТ-2, БП-2) |
| будущая дата | `EXCURSION_DATE.starts_at` | `starts_at > :now` (ФТ-2, ФТ-4) |
| календарная дата | `EXCURSION_DATE.starts_at` + `CITY.timezone` | `(starts_at AT TIME ZONE city.timezone)::date = :date` (ФТ-3) |
| агентство | `EXCURSION.agency_id`, `AGENCY.name` | `agency_id = :agency_id` (ФТ-5) |
| цена | `EXCURSION.price_rub` | `price_rub BETWEEN :price_from AND :price_to` (ФТ-5, ФТ-6) |
| длительность и питание | `EXCURSION.duration_hours`, `has_meal` | поля карточки списка (ФТ-7) |
| рейтинг | `REVIEW.score` | агрегат по `excursion_id` (ФТ-7, БП-4) |
| ближайшая дата | `EXCURSION_DATE.starts_at` | `MIN(...) WHERE starts_at > :now` (ФТ-7, ФТ-8) |
| фото карточки списка | `PHOTO` | минимальный `position` (ФТ-7) |

Агрегаты для страницы:

```sql
-- медиана оценок; NULL, если оценок нет
percentile_cont(0.5) WITHIN GROUP (ORDER BY r.score)::numeric(3,1) AS rating_value,
count(r.id) AS reviews_count

-- ближайшая будущая дата
MIN(d.starts_at) FILTER (WHERE d.starts_at > :now) AS nearest_starts_at
```

Правила запроса:

- Порядок сортировки (ФТ-8):
  - `price`: `ORDER BY price_rub ASC, title ASC, id ASC`;
  - `nearest_date`: `ORDER BY nearest_starts_at ASC, title ASC, id ASC`;
  - `rating`: `ORDER BY rating_value DESC NULLS LAST, title ASC, id ASC`.
- Пагинация: `LIMIT 20 OFFSET (:page - 1) * 20`; `total` считается по тому же набору фильтров без `LIMIT` (ФТ-9).
- Индексы под фичу: `excursion (status, price_rub)` — фильтр и сортировка по цене; `excursion_date (starts_at)` — будущие даты; `excursion_date (excursion_id, starts_at)` — ближайшая дата; `excursion_place (place_id)` — место.
- Выражение с `AT TIME ZONE` не использует индекс по `starts_at`. Для MVP (десятки экскурсий) это допустимо; при росте каталога — см. [`adr/004-poisk-po-date-v-poyase-goroda.md`](adr/004-poisk-po-date-v-poyase-goroda.md).

## 4. Что меняется при росте

- Появится запись от гостя (аккаунт, избранное) → новые таблицы, контракт API не меняется.
- Каталог вырастет настолько, что медиана на лету станет дорогой → материализованное поле `rating_value` и пересчёт при вставке отзыва.
- Появится история изменений → отдельная таблица версий, текущие поля не переписываются.

## Проверка модели

- [x] Каждая сущность словаря `vision.md` §6 есть в модели или помечена «не хранится, потому что…».
- [x] Каждое поле нужно хотя бы одному ФТ; ФТ без поля не осталось.
- [x] Ключи и связи названы; ограничения бизнес-правил записаны.
- [x] Список сравнения и рейтинг не дублируются в БД.
- [x] В журналах нет персональных данных гостя.
