from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
)
from config import METHOD_NAMES, mark_emoji, grade_label

def class_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="7 класс"),
             KeyboardButton(text="8 класс"),
             KeyboardButton(text="9 класс")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )

def methods_kb(methods: list, user_grade: int) -> InlineKeyboardMarkup:
    rows = []
    for m in methods:
        emoji = mark_emoji(m, user_grade)
        name = METHOD_NAMES.get(m, m)
        label = f"{emoji} {name} ({grade_label(m)})"
        rows.append([InlineKeyboardButton(
            text=label, callback_data=f"method:{m}"
        )])
    rows.append([
        InlineKeyboardButton(text="📖 Дискриминант",
                             callback_data="term:discriminant"),
        InlineKeyboardButton(text="📖 Корни",
                             callback_data="term:roots"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def step_kb(is_last: bool) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(
        text="✅ Ответ" if is_last else "➡️ Следующий шаг",
        callback_data="step:next",
    )]]
    rows.append([
        InlineKeyboardButton(text="📖 Дискриминант",
                             callback_data="term:discriminant"),
        InlineKeyboardButton(text="📖 Корни",
                             callback_data="term:roots"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def practice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Новая задача",
                              callback_data="practice:new")],
        [InlineKeyboardButton(text="❌ Закончить",
                              callback_data="practice:stop")],
    ])
