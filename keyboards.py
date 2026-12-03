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
            [KeyboardButton(text="📐 Алгебра"), KeyboardButton(text="📏 Геометрия")],
            [KeyboardButton(text="🔬 Физика"), KeyboardButton(text="🏛 История")],
            [KeyboardButton(text="🧪 Химия"), KeyboardButton(text="📝 Практика")],
            [KeyboardButton(text="🔄 Сменить класс"), KeyboardButton(text="ℹ️ Помощь")]
        ],
        resize_keyboard=True
    )

def algebra_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Формулы сокращённого умножения", callback_data="alg:short")],
        [InlineKeyboardButton(text="Свойства степеней и корней", callback_data="alg:power")],
        [InlineKeyboardButton(text="Прогрессии", callback_data="alg:progress")],
        [InlineKeyboardButton(text="Квадратные уравнения", callback_data="alg:quad")],
    ])

def geometry_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Треугольники", callback_data="geo:triangle")],
        [InlineKeyboardButton(text="Четырёхугольники", callback_data="geo:quad")],
        [InlineKeyboardButton(text="Окружность", callback_data="geo:circle")],
        [InlineKeyboardButton(text="Площади фигур", callback_data="geo:area")],
    ])

def physics_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Механика", callback_data="phys:mech")],
        [InlineKeyboardButton(text="Тепловые явления", callback_data="phys:heat")],
        [InlineKeyboardButton(text="Электричество", callback_data="phys:elec")],
        [InlineKeyboardButton(text="Оптика", callback_data="phys:optics")],
    ])

def history_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Термины и понятия", callback_data="hist:terms")],
        [InlineKeyboardButton(text="🏺 Древний мир", callback_data="hist_cat:ancient")],
        [InlineKeyboardButton(text="🏰 Средние века", callback_data="hist_cat:middle")],
        [InlineKeyboardButton(text="👑 Россия и Мир (XVI-XIX)", callback_data="hist_cat:modern")],
        [InlineKeyboardButton(text="🚀 XX - XXI век", callback_data="hist_cat:contemporary")],
    ])

def chemistry_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Основные понятия и законы", callback_data="chem:basics")],
        [InlineKeyboardButton(text="Расчётные формулы", callback_data="chem:formulas")],
        [InlineKeyboardButton(text="Типы химических реакций", callback_data="chem:reactions")],
    ])

# --- НОВАЯ КЛАВИАТУРА ДЛЯ ЗАДАЧ (ДА/НЕТ) ---
def ask_theorem_kb(prefix: str, data: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, проходили (решай)", callback_data=f"solve_yes:{prefix}:{data}")],
        [InlineKeyboardButton(text="❌ Нет, не проходили", callback_data=f"solve_no:{prefix}")]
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
