import asyncio
import os
import random
import re
from html import escape

from aiohttp import web
from dotenv import load_dotenv

load_dotenv()
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, available_methods
from database import init_db, get_grade, set_grade, save_history, get_history
from texts import (
    WELCOME, HELP, TERMS, PRACTICE_TASKS, HISTORY_DATES, HISTORY_KEYWORDS,
    HISTORY_TERMS, ALGEBRA_TERMS, GEOMETRY_TERMS,
    PHYSICS_MECH, PHYSICS_HEAT, PHYSICS_ELEC, PHYSICS_OPTICS,
    CHEMISTRY_BASICS, CHEMISTRY_FORMULAS, CHEMISTRY_REACTIONS,
    MATH_TERMS, PHYSICS_TERMS, CHEMISTRY_TERMS, HISTORY_CATEGORIES,
)
from keyboards import (
    class_kb, main_menu_kb, algebra_menu_kb, geometry_menu_kb,
    physics_menu_kb, history_menu_kb, chemistry_menu_kb,
    methods_kb, step_kb, practice_kb,
)
from solver import (
    parse_equation, parse_system, detect_type, is_fraction,
    solve_quadratic_discriminant, solve_quadratic_vieta,
    solve_quadratic_factor, solve_quadratic_square,
    solve_linear, solve_fraction, solve_system, check_answer,
)

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения Render")

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


class UserState(StatesGroup):
    waiting_task = State()
    practice = State()


user_solutions = {}
practice_data = {}
user_tasks = {}


@dp.message(CommandStart())
async def start(msg: Message, state: FSMContext):
    await state.clear()
    await init_db()
    await msg.answer(WELCOME)
    await msg.answer("Выбери свой класс:", reply_markup=class_kb())
    await state.set_state(UserState.waiting_task)


@dp.message(Command("help"))
async def help_cmd(msg: Message):
    await msg.answer(HELP)


@dp.message(Command("history"))
async def history_cmd(msg: Message):
    records = await get_history(msg.from_user.id, limit=10)
    if not records:
        await msg.answer("📚 История решений пока пуста. Реши первое уравнение — и оно появится здесь.")
        return
    lines = ["📚 <b>Последние решения:</b>"]
    for task, answer, method, created_at in records:
        lines.append(
            f"\n<b>{escape(str(created_at))}</b>\n"
            f"Задача: <code>{escape(str(task))}</code>\n"
            f"Ответ: <code>{escape(str(answer))}</code>\n"
            f"Метод: {escape(str(method))}"
        )
    await send_long(msg, "\n".join(lines))


@dp.message(F.text.in_({"7 класс", "8 класс", "9 класс"}))
async def set_user_class(msg: Message, state: FSMContext):
    grade = int(msg.text[0])
    await set_grade(msg.from_user.id, grade)
    await msg.answer(f"✅ Класс: {msg.text}.\nТеперь выбери предмет или напиши задачу:", reply_markup=main_menu_kb())
    await state.set_state(UserState.waiting_task)


@dp.message(F.text == "📐 Алгебра")
async def show_algebra_menu(msg: Message):
    await msg.answer("📐 <b>Алгебра — выбери тему для урока.</b> Я объясню правило, покажу пример и разберу типичные ошибки.", reply_markup=algebra_menu_kb())


@dp.message(F.text == "📏 Геометрия")
async def show_geometry_menu(msg: Message):
    await msg.answer("📏 <b>Геометрия — выбери раздел.</b> В каждом уроке есть определения, формулы и пример решения.", reply_markup=geometry_menu_kb())


@dp.message(F.text == "🔬 Физика")
async def show_physics_menu(msg: Message):
    await msg.answer("🔬 <b>Физика — выбери раздел.</b> Разберём величины, единицы измерения, формулу и решение задачи.", reply_markup=physics_menu_kb())


@dp.message(F.text == "🏛 История")
async def show_history_menu(msg: Message):
    await msg.answer("🏛 <b>История — выбери период или термины.</b>", reply_markup=history_menu_kb())


@dp.message(F.text == "🧪 Химия")
async def show_chemistry_menu(msg: Message):
    await msg.answer("🧪 <b>Химия — выбери раздел.</b> Объясню понятие, алгоритм и приведу пример.", reply_markup=chemistry_menu_kb())


