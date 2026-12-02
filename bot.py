# bot.py
import logging
from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardRemove, BufferedInputFile,
    PhotoSize, TelegramObject,
)

from config import BOT_TOKEN
from access import is_allowed, DENIED_TEXT
from materials import MATERIALS
from profiles import CEILING_PROFILES, CURTAIN_PROFILES
from prices import CEILING_TYPES, STANDARD_CORNERS
from estimate import build_estimate
from ocr import recognize_image, guess_rectangle
from keyboards import (
    skip_kb, kb_ceiling_type, kb_materials, kb_ceiling_profile,
    kb_curtain_profile, kb_yesno, kb_confirm, kb_dimensions, kb_ocr_confirm,
)

log = logging.getLogger("ceiling_bot.bot")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

TOTAL_STEPS = 11


# ---------- Whitelist middleware ----------
class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: TelegramObject, data: dict):
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        if not is_allowed(user_id=user.id, username=user.username):
            try:
                if getattr(event, "message", None):
                    await event.message.answer(DENIED_TEXT)
                elif hasattr(event, "answer"):
                    await event.answer(DENIED_TEXT, show_alert=True)
            except Exception:
                pass
            log.warning("Access denied: id=%s username=%s", user.id, user.username)
            return
        return await handler(event, data)


dp.message.middleware(AccessMiddleware())
dp.callback_query.middleware(AccessMiddleware())


# ---------- FSM ----------
class Form(StatesGroup):
    ceiling_type = State()
    material = State()
    ceiling_profile = State()
    dimensions = State()
    waiting_photo = State()
    corners = State()
    pipes = State()
    spots = State()
    track = State()
    lightline = State()
    curtain_yesno = State()
    curtain_profile = State()
    curtain_meters = State()
    confirm = State()


def progress(step: int) -> str:
    filled = "●" * step + "○" * (TOTAL_STEPS - step)
    return f"<code>{filled}</code>  {step}/{TOTAL_STEPS}"


def to_float(text: str) -> float:
    return float(text.replace(",", ".").strip())


async def parse_int(message: Message):
    txt = (message.text or "").lower().strip()
    if txt in ("⏭ пропустить", "пропустить", "0", ""):
        return 0
    try:
        v = int(to_float(txt))
        return v if 0 <= v <= 1000 else None
    except Exception:
        return None


async def parse_float(message: Message):
    txt = (message.text or "").lower().strip()
    if txt in ("⏭ пропустить", "пропустить", "0", ""):
        return 0.0
    try:
        v = to_float(txt)
        return v if 0 <= v <= 10000 else None
    except Exception:
        return None


# ---------- Старт ----------
@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👋 <b>Привет!</b> Я помогу рассчитать смету на натяжной потолок.\n\n"
        f"{progress(1)}\n\nВыберите <b>тип потолка</b>:",
        reply_markup=kb_ceiling_type(),
    )
    await state.set_state(Form.ceiling_type)


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Отменено. /start — начать заново.",
                         reply_markup=ReplyKeyboardRemove())


@dp.message(Command("whoami"))
async def whoami(message: Message):
    u = message.from_user
    await message.answer(
        f"id: <code>{u.id}</code>\n"
        f"username: <code>@{u.username or '—'}</code>\n"
        f"full name: {u.full_name}"
    )


