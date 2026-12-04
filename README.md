# 🎅 Тайный Санта — бэкенд

API для анонимного обмена подарками: группы, вишлисты, жеребьёвка с исключениями, анонимный чат, статусы подарков, уведомления в Telegram и на почту.

**Стек:** Python 3.11+, FastAPI, SQLAlchemy, PostgreSQL (локально можно SQLite), Alembic.

## Как запустить

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # и впишите JWT_SECRET
alembic upgrade head
uvicorn app.main:app --reload
```

Без `DATABASE_URL` создаётся локальный `santa.db` (SQLite).
Документация и «потыкать» API: http://127.0.0.1:8000/docs

Тесты: `pytest`

Уведомления и автожеребьёвку делает отдельный процесс:

```bash
python -m app.worker
```

Через Docker: `docker compose up --build` (API + воркер + Postgres).

## Структура

```
app/
  main.py        — создание приложения, CORS, подключение роутеров
  config.py      — настройки из переменных окружения
  models.py      — таблицы
  schemas.py     — входные данные запросов
  auth.py        — пароли, JWT, вход через Telegram
  draw.py        — алгоритм жеребьёвки
  logic.py       — запуск жеребьёвки, уведомления, проверки доступа
  worker.py      — рассылка уведомлений и жеребьёвка по дате
  routers/       — эндпоинты: auth, users, groups, wishlist, chat
tests/           — тесты алгоритма и всего сценария через API
```

## Как подключить фронтенд

- Все запросы на `/api/...`, ответы в JSON.
- После входа/регистрации приходит `access_token` — отправляйте его в заголовке `Authorization: Bearer <token>`.
- Домен фронтенда добавьте в `CORS_ORIGINS` (через запятую).
- Ссылка-приглашение: фронт делает страницу вида `https://ваш-сайт/join/<invite_code>`, показывает `GET /api/groups/invite/<code>` и по кнопке шлёт `POST /api/groups/join`.
- Вход через Telegram: на фронте ставится [Telegram Login Widget](https://core.telegram.org/widgets/login), всё, что он вернул, отправляется как есть в `POST /api/auth/telegram`.

## Эндпоинты

| | Путь | Что делает |
|---|---|---|
| POST | `/api/auth/register` | регистрация по почте |
| POST | `/api/auth/login` | вход по почте |
| POST | `/api/auth/telegram` | вход через Telegram |
| GET / PATCH / DELETE | `/api/users/me` | профиль, удаление аккаунта |
| POST | `/api/users/me/telegram` | привязать Telegram к аккаунту |
| GET / POST | `/api/groups` | мои группы / создать группу |
| GET | `/api/groups/invite/{code}` | превью приглашения (без входа) |
| POST | `/api/groups/join` | вступить по коду |
| GET | `/api/groups/{id}` | группа и участники |
| PUT | `/api/groups/{id}/sizes` | мои размеры для этой группы |
| GET / POST / PATCH / DELETE | `/api/groups/{id}/wishlist` | вишлист и «что не дарить» |
| GET / POST / DELETE | `/api/groups/{id}/exclusions` | кто кому не дарит (организатор) |
| POST | `/api/groups/{id}/draw` | жеребьёвка (организатор) |
| GET | `/api/groups/{id}/my-target` | мой получатель, его вишлист и размеры |
| GET / POST | `/api/groups/{id}/chat/target` | чат с тем, кому я дарю |
| GET / POST | `/api/groups/{id}/chat/santa` | чат с моим Сантой |
| GET / PATCH | `/api/groups/{id}/status` | «куплен» / «получен» |
| GET | `/api/groups/{id}/progress` | прогресс группы без имён (организатор) |
| POST / GET | `/api/groups/{id}/reveal` | раскрыть пары в день вручения |

## Анонимность

- Пару видит только сам даритель (`/my-target`), организатор в том числе не видит чужие пары.
- В чате получатель видит только роль `santa`, без id и имени.
- Прогресс для организатора — только числа.
- Все пары видны только после раскрытия в день вручения.

## Переменные окружения

Смотрите `.env.example`. Обязательна только `JWT_SECRET`; для Telegram нужен `TELEGRAM_BOT_TOKEN`, для писем — `SMTP_*`.
