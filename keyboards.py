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

# --- ГЛАВНОЕ МЕНЮ (появляется после выбора класса) ---
def main_menu_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 Сборник дат"), KeyboardButton(text="📐 Сборник формул")],
            [KeyboardButton(text="📝 Режим Практики"), KeyboardButton(text="🔄 Сменить класс")]
        ],
        resize_keyboard=True
    )

# --- МЕНЮ СБОРНИКА ДАТ (ИСТОРИЯ) ---
def history_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏺 Древний мир", callback_data="hist_cat:ancient")],
        [InlineKeyboardButton(text="🏰 Средние века", callback_data="hist_cat:middle")],
        [InlineKeyboardButton(text="👑 7-8 класс (Россия и Мир)", callback_data="hist_cat:modern")],
    ])

# --- МЕНЮ СБОРНИКА ФОРМУЛ (МАТЕМАТИКА) ---
def formulas_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Квадратные уравнения", callback_data="form:quad")],
        [InlineKeyboardButton(text="Сокращенное умножение", callback_data="form:short")],
        [InlineKeyboardButton(text="Свойства степеней", callback_data="form:power")],
    ])

def methods_kb(methods: list, user_grade: int) -> InlineKeyboardMarkup:
    rows = []
    for m in methods:
        emoji = mark_emoji(m, user_grade)
        name = METHOD_NAMES.get(m, m)
        label = f"{emoji} {name} ({grade_label(m)})"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"method:{m}")])
    rows.append([
        InlineKeyboardButton(text="📖 Дискриминант", callback_data="term:discriminant"),
        InlineKeyboardButton(text="📖 Корни", callback_data="term:roots"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def step_kb(is_last: bool) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(
        text="✅ Ответ" if is_last else "➡️ Следующий шаг",
        callback_data="step:next",
    )]]
    rows.append([
        InlineKeyboardButton(text="📖 Дискриминант", callback_data="term:discriminant"),
        InlineKeyboardButton(text="📖 Корни", callback_data="term:roots"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def practice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Новая задача", callback_data="practice:new")],
        [InlineKeyboardButton(text="❌ Закончить", callback_data="practice:stop")],
    ])
