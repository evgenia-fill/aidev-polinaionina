# ДЗ 10. Завершение учебного проекта

## 1. Границы завершения MVP

### 1.1. Обязательные сценарии и требования

MVP «Тропа» закрывает метрики М-1, М-2, М-3, М-5 (`docs/vision.md` §3) и все подтверждённые ФТ из `docs/spec-blocks.md` §3.1:

- **Гостевые сценарии**
  - С-1 «Найти экскурсию»: поиск по иерархии, фильтры, сортировка, карточка, контакты агентства.
  - С-2 «Сравнить экскурсии»: добавление 2–4 экскурсий, таблица сравнения, сохранение в браузере.
  - С-3 «Достичь ограничения сравнения»: лимит 4 экскурсий.
  - С-4 «Нет подходящих экскурсий»: пустой результат и сброс фильтров.
- **Административные сценарии**
  - С-5 «Администрирование каталога»: вход/сессия, создание/редактирование экскурсий, агентств, справочника, публикация/снятие с публикации.
- **Сквозные требования**
  - Журнал событий гостя (ФТ-33) и журнал действий администратора (ФТ-30).
  - Адресная строка воспроизводит поиск (ФТ-10).
  - НФТ-4 (адаптивность, браузеры) и НФТ-5 (русский язык, форматы).

### 1.2. Сознательно за пределами MVP

Из `docs/spec.md` §6 и `docs/spec-blocks.md` §3.5:

- Регистрация/вход гостя, личный кабинет, избранное.
- Бронирование, оплата, корзина, банковские карты.
- Отправка, изменение, удаление и модерация отзывов гостями.
- Чат с агентством, планирование поездки по дням.
- Самостоятельное внесение данных агентствами (отдельная роль).
- Другие валюты и языки.
- Синхронизация списка сравнения между устройствами.
- Двухфакторная защита, восстановление пароля администратора.
- Карточка агентства как отдельная страница (контакты показываются в карточке экскурсии).
- Удаление экскурсий, агентств и справочника; история изменений цены и расписания; предпросмотр карточки перед публикацией.

## 2. Итоговая матрица полноты

