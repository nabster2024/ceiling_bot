# Ceiling Bot — сметы на натяжные потолки

Telegram-бот + WebApp для расчёта смет. В WebApp можно нарисовать комнату — площадь и периметр посчитаются автоматически.

## Структура

- `bot.py` — логика бота (aiogram)
- `web.py` — FastAPI, раздаёт `webapp/`
- `main.py` — точка входа: бот + веб одновременно
- `webapp/` — мини-приложение с canvas
- `materials.py`, `profiles.py`, `prices.py` — цены (редактируй свободно)
- `estimate.py` — расчёт сметы

## Локальный запуск

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# впиши BOT_TOKEN

python main.py