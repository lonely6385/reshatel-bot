"""Теория и базовое решение задач на подобие треугольников (8 класс)."""
import re
from sympy import Eq, Symbol, sympify, solve, simplify

x = Symbol("x")

THEORY = {
    "по двум углам": (
        "1-й признак подобия (по двум углам)\n"
        "Если два угла одного треугольника соответственно равны двум углам другого, "
        "то треугольники подобны. Третий угол тоже равен, потому что сумма углов "
        "треугольника равна 180°."
    ),
    "по двум сторонам и углу": (
        "2-й признак подобия (по двум сторонам и углу между ними)\n"
        "Если две стороны одного треугольника пропорциональны двум сторонам другого, "
        "а углы между этими сторонами равны, то треугольники подобны."
    ),
    "по трем сторонам": (
        "3-й признак подобия (по трём сторонам)\n"
        "Если три стороны одного треугольника пропорциональны трём сторонам другого, "
        "то эти треугольники подобны."
    ),
    "подобие треугольников": (
        "Подобные треугольники имеют соответственно равные углы, а соответствующие "
        "стороны пропорциональны. Запись подобия важна: вершины и стороны нужно "
        "сопоставлять в одинаковом порядке."
    ),
}

def _number(value):
    value = value.strip().replace(",", ".").replace("·", "*")
    if not re.fullmatch(r"[0-9.]+", value):
        raise ValueError("Ожидается положительное число.")
    result = sympify(value)
    if result <= 0:
        raise ValueError("Длины должны быть положительными.")
    return result

def solve_proportion(text: str):
    """Решает пропорцию вида 4:6 = 2:x или 4/6=2/x."""
    cleaned = text.lower().replace("х", "x").replace("×", "*")
    patterns = [
        r"(?<![\w.])([0-9]+(?:[.,][0-9]+)?)\s*[:/]\s*([0-9]+(?:[.,][0-9]+)?)\s*=\s*([0-9]+(?:[.,][0-9]+)?)\s*[:/]\s*x",
        r"(?<![\w.])([0-9]+(?:[.,][0-9]+)?)\s*[:/]\s*([0-9]+(?:[.,][0-9]+)?)\s*=\s*([0-9]+(?:[.,][0-9]+)?)\s*[:/]\s*x",
    ]
    match = next((re.search(pattern, cleaned) for pattern in patterns if re.search(pattern, cleaned)), None)
    if not match:
        return None
    a, b, c = (_number(match.group(i)) for i in range(1, 4))
    # a/b = c/x => a*x = b*c
    answer = simplify(b*c/a)
    return (
        "📐 <b>Решение по подобию треугольников</b>\n"
        "Составим пропорцию соответствующих сторон:\n"
        f"<code>{a}/{b} = {c}/x</code>\n"
        "Перемножим крест-накрест:\n"
        f"<code>{a}·x = {b}·{c}</code>\n"
        f"<code>x = ({b}·{c})/{a} = {answer}</code>\n"
        f"✅ <b>Ответ: x = {answer}</b>\n\n"
        "Проверь, что стороны в пропорции соответствуют друг другу."
    )

def solve_geometry_text(text: str):
    low = text.lower().replace("ё", "е")
    for key, explanation in THEORY.items():
        if key in low or (key == "подобие треугольников" and "подоб" in low and not any(ch.isdigit() for ch in low)):
            return "📘 <b>Теория: подобие треугольников</b>\n\n" + explanation
    if "подоб" in low or re.search(r"\d\s*[:/]\s*\d\s*=", low):
        result = solve_proportion(text)
        if result:
            return result
    return None