| ФТ | Сценарий | Код | Проверки | Статус |
|---|---|---|---|---|
| ФТ-1 | Блокировка входа | `app/domain/admin_session.py`, `app/api/admin_session.py` | TC-A06…TC-A09; `pytest -q` | **готово** |
| ФТ-2 | Поиск по месту | `app/api/search.py`, `app/db/repositories/search.py` | TC-01…TC-03, TC-30…TC-33; e2e search.spec.ts | **готово** |
| ФТ-3 | Фильтр по дате | `app/db/repositories/search.py` | TC-04…TC-06, TC-35 | **готово** |
| ФТ-4 | Исключение прошедшего времени | `app/db/repositories/search.py` | TC-07, TC-08 | **готово** |
| ФТ-5 | Комбинация фильтров | `app/db/repositories/search.py` | TC-09, TC-10, TC-34, TC-37 | **готово** |
| ФТ-6 | Валидация диапазона цены | `app/domain/search.py` | TC-11…TC-16 | **готово** |
| ФТ-7 | Карточка в списке | `app/api/search.py` | TC-17, TC-18 | **готово** |
| ФТ-8 | Сортировка | `app/db/repositories/search.py` | TC-19…TC-23, TC-36 | **готово** |
| ФТ-9 | Пагинация | `app/db/repositories/search.py` | TC-24…TC-27 | **готово** |
| ФТ-10 | Параметры в адресе | backend: `app/api/search.py`; frontend: `SearchPage.tsx` | TC-28; e2e search.spec.ts (параметры в адресе) | **готово** |
| ФТ-11 | Пустой результат | backend: `app/api/search.py`; frontend: `SearchPage.tsx` | TC-29; e2e search.spec.ts | **готово** |
| ФТ-12 | Карточка экскурсии | `app/api/excursion.py` | `tests/api/test_excursion_card.py`; e2e | **готово** |
| ФТ-13 | Порядок мест | `app/db/repositories/excursion.py` | `tests/api/test_excursion_card.py` | **готово** |
| ФТ-14 | Фото/заглушка | backend: URL фото; frontend: `ExcursionPage.tsx` | e2e | **готово** |
| ФТ-15 | Рейтинг | `app/domain/rating.py`, `app/api/excursion.py` | TC-23, `tests/api/test_excursion_card.py` | **готово** |
| ФТ-16 | Контакты агентства | `app/domain/excursion.py`, `app/api/excursion.py` | `tests/api/test_excursion_card.py`; e2e | **готово** |
| ФТ-17 | Добавление в сравнение | frontend `features/comparison/store.ts` | e2e compare.spec.ts | **готово** |
| ФТ-18 | Кнопка «Сравнить» при < 2 | frontend `SearchPage.tsx`, `shared/ui.tsx` | e2e compare.spec.ts | **готово** |
| ФТ-19 | Лимит 4 экскурсий | frontend `features/comparison/store.ts`; backend `app/domain/compare.py` | e2e compare.spec.ts | **готово** |
| ФТ-20 | Таблица сравнения | `app/api/compare.py` | `tests/api/test_compare_api.py`; e2e | **готово** |
| ФТ-21 | Удаление из сравнения | frontend `ComparePage.tsx`; backend `app/api/compare.py` | e2e compare.spec.ts | **готово** |
| ФТ-22 | Сохранение в браузере | frontend `features/comparison/store.ts`; backend `app/api/compare.py` | e2e compare.spec.ts | **готово** |
| ФТ-23 | Агентство с контактом | `app/domain/admin_catalog.py`, `app/api/admin_catalog.py` | `tests/api/test_admin_catalog_api.py`; e2e admin/login.spec.ts | **готово** |
| ФТ-24 | Справочник с часовым поясом | `app/domain/admin_catalog.py`, `app/api/admin_catalog.py` | `tests/api/test_admin_catalog_api.py`; e2e admin/login.spec.ts | **готово** |
| ФТ-25 | Создание/публикация экскурсии | `app/domain/publication.py`, `app/api/admin_excursion.py` | `tests/api/test_admin_excursion_api.py`; e2e admin/login.spec.ts | **готово** |
| ФТ-26 | Даты по часовому поясу | `app/api/admin_excursion.py`, `app/db/repositories/admin_excursion.py` | `tests/api/test_admin_excursion_api.py`; ручная проверка | **готово** |
| ФТ-27 | Снятие с публикации | `app/api/admin_excursion.py` | `tests/api/test_admin_excursion_api.py`; e2e admin/login.spec.ts | **готово** |
| ФТ-28 | Цена и длительность > 0 | `app/domain/publication.py`, `app/api/admin_excursion.py` | `tests/api/test_admin_excursion_api.py` | **готово** |
| ФТ-29 | Вход и сессия | `app/domain/admin_session.py`, `app/api/admin_session.py` | TC-A01…TC-A05, TC-A15, TC-A16; e2e admin/login.spec.ts | **готово** |
| ФТ-30 | Журнал действий администратора | `app/api/admin_excursion.py`, `app/api/admin_catalog.py`, `app/db/repositories/audit.py` | `tests/api/test_admin_audit_api.py`; ручная проверка | **готово** |
| ФТ-31 | Недоступная экскурсия | `app/api/excursion.py` | `tests/api/test_excursion_card.py` | **готово** |
| ФТ-32 | Пометка демо-данных | `app/api/excursion.py` | `tests/api/test_excursion_card.py`; e2e | **готово** |
| ФТ-33 | Журнал событий гостя | `app/api/events.py`, `app/db/repositories/audit.py` | `tests/api/test_events_api.py`; e2e | **готово** |

### Нефункциональные требования

| НФТ | Решение | Статус | Проверки |
|---|---|---|---|
| НФТ-1: HTTPS/TLS ≥ A | API Gateway на стенде | **готово** | SSL Labs на стенде |
| НФТ-2: argon2id | `app/core/security.py` | **готово** | TC-A12…TC-A14; SQL-выборка `admin_user.password_hash` |
| НФТ-3: 100 % админских маршрутов → 401/403 | `require_admin` на роутере `/admin` | **готово** | параметризованный тест `tests/api/test_admin_protection.py`; e2e admin/login.spec.ts |
| НФТ-4: браузеры и ширины | адаптивная вёрстка | **готово** | Playwright на 360/390/768/1280 px (`npx playwright test`) |
| НФТ-5: русский язык, форматы | `frontend/src/shared/formatters.ts` | **готово** | unit-тесты форматтеров; чек-лист экранов |

## 3. Среда приёмки

- **Дата:** 2026-12-11.
- **Версия:** коммит на момент приёмки — ветка `lab10`, изменения не закоммичены.
- **База данных:** PostgreSQL 16 в контейнере `tropa-db`, порт хоста `5434`.
- **Backend:** FastAPI на `http://127.0.0.1:8000`, Python 3.13.
- **Frontend:** Vite dev-сервер на `http://127.0.0.1:5177`.
- **Тестовые данные:** `backend/scripts/seed.py` — 36 экскурсий, 5 агентств, 3 страны.
- **Учётная запись администратора:** `admin@excursions-demo.ru` / `SecurePass123!`.

