from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
)
from config import METHOD_NAMES, mark_emoji

def class_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="7 класс"), KeyboardButton(text="8 класс"), KeyboardButton(text="9 класс")]],
        resize_keyboard=True, one_time_keyboard=True,
    )

def main_menu_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 История"), KeyboardButton(text="📐 Математика")],
            [KeyboardButton(text="🔬 Физика"), KeyboardButton(text="📝 Практика")],
            [KeyboardButton(text="🔄 Сменить класс"), KeyboardButton(text="ℹ️ Помощь")]
        ],
        resize_keyboard=True
    )

def history_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏺 Древний мир", callback_data="hist_cat:ancient")],
        [InlineKeyboardButton(text="🏰 Средние века", callback_data="hist_cat:middle")],
        [InlineKeyboardButton(text="👑 Россия и Мир (XVI-XIX)", callback_data="hist_cat:modern")],
        [InlineKeyboardButton(text="🚀 XX - XXI век", callback_data="hist_cat:contemporary")],
    ])

def math_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Квадратные уравнения", callback_data="form:quad")],
        [InlineKeyboardButton(text="Сокращенное умножение", callback_data="form:short")],
        [InlineKeyboardButton(text="Свойства степеней", callback_data="form:power")],
    ])

def physics_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Механика (Движение, сила)", callback_data="phys:mech")],
        [InlineKeyboardButton(text="Тепловые явления", callback_data="phys:heat")],
        [InlineKeyboardButton(text="Электричество", callback_data="phys:elec")],
        [InlineKeyboardButton(text="Оптика", callback_data="phys:optics")],
    ])

def methods_kb(methods: list, user_grade: int) -> InlineKeyboardMarkup:
    rows = []
    for m in methods:
        rows.append([InlineKeyboardButton(text=f"{mark_emoji(m, user_grade)} {METHOD_NAMES.get(m, m)}", callback_data=f"method:{m}")])
    rows.append([InlineKeyboardButton(text="📖 Дискриминант", callback_data="term:discriminant"), InlineKeyboardButton(text="📖 Корни", callback_data="term:roots")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def step_kb(is_last: bool) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="✅ Ответ" if is_last else "➡️ Следующий шаг", callback_data="step:next")]]
    rows.append([InlineKeyboardButton(text="📖 Дискриминант", callback_data="term:discriminant"), InlineKeyboardButton(text="📖 Корни", callback_data="term:roots")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def practice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Новая задача", callback_data="practice:new")],
        [InlineKeyboardButton(text="❌ Закончить", callback_data="practice:stop")],
    ])
