# web.py
import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

log = logging.getLogger("ceiling_bot.web")

BASE_DIR = Path(__file__).resolve().parent
WEBAPP_DIR = BASE_DIR / "webapp"

app = FastAPI(title="Ceiling Bot WebApp")


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def root():
    return HTMLResponse(
        "<h2>Ceiling Bot</h2>"
        "<p>WebApp: <a href='/webapp/index.html'>/webapp/index.html</a></p>"
        "<p>Health: <a href='/healthz'>/healthz</a></p>"
    )


if WEBAPP_DIR.exists():
    app.mount("/webapp", StaticFiles(directory=str(WEBAPP_DIR), html=True), name="webapp")
else:
    log.warning("webapp/ directory not found at %s", WEBAPP_DIR)