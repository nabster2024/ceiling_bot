# ocr.py
import re
import logging
import httpx

from config import OCR_API_KEY

log = logging.getLogger("ceiling_bot.ocr")

OCR_URL = "https://api.ocr.space/parse/image"

NUM_UNIT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(мм|см|м|метр(?:а|ов)?|m|cm|mm)\b",
    re.IGNORECASE,
)
NUM_RE = re.compile(r"\b(\d+(?:[.,]\d+)?)\b")


def _to_float(s: str) -> float:
    return float(s.replace(",", "."))


def _to_meters(value: float, unit: str) -> float:
    u = unit.lower()
    if u in ("мм", "mm"):
        return value / 1000.0
    if u in ("см", "cm"):
        return value / 100.0
    return value


async def recognize_image(image_bytes: bytes, filename: str = "plan.jpg") -> dict:
    files = {"file": (filename, image_bytes, "image/jpeg")}
    data = {
        "language": "rus",
        "isOverlayRequired": "false",
        "OCREngine": "2",
        "scale": "true",
    }
    headers = {"apikey": OCR_API_KEY}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(OCR_URL, files=files, data=data, headers=headers)
            resp.raise_for_status()
            payload = resp.json()
    except Exception as e:
        log.exception("OCR request failed")
        return {"ok": False, "error": str(e), "text": "", "numbers_m": [], "raw_numbers": []}

    if payload.get("IsErroredOnProcessing"):
        msg = payload.get("ErrorMessage") or "OCR error"
        if isinstance(msg, list):
            msg = "; ".join(map(str, msg))
        return {"ok": False, "error": msg, "text": "", "numbers_m": [], "raw_numbers": []}

    results = payload.get("ParsedResults") or []
    text = "\n".join(r.get("ParsedText", "") for r in results).strip()

    numbers_m = []
    for m in NUM_UNIT_RE.finditer(text):
        val = _to_float(m.group(1))
        unit = m.group(2)
        numbers_m.append(round(_to_meters(val, unit), 3))

    raw_numbers = []
    if not numbers_m:
        for m in NUM_RE.finditer(text):
            try:
                v = _to_float(m.group(1))
            except ValueError:
                continue
            if 0.5 <= v <= 50:
                raw_numbers.append(round(v, 3))
        numbers_m = raw_numbers

    return {
        "ok": True,
        "error": None,
        "text": text,
        "numbers_m": numbers_m,
        "raw_numbers": raw_numbers,
    }


def guess_rectangle(numbers_m: list[float]):
    uniq = sorted(set(n for n in numbers_m if n > 0))
    if len(uniq) < 2:
        return None
    a, b = uniq[0], uniq[1]
    if a < 0.5 or b < 0.5 or a > 50 or b > 50:
        return None
    area = round(a * b, 2)
    perimeter = round(2 * (a + b), 2)
    return area, perimeter, a, b