@dp.message(F.text == "📝 Практика")
async def start_practice_btn(msg: Message, state: FSMContext):
    await practice_start(msg, state)


@dp.message(F.text == "🔄 Сменить класс")
async def change_class_btn(msg: Message, state: FSMContext):
    await msg.answer("Выбери класс:", reply_markup=class_kb())
    await state.set_state(UserState.waiting_task)


@dp.message(F.text == "ℹ️ Помощь")
async def help_btn(msg: Message):
    await msg.answer(HELP)


async def send_long(message: Message, text: str):
    # Разбиваем по абзацам, чтобы не превышать лимит Telegram.
    if len(text) <= 3900:
        await message.answer(text)
        return
    chunks, current = [], ""
    for paragraph in text.split("\n\n"):
        addition = paragraph if not current else "\n\n" + paragraph
        if len(current) + len(addition) > 3900:
            if current:
                chunks.append(current)
            current = paragraph
        else:
            current += addition
    if current:
        chunks.append(current)
    for chunk in chunks:
        await message.answer(chunk)


@dp.callback_query(F.data.startswith("alg:"))
async def show_algebra(cb: CallbackQuery):
    topic = cb.data.split(":", 1)[1]
    mapping = {
        "short": (["сокращенное умножение", "разность квадратов", "квадрат суммы", "квадрат разности", "сумма кубов", "разность кубов"], "📐 <b>Урок: формулы сокращённого умножения</b>"),
        "power": (["степень", "корень", "модуль"], "📐 <b>Урок: степени, корни и модуль</b>"),
        "progress": (["прогрессия", "геометрическая прогрессия"], "📈 <b>Урок: прогрессии</b>"),
        "quad": (["дискриминант", "корни квадратного уравнения", "виета"], "📐 <b>Урок: квадратные уравнения</b>"),
    }
    keys, title = mapping.get(topic, mapping["quad"])
    await send_long(cb.message, title + "\n\n" + "\n\n".join(ALGEBRA_TERMS[k] for k in keys if k in ALGEBRA_TERMS))
    await cb.answer()


@dp.callback_query(F.data.startswith("geo:"))
async def show_geometry(cb: CallbackQuery):
    topic = cb.data.split(":", 1)[1]
    mapping = {
        "triangle": (["пифагор", "подобие", "средняя линия", "сумма углов", "синус", "косинус", "тангенс", "теорема косинусов", "теорема синусов"], "📐 <b>Урок: треугольники</b>"),
        "quad": (["площадь трапеции"], "📐 <b>Урок: четырёхугольники</b>"),
        "circle": (["площадь круга", "длина окружности", "вписанный угол", "касательная"], "⭕ <b>Урок: окружность</b>"),
        "area": (["площадь треугольника", "площадь трапеции", "площадь круга", "длина окружности"], "📏 <b>Урок: площади фигур"),
    }
    keys, title = mapping.get(topic, mapping["triangle"])
    await send_long(cb.message, title + "\n\n" + "\n\n".join(GEOMETRY_TERMS[k] for k in keys if k in GEOMETRY_TERMS))
    await cb.answer()


@dp.callback_query(F.data.startswith("phys:"))
async def show_physics(cb: CallbackQuery):
    topic = cb.data.split(":", 1)[1]
    mapping = {
        "mech": ("🔬 <b>Урок: механика</b>", PHYSICS_MECH),
        "heat": ("🔥 <b>Урок: тепловые явления</b>", PHYSICS_HEAT),
        "elec": ("⚡ <b>Урок: электричество</b>", PHYSICS_ELEC),
        "optics": ("💡 <b>Урок: оптика</b>", PHYSICS_OPTICS),
    }
    title, terms = mapping.get(topic, mapping["mech"])
    await send_long(cb.message, title + "\n\n" + "\n\n".join(terms.values()))
    await cb.answer()


