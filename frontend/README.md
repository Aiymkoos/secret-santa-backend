# Тайный Санта — фронтенд

React + Vite + TypeScript. Вёрстка по Figma-файлу «Хакатон», токены в `src/styles/tokens.css`.

## Запуск

```bash
npm install
cp .env.example .env.local   # настройки окружения
npm run dev                  # http://localhost:5173
npm run build                # проверка типов + сборка в dist/
```

## Подключение бэкенда

- `VITE_USE_MOCKS=true` — все запросы обслуживают локальные моки (`src/api/mock`), бэкенд не нужен.
- `VITE_USE_MOCKS=false` и `VITE_API_URL=https://адрес-сервера` — запросы идут на `<VITE_API_URL>/api/...`.
  Если `VITE_API_URL` пуст, запросы идут на `/api` того же домена.
- Все запросы — через `src/api/http.ts` (подставляет `Authorization: Bearer`, бросает `ApiError`/`NetworkError`).
  Новые эндпоинты — отдельным файлом рядом с `src/api/auth.ts`, мок — в `src/api/mock/`.
- Типы запросов в `src/api/types.ts` написаны по памятке; сверить с `/docs` сервера.

## Ассеты из Figma

Лежат в `public/assets/`: `pattern.svg` (фон экранов) и `welcome/photo-1.png … photo-6.png` (фото полароидов,
экспортированы уже с наклоном — см. `TreeIllustration.tsx`). Шрифт Open Runde — в `public/fonts/`.

## Что готово

Сверстаны все секции страницы «↪ UI» из Figma (1–11), данные берутся из моков (`VITE_USE_MOCKS=true`).
В dev-режиме список всех экранов со ссылками: `/dev`. Мок-приглашения: `/invite/DEMO` (рабочее), `/invite/BAD` (недействительное).
После обновления выполнить `npm install` (добавились `@phosphor-icons/react`, `qrcode`).

| Секция | Маршруты |
| --- | --- |
| 1. Вход | `/`, `/register`, `/login`, `/profile`, `/forgot`, `/forgot/sent`, `/invite/:code` |
| 2. Группы | `/groups`, `/groups/new`, `/groups/join`, `/groups/:id`, `…/invite`, `…/settings`, `…/edit`, `…/members`, `…/members/:uid` |
| 3. Вишлист | `/groups/:id/wishlist`, `…/wishlist/new` (`?url=` для импорта по ссылке), `…/wishlist/:itemId`, `…/wishlist/avoid` |
| 4. Жеребьёвка | `/groups/:id/draw` (сводка, неполные вишлисты, «невозможна», подтверждение, процесс, готово), `…/draw/exclusions` |
| 5. Получатель | `/groups/:id/recipient`, `…/recipient/bought`, `…/recipient/wishlist` |
| 6. Чат | `/groups/:id/chat` (я Санта), `…/chat/santa` (я получатель). В моках сообщение, начинающееся с «!», не отправляется (состояние ошибки) |
| 7. Статусы | `/groups/:id/status`, `…/status/confirm`, `…/progress` (организатор) |
| 8. Раскрытие | `/groups/:id/reveal`, `…/reveal/list`, `…/reveal/pair/:pairId`, `…/reveal/thanks` |
| 9. Настройки | `/settings`, `/settings/profile`, `/settings/notifications`, `/settings/language`, `/settings/delete` |
| 10. Система | `/system/offline`, `/system/error`, `/system/loading`; `GroupGate` сам показывает «Нет соединения» / «Ошибка сервера» |
| 11. Бонусы | `…/ideas`, `…/delivery`, `…/delivery/send`, `…/pool/new`, `…/pool`, `…/import`, `…/import/preview`, `/notifications`, `/telegram`, `/telegram/bot`, `/telegram/invite` |

## Допущения, которые нужно сверить с бэкендом

Все эндпоинты ниже придуманы по смыслу экранов (в памятке их нет): типы — `src/api/types.ts`, клиент — `src/api/*.ts`, моки — `src/api/mock/*`.

- Auth/профиль: `POST /auth/forgot-password`, `PATCH /users/me` (name, language), `DELETE /users/me`.
- Группы: `GET/POST /groups`, `GET/PATCH/DELETE /groups/{id}`, `POST /groups/{id}/leave`, `DELETE /groups/{id}/members/{memberId}`, `POST /groups/join`.
- Вишлист: `GET /groups/{id}/wishlist`, `POST/PATCH/DELETE /groups/{id}/wishlist/items[/{itemId}]`, `PATCH /groups/{id}/wishlist` ({avoid}).
- Жеребьёвка: `GET /groups/{id}/draw/preview`, `POST /groups/{id}/draw` (409, если невозможна), `GET/PUT /groups/{id}/exclusions`, `POST /groups/{id}/remind`.
- Получатель/чат/статусы: `GET /groups/{id}/recipient/wishlist`, `GET/POST /groups/{id}/chat/{giver|recipient}`, `POST /groups/{id}/gift/bought`, `POST /groups/{id}/gift/received`, `GET /groups/{id}/progress`.
- Раскрытие: `GET /groups/{id}/reveal` (409 до дня вручения), `POST /groups/{id}/reveal/thanks`.
- Бонусы: `GET /groups/{id}/recipient/ideas`, `POST /link-preview`, `GET/PUT /groups/{id}/delivery`, `GET/POST /groups/{id}/pool`, `POST /groups/{id}/pool/contributions`, `GET /notifications`, `POST /groups/{id}/import`.

Прочее:
- Загрузка файлов (аватар, фото позиции) не реализована: только локальное превью.
- Настройки уведомлений пока хранятся в браузере (`src/lib/notifications.ts`).
- Импорт участников разбирает только CSV (`имя, email, отдел`); Excel потребует библиотеки.
- Ссылка на поддержку — `VITE_SUPPORT_URL`, бот — `VITE_TELEGRAM_BOT_URL` (по умолчанию заглушки).
- Иллюстрации пустых состояний — SVG из Figma в `public/assets/illustrations/` (компонент `Illustration`). Приближение: `chat-empty-recipient` (пунктирный контур). На экранах удаления аккаунта пока иконка Phosphor (`ArtIcon`): в Figma для них нет иллюстрации.
- Тексты новых экранов есть только на русском (en/kk подставляют русский).
- Кнопка настроек (шестерёнка) в шапке списка групп добавлена по смыслу: в макете входа в «Настройки» нет. К экранам идей ИИ, доставки, складчины, импорта и уведомлений тоже нет входа из основного потока: они доступны по маршрутам.
