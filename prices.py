# prices.py

CEILING_TYPES = {
    "regular":  {"name": "Обычный", "extra_per_m2": 0,   "emoji": "▫️", "desc": "Классический потолок"},
    "shadow":   {"name": "Теневой", "extra_per_m2": 400, "emoji": "🌑", "desc": "Скрытый профиль, тень по периметру"},
    "floating": {"name": "Парящий", "extra_per_m2": 550, "emoji": "💡", "desc": "LED-подсветка по периметру"},
}

WORKS = {
    "corner_extra": {"name": "Угол сверх 4",        "price": 300,  "unit": "шт"},
    "pipe":         {"name": "Обход трубы",         "price": 500,  "unit": "шт"},
    "spot_light":   {"name": "Точечный светильник", "price": 400,  "unit": "шт"},
    "track_light":  {"name": "Трековый свет",       "price": 2500, "unit": "м"},
    "light_line":   {"name": "Световая линия",      "price": 3500, "unit": "м"},
}

STANDARD_CORNERS = 4
MIN_ORDER = 5000