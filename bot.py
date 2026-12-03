import asyncio
import random
import re
import os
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
    PHYSICS_MECH, PHYSICS_HEAT, PHYSICS_ELEC, PHYSICS_OPTICS,
    MATH_ALGEBRA, MATH_GEOMETRY, PHYSICS_TERMS, MATH_TERMS
)
from keyboards import (
    class_kb, main_menu_kb, history_menu_kb, math_menu_kb, physics_menu_kb,
    methods_kb, step_kb, practice_kb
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

@dp.message(Command("class"))
async def change_class(msg: Message, state: FSMContext):
    await msg.answer("Выбери класс:", reply_markup=class_kb())
    await state.set_state(UserState.waiting_task)

@dp.message(F.text.in_({"7 класс", "8 класс", "9 класс"}))
async def set_user_class(msg: Message, state: FSMContext):
    grade = int(msg.text[0])
    await set_grade(msg.from_user.id, grade)
    await msg.answer(
        f"✅ Класс: {msg.text}.\nТеперь выбери предмет или просто напиши задачу/термин:", 
        reply_markup=main_menu_kb()
    )
    await state.set_state(UserState.waiting_task)

@dp.message(F.text == "📚 История")
async def show_history_menu(msg: Message):
    await msg.answer("Выбери раздел истории:", reply_markup=history_menu_kb())

@dp.message(F.text == "📐 Математика")
async def show_math_menu(msg: Message):
    await msg.answer("Выбери раздел математики:", reply_markup=math_menu_kb())

@dp.message(F.text == "🔬 Физика")
async def show_physics_menu(msg: Message):
    await msg.answer("Выбери раздел физики:", reply_markup=physics_menu_kb())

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

# --- СБОРНИК ИСТОРИИ ---
@dp.callback_query(F.data.startswith("hist_cat:"))
async def show_history_category(cb: CallbackQuery):
    category = cb.data.split(":")[1]
    text = ""
    all_years = sorted([int(y) for y in HISTORY_DATES.keys()])
    
    if category == "ancient":
        text = "🏺 <b>История: Древний мир</b>\n\n"
        years = [str(y) for y in all_years if y <= 476]
    elif category == "middle":
        text = "🏰 <b>История: Средние века</b>\n\n"
        years = [str(y) for y in all_years if 477 <= y <= 1499]
    elif category == "modern":
        text = "👑 <b>История: Россия и Мир (XVI-XIX)</b>\n\n"
        years = [str(y) for y in all_years if 1500 <= y <= 1899]
    else:
        text = "🚀 <b>История: XX - XXI век</b>\n\n"
        years = [str(y) for y in all_years if y >= 1900]
    
    for y in years:
        text += f"📅 <b>{y}</b> — {HISTORY_DATES[y]}\n"
    
    if len(text) > 4000:
        for i in range(0, len(text), 4000):
            await cb.message.answer(text[i:i+4000], parse_mode="HTML")
    else:
        await cb.message.answer(text, parse_mode="HTML")
    await cb.answer()

# --- СБОРНИКИ МАТЕМАТИКИ ---
@dp.callback_query(F.data.startswith("form:"))
async def show_formula(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    
    if topic == "algebra":
        text = "📖 <b>Сборник формул Алгебры</b>\n\n"
        for term, desc in MATH_ALGEBRA.items():
            text += f"{desc}\n\n"
    elif topic == "geometry":
        text = "📐 <b>Сборник теорем Геометрии</b>\n\n"
        for term, desc in MATH_GEOMETRY.items():
            text += f"{desc}\n\n"
    else:
        return
        
    if len(text) > 4000:
        for i in range(0, len(text), 4000):
            await cb.message.answer(text[i:i+4000], parse_mode="HTML")
    else:
        await cb.message.answer(text, parse_mode="HTML")
    await cb.answer()

# --- СБОРНИКИ ФИЗИКИ ---
@dp.callback_query(F.data.startswith("phys:"))
async def show_physics(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    
    if topic == "mech":
        text = "🔬 <b>Физика: Сборник формул Механики</b>\n\n"
        for term, desc in PHYSICS_MECH.items():
            text += f"{desc}\n\n"
    elif topic == "heat":
        text = "🔬 <b>Физика: Тепловые явления</b>\n\n"
        for term, desc in PHYSICS_HEAT.items():
            text += f"{desc}\n\n"
    elif topic == "elec":
        text = "🔬 <b>Физика: Электричество</b>\n\n"
        for term, desc in PHYSICS_ELEC.items():
            text += f"{desc}\n\n"
    else:
        text = "🔬 <b>Физика: Оптика</b>\n\n"
        for term, desc in PHYSICS_OPTICS.items():
            text += f"{desc}\n\n"
            
    if len(text) > 4000:
        for i in range(0, len(text), 4000):
            await cb.message.answer(text[i:i+4000], parse_mode="HTML")
    else:
        await cb.message.answer(text, parse_mode="HTML")
    await cb.answer()

# --- ОБРАБОТКА ТЕКСТА ---
@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(msg: Message, state: FSMContext):
    if msg.from_user.id in practice_data:
        await check_practice(msg)
        return
    
    text_lower = msg.text.strip().lower()
    
    # Поиск в математике
    if text_lower in MATH_TERMS:
        await msg.answer(f"📐 <b>Математика:</b>\n\n{MATH_TERMS[text_lower]}", parse_mode="HTML")
        return

    # Поиск в физике
    if text_lower in PHYSICS_TERMS:
        await msg.answer(f"🔬 <b>Физика:</b>\n\n{PHYSICS_TERMS[text_lower]}", parse_mode="HTML")
        return

    # Поиск в истории (события)
    for keyword, year in HISTORY_KEYWORDS.items():
        if keyword in text_lower:
            await msg.answer(f"🏛 <b>{keyword.capitalize()}</b>\n\n📅 Год: <b>{year}</b>\n{HISTORY_DATES.get(year, '')}", parse_mode="HTML")
            return

    # Поиск по 4 цифрам (год)
    match = re.search(r'\b(\d{4})\b', msg.text)
    if match and match.group(1) in HISTORY_DATES:
        year = match.group(1)
        await msg.answer(f"🏛 <b>Событие {year} года:</b>\n\n{HISTORY_DATES[year]}", parse_mode="HTML")
        return

    # Математика (решение)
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
        await msg.answer("😕 Пока умею: математику, историю и физику.")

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
