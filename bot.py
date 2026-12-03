import asyncio
import random
import re
import os

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, available_methods
from database import init_db, get_grade, set_grade, save_history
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
    methods_kb, step_kb, practice_kb
)
from solver import (
    parse_equation, parse_system, detect_type, is_fraction,
    solve_quadratic_discriminant, solve_quadratic_vieta,
    solve_quadratic_factor, solve_quadratic_square,
    solve_linear, solve_fraction, solve_system, check_answer,
)

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения Render")

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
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


@dp.message(F.text.in_({"7 класс", "8 класс", "9 класс"}))
async def set_user_class(msg: Message, state: FSMContext):
    grade = int(msg.text[0])
    await set_grade(msg.from_user.id, grade)
    await msg.answer(
        f"✅ Класс: {msg.text}.\nТеперь выбери предмет или напиши задачу:",
        reply_markup=main_menu_kb()
    )
    await state.set_state(UserState.waiting_task)


# Главное меню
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
    await msg.answer(HELP)


# Сборники
@dp.callback_query(F.data.startswith("alg:"))
async def show_algebra(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    if topic == "short":
        keys = ["сокращенное умножение", "разность квадратов", "квадрат суммы",
                "квадрат разности", "сумма кубов", "разность кубов"]
        title = "📐 <b>Сокращённое умножение</b>"
    elif topic == "power":
        keys = ["степень", "корень"]
        title = "📐 <b>Степени и корни</b>"
    elif topic == "progress":
        keys = ["прогрессия", "геометрическая прогрессия"]
        title = "📈 <b>Прогрессии</b>"
    else:
        keys = ["дискриминант", "корни квадратного уравнения", "виета"]
        title = "📐 <b>Квадратные уравнения</b>"
    text = title + "\n\n" + "\n\n".join(ALGEBRA_TERMS[k] for k in keys if k in ALGEBRA_TERMS)
    await send_long(cb.message, text)
    await cb.answer()


@dp.callback_query(F.data.startswith("geo:"))
async def show_geometry(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    if topic == "triangle":
        keys = ["пифагор", "средняя линия", "сумма углов", "площадь треугольника",
                "синус", "косинус", "тангенс", "теорема косинусов", "теорема синусов"]
        title = "📐 <b>Треугольники</b>"
    elif topic == "quad":
        keys = ["площадь трапеции"]
        title = "📐 <b>Четырёхугольники</b>"
    elif topic == "circle":
        keys = ["площадь круга", "длина окружности", "вписанный угол", "касательная"]
        title = "⭕ <b>Окружность</b>"
    else:
        keys = ["площадь треугольника", "площадь трапеции", "площадь круга", "длина окружности"]
        title = "📐 <b>Площади фигур</b>"
    text = title + "\n\n" + "\n\n".join(GEOMETRY_TERMS[k] for k in keys if k in GEOMETRY_TERMS)
    await send_long(cb.message, text)
    await cb.answer()


@dp.callback_query(F.data.startswith("phys:"))
async def show_physics(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    data = {
        "mech": ("🔬 <b>Механика</b>", PHYSICS_MECH),
        "heat": ("🔬 <b>Тепловые явления</b>", PHYSICS_HEAT),
        "elec": ("🔬 <b>Электричество</b>", PHYSICS_ELEC),
        "optics": ("🔬 <b>Оптика</b>", PHYSICS_OPTICS),
    }
    title, terms = data.get(topic, data["optics"])
    await send_long(cb.message, title + "\n\n" + "\n\n".join(terms.values()))
    await cb.answer()


@dp.callback_query(F.data.startswith("chem:"))
async def show_chemistry(cb: CallbackQuery):
    topic = cb.data.split(":")[1]
    data = {
        "basics": ("🧪 <b>Основы химии</b>", CHEMISTRY_BASICS),
        "formulas": ("🧪 <b>Формулы</b>", CHEMISTRY_FORMULAS),
        "reactions": ("🧪 <b>Реакции</b>", CHEMISTRY_REACTIONS),
    }
    title, terms = data.get(topic, data["reactions"])
    await send_long(cb.message, title + "\n\n" + "\n\n".join(terms.values()))
    await cb.answer()


@dp.callback_query(F.data.startswith("hist:"))
async def show_history_terms(cb: CallbackQuery):
    if cb.data == "hist:terms":
        await send_long(
            cb.message,
            "🏛 <b>Термины</b>\n\n" + "\n\n".join(HISTORY_TERMS.values())
        )
    await cb.answer()


async def send_long(message: Message, text: str):
    # Не разрезаем сообщение посреди HTML-тега; для больших текстов отправляем абзацами.
    if len(text) <= 4000:
        await message.answer(text)
        return
    chunks = []
    current = ""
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


# Умный парсер задач и поиск
@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(msg: Message, state: FSMContext):
    if msg.from_user.id in practice_data:
        await check_practice(msg)
        return

    text_lower = msg.text.lower()
    nums = [
        float(value.replace(",", "."))
        for value in re.findall(r"-?\d+(?:[.,]\d+)?", text_lower)
    ]

    if "скорость" in text_lower and len(nums) >= 2:
        distance, time_value = nums[0], nums[1]
        if time_value != 0:
            speed = distance / time_value
            await msg.answer(
                f"🔬 <b>Задача на скорость:</b>\nДано: S = {distance}, t = {time_value}\n"
                f"<b>v = S / t = {distance} / {time_value} = {speed:g}</b> м/с"
            )
            return

    if "плотность" in text_lower and len(nums) >= 2:
        mass, volume = nums[0], nums[1]
        if volume != 0:
            density = mass / volume
            await msg.answer(
                f"🔬 <b>Задача на плотность:</b>\nДано: m = {mass}, V = {volume}\n"
                f"<b>ρ = m / V = {mass} / {volume} = {density:g}</b>"
            )
            return

    if ("моль" in text_lower or "молярная" in text_lower) and len(nums) >= 2:
        amount, molar_mass = nums[0], nums[1]
        mass = amount * molar_mass
        await msg.answer(
            f"🧪 <b>Задача на массу:</b>\nДано: n = {amount} моль, M = {molar_mass} г/моль\n"
            f"<b>m = n · M = {amount} · {molar_mass} = {mass} г.</b>"
        )
        return

    if "прямоугольник" in text_lower and len(nums) >= 2:
        a, b = nums[0], nums[1]
        area = a * b
        await msg.answer(
            f"📐 <b>Площадь прямоугольника:</b>\nДано: a = {a}, b = {b}\n"
            f"<b>S = a · b = {a} · {b} = {area:g}</b>"
        )
        return

    if "треугольник" in text_lower and len(nums) >= 2:
        base, height = nums[0], nums[1]
        area = 0.5 * base * height
        await msg.answer(
            f"📐 <b>Площадь треугольника:</b>\nДано: основание = {base}, высота = {height}\n"
            f"<b>S = ½ · a · h = {area:g}</b>"
        )
        return

    if text_lower in MATH_TERMS:
        await msg.answer(f"📐 <b>Математика:</b>\n\n{MATH_TERMS[text_lower]}")
        return
    if text_lower in PHYSICS_TERMS:
        await msg.answer(f"🔬 <b>Физика:</b>\n\n{PHYSICS_TERMS[text_lower]}")
        return
    if text_lower in CHEMISTRY_TERMS:
        await msg.answer(f"🧪 <b>Химия:</b>\n\n{CHEMISTRY_TERMS[text_lower]}")
        return
    if text_lower in HISTORY_TERMS:
        await msg.answer(f"🏛 <b>История:</b>\n\n{HISTORY_TERMS[text_lower]}")
        return

    for keyword, year in HISTORY_KEYWORDS.items():
        if keyword in text_lower:
            await msg.answer(
                f"🏛 <b>{keyword.capitalize()}</b>\n\n📅 Год: <b>{year}</b>\n"
                f"{HISTORY_DATES.get(year, '')}"
            )
            return

    year_match = re.search(r"\b(\d{3,4})\b", msg.text)
    if year_match and year_match.group(1) in HISTORY_DATES:
        year = year_match.group(1)
        await msg.answer(f"🏛 <b>Событие {year} года:</b>\n\n{HISTORY_DATES[year]}")
        return

    await process_task(msg, state, msg.text)


async def process_task(msg: Message, state: FSMContext, text: str):
    user_grade = await get_grade(msg.from_user.id)

    if ";" in text:
        equations = parse_system(text)
        if equations is None:
            await msg.answer("🤔 Не понял систему.")
            return
        user_tasks[msg.from_user.id] = text
        methods = ["system_subst", "system_add"]
        if user_grade >= 9:
            methods.append("system_graphic")
        methods = [method for method in methods if available_methods(method, user_grade)]
        await msg.answer(
            f"✅ Система:\n<code>{text}</code>",
            reply_markup=methods_kb(methods, user_grade)
        )
        return

    equation = parse_equation(text)
    if equation is None:
        await msg.answer(
            "🤔 Не понял. Напиши уравнение, год, событие или задачу с числами "
            "(например: <i>скорость 100 и 10</i>)."
        )
        return

    if is_fraction(equation):
        steps, answer = solve_fraction(equation)
        user_solutions[msg.from_user.id] = {
            "steps": steps, "index": 0, "answer": answer,
            "method": "fractions", "task": text
        }
        await msg.answer("✅ Уравнение с дробями. 📝 По шагам:")
        await send_step(msg, msg.from_user.id)
        return

    equation_type = detect_type(equation)
    if equation_type == "quadratic":
        user_tasks[msg.from_user.id] = text
        methods = ["quadratic_disc", "quadratic_vieta", "quadratic_factor"]
        if user_grade >= 9:
            methods.append("quadratic_square")
        methods = [method for method in methods if available_methods(method, user_grade)]
        await msg.answer(
            f"✅ Распознано: <code>{equation}</code>\n\nВыбери способ 👇",
            reply_markup=methods_kb(methods, user_grade)
        )
    elif equation_type == "linear":
        steps, answer = solve_linear(equation)
        user_solutions[msg.from_user.id] = {
            "steps": steps, "index": 0, "answer": answer,
            "method": "linear", "task": text
        }
        await msg.answer("📝 Решение:")
        await send_step(msg, msg.from_user.id)
    else:
        await msg.answer("😕 Пока умею: математику, историю, физику и химию.")


@dp.callback_query(F.data.startswith("method:"))
async def choose_method(cb: CallbackQuery):
    method = cb.data.split(":")[1]
    task_text = user_tasks.get(cb.from_user.id)
    if not task_text:
        await cb.answer("Ошибка: сначала отправь задачу", show_alert=True)
        return

    if ";" in task_text:
        equations = parse_system(task_text)
        if equations is None:
            await cb.answer("Не удалось распознать систему", show_alert=True)
            return
        steps, answer = solve_system(equations, method)
    else:
        steps, answer = dispatch_method(method, parse_equation(task_text))

    if steps is None:
        await cb.answer("Этот способ пока неприменим", show_alert=True)
        return

    user_solutions[cb.from_user.id] = {
        "steps": steps, "index": 0, "answer": answer,
        "method": method, "task": task_text
    }
    await cb.message.answer("📝 Решение:")
    await send_step(cb.message, cb.from_user.id)
    await cb.answer()


def dispatch_method(method, equation):
    if method == "quadratic_disc":
        return solve_quadratic_discriminant(equation)
    if method == "quadratic_vieta":
        return solve_quadratic_vieta(equation)
    if method == "quadratic_factor":
        return solve_quadratic_factor(equation)
    if method == "quadratic_square":
        return solve_quadratic_square(equation)
    return None, None


async def send_step(target, user_id):
    data = user_solutions.get(user_id)
    if not data:
        return
    index = data["index"]
    if index < len(data["steps"]):
        title, body = data["steps"][index]
        is_last = index == len(data["steps"]) - 1
        body_text = f"\n\n<code>{body}</code>" if body else ""
        await target.answer(
            f"<b>{title}</b>{body_text}",
            reply_markup=step_kb(is_last)
        )
    else:
        await finish_solution(target, user_id)


async def finish_solution(target, user_id):
    data = user_solutions.get(user_id)
    if not data:
        return
    await target.answer(f"🎯 <b>Ответ:</b> <code>{data['answer']}</code>")
    await save_history(user_id, data["task"], data["answer"], data["method"])
    user_solutions.pop(user_id, None)


@dp.callback_query(F.data == "step:next")
async def step_next(cb: CallbackQuery):
    data = user_solutions.get(cb.from_user.id)
    if not data:
        await cb.answer("Сначала отправь задачу")
        return
    data["index"] += 1
    if data["index"] < len(data["steps"]):
        await send_step(cb.message, cb.from_user.id)
    else:
        await finish_solution(cb.message, cb.from_user.id)
    await cb.answer()


@dp.callback_query(F.data.startswith("term:"))
async def show_term(cb: CallbackQuery):
    term = TERMS.get(cb.data.split(":")[1])
    if term:
        await cb.message.answer(f"<b>{term['title']}</b>\n\n{term['body']}")
    await cb.answer()


async def practice_start(msg: Message, state: FSMContext):
    await send_practice_task(msg, msg.from_user.id)
    await state.set_state(UserState.practice)


async def send_practice_task(target, user_id):
    task, answer = random.choice(PRACTICE_TASKS)
    practice_data[user_id] = {"task": task, "answer": answer}
    await target.answer(
        f"📝 <b>Реши сам:</b>\n"
        f"<code>{task}</code>\n\n"
        f"Напиши ответ:",
        reply_markup=practice_kb()
    )


@dp.callback_query(F.data == "practice:new")
async def practice_new(cb: CallbackQuery):
    await send_practice_task(cb.message, cb.from_user.id)
    await cb.answer()


@dp.callback_query(F.data == "practice:stop")
async def practice_stop(cb: CallbackQuery, state: FSMContext):
    practice_data.pop(cb.from_user.id, None)
    await state.set_state(UserState.waiting_task)
    await cb.message.answer("👌 Ок!", reply_markup=main_menu_kb())
    await cb.answer()


async def check_practice(msg: Message):
    user_id = msg.from_user.id
    data = practice_data.get(user_id)
    if not data:
        return
    if check_answer(data["task"], msg.text):
        await msg.answer("✅ Верно!", reply_markup=practice_kb())
        practice_data.pop(user_id, None)
    else:
        await msg.answer("❌ Не совсем. Попробуй ещё раз.", reply_markup=practice_kb())


async def start_dummy_server():
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="Bot is alive!"))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    await init_db()
    print("🤖 Бот запущен")
    await asyncio.gather(start_dummy_server(), dp.start_polling(bot))


if __name__ == "__main__":
    asyncio.run(main())
