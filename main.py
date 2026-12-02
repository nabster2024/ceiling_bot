# main.py
import asyncio
import logging
import uvicorn

from config import WEBAPP_HOST, WEBAPP_PORT
from bot import bot, dp
from web import app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("ceiling_bot.main")


async def run_bot():
    log.info("Starting aiogram polling...")
    await dp.start_polling(bot)


async def run_web():
    log.info("Starting FastAPI on %s:%s", WEBAPP_HOST, WEBAPP_PORT)
    config = uvicorn.Config(
        app,
        host=WEBAPP_HOST,
        port=WEBAPP_PORT,
        log_level="info",
        access_log=False,
    )
    server = uvicorn.Server(config)
    await server.serve()


async def main():
    await asyncio.gather(run_bot(), run_web())


if __name__ == "__main__":
    asyncio.run(main())