@dp.callback_query(F.data.startswith("chem:"))
async def show_chemistry(cb: CallbackQuery):
    topic = cb.data.split(":", 1)[1]
    mapping = {
        "basics": ("🧪 <b>Урок: основные понятия химии</b>", CHEMISTRY_BASICS),
        "formulas": ("⚖️ <b>Урок: расчётные формулы</b>", CHEMISTRY_FORMULAS),
        "reactions": ("🧪 <b>Урок: типы химических реакций</b>", CHEMISTRY_REACTIONS),
    }
    title, terms = mapping.get(topic, mapping["basics"])
    await send_long(cb.message, title + "\n\n" + "\n\n".join(terms.values()))
    await cb.answer()


@dp.callback_query(F.data == "hist:terms")
async def show_history_terms(cb: CallbackQuery):
    await send_long(cb.message, "🏛 <b>Урок: исторические термины</b>\n\n" + "\n\n".join(HISTORY_TERMS.values()))
    await cb.answer()


@dp.callback_query(F.data.startswith("hist_cat:"))
async def show_history_category(cb: CallbackQuery):
    category = cb.data.split(":", 1)[1]
    title, body = HISTORY_CATEGORIES.get(category, ("🏛 История", "Выбери другой раздел."))
    await send_long(cb.message, f"{title}\n\n{body}")
    await cb.answer()


def extract_numbers(text):
    return [float(v.replace(",", ".")) for v in re.findall(r"(?<![\w])[-+]?\d+(?:[.,]\d+)?", text)]


def pretty(value):
    if abs(value - round(value)) < 1e-10:
        return str(int(round(value)))
    return f"{value:.4g}"