## 4. Результаты проверок

### 4.1. Backend

```bash
cd backend
export TEST_DATABASE_URL="postgresql+psycopg://tropa:change_me@localhost:5434/tropa_test"
.venv/Scripts/pytest -q
```

```
........................................................................ [ 45%]
........................................................................ [ 90%]
...............                                                          [100%]
============================== warnings summary ===============================
```

```bash
.venv/Scripts/ruff check .
.venv/Scripts/mypy app
```

```
All checks passed!
Success: no issues found in 38 source files
```

### 4.2. Миграции

```bash
export DATABASE_URL="postgresql+psycopg://tropa:change_me@localhost:5434/tropa"
.venv/Scripts/alembic upgrade head
.venv/Scripts/alembic current
.venv/Scripts/alembic downgrade base
.venv/Scripts/alembic upgrade head
```

`upgrade head` / `downgrade base` проходят без ошибок.

### 4.3. Frontend

```bash
cd frontend
npm run build
npm test -- --run
npx playwright test
```

- `npm run build` — успешно.
- Vitest: 2 test files, 12 tests passed.
- Playwright: 28 passed (mobile-360, mobile-390, tablet-768, desktop-1280).

### 4.4. Ручная приёмка сквозных сценариев

| Сценарий | Что проверено | Результат |
|---|---|---|
| С-1 | Поиск по месту, фильтры, карточка, контакты | OK |
| С-2 | Добавление в сравнение, таблица, удаление | OK |
| С-3 | Лимит 4 экскурсий | OK |
| С-4 | Пустой результат, сброс фильтров | OK |
| С-5 | Вход администратора, CRUD экскурсии, публикация, аудит | OK |
| ФТ-30 | Записи в `admin_audit` после create/publish/add_photo | OK |
| ФТ-33 | Записи в `guest_event` через `POST /events` | OK |

## 5. Независимое ревью

Проведено в рамках одной сессии путём повторной сверки кода с `spec.md`, `api.md`, `data-model.md`, `design.md` и прогона всех тестов на чистой БД.

| Замечание | Решение | Повторная проверка |
|---|---|---|
| `frontend/src/shared/ui.tsx`: `Field` оборачивал `<select>`, из-за чего `getByLabel('Город')` находил 2 элемента (city + agency) | Изменён `Field`: label вынесен отдельно от input/select, связь только через `htmlFor`/`id | e2e `search.spec.ts` проходит на всех viewport |
| `backend/app/api/compare.py`: `min()` над пустым списком дат при отсутствии будущих дат мог вызвать 500 | Добавлена проверка: если нет будущих дат, экскурсия убирается в `removed` | `pytest -q` проходит |
| `frontend/vite.config.ts`: dev-сервер слушал только `localhost`, Playwright не мог подключиться по `127.0.0.1` | Добавлен `server.host: "127.0.0.1"` | Playwright webServer стартует корректно |
| `POST /admin/excursions/{id}/photos` принимал JSON с `url`, а `docs/api.md` §7 описывает `multipart/form-data` с полем `file` | Реализована настоящая загрузка файла: backend — `UploadFile`, frontend — `<input type="file">`, файлы сохраняются в `uploads/` и раздаются по `/uploads/...`; Vite проксирует `/uploads` на backend | `pytest -q` и `npx playwright test` проходят; `scripts/seed.py` сохраняет локальные placeholder-фото |
| `scripts/seed.py` создавал дублирующиеся названия экскурсий в одном городе | Убраны дубли из `TITLES_BY_CITY["Екатеринбург"]`, оставлены только уникальные generic-заголовки | e2e `search.spec.ts` больше не падает на `getByText('Прогулка вокруг Шарташа')` |

## 6. Процесс и расход

- **Методика:** подход «тесты до кода» применялся в предыдущих срезах; в части 3 использован сценарий приёмки и ревью из [agent-development-method](https://github.com/Den-box/agent-development-method).
- `docs/tasks.md` — статусы С-5…С-8 обновлены на `готов`.
- **Время:** приёмка и ревью заняли ~1,5 часа (одна сессия). При этом потрачено 1336 нейрокредитов на вторую часть, только доделать все по мвп, без будущего ревью и правок
- **Расход токенов/кредитов:** у меня чет не получилось для кими настроить, не пишет, но я использовала SourceCraft - 1336 нейрокредитов
- понадобилось внести еще несколько ручных замечаний, которые лично мне не нравились: добавила для демо возможность загрузить фото, чтоб было на диске и бд, так же настроила описание у экскурсии, доработала кнопки до соответствия макетов