import asyncio
import random
import re
import os
import math
from datetime import datetime
from aiohttp import web

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import BOT_TOKEN, METHOD_NAMES, available_methods
from database import init_db, get_grade, set_grade, save_history, get_history
from texts import (
    WELCOME, HELP, TERMS, PRACTICE_TASKS, HISTORY_DATES, HISTORY_KEYWORDS,
    HISTORY_TERMS, ALGEBRA_TERMS, GEOMETRY_TERMS,
    PHYSICS_MECH, PHYSICS_HEAT, PHYSICS_ELEC, PHYSICS_OPTICS,
    CHEMISTRY_BASICS, CHEMISTRY_FORMULAS, CHEMISTRY_REACTIONS,
    MATH_TERMS, PHYSICS_TERMS, CHEMISTRY_TERMS
)
from keyboards import (
    class_kb, main_menu_kb, algebra_menu_kb, geometry_menu_kb,
    physics_menu_kb, history_menu_kb, chemistry_menu_kb,
    methods_kb, step_kb, practice_kb, ask_theorem_kb
)
from solver import (
    parse_equation, parse_system, detect_type, is_fraction,
    solve_quadratic_discriminant, solve_quadratic_vieta,
    solve_quadratic_factor, solve_quadratic_square,
    solve_linear, solve_fraction, solve_system, check_answer,
)

bot = Bot(token=BOT_TOKEN)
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
    await msg.answer(WELCOME, parse_mode="HTML")
    await msg.answer("Выбери свой класс:", reply_markup=class_kb())
    await state.set_state(UserState.waiting_task)

@dp.message(Command("help"))
async def help_cmd(msg: Message):
    await msg.answer(HELP, parse_mode="HTML")

@dp.message(F.text.in_({"7 класс", "8 класс", "9 класс"}))
async def set_user_class(msg: Message, state: FSMContext):
    grade = int(msg.text[0])
    await set_grade(msg.from_user.id, grade)
    await msg.answer(
        f"✅ Класс: {msg.text}.\nТеперь выбери предмет:", 
        reply_markup=main_menu_kb()
    )
    await state.set_state(UserState.waiting_task)

# --- ГЛАВНОЕ МЕНЮ ---
@dp.message(F.text == "📐 Алгебра")
async def show_algebra_menu(msg: Message):
    await msg.answer("Выбери раздел алгебры:", reply_markup=algebra_menu_kb())

@dp.message(F.text == "📏 Геометрия")
async def show_geometry_menu(msg: Message):
    await msg.answer("Выбери раздел геометрии:", reply_markup=geometry_menu_kb())

@dp.message(F.text == "🔬 Физика")
async def show_physics_menu(msg: Message):
    await msg.answer("Выбери раздел физики:", reply_markup=physics_menu_kb())

@dp.message(F.text == "🏛 История")
async def show_history_menu(msg: Message):
    await msg.answer("Выбери раздел истории:", reply_markup=history_menu_kb())

@dp.message(F.text == "🧪 Химия")
async def show_chemistry_menu(msg: Message):
    await msg.answer("Выбери раздел химии:", reply_markup=chemistry_menu_kb())

@dp.message(F.text == "📝 Практика")
async def start_practice_btn(msg: Message, state: FSMContext):
    await practice_start(msg, state)

@dp.message(F.text == "🔄 Сменить класс")
async def change_class_btn(msg: Message, state: FSMContext):
    await msg.answer("Выбери класс:", reply_markup=class_kb())
    await state.set_state(UserState.waiting_task)

@dp.message(F.text == "ℹ️ Помощь")
async def help_btn(msg: Message):
    await msg.answer(HELP, parse_mode="HTML")

