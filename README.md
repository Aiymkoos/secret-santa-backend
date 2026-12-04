# 🎅 Тайный Санта — бэкенд

API для анонимного обмена подарками: группы, вишлисты, жеребьёвка с исключениями, анонимный чат, статусы подарков, уведомления в Telegram и на почту, подсказки подарков от ИИ и три языка: қазақша, русский, English.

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
  ai.py          — подсказки подарков через Claude
  i18n.py        — тексты на казахском, русском и английском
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
| PUT | `/api/groups/{id}/me` | мои размеры и интересы для этой группы |
| GET / POST / PATCH / DELETE | `/api/groups/{id}/wishlist` | вишлист и «что не дарить» |
| GET / POST / DELETE | `/api/groups/{id}/exclusions` | кто кому не дарит (организатор) |
| POST | `/api/groups/{id}/draw` | жеребьёвка (организатор) |
| GET | `/api/groups/{id}/my-target` | мой получатель, его вишлист, размеры и интересы |
| GET | `/api/groups/{id}/gift-ideas` | 5 идей подарка от ИИ в рамках бюджета |
| GET / POST | `/api/groups/{id}/chat/target` | чат с тем, кому я дарю |
| GET / POST | `/api/groups/{id}/chat/santa` | чат с моим Сантой |
| GET / PATCH | `/api/groups/{id}/status` | «куплен» / «получен» |
| GET | `/api/groups/{id}/progress` | прогресс группы без имён (организатор) |
| POST / GET | `/api/groups/{id}/reveal` | раскрыть пары в день вручения |

## Подсказки подарков (ИИ)

`GET /api/groups/{id}/gift-ideas` — даритель получает 5 идей подарка для своего получателя.
Claude смотрит на вишлист, список «не дарить», интересы, размеры и бюджет группы и предлагает то, что можно купить в Казахстане:

```json
{"budget": 5000, "currency": "KZT", "ideas": [
  {"title": "Термос 0.5 л", "why": "Любит горы и кофе", "price": 4500, "search_query": "термос 0.5 л"}
]}
```

`search_query` можно сразу подставить в ссылку поиска Kaspi или Wildberries. Нужен `ANTHROPIC_API_KEY`, лимит — 10 запросов в час на человека.

## Языки

Поддерживаются казахский (`kk`), русский (`ru`) и английский (`en`).
- Ошибки API приходят на языке из заголовка `Accept-Language`, в ответе есть `code`, по которому фронт может показывать свой текст.
- Язык пользователя хранится в профиле (`language` в регистрации и `PATCH /api/users/me`), на нём приходят уведомления и подсказки ИИ.

## Анонимность

- Пару видит только сам даритель (`/my-target`), организатор в том числе не видит чужие пары.
- В чате получатель видит только роль `santa`, без id и имени.
- Прогресс для организатора — только числа.
- Все пары видны только после раскрытия в день вручения.

## Переменные окружения

Смотрите `.env.example`. Обязательна только `JWT_SECRET`; для Telegram нужен `TELEGRAM_BOT_TOKEN`, для писем — `SMTP_*`, для подсказок ИИ — `ANTHROPIC_API_KEY`.
