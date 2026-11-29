# Отчёт по ДЗ 8. Дорожная карта и следующие фичи

**Статус:** завершены Часть 1, T-002 и T-003; остаётся независимое ревью и расчёт расхода.

## Часть 1. План разработки и правила

### Что сделано

| Документ | Изменение |
|---|---|
| `docs/tasks.md` | Переведён в дорожную карту MVP: срезы С-0…С-8, закреплённые ФТ, зависимости, статусы, сквозные требования, Definition of Done. |
| `tasks/T-002.md` | Задание на срез «Карточка экскурсии и контакты» (Б-2, backend). |
| `tasks/T-003.md` | Задание на срез «Сравнение экскурсий» (Б-3, backend). |
| `docs/testing.md` | Добавлен раздел 0 «Стратегия тестирования проекта»: уровни, инструменты, доказательство готовности, подмена внешних зависимостей, обязательные проверки по срезам. |
| `docs/architecture.md` | Python 3.12 → 3.13, заголовок §11 приведён к виду «Детализация фичи „Поиск и фильтры“ (Б-1)». |
| `AGENTS.md` | Дополнен пайплайном: порядок работы над срезом, защищённые файлы, правило статусов (`готов` выставляет человек), ветки/PR, ограничение на субагентов. |

Новых ADR не создано: архитектурных развилок после ДЗ 7 не появилось, действующие ADR (`001`…`004`) согласованы с `architecture.md`.

### Ручные правки в `AGENTS.md`

- заменён короткий список рабочих правил на структурированный пайплайн;
- явно прописаны защищённые файлы (`docs/tasks.md`, `tasks/T-*.md`, `docs/testing.md`, тесты красного коммита, контракты, ADR);
- добавлено правило, что статус `готов` ставит человек;
- уточнён порядок: правила → дорожная карта/задание → архитектура/контракты/ADR → проверки → реализация;
- добавлено ограничение на субагентов.

## Часть 2. Реализация фич

### T-002. Карточка экскурсии (Б-2, backend)

**Закрываемые ФТ:** ФТ-12, ФТ-13, ФТ-14, ФТ-15, ФТ-16, ФТ-31, ФТ-32.

**Коммиты:**

| Хэш | Сообщение | Содержание |
|---|---|---|
| `e8f3de4` | `красный коммит - тесты карточки экскурсии` | unit- и api-тесты T-002 + заглушки (`501` / `NotImplementedError`) |
| `631362b` | `зелёный коммит - реализация карточки экскурсии` | домен, репозиторий, роутер карточки |

**Файлы:**

- `backend/app/api/excursion.py`
- `backend/app/domain/excursion.py`
- `backend/app/db/repositories/excursion.py`
- `backend/tests/api/test_excursion_card.py`
- `backend/tests/unit/test_excursion_rules.py`

#### Красный прогон T-002 (до реализации)

```text
FAILED tests/api/test_excursion_card.py::test_card_no_reviews_rating_null_tc15
FAILED tests/api/test_excursion_card.py::test_card_draft_returns_404_tc31
FAILED tests/api/test_excursion_card.py::test_card_unknown_returns_404_tc31
FAILED tests/unit/test_excursion_rules.py::test_published_with_future_date_is_available
FAILED tests/unit/test_excursion_rules.py::test_draft_is_not_available
FAILED tests/unit/test_excursion_rules.py::test_published_with_only_past_dates_is_not_available
ERROR tests/api/test_excursion_card.py::test_card_returns_all_fields_tc12 - assert 501 == 200
ERROR tests/api/test_excursion_card.py::test_card_places_order_tc12 - assert 501 == 200
...
NotImplementedError  # в unit-тестах
```

Причина падения — отсутствие поведения (endpoint возвращал `501`, домен бросал `NotImplementedError`), а не ошибки импорта или фикстур.

#### Зелёный прогон T-002

```bash
cd backend
set "TEST_DATABASE_URL=postgresql+psycopg://tropa:change_me@localhost:5433/tropa_test"
.venv\Scripts\pytest -q tests/api/test_excursion_card.py tests/unit/test_excursion_rules.py
```

```text
...........                                                              [100%]
11 passed
```

#### Полный прогон после T-002 (без T-003)

```text
..........................................................               [100%]
58 passed
```

#### Полный прогон после T-003

```bash
cd backend
set "TEST_DATABASE_URL=postgresql+psycopg://tropa:change_me@localhost:5433/tropa_test"
.venv\Scripts\pytest -q
```

```text
.....................................................................    [100%]
69 passed
```

### T-003. Сравнение экскурсий (Б-3, backend)

**Закрываемые ФТ:** ФТ-20, ФТ-21, ФТ-22.

**Коммиты:**

| Хэш | Сообщение | Содержание |
|---|---|---|
| `<red>` | `ДЗ 8: T-003 красный коммит — тесты сравнения экскурсий` | unit- и api-тесты T-003 + заглушки (`501` / `NotImplementedError`) |
| `<green>` | `ДЗ 8: T-003 зелёный коммит — реализация сравнения экскурсий` | доменная валидация `ids`, репозиторий, роутер `/excursions/compare` |

**Файлы:**

- `backend/app/api/compare.py`
- `backend/app/domain/compare.py`
- `backend/app/db/repositories/compare.py`
- `backend/tests/api/test_compare_api.py`
- `backend/tests/unit/test_compare_rules.py`
- `backend/app/main.py` (подключение роутера `/excursions/compare`)

#### Красный прогон T-003 (до реализации)

```text
FAILED tests/api/test_compare_api.py::test_compare_two_published_ok - assert 501 == 200
FAILED tests/api/test_compare_api.py::test_compare_draft_removed - assert 501 == 200
FAILED tests/api/test_compare_api.py::test_compare_item_fields - assert 501 == 200
FAILED tests/api/test_compare_api.py::test_compare_too_few_ids - assert 501 == 400
FAILED tests/api/test_compare_api.py::test_compare_too_many_ids - assert 501 == 400
FAILED tests/api/test_compare_api.py::test_compare_invalid_ids - assert 501 == 400
FAILED tests/unit/test_compare_rules.py::test_valid_ids_parsed - NotImplementedError
FAILED tests/unit/test_compare_rules.py::test_too_few_ids_rejected - NotImplementedError
FAILED tests/unit/test_compare_rules.py::test_too_many_ids_rejected - NotImplementedError
FAILED tests/unit/test_compare_rules.py::test_invalid_ids_rejected - NotImplementedError
10 failed
```

Причина падения — отсутствие поведения, как и положено красному коммиту.

#### Зелёный прогон T-003

```bash
cd backend
set "TEST_DATABASE_URL=postgresql+psycopg://tropa:change_me@localhost:5433/tropa_test"
.venv\Scripts\pytest -q tests/api/test_compare_api.py tests/unit/test_compare_rules.py
```

```text
...........                                                              [100%]
11 passed
```

#### Изменения тестов после красного коммита

В `tests/unit/test_compare_rules.py` заменены ожидания `is None` на `pytest.raises(DomainValidationError)`, потому что реальная валидация бросает исключение, а не возвращает `None`. В `tests/api/test_compare_api.py` тест `test_compare_item_fields` переведён с одного id на два id (`A1` и `A2`), так как endpoint требует 2–4 экскурсии; проверяется элемент с `id == A1`.

## Проверки качества кода

```bash
cd backend
.venv\Scripts\ruff check .
.venv\Scripts\mypy app
```

```text
All checks passed!
Success: no issues found in 22 source files
```