@dp.callback_query(F.data == "cancel")
async def cb_cancel(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.edit_text("❌ Отменено. /start — начать заново.")
    await cb.answer()


@dp.callback_query(F.data == "restart")
async def cb_restart(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.edit_text("🔄 Начинаем заново. /start")
    await cb.answer()


# ---------- Шаг 1 ----------
@dp.callback_query(F.data.startswith("ct:"), Form.ceiling_type)
async def cb_ceiling_type(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    await state.update_data(ceiling_type=key)
    t = CEILING_TYPES[key]
    await cb.message.edit_text(
        f"✅ Тип: <b>{t['emoji']} {t['name']}</b>\n<i>{t['desc']}</i>\n\n"
        f"{progress(2)}\n\nВыберите <b>полотно</b>:",
        reply_markup=kb_materials(),
    )
    await state.set_state(Form.material)
    await cb.answer()


# ---------- Шаг 2 ----------
@dp.callback_query(F.data.startswith("mat:"), Form.material)
async def cb_material(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    await state.update_data(material=key)
    m = MATERIALS[key]
    await cb.message.edit_text(
        f"✅ Полотно: <b>{m['emoji']} {m['name']}</b>\n"
        f"<i>{m['desc']}</i> · {m['price']} ₽/м²\n\n"
        f"{progress(3)}\n\nВыберите <b>профиль потолка</b>:",
        reply_markup=kb_ceiling_profile(),
    )
    await state.set_state(Form.ceiling_profile)
    await cb.answer()


# ---------- Шаг 3 ----------
@dp.callback_query(F.data.startswith("cp:"), Form.ceiling_profile)
async def cb_ceiling_profile(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    await state.update_data(ceiling_profile=key)
    p = CEILING_PROFILES[key]
    await cb.message.edit_text(
        f"✅ Профиль: <b>{p['emoji']} {p['name']}</b> · {p['price']} ₽/м\n\n"
        f"{progress(4)}\n\n"
        "Теперь <b>размеры комнаты</b>.\n"
        "Можно загрузить фото чертежа или ввести вручную."
    )
    await cb.message.answer("Выберите способ:", reply_markup=kb_dimensions())
    await state.set_state(Form.dimensions)
    await cb.answer()


# ---------- Шаг 4: фото ----------
@dp.callback_query(F.data == "upload_photo", Form.dimensions)
async def cb_upload_photo(cb: CallbackQuery, state: FSMContext):
    await cb.message.edit_text(
        "📷 Пришлите <b>фото чертежа</b> одним сообщением.\n\n"
        "Лучше всего работает, если на чертеже подписаны размеры "
        "(например, «3.5 м» или «3500 мм»)."
    )
    await state.set_state(Form.waiting_photo)
    await cb.answer()


@dp.message(Form.waiting_photo, F.photo)
async def on_plan_photo(message: Message, state: FSMContext):
    photo: PhotoSize = message.photo[-1]
    file = await bot.get_file(photo.file_id)
    buf = await bot.download_file(file.file_path)

    await message.answer("🔍 Распознаю чертёж...")
    result = await recognize_image(buf.read(), filename="plan.jpg")

    if not result["ok"]:
        await message.answer(
            f"⚠️ Не удалось распознать фото: <code>{result['error']}</code>\n\n"
            "Попробуйте другое фото или введите размеры вручную.",
            reply_markup=kb_dimensions(),
        )
        await state.set_state(Form.dimensions)
        return

    text_preview = (result["text"] or "")[:500].strip()
    numbers = result["numbers_m"]

    if not numbers:
        await message.answer(
            "😔 На фото не нашёл размеров.\n\n"
            f"<i>Распознанный текст:</i>\n<code>{text_preview or '(пусто)'}</code>\n\n"
            "Введите размеры вручную.",
            reply_markup=kb_dimensions(),
        )
        await state.set_state(Form.dimensions)
        return

    rect = guess_rectangle(numbers)
    if rect:
        area, perimeter, a, b = rect
        await state.update_data(area=area, perimeter=perimeter, ocr_numbers=numbers)
        await message.answer(
            f"🔍 <b>Распознал размеры</b>\n\n"
            f"Найдены числа (м): <code>{', '.join(map(str, numbers[:8]))}</code>\n\n"
            f"Похоже на прямоугольник <b>{a:g} × {b:g} м</b>:\n"
            f"📐 Площадь: <b>{area:g} м²</b>\n"
            f"📏 Периметр: <b>{perimeter:g} м</b>\n\n"
            "Всё верно?",
            reply_markup=kb_ocr_confirm(area, perimeter),
        )
        await state.set_state(Form.dimensions)
    else:
        await state.update_data(ocr_numbers=numbers)
        await message.answer(
            f"🔍 <b>Распознал числа (м):</b>\n<code>{', '.join(map(str, numbers[:10]))}</code>\n\n"
            "Не смог автоматически определить длину и ширину.\n"
            "Введите <b>площадь и периметр</b> вручную через запятую, "
            "например: <code>18.5, 17</code>",
        )
        await state.set_state(Form.dimensions)


@dp.message(Form.waiting_photo)
async def on_waiting_photo_not_photo(message: Message, state: FSMContext):
    await message.answer(
        "Это не фото. Пришлите <b>фото чертежа</b> или нажмите «Отмена».",
        reply_markup=kb_dimensions(),
    )


@dp.callback_query(F.data.startswith("ocr_ok:"), Form.dimensions)
async def cb_ocr_ok(cb: CallbackQuery, state: FSMContext):
    _, area_s, perim_s = cb.data.split(":")
    area = float(area_s)
    perimeter = float(perim_s)
    await state.update_data(area=area, perimeter=perimeter)
    await cb.message.edit_text(
        f"✅ Площадь: <b>{area:g} м²</b>, периметр: <b>{perimeter:g} м</b>\n\n"
        f"{progress(5)}\n\n"
        f"Сколько <b>углов</b> в комнате?\n"
        f"<i>Первые {STANDARD_CORNERS} — стандарт. Доплата только за углы сверх {STANDARD_CORNERS}.</i>",
        reply_markup=skip_kb(),
    )
    await state.set_state(Form.corners)
    await cb.answer()


# ---------- Шаг 4: ручной ввод ----------
@dp.callback_query(F.data == "manual_dims", Form.dimensions)
async def cb_manual_dims(cb: CallbackQuery, state: FSMContext):
    await cb.message.edit_text(
        "Введите <b>площадь и периметр</b> через запятую.\n"
        "Например: <code>18.5, 17</code>\n<i>(площадь м², периметр м)</i>"
    )
    await cb.answer()


@dp.message(Form.dimensions)
async def enter_dimensions(message: Message, state: FSMContext):
    parts = (message.text or "").replace(";", ",").split(",")
    if len(parts) != 2:
        await message.answer("Введите два числа через запятую: <code>площадь, периметр</code>")
        return
    try:
        area = to_float(parts[0])
        perim = to_float(parts[1])
        if not (0 < area <= 1000 and 0 <= perim <= 1000):
            raise ValueError
    except Exception:
        await message.answer("Некорректно. Пример: <code>18.5, 17</code>")
        return
    await state.update_data(area=area, perimeter=perim)
    await message.answer(
        f"✅ Площадь: <b>{area:g} м²</b>, периметр: <b>{perim:g} м</b>\n\n"
        f"{progress(5)}\n\n"
        f"Сколько <b>углов</b> в комнате?\n"
        f"<i>Первые {STANDARD_CORNERS} — стандарт. Доплата только за углы сверх {STANDARD_CORNERS}.</i>",
        reply_markup=skip_kb(),
    )
    await state.set_state(Form.corners)


# ---------- Шаги 5–9 ----------
@dp.message(Form.corners)
async def enter_corners(message: Message, state: FSMContext):
    v = await parse_int(message)
    if v is None:
        await message.answer("Целое число, или «⏭ Пропустить»:")
        return
    await state.update_data(corners=v)
    await message.answer(
        f"✅ Углов: <b>{v}</b>\n\n{progress(6)}\n\n"
        "Сколько <b>обходов труб</b>? (0 — если нет)",
        reply_markup=skip_kb(),
    )
    await state.set_state(Form.pipes)


@dp.message(Form.pipes)
async def enter_pipes(message: Message, state: FSMContext):
    v = await parse_int(message)
    if v is None:
        await message.answer("Целое число, или «⏭ Пропустить»:")
        return
    await state.update_data(pipes=v)
    await message.answer(
        f"✅ Обходов труб: <b>{v}</b>\n\n{progress(7)}\n\n"
        "Сколько <b>точечных светильников</b>? (0 — если нет)",
        reply_markup=skip_kb(),
    )
    await state.set_state(Form.spots)


@dp.message(Form.spots)
async def enter_spots(message: Message, state: FSMContext):
    v = await parse_int(message)
    if v is None:
        await message.answer("Целое число, или «⏭ Пропустить»:")
        return
    await state.update_data(spots=v)
    await message.answer(
        f"✅ Точечных светильников: <b>{v}</b>\n\n{progress(8)}\n\n"
        "<b>Трековое освещение</b> — сколько метров? (0 — если нет)",
        reply_markup=skip_kb(),
    )
    await state.set_state(Form.track)


@dp.message(Form.track)
async def enter_track(message: Message, state: FSMContext):
    v = await parse_float(message)
    if v is None:
        await message.answer("Число, или «⏭ Пропустить»:")
        return
    await state.update_data(track_m=v)
    await message.answer(
        f"✅ Трековый свет: <b>{v:g} м</b>\n\n{progress(9)}\n\n"
        "<b>Световые линии</b> — сколько метров? (0 — если нет)",
        reply_markup=skip_kb(),
    )
    await state.set_state(Form.lightline)


@dp.message(Form.lightline)
async def enter_lightline(message: Message, state: FSMContext):
    v = await parse_float(message)
    if v is None:
        await message.answer("Число, или «⏭ Пропустить»:")
        return
    await state.update_data(lightline_m=v)
    await message.answer(
        f"✅ Световые линии: <b>{v:g} м</b>\n\n{progress(10)}\n\n"
        "Нужны ли <b>парящие шторы</b>?",
        reply_markup=kb_yesno("cur"),
    )
    await state.set_state(Form.curtain_yesno)


# ---------- Шаг 10 ----------
@dp.callback_query(F.data.startswith("cur:"), Form.curtain_yesno)
async def cb_curtain_yesno(cb: CallbackQuery, state: FSMContext):
    ans = cb.data.split(":")[1]
    if ans == "no":
        await state.update_data(curtain_m=0, curtain_profile=None)
        await cb.message.edit_text(
            f"✅ Парящие шторы: <b>нет</b>\n\n{progress(11)}\n\nПроверьте данные:",
            reply_markup=kb_confirm(),
        )
        await state.set_state(Form.confirm)
    else:
        await cb.message.edit_text(
            f"{progress(10)}\n\nВыберите <b>профиль для парящих штор</b>:",
            reply_markup=kb_curtain_profile(),
        )
        await state.set_state(Form.curtain_profile)
    await cb.answer()


@dp.callback_query(F.data.startswith("curp:"), Form.curtain_profile)
async def cb_curtain_profile(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    await state.update_data(curtain_profile=key)
    p = CURTAIN_PROFILES[key]
    await cb.message.edit_text(
        f"✅ Профиль штор: <b>{p['emoji']} {p['name']}</b> · {p['price']} ₽/м\n\n"
        "Введите <b>длину карниза в метрах</b> (например: 3.2):"
    )
    await state.set_state(Form.curtain_meters)
    await cb.answer()


@dp.message(Form.curtain_meters)
async def enter_curtain_m(message: Message, state: FSMContext):
    try:
        v = to_float(message.text)
        if not (0 < v <= 200):
            raise ValueError
    except Exception:
        await message.answer("Введите число метров, например: 3.2")
        return
    await state.update_data(curtain_m=v)
    await message.answer(
        f"✅ Парящие шторы: <b>{v:g} м</b>\n\n{progress(11)}\n\nПроверьте данные:",
        reply_markup=kb_confirm(),
    )
    await state.set_state(Form.confirm)


# ---------- Финал ----------
@dp.callback_query(F.data == "calc", Form.confirm)
async def cb_calc(cb: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    for k in ("corners", "pipes", "spots", "track_m", "lightline_m", "curtain_m"):
        data.setdefault(k, 0)

    summary, html_text, file_text = build_estimate(data)
    file = BufferedInputFile(file_text.encode("utf-8"), filename="smeta.txt")

    await cb.message.edit_text("🧮 Считаю смету...")
    await cb.message.answer(html_text)
    await cb.message.answer_document(
        file,
        caption=f"📄 Смета готова. Итого: <b>{summary['total']:,.0f} ₽</b>".replace(",", " "),
    )
    await cb.message.answer("🔄 /start — новый расчёт.", reply_markup=ReplyKeyboardRemove())
    await state.clear()
    await cb.answer()


# ---------- Навигация «Назад» ----------
BACK_MAP = {
    "ceiling_type":    (Form.ceiling_type,     "Выберите <b>тип потолка</b>:", kb_ceiling_type, 1),
    "material":        (Form.material,         "Выберите <b>полотно</b>:", kb_materials, 2),
    "ceiling_profile": (Form.ceiling_profile,  "Выберите <b>профиль потолка</b>:", kb_ceiling_profile, 3),
    "curtain_yesno":   (Form.curtain_yesno,    "Нужны ли <b>парящие шторы</b>?", None, 10),
}


@dp.callback_query(F.data.startswith("back:"))
async def cb_back(cb: CallbackQuery, state: FSMContext):
    target = cb.data.split(":", 1)[1]
    if target not in BACK_MAP:
        await cb.answer("Назад сюда нельзя", show_alert=False)
        return
    new_state, text, kb_fn, step = BACK_MAP[target]
    kb = kb_fn() if kb_fn else kb_yesno("cur")
    await cb.message.edit_text(f"{progress(step)}\n\n{text}", reply_markup=kb)
    await state.set_state(new_state)
    await cb.answer()