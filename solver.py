from sympy import symbols, solve, Eq, sqrt, Rational, denom, together
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application,
)
import re

x, y = symbols("x y")
TRANSFORMS = standard_transformations + (implicit_multiplication_application,)

# --- ФУНКЦИЯ ДЛЯ КРАСИВЫХ ДРОБЕЙ ---
def format_sympy(val):
    s = str(val)
    replacements = {
        "1/2": "½", "-1/2": "-½",
        "1/3": "⅓", "-1/3": "-⅓",
        "2/3": "⅔", "-2/3": "-⅔",
        "1/4": "¼", "-1/4": "-¼",
        "3/4": "¾", "-3/4": "-¾",
        "1/5": "⅕", "2/5": "⅖", "3/5": "⅗", "4/5": "⅘",
        "1/8": "⅛", "3/8": "⅜", "5/8": "⅝", "7/8": "⅞",
    }
    if s in replacements:
        return replacements[s]
    return s

def parse_equation(text: str):
    text = text.replace("^", "**").replace(" ", "")
    if "=" in text:
        left, right = text.split("=", 1)
    else:
        left, right = text, "0"
    try:
        lhs = parse_expr(left, transformations=TRANSFORMS)
        rhs = parse_expr(right, transformations=TRANSFORMS)
        return Eq(lhs, rhs)
    except Exception:
        return None

def parse_system(text: str):
    parts = [p.strip() for p in text.split(";") if p.strip()]
    if len(parts) != 2:
        return None
    eqs = [parse_equation(p) for p in parts]
    if any(e is None for e in eqs):
        return None
    return eqs

def detect_type(eq) -> str:
    if eq is None:
        return "unknown"
    try:
        poly = eq.lhs - eq.rhs
        deg = poly.as_poly(x).degree()
        if deg == 2:
            return "quadratic"
        if deg == 1:
            return "linear"
        return "other"
    except Exception:
        return "unknown"

def is_fraction(eq) -> bool:
    if eq is None:
        return False
    try:
        expr = together(eq.lhs - eq.rhs)
        return x in denom(expr).free_symbols
    except Exception:
        return False

def get_coeffs(eq):
    poly = eq.lhs - eq.rhs
    p = poly.as_poly(x)
    a = int(p.coeff_monomial(x**2) or 0)
    b = int(p.coeff_monomial(x) or 0)
    c = int(p.coeff_monomial(1) or 0)
    return a, b, c

def solve_quadratic_discriminant(eq):
    a, b, c = get_coeffs(eq)
    D = b * b - 4 * a * c
    steps = [
        ("ШАГ 1 · Коэффициенты", f"a = {a},  b = {b},  c = {c}"),
        ("ШАГ 2 · Дискриминант",
         f"D = b² − 4ac\n"
         f"D = ({b})² − 4·{a}·{c}\n"
         f"D = {b*b} − {4*a*c}\n"
         f"D = {D}"),
    ]
    if D > 0:
        sq = sqrt(D)
        r1 = format_sympy((-b - sq) / (2 * a))
        r2 = format_sympy((-b + sq) / (2 * a))
        steps.append(("ШАГ 3 · Формула корней",
                      "D > 0 → два корня\nx₁,₂ = (−b ± √D) / 2a"))
        steps.append(("ШАГ 4 · Подстановка",
                      f"x₁ = ({-b} − √{D}) / {2*a} = {r1}\n"
                      f"x₂ = ({-b} + √{D}) / {2*a} = {r2}"))
        answer = f"x₁ = {r1},  x₂ = {r2}"
    elif D == 0:
        r = format_sympy(Rational(-b, 2 * a))
        steps.append(("ШАГ 3 · Один корень",
                      f"D = 0 → один корень\nx = −b / 2a = {r}"))
        answer = f"x = {r}"
    else:
        steps.append(("ШАГ 3 · Корней нет",
                      "D < 0 → в 8 классе корней нет"))
        answer = "Корней нет (D < 0)"
    return steps, answer

def solve_quadratic_vieta(eq):
    a, b, c = get_coeffs(eq)
    if a != 1:
        return None, None
    steps = [
        ("ШАГ 1 · Проверка", f"a = {a} = 1 → Виета применима"),
        ("ШАГ 2 · Сумма и произведение",
         f"x₁ + x₂ = −b = {-b}\n"
         f"x₁ · x₂ = c = {c}"),
    ]
    roots = solve(eq, x)
    if not roots:
        return None, None
    steps.append(("ШАГ 3 · Подбор корней",
                  f"Нужны два числа:\n"
                  f"• сумма = {-b}\n"
                  f"• произведение = {c}\n\n"
                  f"Это {roots[0]} и {roots[1] if len(roots) > 1 else roots[0]}"))
    if len(roots) >= 2:
        answer = f"x₁ = {format_sympy(roots[0])},  x₂ = {format_sympy(roots[1])}"
    else:
        answer = f"x = {format_sympy(roots[0])}"
    return steps, answer