# --- СБОРНИКИ ПО ПРЕДМЕТАМ ---
@dp.callback_query(F.data.startswith("alg:"))
async def show_algebra(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    if topic == "short":
        text = "📐 <b>Формулы сокращённого умножения</b>\n\n" + "\n\n".join(ALGEBRA_TERMS[k] for k in ["сокращенное умножение", "разность квадратов", "квадрат суммы", "квадрат разности"] if k in ALGEBRA_TERMS)
    elif topic == "power":
        text = "📐 <b>Свойства степеней и корней</b>\n\n" + "\n\n".join(ALGEBRA_TERMS[k] for k in ["степень", "корень"] if k in ALGEBRA_TERMS)
    elif topic == "progress":
        text = "📈 <b>Прогрессии</b>\n\n" + "\n\n".join(ALGEBRA_TERMS[k] for k in ["прогрессия", "геометрическая прогрессия"] if k in ALGEBRA_TERMS)
    else:
        text = "📐 <b>Квадратные уравнения</b>\n\n" + "\n\n".join(ALGEBRA_TERMS[k] for k in ["дискриминант", "корни квадратного уравнения", "виета"] if k in ALGEBRA_TERMS)
    await send_long(cb.message, text)
    await cb.answer()

@dp.callback_query(F.data.startswith("geo:"))
async def show_geometry(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    if topic == "triangle":
        keys = ["пифагор", "средняя линия", "сумма углов", "площадь треугольника", "синус", "косинус", "тангенс", "теорема косинусов", "теорема синусов"]
        text = "📐 <b>Треугольники</b>\n\n" + "\n\n".join(GEOMETRY_TERMS[k] for k in keys if k in GEOMETRY_TERMS)
    elif topic == "quad":
        keys = ["площадь трапеции"]
        text = "📐 <b>Четырёхугольники</b>\n\n" + "\n\n".join(GEOMETRY_TERMS[k] for k in keys if k in GEOMETRY_TERMS)
    elif topic == "circle":
        keys = ["площадь круга", "длина окружности", "вписанный угол", "касательная"]
        text = "⭕ <b>Окружность</b>\n\n" + "\n\n".join(GEOMETRY_TERMS[k] for k in keys if k in GEOMETRY_TERMS)
    else:
        keys = ["площадь треугольника", "площадь трапеции", "площадь круга", "длина окружности"]
        text = "📐 <b>Площади фигур</b>\n\n" + "\n\n".join(GEOMETRY_TERMS[k] for k in keys if k in GEOMETRY_TERMS)
    await send_long(cb.message, text)
    await cb.answer()

@dp.callback_query(F.data.startswith("phys:"))
async def show_physics(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    if topic == "mech":
        text = "🔬 <b>Механика</b>\n\n" + "\n\n".join(PHYSICS_MECH.values())
    elif topic == "heat":
        text = "🔬 <b>Тепловые явления</b>\n\n" + "\n\n".join(PHYSICS_HEAT.values())
    elif topic == "elec":
        text = "🔬 <b>Электричество</b>\n\n" + "\n\n".join(PHYSICS_ELEC.values())
    else:
        text = "🔬 <b>Оптика</b>\n\n" + "\n\n".join(PHYSICS_OPTICS.values())
    await send_long(cb.message, text)
    await cb.answer()

@dp.callback_query(F.data.startswith("chem:"))
async def show_chemistry(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    if topic == "basics":
        text = "🧪 <b>Основные понятия и законы</b>\n\n" + "\n\n".join(CHEMISTRY_BASICS.values())
    elif topic == "formulas":
        text = "🧪 <b>Расчётные формулы</b>\n\n" + "\n\n".join(CHEMISTRY_FORMULAS.values())
    else:
        text = "🧪 <b>Типы химических реакций</b>\n\n" + "\n\n".join(CHEMISTRY_REACTIONS.values())
    await send_long(cb.message, text)
    await cb.answer()

@dp.callback_query(F.data.startswith("hist:"))
async def show_history_terms(cb: CallbackQuery):
    if cb.data == "hist:terms":
        text = "🏛 <b>Исторические термины</b>\n\n" + "\n\n".join(HISTORY_TERMS.values())
        await send_long(cb.message, text)
    await cb.answer()

# --- ВЫВОД ДЛИННЫХ СООБЩЕНИЙ ---
async def send_long(message: Message, text: str):
    if len(text) > 4000:
        for i in range(0, len(text), 4000):
            await message.answer(text[i:i+4000], parse_mode="HTML")
    else:
        await message.answer(text, parse_mode="HTML")

# --- ИНТЕРАКТИВНЫЕ ЗАДАЧИ (ДА/НЕТ) ---
@dp.message(F.text.regexp(r'(?i).*гипотенуза.*'))
async def ask_pythagoras(msg: Message):
    # Ищем два числа в тексте (катеты)
    nums = re.findall(r'\d+', msg.text)
    if len(nums) >= 2:
        a, b = int(nums[0]), int(nums[1])
        await msg.answer(
            "📐 Для решения этой задачи нужна <b>Теорема Пифагора</b>.\n"
            "Вы проходили её?",
            parse_mode="HTML",
            reply_markup=ask_theorem_kb("pyth", f"{a}:{b}")
        )
    else:
        await msg.answer("Напиши задачу с двумя числами, например: <i>Найди гипотенузу, если катеты 3 и 4</i>", parse_mode="HTML")

@dp.message(F.text.regexp(r'(?i).*площадь круга.*'))
async def ask_circle(msg: Message):
    nums = re.findall(r'\d+', msg.text)
    if len(nums) >= 1:
        r = int(nums[0])
        await msg.answer(
            "⭕ Для решения нужна формула <b>Площади круга (S = πR²)</b>.\n"
            "Вы проходили её?",
            parse_mode="HTML",
            reply_markup=ask_theorem_kb("circle", str(r))
        )
    else:
        await msg.answer("Напиши задачу с числом, например: <i>Найди площадь круга, если радиус 5</i>", parse_mode="HTML")

@dp.message(F.text.regexp(r'(?i).*моль.*'))
async def ask_chem_mass(msg: Message):
    nums = re.findall(r'\d+', msg.text)
    if len(nums) >= 2:
        n, M = int(nums[0]), int(nums[1])
        await msg.answer(
            "🧪 Для решения нужна формула <b>Массы (m = n · M)</b>.\n"
            "Вы проходили её?",
            parse_mode="HTML",
            reply_markup=ask_theorem_kb("chem_mass", f"{n}:{M}")
        )
    else:
        await msg.answer("Напиши задачу с двумя числами, например: <i>Найди массу, если моль 2, а молярная масса 18</i>", parse_mode="HTML")

@dp.message(F.text.regexp(r'(?i).*виета.*'))
async def ask_vieta(msg: Message):
    # Ищем уравнение
    match = re.search(r'x\^2\s*([+-]\s*\d+)x\s*([+-]\s*\d+)', msg.text)
    if match:
        b = int(match.group(1).replace(" ", ""))
        c = int(match.group(2).replace(" ", ""))
        await msg.answer(
            "📐 Для решения можно использовать <b>Теорему Виета</b>.\n"
            "Вы проходили её?",
            parse_mode="HTML",
            reply_markup=ask_theorem_kb("vieta", f"{b}:{c}")
        )

# --- ОБРАБОТКА ОТВЕТОВ НА ЗАДАЧИ ---
@dp.callback_query(F.data.startswith("solve_yes:"))
async def solve_problem(cb: CallbackQuery):
    _, prefix, data = cb.data.split(":")
    
    if prefix == "pyth":
        a, b = map(int, data.split(":"))
        c = math.sqrt(a**2 + b**2)
        text = (
            f"✅ <b>Отлично! Решение по теореме Пифагора:</b>\n\n"
            f"Дано: катеты a = {a}, b = {b}\n"
            f"Формула: <b>c² = a² + b²</b>\n"
            f"c² = {a}² + {b}² = {a**2} + {b**2} = {a**2 + b**2}\n"
            f"c = √{a**2 + b**2} = <b>{c:g}</b>\n\n"
            f"🎯 Ответ: гипотенуза = <b>{c:g}</b>"
        )
    elif prefix == "circle":
        r = int(data)
        S = math.pi * r**2
        text = (
            f"✅ <b>Отлично! Решение:</b>\n\n"
            f"Дано: R = {r}\n"
            f"Формула: <b>S = πR²</b>\n"
            f"S = 3.14 · {r}² = 3.14 · {r**2} = <b>{S:.2f}</b>\n\n"
            f"🎯 Ответ: S ≈ <b>{S:.2f}</b>"
        )
    elif prefix == "chem_mass":
        n, M = map(int, data.split(":"))
        m = n * M
        text = (
            f"✅ <b>Отлично! Решение:</b>\n\n"
            f"Дано: n = {n} моль, M = {M} г/моль\n"
            f"Формула: <b>m = n · M</b>\n"
            f"m = {n} · {M} = <b>{m}</b> г.\n\n"
            f"🎯 Ответ: масса = <b>{m} г.</b>"
        )
    elif prefix == "vieta":
        b, c = map(int, data.split(":"))
        # x^2 + bx + c = 0
        # x1 + x2 = -b, x1*x2 = c
        text = (
            f"✅ <b>Отлично! Решение по теореме Виета:</b>\n\n"
            f"Уравнение: <b>x² {b:+}x {c:+} = 0</b>\n"
            f"Сумма корней: x₁ + x₂ = <b>{-b}</b>\n"
            f"Произведение: x₁ · x₂ = <b>{c}</b>\n\n"
            f"Подбираем числа...\n"
            f"🎯 Ответ: x₁ = <b>{-b if c==0 else ''}</b>, x₂ = <b>{c if b==0 else ''}</b> (проверь подбором)"
        )
    
    await cb.message.answer(text, parse_mode="HTML")
    await cb.answer()

@dp.callback_query(F.data.startswith("solve_no:"))
async def solve_no(cb: CallbackQuery):
    await cb.message.answer(
        "👌 Понятно! Тогда эту тему вы ещё не проходили. "
        "Не переживай, скоро пройдёте на уроках! "
        "А пока можешь спросить меня о чём-нибудь другом.",
        parse_mode="HTML"
    )
    await cb.answer()

# --- ПОИСК ПО ТЕКСТУ ---
@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(msg: Message, state: FSMContext):
    if msg.from_user.id in practice_data:
        await check_practice(msg)
        return
    
    text_lower = msg.text.strip().lower()
    
    if text_lower in MATH_TERMS:
        await msg.answer(f"📐 <b>Математика:</b>\n\n{MATH_TERMS[text_lower]}", parse_mode="HTML")
        return

    if text_lower in PHYSICS_TERMS:
        await msg.answer(f"🔬 <b>Физика:</b>\n\n{PHYSICS_TERMS[text_lower]}", parse_mode="HTML")
        return

    if text_lower in CHEMISTRY_TERMS:
        await msg.answer(f"🧪 <b>Химия:</b>\n\n{CHEMISTRY_TERMS[text_lower]}", parse_mode="HTML")
        return

    if text_lower in HISTORY_TERMS:
        await msg.answer(f"🏛 <b>История:</b>\n\n{HISTORY_TERMS[text_lower]}", parse_mode="HTML")
        return

    for keyword, year in HISTORY_KEYWORDS.items():
        if keyword in text_lower:
            await msg.answer(f"🏛 <b>{keyword.capitalize()}</b>\n\n📅 Год: <b>{year}</b>\n{HISTORY_DATES.get(year, '')}", parse_mode="HTML")
            return

    match = re.search(r'\b(\d{4})\b', msg.text)
    if match and match.group(1) in HISTORY_DATES:
        year = match.group(1)
        await msg.answer(f"🏛 <b>Событие {year} года:</b>\n\n{HISTORY_DATES[year]}", parse_mode="HTML")
        return

    await process_task(msg, state, msg.text)

async def process_task(msg: Message, state: FSMContext, text: str):
    user_grade = await get_grade(msg.from_user.id)
    if ";" in text:
        eqs = parse_system(text)
        if eqs is None:
            await msg.answer("🤔 Не понял систему. Формат:\n<code>x+y=5; x-y=1</code>", parse_mode="HTML")
            return
        user_tasks[msg.from_user.id] = text
        methods = ["system_subst", "system_add"]
        if user_grade >= 9: methods.append("system_graphic")
        methods = [m for m in methods if available_methods(m, user_grade)]
        await msg.answer(f"✅ Система уравнений:\n<code>{text}</code>\n\nВыбери способ 👇", parse_mode="HTML", reply_markup=methods_kb(methods, user_grade))
        return
    eq = parse_equation(text)
    if eq is None:
        await msg.answer("🤔 Не понял. Напиши уравнение, год, событие или термин.", parse_mode="HTML")
        return
    if is_fraction(eq):
        steps, answer = solve_fraction(eq)
        user_solutions[msg.from_user.id] = {"steps": steps, "index": 0, "answer": answer, "method": "fractions", "task": text}
        await msg.answer("✅ Уравнение с дробями. 📝 По шагам:")
        await send_step(msg, msg.from_user.id)
        return
    eq_type = detect_type(eq)
    if eq_type == "quadratic":
        user_tasks[msg.from_user.id] = text
        methods = ["quadratic_disc", "quadratic_vieta", "quadratic_factor"]
        if user_grade >= 9: methods.append("quadratic_square")
        methods = [m for m in methods if available_methods(m, user_grade)]
        await msg.answer(f"✅ Распознано: <code>{eq}</code>\nТема: <b>Квадратное уравнение</b>\n\nВыбери способ 👇", parse_mode="HTML", reply_markup=methods_kb(methods, user_grade))
    elif eq_type == "linear":
        steps, answer = solve_linear(eq)
        user_solutions[msg.from_user.id] = {"steps": steps, "index": 0, "answer": answer, "method": "linear", "task": text}
        await msg.answer("📝 Решение:")
        await send_step(msg, msg.from_user.id)
    else:
        await msg.answer("😕 Пока умею: математику, историю, физику и химию.")

@dp.callback_query(F.data.startswith("method:"))
async def choose_method(cb: CallbackQuery):
    method = cb.data.split(":")[1]
    task_text = user_tasks.get(cb.from_user.id)
    if not task_text:
        await cb.answer("Ошибка: пришли задачу заново", show_alert=True)
        return
    if ";" in task_text:
        steps, answer = solve_system(parse_system(task_text), method)
    else:
        steps, answer = dispatch_method(method, parse_equation(task_text))
    if steps is None:
        await cb.answer("Этот способ не применим", show_alert=True)
        return
    user_solutions[cb.from_user.id] = {"steps": steps, "index": 0, "answer": answer, "method": method, "task": task_text}
    await cb.message.answer("📝 Решение по шагам:")
    await send_step(cb.message, cb.from_user.id)
    await cb.answer()

def dispatch_method(method, eq):
    if method == "quadratic_disc": return solve_quadratic_discriminant(eq)
    if method == "quadratic_vieta": return solve_quadratic_vieta(eq)
    if method == "quadratic_factor": return solve_quadratic_factor(eq)
    if method == "quadratic_square": return solve_quadratic_square(eq)
    return None, None

async def send_step(target, user_id):
    data = user_solutions.get(user_id)
    if not data: return
    idx = data["index"]
    if idx < len(data["steps"]):
        title, body = data["steps"][idx]
        is_last = (idx == len(data["steps"]) - 1)
        body_str = f"\n\n<code>{body}</code>" if body else ""
        await target.answer(f"<b>{title}</b>{body_str}", parse_mode="HTML", reply_markup=step_kb(is_last))
    else:
        await finish_solution(target, user_id)

async def finish_solution(target, user_id):
    data = user_solutions.get(user_id)
    if not data: return
    await target.answer(f"🎯 <b>Ответ:</b> <code>{data['answer']}</code>", parse_mode="HTML")
    await save_history(user_id, data["task"], data["answer"], data["method"])
    user_solutions.pop(user_id, None)

@dp.callback_query(F.data == "step:next")
async def step_next(cb: CallbackQuery):
    data = user_solutions.get(cb.from_user.id)
    if not data: return await cb.answer("Сначала пришли задачу")
    data["index"] += 1
    if data["index"] < len(data["steps"]):
        await send_step(cb.message, cb.from_user.id)
    else:
        await finish_solution(cb.message, cb.from_user.id)
    await cb.answer()

@dp.callback_query(F.data.startswith("term:"))
async def show_term(cb: CallbackQuery):
    term = TERMS.get(cb.data.split(":")[1])
    if term: await cb.message.answer(f"<b>{term['title']}</b>\n\n{term['body']}", parse_mode="HTML")
    await cb.answer()

async def practice_start(msg: Message, state: FSMContext):
    await send_practice_task(msg, msg.from_user.id)
    await state.set_state(UserState.practice)

async def send_practice_task(target, user_id):
    task, ans = random.choice(PRACTICE_TASKS)
    practice_data[user_id] = {"task": task, "answer": ans}
    await target.answer(f"📝 <b>Реши сам:</b>\n<code>{task}</code>\n\nНапиши ответ (например: <code>3, 4</code>)", parse_mode="HTML", reply_markup=practice_kb())

@dp.callback_query(F.data == "practice:new")
async def practice_new(cb: CallbackQuery):
    await send_practice_task(cb.message, cb.from_user.id)
    await cb.answer()

@dp.callback_query(F.data == "practice:stop")
async def practice_stop(cb: CallbackQuery, state: FSMContext):
    practice_data.pop(cb.from_user.id, None)
    await state.set_state(UserState.waiting_task)
    await cb.message.answer("👌 Ок! Пришли новую задачу.", reply_markup=main_menu_kb())
    await cb.answer()

async def check_practice(msg: Message):
    user_id = msg.from_user.id
    data = practice_data.get(user_id)
    if not data: return
    if check_answer(data["task"], msg.text):
        await msg.answer(f"✅ Верно! Ответ: <code>{data['answer']}</code>", parse_mode="HTML", reply_markup=practice_kb())
        practice_data.pop(user_id, None)
    else:
        await msg.answer("❌ Не совсем. Попробуй ещё раз.", reply_markup=practice_kb())

async def start_dummy_server():
    app = web.Application()
    app.router.add_get('/', lambda r: web.Response(text="Bot is alive!"))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    await init_db()
    print("🤖 Бот запущен")
    await asyncio.gather(
        start_dummy_server(),
        dp.start_polling(bot)
    )

if __name__ == "__main__":
    asyncio.run(main())
