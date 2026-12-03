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
from keyboards import class_kb, methods_kb, step_kb, practice_kb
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
        m_name = METHOD_NAMES.get(method, method)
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
    await msg.answer(f"✅ Класс: {msg.text}\n\nПришли задачу или год:", parse_mode="HTML")
    await state.set_state(UserState.waiting_task)

@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(msg: Message, state: FSMContext):
    if msg.from_user.id in practice_data:
        await check_practice(msg)
        return
    
    text = msg.text.strip()
    text_lower = text.lower()
    
    # 1. Поиск по 4 цифрам (год)
    match = re.search(r'\b(\d{4})\b', text)
    if match:
        year = match.group(1)
        if year in HISTORY_DATES:
            await msg.answer(f"🏛 <b>Событие {year} года:</b>\n\n{HISTORY_DATES[year]}", parse_mode="HTML")
            return

    # 2. Поиск по названию события (Крещение Руси и т.д.)
    for keyword, year in HISTORY_KEYWORDS.items():
        if keyword in text_lower:
            await msg.answer(
                f"🏛 <b>{keyword.capitalize()}</b>\n\n"
                f"📅 Год: <b>{year}</b>\n"
                f"{HISTORY_DATES.get(year, '')}",
                parse_mode="HTML"
            )
            return

    # 3. Если ничего не нашли — отправляем в математику
    await process_task(msg, state, msg.text)

# ... (дальше идет код process_task и остальные функции без изменений, как в прошлом сообщении)