def solve_word_problem(text):
    """Решает распространённые школьные текстовые задачи по ключевым словам и числам."""
    t = text.lower().replace("ё", "е")
    n = extract_numbers(t)
    if len(n) < 2:
        return None

    # Физика: движение. Поддерживает формулировки с известными расстоянием и временем.
    if any(w in t for w in ("скорост", "путь", "расстояни")) and any(w in t for w in ("врем", "час", "минут", "секунд")):
        if len(n) >= 2:
            s, tm = n[0], n[1]
            if tm == 0: return "Время не может быть равно нулю. Проверь условие."
            v = s / tm
            return ("🔬 <b>Разберём задачу на движение.</b>\n"
                    f"<b>Дано:</b> путь S = {pretty(s)}, время t = {pretty(tm)}.\n"
                    "<b>1. Что найти?</b> Скорость.\n<b>2. Формула:</b> v = S / t.\n"
                    f"<b>3. Подставляем:</b> v = {pretty(s)} / {pretty(tm)} = <b>{pretty(v)}</b>.\n"
                    "<b>Ответ:</b> скорость равна полученному значению (единицы — единицы пути за единицу времени).")

    # Плотность.
    if "плотност" in t and len(n) >= 2:
        m, volume = n[0], n[1]
        if volume == 0: return "Объём не может быть равен нулю. Проверь условие."
        value = m / volume
        return ("🔬 <b>Разберём задачу на плотность.</b>\n"
                f"<b>Дано:</b> масса m = {pretty(m)}, объём V = {pretty(volume)}.\n"
                "<b>1. Формула:</b> ρ = m / V.\n"
                f"<b>2. Подстановка:</b> ρ = {pretty(m)} / {pretty(volume)} = <b>{pretty(value)}</b>.\n"
                "<b>Ответ:</b> плотность равна полученному значению. Не забудь согласовать единицы измерения.")

    # Сила тяжести.
    if "сил" in t and ("тяжест" in t or "g =" in t or "ускорение свободного" in t):
        m = n[0]
        g = n[1] if len(n) > 1 else 9.8
        value = m * g
        return ("🔬 <b>Задача на силу тяжести.</b>\n"
                f"<b>Дано:</b> m = {pretty(m)} кг, g = {pretty(g)} Н/кг.\n"
                "<b>Формула:</b> F = m · g.\n"
                f"<b>Подстановка:</b> F = {pretty(m)} · {pretty(g)} = <b>{pretty(value)} Н</b>.\n<b>Ответ:</b> {pretty(value)} Н.")

    # Давление.
    if "давлен" in t and len(n) >= 2:
        force, area = n[0], n[1]
        if area == 0: return "Площадь не может быть равна нулю. Проверь условие."
        value = force / area
        return ("🔬 <b>Задача на давление.</b>\n"
                f"<b>Дано:</b> сила F = {pretty(force)} Н, площадь S = {pretty(area)} м².\n"
                "<b>Формула:</b> p = F / S.\n"
                f"<b>Решение:</b> p = {pretty(force)} / {pretty(area)} = <b>{pretty(value)} Па</b>.\n<b>Ответ:</b> {pretty(value)} Па.")

    # Механическая работа и мощность.
    if "мощност" in t and len(n) >= 2:
        work, tm = n[0], n[1]
        if tm == 0: return "Время не может быть равно нулю."
        value = work / tm
        return f"🔬 <b>Мощность</b>\nФормула: N = A / t.\nN = {pretty(work)} / {pretty(tm)} = <b>{pretty(value)} Вт</b>.\nОтвет: {pretty(value)} Вт."
    if ("работ" in t or "перемещ" in t) and "сил" in t and len(n) >= 2:
        force, distance = n[0], n[1]
        value = force * distance
        return f"🔬 <b>Механическая работа</b>\nФормула: A = F · S.\nA = {pretty(force)} · {pretty(distance)} = <b>{pretty(value)} Дж</b>.\nОтвет: {pretty(value)} Дж."

    # Геометрия.
    if "периметр" in t and "прямоугольник" in t and len(n) >= 2:
        a, b = n[0], n[1]
        return f"📐 <b>Периметр прямоугольника</b>\nФормула: P = 2(a+b).\nP = 2({pretty(a)}+{pretty(b)}) = <b>{pretty(2*(a+b))}</b>."
    if "прямоугольник" in t and len(n) >= 2:
        a, b = n[0], n[1]
        return f"📐 <b>Площадь прямоугольника</b>\nФормула: S = a · b.\nS = {pretty(a)} · {pretty(b)} = <b>{pretty(a*b)}</b>.\nОтвет: {pretty(a*b)} квадратных единиц."
    if "треугольник" in t and ("площад" in t or "высот" in t) and len(n) >= 2:
        a, h = n[0], n[1]
        return f"📐 <b>Площадь треугольника</b>\nФормула: S = a · h / 2.\nS = {pretty(a)} · {pretty(h)} / 2 = <b>{pretty(a*h/2)}</b>.\nОтвет: {pretty(a*h/2)} квадратных единиц."

    # Химия: количество вещества, масса, молярная масса.
    if "моль" in t or "количеств" in t or "молярн" in t:
        if len(n) >= 2:
            a, b = n[0], n[1]
            if "найти количество" in t or "сколько моль" in t:
                if b == 0: return "Молярная масса не может быть нулевой."
                val = a / b
                return f"🧪 <b>Количество вещества</b>\nФормула: n = m / M.\nn = {pretty(a)} / {pretty(b)} = <b>{pretty(val)} моль</b>."
            val = a * b
            return ("🧪 <b>Найдём массу вещества.</b>\n"
                    f"<b>Дано:</b> n = {pretty(a)} моль, M = {pretty(b)} г/моль.\n"
                    "<b>Формула:</b> m = n · M.\n"
                    f"<b>Решение:</b> m = {pretty(a)} · {pretty(b)} = <b>{pretty(val)} г</b>.\n<b>Ответ:</b> {pretty(val)} г.")

    # Проценты: найти процент от числа.
    if ("процент" in t or "%" in t) and len(n) >= 2:
        number, percent = n[0], n[1]
        val = number * percent / 100
        return f"📘 <b>Найдём процент от числа.</b>\nЧтобы найти {pretty(percent)}% от {pretty(number)}, умножаем число на процент и делим на 100.\n{pretty(number)} · {pretty(percent)} / 100 = <b>{pretty(val)}</b>.\nОтвет: {pretty(val)}."

    return None


