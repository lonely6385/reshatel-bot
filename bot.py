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
from texts import WELCOME, HELP, TERMS, PRACTICE_TASKS, HISTORY_DATES, HISTORY_KEYWORDS
from keyboards import (
    class_kb, main_menu_kb, history_menu_kb, formulas_menu_kb, 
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

@dp.message(Command("history"))
async def history_cmd(msg: Message):
    rows = await get_history(msg.from_user.id, limit=10)
    if not rows:
        await msg.answer("📭 История пуста.")
        return
    text = "📜 <b>Твоя история решений</b>\n\n"
    for i, (task, answer, method, ts) in enumerate(rows, 1):
        try:
            dt = datetime.strptime(ts.split('.')[0], "%Y-%m-%d %H:%M:%S")
            date_str = dt.strftime("%d.%m.%Y в %H:%M")
        except Exception:
            date_str = "Дата неизвестна"
        text += f"🗓 <b>{date_str}</b>\n<code>{task}</code>\n→ {answer}\n\n"
    await msg.answer(text, parse_mode="HTML")

@dp.message(F.text.in_({"7 класс", "8 класс", "9 класс"}))
async def set_user_class(msg: Message, state: FSMContext):
    grade = int(msg.text[0])
    await set_grade(msg.from_user.id, grade)
    await msg.answer(
        f"✅ Класс: {msg.text}. Теперь выбери действие на панели ниже 👇", 
        parse_mode="HTML", 
        reply_markup=main_menu_kb()
    )
    await state.set_state(UserState.waiting_task)

# --- ГЛАВНОЕ МЕНЮ ---
@dp.message(F.text == "📚 Сборник дат")
async def show_history_menu(msg: Message):
    await msg.answer("Выбери раздел истории:", reply_markup=history_menu_kb())

@dp.message(F.text == "📐 Сборник формул")
async def show_formulas_menu(msg: Message):
    await msg.answer("Выбери раздел математики:", reply_markup=formulas_menu_kb())

@dp.message(F.text == "📝 Режим Практики")
async def start_practice(msg: Message, state: FSMContext):
    await practice_start(msg, state)

@dp.message(F.text == "🔄 Сменить класс")
async def change_class_btn(msg: Message, state: FSMContext):
    await msg.answer("Выбери класс:", reply_markup=class_kb())
    await state.set_state(UserState.waiting_task)

# --- СБОРНИК ДАТ (АВТОМАТИЧЕСКИЙ ВЫВОД ВСЕХ ДАТ) ---
@dp.callback_query(F.data.startswith("hist_cat:"))
async def show_history_category(cb: CallbackQuery):
    category = cb.data.split(":")[1]
    text = ""
    
    # Сортируем все годы из базы по возрастанию
    all_years = sorted([int(y) for y in HISTORY_DATES.keys()])
    
    if category == "ancient":
        text = "🏺 <b>Сборник дат: Древний мир</b>\n\n"
        # Берем всё до 476 года (включительно)
        years = [str(y) for y in all_years if y <= 476]
    elif category == "middle":
        text = "🏰 <b>Сборник дат: Средние века</b>\n\n"
        # Берем с 477 по 1499 год
        years = [str(y) for y in all_years if 477 <= y <= 1499]
    else:
        text = "👑 <b>Сборник дат: Новое время и Россия</b>\n\n"
        # Берем всё с 1500 года
        years = [str(y) for y in all_years if y >= 1500]
    
    if not years:
        text += "<i>В этой категории пока нет дат.</i>"
    else:
        for y in years:
            text += f"📅 <b>{y}</b> — {HISTORY_DATES[y]}\n"
    
    # Телеграм имеет лимит 4096 символов на сообщение, разбиваем, если длинно
    if len(text) > 4000:
        chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
        for chunk in chunks:
            await cb.message.answer(chunk, parse_mode="HTML")
    else:
        await cb.message.answer(text, parse_mode="HTML")
        
    await cb.answer()

# --- СБОРНИК ФОРМУЛ ---
@dp.callback_query(F.data.startswith("form:"))
async def show_formula(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    if topic == "quad":
        text = "📐 <b>Квадратные уравнения</b>\n\n<b>1. Дискриминант:</b>\n<code>D = b² - 4ac</code>\nЕсли D > 0, корни: <code>x = (-b ± √D) / 2a</code>\n\n<b>2. Теорема Виета:</b>\n<code>x₁ + x₂ = -b</code>\n<code>x₁ · x₂ = c</code> (если a=1)"
    elif topic == "short":
        text = "📐 <b>Формулы сокращенного умножения</b>\n\n<code>(a+b)² = a² + 2ab + b²</code>\n<code>(a-b)² = a² - 2ab + b²</code>\n<code>a² - b² = (a-b)(a+b)</code>"
    else:
        text = "📐 <b>Свойства степеней</b>\n\n<code>aᵐ · aⁿ = aᵐ⁺ⁿ</code>\n<code>aᵐ / aⁿ = aᵐ⁻ⁿ</code>\n<code>(aᵐ)ⁿ = aᵐⁿ</code>"
    
    await cb.message.answer(text, parse_mode="HTML")
    await cb.answer()

# --- ОБРАБОТКА ТЕКСТА (МАТЕМАТИКА И ПОИСК ДАТ) ---
@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(msg: Message, state: FSMContext):
    if msg.from_user.id in practice_data:
        await check_practice(msg)
        return
    
    text = msg.text.strip()
    text_lower = text.lower()
    
    # 1. Поиск по названию события
    for keyword, year in HISTORY_KEYWORDS.items():
        if keyword in text_lower:
            await msg.answer(
                f"🏛 <b>{keyword.capitalize()}</b>\n\n"
                f"📅 Год: <b>{year}</b>\n"
                f"{HISTORY_DATES.get(year, '')}",
                parse_mode="HTML"
            )
            return

    # 2. Поиск по 4 цифрам (год)
    match = re.search(r'\b(\d{4})\b', text)
    if match:
        year = match.group(1)
        if year in HISTORY_DATES:
            await msg.answer(f"🏛 <b>Событие {year} года:</b>\n\n{HISTORY_DATES[year]}", parse_mode="HTML")
            return

    # 3. Математика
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
        if user_grade >= 9:
            methods.append("system_graphic")
        methods = [m for m in methods if available_methods(m, user_grade)]
        await msg.answer(
            f"✅ Система уравнений:\n<code>{text}</code>\n\nВыбери способ 👇",
            parse_mode="HTML",
            reply_markup=methods_kb(methods, user_grade),
        )
        return

    eq = parse_equation(text)
    if eq is None:
        await msg.answer(
            "🤔 Не понял. Напиши уравнение (<code>x^2-5x+6=0</code>), год (<code>1709</code>) или событие (<code>Крещение Руси</code>).", 
            parse_mode="HTML"
        )
        return

    if is_fraction(eq):
        steps, answer = solve_fraction(eq)
        user_solutions[msg.from_user.id] = {
            "steps": steps, "index": 0, "answer": answer,
            "method": "fractions", "task": text,
        }
        await msg.answer("✅ Уравнение с дробями. 📝 По шагам:")
        await send_step(msg, msg.from_user.id)
        return

    eq_type = detect_type(eq)
    if eq_type == "quadratic":
        user_tasks[msg.from_user.id] = text
        methods = ["quadratic_disc", "quadratic_vieta", "quadratic_factor"]
        if user_grade >= 9:
            methods.append("quadratic_square")
        methods = [m for m in methods if available_methods(m, user_grade)]
        await msg.answer(
            f"✅ Распознано: <code>{eq}</code>\nТема: <b>Квадратное уравнение</b>\n\nВыбери способ 👇",
            parse_mode="HTML",
            reply_markup=methods_kb(methods, user_grade),
        )
    elif eq_type == "linear":
        steps, answer = solve_linear(eq)
        user_solutions[msg.from_user.id] = {
            "steps": steps, "index": 0, "answer": answer,
            "method": "linear", "task": text,
        }
        await msg.answer("📝 Решение:")
        await send_step(msg, msg.from_user.id)
    else:
        await msg.answer("😕 Пока умею: квадратные, линейные, дроби, системы и историю.")

@dp.callback_query(F.data.startswith("method:"))
async def choose_method(cb: CallbackQuery):
    method = cb.data.split(":")[1]
    user_id = cb.from_user.id
    
    task_text = user_tasks.get(user_id)
    if not task_text:
        await cb.answer("Ошибка: пришли задачу заново", show_alert=True)
        return

    if ";" in task_text:
        eqs = parse_system(task_text)
        steps, answer = solve_system(eqs, method)
    else:
        eq = parse_equation(task_text)
        steps, answer = dispatch_method(method, eq)

    if steps is None:
        await cb.answer("Этот способ не применим", show_alert=True)
        return

    user_solutions[user_id] = {
        "steps": steps, "index": 0, "answer": answer,
        "method": method, "task": task_text,
    }
    await cb.message.answer("📝 Решение по шагам:")
    await send_step(cb.message, user_id)
    await cb.answer()

def dispatch_method(method, eq):
    if method == "quadratic_disc":
        return solve_quadratic_discriminant(eq)
    if method == "quadratic_vieta":
        return solve_quadratic_vieta(eq)
    if method == "quadratic_factor":
        return solve_quadratic_factor(eq)
    if method == "quadratic_square":
        return solve_quadratic_square(eq)
    return None, None

async def send_step(target, user_id):
    data = user_solutions.get(user_id)
    if not data:
        return
    idx = data["index"]
    steps = data["steps"]
    if idx < len(steps):
        title, body = steps[idx]
        is_last = (idx == len(steps) - 1)
        body_str = f"\n\n<code>{body}</code>" if body else ""
        await target.answer(
            f"<b>{title}</b>{body_str}",
            parse_mode="HTML",
            reply_markup=step_kb(is_last),
        )
    else:
        await finish_solution(target, user_id)

async def finish_solution(target, user_id):
    data = user_solutions.get(user_id)
    if not data:
        return
    await target.answer(f"🎯 <b>Ответ:</b> <code>{data['answer']}</code>", parse_mode="HTML")
    await save_history(user_id, data["task"], data["answer"], data["method"])
    user_solutions.pop(user_id, None)

@dp.callback_query(F.data == "step:next")
async def step_next(cb: CallbackQuery):
    data = user_solutions.get(cb.from_user.id)
    if not data:
        await cb.answer("Сначала пришли задачу")
        return
    data["index"] += 1
    if data["index"] < len(data["steps"]):
        await send_step(cb.message, cb.from_user.id)
    else:
        await finish_solution(cb.message, cb.from_user.id)
    await cb.answer()

@dp.callback_query(F.data.startswith("term:"))
async def show_term(cb: CallbackQuery):
    key = cb.data.split(":")[1]
    term = TERMS.get(key)
    if not term:
        await cb.answer("Нет термина")
        return
    await cb.message.answer(f"<b>{term['title']}</b>\n\n{term['body']}", parse_mode="HTML")
    await cb.answer()

# --- ПРАКТИКА ---
async def practice_start(msg: Message, state: FSMContext):
    await send_practice_task(msg, msg.from_user.id)
    await state.set_state(UserState.practice)

async def send_practice_task(target, user_id):
    task, ans = random.choice(PRACTICE_TASKS)
    practice_data[user_id] = {"task": task, "answer": ans}
    await target.answer(
        f"📝 <b>Реши сам:</b>\n<code>{task}</code>\n\nНапиши ответ (например: <code>3, 4</code>)",
        parse_mode="HTML",
        reply_markup=practice_kb(),
    )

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
    if not data:
        return
    if check_answer(data["task"], msg.text):
        await msg.answer(f"✅ Верно! Ответ: <code>{data['answer']}</code>", parse_mode="HTML", reply_markup=practice_kb())
        practice_data.pop(user_id, None)
    else:
        await msg.answer("❌ Не совсем. Попробуй ещё раз.", reply_markup=practice_kb())

# --- ЗАГЛУШКА ДЛЯ RENDER ---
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
