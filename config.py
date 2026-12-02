import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBAPP_HOST = os.getenv("WEBAPP_HOST", "0.0.0.0")
WEBAPP_PORT = int(os.getenv("WEBAPP_PORT", "8080"))

# На Render автоматически задаётся RENDER_EXTERNAL_URL — используем его.
_base = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("WEBAPP_URL") or ""

# Нормализуем: нужен полный URL до index.html
if _base:
    _base = _base.rstrip("/")
    if _base.endswith("/webapp"):
        WEBAPP_URL = f"{_base}/index.html"
    elif _base.endswith("/webapp/index.html"):
        WEBAPP_URL = _base
    else:
        WEBAPP_URL = f"{_base}/webapp/index.html"
else:
    WEBAPP_URL = ""