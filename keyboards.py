# keyboards.py
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, WebAppInfo,
)
from materials import MATERIALS
from profiles import CEILING_PROFILES, CURTAIN_PROFILES
from prices import CEILING_TYPES
from config import WEBAPP_URL


def ikb(rows):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t, callback_data=d) for t, d in row] for row in rows
    ])


def skip_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="⏭ Пропустить")]],
        resize_keyboard=True,
    )


def kb_ceiling_type():
    rows = []
    for k, v in CEILING_TYPES.items():
        extra = f" +{v['extra_per_m2']} ₽/м²" if v["extra_per_m2"] else ""
        rows.append([(f"{v['emoji']} {v['name']}{extra}", f"ct:{k}")])
    rows.append([("❌ Отмена", "cancel")])
    return ikb(rows)


def kb_materials():
    rows = []
    for k, v in MATERIALS.items():
        rows.append([(f"{v['emoji']} {v['name']} — {v['price']} ₽/м²", f"mat:{k}")])
    rows.append([("⬅️ Назад", "back:ceiling_type"), ("❌ Отмена", "cancel")])
    return ikb(rows)


def kb_ceiling_profile():
    rows = []
    for k, v in CEILING_PROFILES.items():
        rows.append([(f"{v['emoji']} {v['name']} — {v['price']} ₽/м", f"cp:{k}")])
    rows.append([("⬅️ Назад", "back:material"), ("❌ Отмена", "cancel")])
    return ikb(rows)


def kb_curtain_profile():
    rows = []
    for k, v in CURTAIN_PROFILES.items():
        rows.append([(f"{v['emoji']} {v['name']} — {v['price']} ₽/м", f"curp:{k}")])
    rows.append([("⬅️ Назад", "back:curtain_yesno"), ("❌ Отмена", "cancel")])
    return ikb(rows)


def kb_yesno(prefix):
    return ikb([
        [("✅ Да", f"{prefix}:yes"), ("❌ Нет", f"{prefix}:no")],
        [("❌ Отмена", "cancel")],
    ])


def kb_confirm():
    return ikb([
        [("📄 Рассчитать и получить смету", "calc")],
        [("⬅️ Назад", "back:lightline"), ("🔄 Заново", "restart")],
    ])


def kb_dimensions():
    rows = []
    if WEBAPP_URL:
        rows.append([InlineKeyboardButton(
            text="📐 Нарисовать комнату",
            web_app=WebAppInfo(url=WEBAPP_URL),
        )])
    rows.append([InlineKeyboardButton(text="📷 Загрузить фото чертежа", callback_data="upload_photo")])
    rows.append([InlineKeyboardButton(text="✍️ Ввести вручную", callback_data="manual_dims")])
    rows.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_ocr_confirm(area: float, perimeter: float):
    return ikb([
        [("✅ Верно, продолжить", f"ocr_ok:{area}:{perimeter}")],
        [("✏️ Исправить вручную", "manual_dims")],
        [("❌ Отмена", "cancel")],
    ])