# Тайный Санта — серверная часть

FastAPI + PostgreSQL + уведомления по Email и в Telegram.

Бэкенд для анонимного обмена новогодними подарками:

- регистрация и вход по Email или через Telegram Login Widget, привязка Telegram к аккаунту;
- отзываемые сессии (JWT + таблица сессий), выход с одного или всех устройств;
- группы с приглашением по коду, роли организатора и участника;
- вишлисты и антивишлисты («что не дарить»);
- серверная жеребьёвка с исключениями пар и автозапуском в `draw_date`;
- анонимный чат Санта ↔ получатель;
- статусы «купил» / «получил» и прогресс для организатора;
- раскрытие пар в день вручения;
- удаление аккаунта с анонимизацией и передачей роли организатора;
- очередь уведомлений (outbox) с повторными попытками.

## Запуск локально

Python 3.11+. Без `DATABASE_URL` используется SQLite-файл `santa.db`; для продакшена нужен PostgreSQL 15+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\activate
pip install -r requirements-dev.txt
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export CORS_ORIGINS="http://localhost:5173"
alembic upgrade head
uvicorn app.main:app --reload
```

Документация OpenAPI: <http://127.0.0.1:8000/docs>.

Тесты: `pytest -q`. Чтобы прогнать их на PostgreSQL, задайте `TEST_DATABASE_URL`, указывающий на отдельную базу `santa_test`.

## Процессы

| Процесс | Команда | Что делает |
|---|---|---|
| API | `uvicorn app.main:app` | HTTP API |
| Воркер | `python -m app.worker` | Рассылает уведомления, раз в минуту проводит жеребьёвку в группах, у которых наступила `draw_date` |
| Обслуживание | `python -m app.maintenance` | Удаляет истёкшие сессии, счётчики лимитов и доставленные уведомления старше 30 дней |

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | Строка подключения, например `postgresql+psycopg://santa:password@localhost:5432/santa` (или `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_PORT`) |
| `JWT_SECRET` | Случайный секрет от 32 символов, обязателен для API |
| `ACCESS_TOKEN_MINUTES` | Время жизни токена, по умолчанию 60 |
| `CORS_ORIGINS` | Разрешённые домены фронтенда через запятую (в продакшене только `https://`) |
| `TELEGRAM_BOT_TOKEN` | Токен бота для входа через Telegram и уведомлений |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_TLS_MODE`, `SMTP_USERNAME`, `SMTP_PASSWORD` | SMTP для писем (`SMTP_TLS_MODE` = `starttls` или `tls`) |
| `DATE_CHECK_OFFSET_MINUTES` | Смещение от UTC в минутах для календарных дат `draw_date` и `gift_date` (например, `300` для UTC+5) |

## Docker Compose

```bash
cp .env.production.example .env.production
# заполните секреты в .env.production
docker compose --env-file .env.production up -d --build
```

Поднимаются PostgreSQL, миграции, API, воркер, обслуживание и Caddy с автоматическим HTTPS для `DOMAIN`.

## Основные эндпоинты

| Метод | Путь | Описание |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login`, `/api/auth/telegram` | Вход и регистрация |
| POST | `/api/auth/logout`, `/api/auth/logout-all` | Выход |
| GET/PATCH/DELETE | `/api/users/me` | Профиль, удаление аккаунта |
| POST | `/api/users/me/telegram` | Привязать Telegram |
| GET/POST | `/api/groups`, `/api/groups/join` | Мои группы, создать, вступить |
| GET | `/api/groups/{id}` | Группа и участники |
| GET/POST/PATCH/DELETE | `/api/groups/{id}/wishlist[/{wish_id}]` | Вишлист |
| GET/POST/DELETE | `/api/groups/{id}/exclusions[/{exclusion_id}]` | Исключения пар (организатор) |
| POST | `/api/groups/{id}/draw` | Жеребьёвка (организатор) |
| GET | `/api/groups/{id}/my-target` | Мой получатель и его вишлист |
| GET/POST | `/api/groups/{id}/chat/{target\|santa}` | Анонимный чат |
| GET/PATCH | `/api/groups/{id}/status` | Статусы «купил» / «получил» |
| GET | `/api/groups/{id}/progress` | Прогресс (организатор) |
| POST/GET | `/api/groups/{id}/reveal` | Раскрытие пар |
