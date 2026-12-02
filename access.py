# access.py
# Белый список по Telegram username (без @, регистр не важен).

ALLOWED_USERNAMES = {
    "akazakevich",
}

ALLOWED_IDS = set()  # при желании добавь числовые user_id

DENIED_TEXT = (
    "🔒 <b>Доступ закрыт</b>\n\n"
    "Этот бот доступен только сотрудникам.\n"
    "Если вы считаете, что это ошибка — свяжитесь с администратором."
)


def normalize(username: str | None) -> str:
    return (username or "").lstrip("@").lower().strip()


def is_allowed(user_id: int | None = None, username: str | None = None) -> bool:
    if user_id is not None and user_id in ALLOWED_IDS:
        return True
    return normalize(username) in {u.lower() for u in ALLOWED_USERNAMES}