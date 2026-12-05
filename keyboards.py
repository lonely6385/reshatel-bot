from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from config import METHOD_NAMES, mark_emoji
from history_data import CHAPTERS, PARAGRAPHS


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
            [KeyboardButton(text="🔄 Сменить класс"), KeyboardButton(text="ℹ️ Помощь")],
        ], resize_keyboard=True,
    )


def algebra_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Формулы сокращённого умножения", callback_data="alg:short")],
        [InlineKeyboardButton(text="Степени, корни и модуль", callback_data="alg:power")],
        [InlineKeyboardButton(text="Прогрессии", callback_data="alg:progress")],
        [InlineKeyboardButton(text="Квадратные уравнения", callback_data="alg:quad")],
        [InlineKeyboardButton(text="Дискриминант: формула и примеры", callback_data="alg:discriminant")],
    ])


def geometry_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Треугольники", callback_data="geo:triangle")],
        [InlineKeyboardButton(text="Четырёхугольники", callback_data="geo:quad")],
        [InlineKeyboardButton(text="Окружность", callback_data="geo:circle")],
        [InlineKeyboardButton(text="Площади фигур", callback_data="geo:area")],
        [InlineKeyboardButton(text="Углы и параллельные прямые", callback_data="geo:angles")],
        [InlineKeyboardButton(text="Подобие треугольников", callback_data="geo:similarity")],
        [InlineKeyboardButton(text="Теоремы и свойства — 7 класс", callback_data="geo:grade7")],
        [InlineKeyboardButton(text="Теоремы и свойства — 8 класс", callback_data="geo:grade8")],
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
        [InlineKeyboardButton(text="🧭 Раннее Новое время", callback_data="hist_cat:early_modern")],
        [InlineKeyboardButton(text="🏭 Новое время", callback_data="hist_cat:modern")],
        [InlineKeyboardButton(text="🚀 Новейшее время (XX–XXI век)", callback_data="hist_cat:contemporary")],
    ])


def chemistry_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Основные понятия и законы", callback_data="chem:basics")],
        [InlineKeyboardButton(text="Расчётные формулы", callback_data="chem:formulas")],
        [InlineKeyboardButton(text="Типы химических реакций", callback_data="chem:reactions")],
    ])


def methods_kb(methods: list, user_grade: int):
    rows = [[InlineKeyboardButton(text=f"{mark_emoji(m, user_grade)} {METHOD_NAMES.get(m, m)}", callback_data=f"method:{m}")] for m in methods]
    rows.append([InlineKeyboardButton(text="📖 Дискриминант", callback_data="term:discriminant"), InlineKeyboardButton(text="📖 Корни", callback_data="term:roots")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def step_kb(is_last: bool):
    rows = [[InlineKeyboardButton(text="✅ Показать ответ" if is_last else "➡️ Следующий шаг", callback_data="step:next")]]
    rows.append([InlineKeyboardButton(text="📖 Дискриминант", callback_data="term:discriminant"), InlineKeyboardButton(text="📖 Корни", callback_data="term:roots")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def practice_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Новая задача", callback_data="practice:new")],
        [InlineKeyboardButton(text="❌ Закончить", callback_data="practice:stop")],
    ])


# Клавиатуры для пересказов истории России за 8 класс.
def history_chapters_kb():
    rows = [
        [InlineKeyboardButton(
            text=chapter["title"],
            callback_data=f"hist8:chapter:{chapter_id}",
        )]
        for chapter_id, chapter in CHAPTERS.items()
    ]
    rows.append([InlineKeyboardButton(text="⬅️ Назад к истории", callback_data="hist8:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def history_paragraphs_kb(chapter_id: str):
    chapter = CHAPTERS.get(chapter_id)
    if not chapter:
        return history_chapters_kb()

    rows = []
    for paragraph_id in chapter.get("paragraphs", []):
        item = PARAGRAPHS.get(paragraph_id)
        if item:
            rows.append([InlineKeyboardButton(
                text=f'{item["number"]} — {item["title"]}',
                callback_data=f"hist8:paragraph:{paragraph_id}",
            )])
    rows.append([InlineKeyboardButton(text="⬅️ К главам", callback_data="hist8:chapters")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def history_paragraph_nav_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📚 К главам", callback_data="hist8:chapters")]
    ])