@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(msg: Message, state: FSMContext):
    user_id = msg.from_user.id
    if user_id in practice_data:
        await check_practice(msg)
        return

    text = msg.text.strip()
    low = text.lower().replace("ё", "е")

    # Сначала проверяем текстовые задачи, затем словарь тем и уравнения.
    word_answer = solve_word_problem(text)
    if word_answer:
        await msg.answer(word_answer)
        return

    for dictionary, icon, label in (
        (MATH_TERMS, "📐", "Математика"),
        (PHYSICS_TERMS, "🔬", "Физика"),
        (CHEMISTRY_TERMS, "🧪", "Химия"),
        (HISTORY_TERMS, "🏛", "История"),
    ):
        if low in dictionary:
            await send_long(msg, f"{icon} <b>{label}: мини-урок</b>\n\n{dictionary[low]}")
            return
        # Ищем фразу темы внутри вопроса, например «объясни закон Ома».
        matched = next((key for key in dictionary if key in low and len(key) > 3), None)
        if matched:
            await send_long(msg, f"{icon} <b>{label}: мини-урок</b>\n\n{dictionary[matched]}")
            return

    for keyword, year in HISTORY_KEYWORDS.items():
        if keyword in low:
            await msg.answer(f"🏛 <b>{keyword.capitalize()}</b>\n📅 Год: <b>{year}</b>\n{HISTORY_DATES.get(year, '')}")
            return
    year_match = re.search(r"\b(\d{3,4})\b", text)
    if year_match and year_match.group(1) in HISTORY_DATES:
        year = year_match.group(1)
        await msg.answer(f"🏛 <b>Событие {year} года:</b>\n\n{HISTORY_DATES[year]}")
        return

    await process_task(msg, state, text)


async def process_task(msg: Message, state: FSMContext, text: str):
    user_grade = await get_grade(msg.from_user.id)
    if ";" in text:
        equations = parse_system(text)
        if equations is None:
            await msg.answer("🤔 Не распознал систему. Запиши два уравнения через точку с запятой, например: <code>x+y=7; x-y=3</code>.")
            return
        user_tasks[msg.from_user.id] = text
        methods = [m for m in ["system_subst", "system_add"] if available_methods(m, user_grade)]
        await msg.answer(f"✅ <b>Система распознана:</b>\n<code>{escape(text)}</code>\nВыбери способ решения:", reply_markup=methods_kb(methods, user_grade))
        return

    equation = parse_equation(text)
    if equation is None:
        await msg.answer("🤔 Пока не смог распознать условие. Напиши уравнение или текстовую задачу с названием величины и числами.\nПримеры: <code>скорость 120 км за 2 часа</code>, <code>плотность масса 200 г объём 50 см3</code>, <code>x^2-5x+6=0</code>.")
        return

    if is_fraction(equation):
        if not available_methods("fractions", user_grade):
            await msg.answer("Дробные уравнения доступны с 8 класса. Можешь сменить класс в меню.")
            return
        steps, answer = solve_fraction(equation)
        method = "fractions"
    else:
        kind = detect_type(equation)
        if kind == "quadratic":
            user_tasks[msg.from_user.id] = text
            methods = [m for m in ["quadratic_disc", "quadratic_vieta", "quadratic_factor", "quadratic_square"] if available_methods(m, user_grade)]
            await msg.answer(f"✅ <b>Распознано квадратное уравнение:</b>\n<code>{escape(str(equation))}</code>\n\nВыбери способ решения:", reply_markup=methods_kb(methods, user_grade))
            return
        elif kind == "linear":
            steps, answer = solve_linear(equation)
            method = "linear"
        else:
            await msg.answer("Пока поддерживаю линейные и квадратные уравнения, дробные уравнения и системы из двух уравнений.")
            return

    user_solutions[msg.from_user.id] = {"steps": steps, "index": 0, "answer": answer, "method": method, "task": text}
    await msg.answer("📝 <b>Решим по шагам.</b>")
    await send_step(msg, msg.from_user.id)


@dp.callback_query(F.data.startswith("method:"))
async def choose_method(cb: CallbackQuery):
    method = cb.data.split(":", 1)[1]
    task_text = user_tasks.get(cb.from_user.id)
    if not task_text:
        await cb.answer("Сначала отправь уравнение.", show_alert=True)
        return
    if ";" in task_text:
        equations = parse_system(task_text)
        steps, answer = solve_system(equations, method) if equations else (None, None)
    else:
        steps, answer = dispatch_method(method, parse_equation(task_text))
    if steps is None:
        await cb.answer("Этот способ неприменим к данному уравнению.", show_alert=True)
        return
    user_solutions[cb.from_user.id] = {"steps": steps, "index": 0, "answer": answer, "method": method, "task": task_text}
    await cb.message.answer("📝 <b>Решение по шагам:</b>")
    await send_step(cb.message, cb.from_user.id)
    await cb.answer()


