"""Тексты на казахском, русском и английском.

В коде ошибки и уведомления указываются ключом (например "group_not_found"),
а перевод подставляется по языку пользователя или заголовку Accept-Language.
"""
LANGUAGES = ("kk", "ru", "en")
DEFAULT_LANGUAGE = "ru"

TEXTS = {
    "notify_test": {"ru": "🎄 Проверка уведомлений: сообщение доставлено.", "kk": "🎄 Хабарландыру тексерісі: хабарлама жеткізілді.", "en": "🎄 Notification test: your message was delivered."},
    "pool_not_found": {"kk": "Жинақ табылмады", "ru": "Складчина не найдена", "en": "Gift pool not found"},
    "pool_draw_required": {"kk": "Алдымен жеребе тартылуы керек", "ru": "Складчина доступна после жеребьёвки и до раскрытия", "en": "A gift pool can be created after the draw and before the reveal"},
    "pool_invalid_helpers": {"kk": "Топтан сыйлық алушы емес қатысушыларды таңдаңыз", "ru": "Выберите участников группы, кроме себя и получателя подарка", "en": "Choose group members other than yourself and the gift recipient"},
    "pool_empty_title": {"kk": "Сыйлық атауын жазыңыз", "ru": "Укажите название подарка", "en": "Enter a gift title"},
    "pool_not_open": {"kk": "Жинақ жабылған", "ru": "Складчина уже закрыта", "en": "The gift pool is closed"},
    "pool_creator_only": {"kk": "Мұны жинақты жасаған адам ғана істей алады", "ru": "Это может сделать только создатель складчины", "en": "Only the gift pool creator can do this"},
    "pool_target_not_met": {"kk": "Белгіленген сома әлі жиналмады", "ru": "Отмеченные взносы пока меньше цели", "en": "Marked contributions have not reached the target"},
    "notify_pool_invite": {"kk": "🎁 Сізді сыйлыққа бірге үлес қосуға шақырды. Қосымшаны ашыңыз.", "ru": "🎁 Вас пригласили в складчину на подарок. Откройте приложение.", "en": "🎁 You were invited to contribute to a group gift. Open the app."},
    # --- ошибки ---
    "auth_required": {
        "kk": "Аккаунтқа кіру керек",
        "ru": "Нужно войти в аккаунт",
        "en": "Please sign in",
    },
    "telegram_not_configured": {
        "kk": "Telegram арқылы кіру бапталмаған",
        "ru": "Вход через Telegram не настроен",
        "en": "Telegram sign-in is not configured",
    },
    "telegram_expired": {
        "kk": "Telegram деректері ескірген, қайта кіріңіз",
        "ru": "Данные Telegram устарели, войдите заново",
        "en": "Telegram data has expired, please sign in again",
    },
    "telegram_bad_signature": {
        "kk": "Telegram қолтаңбасы дұрыс емес",
        "ru": "Неверная подпись Telegram",
        "en": "Invalid Telegram signature",
    },
    "telegram_taken": {
        "kk": "Бұл Telegram басқа аккаунтқа байланған",
        "ru": "Этот Telegram уже привязан к другому аккаунту",
        "en": "This Telegram account is linked to another user",
    },
    "too_many_attempts": {
        "kk": "Әрекет тым көп, кейінірек қайталаңыз",
        "ru": "Слишком много попыток, попробуйте позже",
        "en": "Too many attempts, try again later",
    },
    "email_taken": {
        "kk": "Бұл пошта тіркелген",
        "ru": "Эта почта уже зарегистрирована",
        "en": "This email is already registered",
    },
    "bad_credentials": {
        "kk": "Пошта немесе құпиясөз қате",
        "ru": "Неверная почта или пароль",
        "en": "Wrong email or password",
    },
    "wrong_password": {
        "kk": "Құпиясөз қате",
        "ru": "Неверный пароль",
        "en": "Wrong password",
    },
    "group_not_found": {
        "kk": "Топ табылмады",
        "ru": "Группа не найдена",
        "en": "Group not found",
    },
    "owner_only": {
        "kk": "Мұны тек ұйымдастырушы жасай алады",
        "ru": "Это может сделать только организатор",
        "en": "Only the organizer can do this",
    },
    "invite_not_found": {
        "kk": "Шақыру табылмады",
        "ru": "Приглашение не найдено",
        "en": "Invite not found",
    },
    "draw_already_done": {
        "kk": "Жеребе тартылып қойған",
        "ru": "Жеребьёвка уже прошла",
        "en": "The draw has already happened",
    },
    "draw_not_done": {
        "kk": "Жеребе әлі тартылған жоқ",
        "ru": "Жеребьёвка ещё не прошла",
        "en": "The draw hasn't happened yet",
    },
    "draw_too_few": {
        "kk": "Жеребе үшін кемінде 3 қатысушы керек",
        "ru": "Для жеребьёвки нужно минимум 3 участника",
        "en": "The draw needs at least 3 members",
    },
    "draw_date_too_early": {
        "kk": "Жеребе күні ертеңнен ерте болмауы керек",
        "ru": "Дата жеребьёвки должна быть не раньше завтрашнего дня",
        "en": "The draw date must be tomorrow or later",
    },
    "delivery_no_address": {
        "kk": "Алушы жеткізу мекенжайын әлі көрсетпеді",
        "ru": "Получатель ещё не указал адрес доставки",
        "en": "The recipient has not added a delivery address yet",
    },
    "preview_failed": {
        "kk": "Сілтемеден тауар туралы деректерді алу мүмкін болмады",
        "ru": "Не удалось получить данные товара по ссылке",
        "en": "Could not read the product from this link",
    },
    "draw_impossible": {
        "kk": "Мұндай шектеулермен жеребе мүмкін емес — кейбірін алып тастаңыз",
        "ru": "С такими исключениями жеребьёвка невозможна — уберите часть исключений",
        "en": "The draw is impossible with these exclusions — remove some of them",
    },
    "pick_two_members": {
        "kk": "Топтың екі түрлі қатысушысын таңдаңыз",
        "ru": "Выберите двух разных участников группы",
        "en": "Choose two different group members",
    },
    "exclusion_not_found": {
        "kk": "Шектеу табылмады",
        "ru": "Исключение не найдено",
        "en": "Exclusion not found",
    },
    "wish_not_found": {
        "kk": "Тілек табылмады",
        "ru": "Пожелание не найдено",
        "en": "Wish not found",
    },
    "chat_not_ready": {
        "kk": "Чат жеребеден кейін ашылады",
        "ru": "Чат появится после жеребьёвки",
        "en": "The chat opens after the draw",
    },
    "partner_deleted": {
        "kk": "Әңгімелесуші аккаунтын өшірді",
        "ru": "Собеседник удалил аккаунт",
        "en": "The other person deleted their account",
    },
    "empty_message": {
        "kk": "Хабарлама бос",
        "ru": "Пустое сообщение",
        "en": "Message is empty",
    },
    "reveal_not_today": {
        "kk": "Жұптарды сыйлық беру күні ғана ашуға болады",
        "ru": "Раскрыть пары можно в день вручения",
        "en": "Pairs can be revealed on the gift day",
    },
    "pairs_hidden": {
        "kk": "Жұптар әлі ашылған жоқ",
        "ru": "Пары ещё не раскрыты",
        "en": "Pairs are not revealed yet",
    },
    "ai_not_configured": {
        "kk": "ИИ-кеңестер бапталмаған",
        "ru": "Подсказки ИИ не настроены",
        "en": "AI suggestions are not configured",
    },
    "ai_failed": {
        "kk": "ИИ қазір жауап бере алмады, кейінірек көріңіз",
        "ru": "ИИ сейчас не ответил, попробуйте позже",
        "en": "The AI didn't answer, try again later",
    },
    # --- уведомления ---
    "notify_subject": {
        "kk": "Жасырын Аяз Ата",
        "ru": "Тайный Санта",
        "en": "Secret Santa",
    },
    "notify_draw": {
        "kk": "🎄 Жеребе тартылды! Кімге сыйлық беретініңізді қосымшадан қараңыз.",
        "ru": "🎄 Жеребьёвка прошла! Загляните в приложение — там ваш получатель.",
        "en": "🎄 The draw is done! Open the app to see who you're gifting.",
    },
    "notify_message": {
        "kk": "✉️ Жасырын чатта жаңа хабарлама.",
        "ru": "✉️ Новое сообщение в анонимном чате.",
        "en": "✉️ New message in the anonymous chat.",
    },
    "notify_wishlist": {
        "kk": "🎁 Сыйлық алушыңыз тілектер тізімін жаңартты.",
        "ru": "🎁 Ваш получатель обновил вишлист.",
        "en": "🎁 Your recipient updated their wishlist.",
    },
    "notify_reminder": {
        "kk": "⏰ Ертең — сыйлық беру күні!",
        "ru": "⏰ Завтра день вручения подарков!",
        "en": "⏰ Tomorrow is gift day!",
    },
}


def pick_language(accept_language: str | None) -> str:
    """Выбирает язык из заголовка Accept-Language, например 'kk-KZ,ru;q=0.8'."""
    for part in (accept_language or "").split(","):
        code = part.split(";")[0].strip().lower()[:2]
        if code in LANGUAGES:
            return code
    return DEFAULT_LANGUAGE


def t(key: str, lang: str | None = None) -> str:
    variants = TEXTS.get(key)
    if not variants:
        return key
    return variants.get(lang or DEFAULT_LANGUAGE) or variants[DEFAULT_LANGUAGE]
