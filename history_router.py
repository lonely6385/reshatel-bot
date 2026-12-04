from aiogram import Router, F
from aiogram.types import CallbackQuery
from history_data import CHAPTERS, PARAGRAPHS
from keyboards import history_chapters_kb, history_paragraphs_kb, history_paragraph_nav_kb, history_menu_kb

history_router = Router()


async def _send_long(message, text: str):
    # Telegram ограничивает длину одного сообщения.
    for start in range(0, len(text), 3900):
        await message.answer(text[start:start + 3900])


@history_router.callback_query(F.data == "hist8:chapters")
async def history8_chapters(cb: CallbackQuery):
    await cb.message.answer(
        "📚 <b>История России — 8 класс.</b>\nВыбери главу:",
        reply_markup=history_chapters_kb(),
    )
    await cb.answer()


@history_router.callback_query(F.data == "hist8:back")
async def history8_back(cb: CallbackQuery):
    await cb.message.answer("🏛 <b>История — выбери раздел.</b>", reply_markup=history_menu_kb())
    await cb.answer()


@history_router.callback_query(F.data.startswith("hist8:chapter:"))
async def history8_chapter(cb: CallbackQuery):
    chapter_id = cb.data.rsplit(":", 1)[1]
    chapter = CHAPTERS.get(chapter_id)
    if not chapter:
        await cb.answer("Глава не найдена.", show_alert=True)
        return
    await cb.message.answer(
        f'<b>{chapter["title"]}</b>\nВыбери параграф:',
        reply_markup=history_paragraphs_kb(chapter_id),
    )
    await cb.answer()


@history_router.callback_query(F.data.startswith("hist8:paragraph:"))
async def history8_paragraph(cb: CallbackQuery):
    pid = cb.data.rsplit(":", 1)[1]
    item = PARAGRAPHS.get(pid)
    if not item:
        await cb.answer("Параграф не найден.", show_alert=True)
        return

    text = f'📖 <b>{item["number"]}. {item["title"]}</b>\n\n{item["summary"]}'
    dates = item.get("dates", [])
    if dates:
        text += "\n\n📅 <b>Важные даты</b>\n" + "\n".join(
            f"• <b>{year}</b> — {event}" for year, event in dates
        )
    else:
        text += "\n\n📅 Важные даты для этого параграфа пока не добавлены."

    await _send_long(cb.message, text)
    await cb.message.answer(
        "Выбери другой параграф или вернись к главам:",
        reply_markup=history_paragraph_nav_kb(),
    )
    await cb.answer()