def solve_quadratic_factor(eq):
    from sympy import factor
    a, b, c = get_coeffs(eq)
    if a != 1:
        return None, None
    poly = eq.lhs - eq.rhs
    factored = factor(poly)
    steps = [
        ("ШАГ 1 · Записываем уравнение", f"{poly} = 0"),
        ("ШАГ 2 · Раскладываем на множители", f"{factored} = 0"),
        ("ШАГ 3 · Каждый множитель = 0",
         "Произведение = 0, когда хотя бы один множитель = 0"),
    ]
    roots = solve(eq, x)
    answer = ",  ".join(f"x = {format_sympy(r)}" for r in roots) or "корней нет"
    return steps, answer

def solve_quadratic_square(eq):
    a, b, c = get_coeffs(eq)
    if a != 1:
        return None, None
    steps = [
        ("ШАГ 1 · Уравнение", f"x² + {b}x + {c} = 0"),
        ("ШАГ 2 · Выделяем квадрат",
         f"(x + {b//2})² − {b//2}² + {c} = 0"),
        ("ШАГ 3 · Переносим",
         f"(x + {b//2})² = {(b//2)**2 - c}"),
    ]
    roots = solve(eq, x)
    answer = ",  ".join(f"x = {format_sympy(r)}" for r in roots) or "корней нет"
    return steps, answer

def solve_linear(eq):
    steps = [
        ("ШАГ 1 · Уравнение", str(eq)),
        ("ШАГ 2 · Переносим всё с x влево", ""),
    ]
    sol = solve(eq, x)
    answer = f"x = {format_sympy(sol[0])}" if sol else "Решений нет"
    steps.append(("ШАГ 3 · Ответ", answer))
    return steps, answer

def solve_fraction(eq):
    steps = []
    expr = together(eq.lhs - eq.rhs)
    d = denom(expr)
    steps.append(("ШАГ 1 · ОДЗ",
                  f"Знаменатель ≠ 0:\n{d} ≠ 0"))
    steps.append(("ШАГ 2 · Умножаем на общий знаменатель",
                  f"{eq.lhs} = {eq.rhs}\n→ {expr} = 0"))
    roots = solve(eq, x)
    valid = []
    for r in roots:
        try:
            if d.subs(x, r) != 0:
                valid.append(r)
        except Exception:
            pass
    steps.append(("ШАГ 3 · Проверка ОДЗ",
                  "Подставляем корни в знаменатель:\n"
                  + "\n".join(f"x = {format_sympy(r)} → ✓" for r in valid)))
    answer = ",  ".join(f"x = {format_sympy(r)}" for r in valid) or "корней нет (ОДЗ)"
    return steps, answer

def solve_system_subst(eqs):
    eq1, eq2 = eqs
    try:
        sol = solve(eqs, [x, y], dict=True)
    except Exception:
        sol = []
    steps = [
        ("ШАГ 1 · Система", f"{eq1}\n{eq2}"),
        ("ШАГ 2 · Выражаем одну переменную",
         "Из первого уравнения выражаем x (или y)"),
        ("ШАГ 3 · Подставляем во второе",
         "Получаем уравнение с одной переменной"),
        ("ШАГ 4 · Находим вторую",
         "Подставляем найденное обратно"),
    ]
    if sol:
        answer = ",  ".join(f"{k} = {format_sympy(v)}" for k, v in sol[0].items())
    else:
        answer = "решений нет"
    return steps, answer

def solve_system_add(eqs):
    eq1, eq2 = eqs
    try:
        sol = solve(eqs, [x, y], dict=True)
    except Exception:
        sol = []
    steps = [
        ("ШАГ 1 · Система", f"{eq1}\n{eq2}"),
        ("ШАГ 2 · Умножаем так, чтобы коэффициенты совпали",
         "При одной переменной коэффициенты должны быть "
         "противоположными (a и −a)"),
        ("ШАГ 3 · Складываем уравнения",
         "Одна переменная исчезает → решаем линейное"),
        ("ШАГ 4 · Возвращаемся ко второй переменной", ""),
    ]
    if sol:
        answer = ",  ".join(f"{k} = {format_sympy(v)}" for k, v in sol[0].items())
    else:
        answer = "решений нет"
    return steps, answer

def solve_system(eqs, method: str):
    if method == "system_subst":
        return solve_system_subst(eqs)
    if method == "system_add":
        return solve_system_add(eqs)
    return None, None

def check_answer(task_text: str, user_answer: str) -> bool:
    eq = parse_equation(task_text)
    if eq is None:
        eqs = parse_system(task_text)
        if eqs:
            sol = solve(eqs, [x, y], dict=True)
            if not sol:
                return False
            correct = {str(k): str(v) for k, v in sol[0].items()}
            user = user_answer.lower().replace(" ", "")
            for var, val in correct.items():
                if f"{var}={val}" not in user and val not in user:
                    return False
            return True
        return False

    roots = solve(eq, x)
    if not roots:
        return False
    user = user_answer.lower().replace(" ", "").replace("х", "x")
    user_parts = re.split(r"[,;]", user)
    user_vals = set()
    for p in user_parts:
        p = p.replace("x=", "").strip()
        if p:
            try:
                user_vals.add(float(p))
            except ValueError:
                pass
    correct_vals = set()
    for r in roots:
        try:
            correct_vals.add(float(r))
        except (ValueError, TypeError):
            pass
    return user_vals == correct_vals