def dispatch_method(method, equation):
    methods = {
        "quadratic_disc": solve_quadratic_discriminant,
        "quadratic_vieta": solve_quadratic_vieta,
        "quadratic_factor": solve_quadratic_factor,
        "quadratic_square": solve_quadratic_square,
    }
    function = methods.get(method)
    return function(equation) if function and equation is not None else (None, None)


async def send_step(target, user_id):
    data = user_solutions.get(user_id)
    if not data:
        return
    index = data["index"]
    if index < len(data["steps"]):
        title, body = data["steps"][index]
        is_last = index == len(data["steps"]) - 1
        body_text = f"\n\n<code>{escape(str(body))}</code>" if body else ""
        await target.answer(f"<b>{title}</b>{body_text}", reply_markup=step_kb(is_last))
    else:
        await finish_solution(target, user_id)


async def finish_solution(target, user_id):
    data = user_solutions.get(user_id)
    if not data:
        return
    await target.answer(f"🎯 <b>Ответ:</b> <code>{escape(str(data['answer']))}</code>")
    await save_history(user_id, data["task"], data["answer"], data["method"])
    user_solutions.pop(user_id, None)


@dp.callback_query(F.data == "step:next")
async def step_next(cb: CallbackQuery):
    data = user_solutions.get(cb.from_user.id)
    if not data:
        await cb.answer("Сначала отправь задачу.")
        return
    data["index"] += 1
    if data["index"] < len(data["steps"]):
        await send_step(cb.message, cb.from_user.id)
    else:
        await finish_solution(cb.message, cb.from_user.id)
    await cb.answer()


@dp.callback_query(F.data.startswith("term:"))
async def show_term(cb: CallbackQuery):
    term = TERMS.get(cb.data.split(":", 1)[1])
    if term:
        await cb.message.answer(f"<b>{term['title']}</b>\n\n{term['body']}")
    await cb.answer()


async def practice_start(msg: Message, state: FSMContext):
    await send_practice_task(msg, msg.from_user.id)
    await state.set_state(UserState.practice)


async def send_practice_task(target, user_id):
    task, answer = random.choice(PRACTICE_TASKS)
    practice_data[user_id] = {"task": task, "answer": answer}
    await target.answer(f"📝 <b>Реши самостоятельно:</b>\n<code>{task}</code>\n\nНапиши ответ:", reply_markup=practice_kb())


@dp.callback_query(F.data == "practice:new")
async def practice_new(cb: CallbackQuery):
    await send_practice_task(cb.message, cb.from_user.id)
    await cb.answer()


@dp.callback_query(F.data == "practice:stop")
async def practice_stop(cb: CallbackQuery, state: FSMContext):
    practice_data.pop(cb.from_user.id, None)
    await state.set_state(UserState.waiting_task)
    await cb.message.answer("Практика завершена. Можешь выбрать предмет или отправить задачу.", reply_markup=main_menu_kb())
    await cb.answer()


async def check_practice(msg: Message):
    user_id = msg.from_user.id
    data = practice_data.get(user_id)
    if not data:
        return
    if check_answer(data["task"], msg.text or ""):
        await msg.answer("✅ Верно! Отличная работа.", reply_markup=practice_kb())
        practice_data.pop(user_id, None)
    else:
        await msg.answer("❌ Ответ пока не совпал. Попробуй ещё раз или нажми «Новая задача».", reply_markup=practice_kb())


async def start_dummy_server():
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="Bot is alive!"))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    await web.TCPSite(runner, "0.0.0.0", port).start()


async def main():
    await init_db()
    print("🤖 AI-Решатель запущен")
    await asyncio.gather(start_dummy_server(), dp.start_polling(bot))


if __name__ == "__main__":
    asyncio.run(main())
