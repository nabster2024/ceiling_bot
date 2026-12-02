# estimate.py
from datetime import datetime
from materials import MATERIALS
from profiles import CEILING_PROFILES, CURTAIN_PROFILES
from prices import CEILING_TYPES, WORKS, STANDARD_CORNERS, MIN_ORDER


def build_estimate(data: dict) -> tuple[dict, str, str]:
    """Возвращает (summary, html_text, file_text)."""
    mat = MATERIALS[data["material"]]
    ctype = CEILING_TYPES[data["ceiling_type"]]
    profile = CEILING_PROFILES[data["ceiling_profile"]]

    area = data["area"]
    perimeter = data.get("perimeter", 0)

    ceiling_area_cost = area * mat["price"]
    ceiling_type_cost = area * ctype["extra_per_m2"]
    ceiling_profile_cost = perimeter * profile["price"]

    corners = data.get("corners", 0)
    extra_corners = max(0, corners - STANDARD_CORNERS)
    corners_cost = extra_corners * WORKS["corner_extra"]["price"]

    pipes = data.get("pipes", 0)
    pipes_cost = pipes * WORKS["pipe"]["price"]

    spots = data.get("spots", 0)
    track_m = data.get("track_m", 0)
    lightline_m = data.get("lightline_m", 0)
    spots_cost = spots * WORKS["spot_light"]["price"]
    track_cost = track_m * WORKS["track_light"]["price"]
    lightline_cost = lightline_m * WORKS["light_line"]["price"]

    curtain_m = data.get("curtain_m", 0)
    curtain_profile_cost = 0
    curtain_profile_name = "—"
    if curtain_m > 0:
        cp = CURTAIN_PROFILES[data["curtain_profile"]]
        curtain_profile_cost = curtain_m * cp["price"]
        curtain_profile_name = cp["name"]

    subtotal = (
        ceiling_area_cost + ceiling_type_cost + ceiling_profile_cost +
        corners_cost + pipes_cost +
        spots_cost + track_cost + lightline_cost +
        curtain_profile_cost
    )
    total = max(subtotal, MIN_ORDER)

    # ---------- HTML для Telegram ----------
    h = []
    h.append("🧾 <b>СМЕТА: НАТЯЖНОЙ ПОТОЛОК</b>")
    h.append(f"<i>{datetime.now():%d.%m.%Y %H:%M}</i>")
    h.append("")
    h.append(f"▫️ Тип: <b>{ctype['emoji']} {ctype['name']}</b>")
    h.append(f"🧵 Полотно: <b>{mat['emoji']} {mat['name']}</b>")
    h.append(f"🔲 Профиль: <b>{profile['emoji']} {profile['name']}</b>")
    h.append(f"📐 Площадь: <b>{area:g} м²</b>  |  Периметр: <b>{perimeter:g} м</b>")
    h.append("")
    h.append("━━━━━━━━━━━━━━━━━━━━")
    h.append("📋 <b>Работы и материалы</b>")
    h.append("")
    h.append(f"• Полотно: {area:g} м² × {mat['price']} ₽ = <b>{ceiling_area_cost:,.0f} ₽</b>")
    if ceiling_type_cost:
        h.append(f"• Тип «{ctype['name']}»: {area:g} м² × {ctype['extra_per_m2']} ₽ = <b>{ceiling_type_cost:,.0f} ₽</b>")
    if perimeter:
        h.append(f"• Профиль: {perimeter:g} м × {profile['price']} ₽ = <b>{ceiling_profile_cost:,.0f} ₽</b>")
    if extra_corners:
        h.append(f"• Углы сверх {STANDARD_CORNERS}: {extra_corners} шт × {WORKS['corner_extra']['price']} ₽ = <b>{corners_cost:,.0f} ₽</b>")
    elif corners:
        h.append(f"• Углы: {corners} шт — в стандарте, <b>0 ₽</b>")
    if pipes:
        h.append(f"• Обход труб: {pipes} шт × {WORKS['pipe']['price']} ₽ = <b>{pipes_cost:,.0f} ₽</b>")
    if spots:
        h.append(f"• Точечный свет: {spots} шт × {WORKS['spot_light']['price']} ₽ = <b>{spots_cost:,.0f} ₽</b>")
    if track_m:
        h.append(f"• Трековый свет: {track_m:g} м × {WORKS['track_light']['price']} ₽ = <b>{track_cost:,.0f} ₽</b>")
    if lightline_m:
        h.append(f"• Световые линии: {lightline_m:g} м × {WORKS['light_line']['price']} ₽ = <b>{lightline_cost:,.0f} ₽</b>")
    if curtain_m:
        cp = CURTAIN_PROFILES[data["curtain_profile"]]
        h.append(f"• Парящие шторы ({curtain_profile_name}): {curtain_m:g} м × {cp['price']} ₽ = <b>{curtain_profile_cost:,.0f} ₽</b>")
    h.append("")
    h.append("━━━━━━━━━━━━━━━━━━━━")
    h.append(f"💰 <b>ИТОГО: {total:,.0f} ₽</b>")
    if subtotal < MIN_ORDER:
        h.append(f"<i>Применён минимальный заказ {MIN_ORDER:,} ₽</i>")
    html_text = "\n".join(h).replace(",", " ")

    # ---------- Текст для файла ----------
    f = []
    f.append("=" * 50)
    f.append("            СМЕТА: НАТЯЖНОЙ ПОТОЛОК")
    f.append(f"            Дата: {datetime.now():%d.%m.%Y %H:%M}")
    f.append("=" * 50)
    f.append("")
    f.append(f"Тип потолка:     {ctype['name']}")
    f.append(f"Полотно:         {mat['name']}")
    f.append(f"Профиль:         {profile['name']}")
    f.append(f"Площадь:         {area:g} м²")
    f.append(f"Периметр:        {perimeter:g} м")
    f.append(f"Углов всего:     {corners} (из них {STANDARD_CORNERS} в стандарте)")
    f.append("")
    f.append("-" * 50)
    f.append("РАБОТЫ И МАТЕРИАЛЫ")
    f.append("-" * 50)
    f.append(f"Полотно:              {area:g} м² × {mat['price']} ₽ = {ceiling_area_cost:,.0f} ₽")
    if ceiling_type_cost:
        f.append(f"Тип «{ctype['name']}»:        {area:g} м² × {ctype['extra_per_m2']} ₽ = {ceiling_type_cost:,.0f} ₽")
    if perimeter:
        f.append(f"Профиль:              {perimeter:g} м × {profile['price']} ₽ = {ceiling_profile_cost:,.0f} ₽")
    if extra_corners:
        f.append(f"Углы сверх {STANDARD_CORNERS}:       {extra_corners} шт × {WORKS['corner_extra']['price']} ₽ = {corners_cost:,.0f} ₽")
    if pipes:
        f.append(f"Обход труб:           {pipes} шт × {WORKS['pipe']['price']} ₽ = {pipes_cost:,.0f} ₽")
    if spots:
        f.append(f"Точечный свет:        {spots} шт × {WORKS['spot_light']['price']} ₽ = {spots_cost:,.0f} ₽")
    if track_m:
        f.append(f"Трековый свет:        {track_m:g} м × {WORKS['track_light']['price']} ₽ = {track_cost:,.0f} ₽")
    if lightline_m:
        f.append(f"Световые линии:       {lightline_m:g} м × {WORKS['light_line']['price']} ₽ = {lightline_cost:,.0f} ₽")
    if curtain_m:
        cp = CURTAIN_PROFILES[data["curtain_profile"]]
        f.append(f"Парящие шторы ({curtain_profile_name}):")
        f.append(f"                      {curtain_m:g} м × {cp['price']} ₽ = {curtain_profile_cost:,.0f} ₽")
    f.append("")
    f.append("-" * 50)
    f.append(f"ИТОГО: {total:,.0f} ₽")
    if subtotal < MIN_ORDER:
        f.append(f"(применён минимальный заказ {MIN_ORDER:,} ₽)")
    f.append("=" * 50)
    file_text = "\n".join(f).replace(",", " ")

    summary = {
        "total": total,
        "subtotal": subtotal,
        "area": area,
        "perimeter": perimeter,
        "material": mat["name"],
        "ceiling_type": ctype["name"],
        "profile": profile["name"],
        "corners": corners,
        "extra_corners": extra_corners,
    }
    return summary, html_text, file_text