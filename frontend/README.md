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

В продакшене интерфейс собирается в Docker-образ вместе с API и открывается с того же адреса (`VITE_API_URL` пустой), см. `DEPLOYMENT.md` в корне.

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

Сверстаны все секции страницы «↪ UI» из Figma (1–11) и подключены к API из корня репозитория.
Для работы без сервера можно включить моки: `VITE_USE_MOCKS=true`. В dev-режиме список всех экранов со ссылками: `/dev`.

| Секция | Маршруты |
| --- | --- |
| 1. Вход | `/`, `/register`, `/login`, `/profile`, `/forgot`, `/forgot/sent`, `/invite/:code` |
| 2. Группы | `/groups`, `/groups/new`, `/groups/join`, `/groups/:id`, `…/invite`, `…/settings`, `…/edit`, `…/members`, `…/members/:uid` |
| 3. Вишлист | `/groups/:id/wishlist`, `…/wishlist/new`, `…/wishlist/:itemId`, `…/wishlist/avoid` |
| 4. Жеребьёвка | `/groups/:id/draw`, `…/draw/exclusions` |
| 5. Получатель | `/groups/:id/recipient`, `…/recipient/bought`, `…/recipient/wishlist` (кнопки поиска в Kaspi и Wildberries) |
| 6. Чат | `/groups/:id/chat` (я Санта), `…/chat/santa` (я получатель) |
| 7. Статусы | `/groups/:id/status`, `…/status/confirm`, `…/progress` (организатор) |
| 8. Раскрытие | `/groups/:id/reveal`, `…/reveal/list`, `…/reveal/pair/:pairId`, `…/reveal/thanks` |
| 9. Настройки | `/settings`, `/settings/profile`, `/settings/notifications`, `/settings/language`, `/settings/delete` |
| 10. Система | `/system/offline`, `/system/error`, `/system/loading` |
| 11. Бонусы | `…/ideas`, `…/delivery`, `…/delivery/send`, `…/pool/new`, `…/pool`, `…/import`, `…/import/preview`, `/notifications`, `/telegram`, `/telegram/bot`, `/telegram/invite` |

По ссылке-приглашению новый участник регистрируется и сразу попадает в группу, без отдельного шага «Вступить».

## Ограничения

- Восстановление пароля и предпросмотр товара по ссылке на сервере пока не реализованы: экран сообщает об этом, позицию можно заполнить вручную.
- Загрузка файлов (аватар, фото позиции) не реализована: только локальное превью.
- Подсказки ИИ работают, когда на сервере задан `ANTHROPIC_API_KEY`.
- Импорт участников разбирает только CSV (`имя, email, отдел`).
- Интерфейс переведён на русский, казахский и английский; ошибки сервера приходят на языке интерфейса.
