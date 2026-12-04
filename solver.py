""Разбор и решение школьных уравнений с помощью SymPy."""
import re
from sympy import (
    symbols, solve, Eq, sqrt, Rational, denom, together, factor,
    simplify, sympify, S,
)
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, implicit_multiplication_application, rationalize,
)

x, y = symbols("x y")
TRANSFORMS = standard_transformations + (implicit_multiplication_application, rationalize)
_ALLOWED_EQUATION = re.compile(r"^[0-9xyXY+\-*/().^=\s]+$")


def format_sympy(value):
    """Показывает дроби и корни в удобном школьном виде."""
    value = simplify(value)
    replacements = {
        "1/2": "½", "-1/2": "-½", "1/3": "⅓", "-1/3": "-⅓",
        "2/3": "⅔", "-2/3": "-⅔", "1/4": "¼", "-1/4": "-¼",
        "3/4": "¾", "-3/4": "-¾", "1/5": "⅕", "2/5": "⅖",
        "3/5": "⅗", "4/5": "⅘", "1/8": "⅛", "3/8": "⅜",
        "5/8": "⅝", "7/8": "⅞",
    }
    result = str(value)
    if result in replacements:
        return replacements[result]
    # SymPy печатает sqrt(2); для школьной записи используем √2.
    result = re.sub(r"sqrt\(([^()]+)\)", r"√(\1)", result)
    result = result.replace("*", "·")
    return result


def _parse_expression(source):
    source = source.replace("^", "**").replace(",", ".")
    if not source or not _ALLOWED_EQUATION.fullmatch(source):
        raise ValueError("Недопустимые символы")
    # Ограничиваем имена переменных только x и y.
    return parse_expr(
        source,
        transformations=TRANSFORMS,
        local_dict={"x": x, "y": y, "X": x, "Y": y},
        evaluate=True,
    )


def parse_equation(text: str):
    """Разбирает уравнение; выражение без '=' считается равным нулю."""
    if not isinstance(text, str):
        return None
    text = text.strip()
    if text.count("=") > 1:
        return None
    try:
        if "=" in text:
            left, right = text.split("=", 1)
        else:
            left, right = text, "0"
        return Eq(_parse_expression(left), _parse_expression(right))
    except Exception:
        return None


def parse_system(text: str):
    parts = [part.strip() for part in text.split(";") if part.strip()]
    if len(parts) != 2:
        return None
    equations = [parse_equation(part) for part in parts]
    return None if any(eq is None for eq in equations) else equations


def detect_type(eq) -> str:
    if eq is None:
        return "unknown"
    try:
        poly = (eq.lhs - eq.rhs).as_poly(x)
        if poly is None:
            return "other"
        degree = poly.degree()
        if degree == 2:
            return "quadratic"
        if degree == 1:
            return "linear"
        return "other"
    except Exception:
        return "unknown"


def is_fraction(eq) -> bool:
    if eq is None:
        return False
    try:
        expression = together(eq.lhs - eq.rhs)
        return denom(expression) != 1 and x in denom(expression).free_symbols
    except Exception:
        return False


def get_coeffs(eq):
    """Коэффициенты квадратного многочлена без потери дробной части."""
    poly = (eq.lhs - eq.rhs).as_poly(x)
    if poly is None or poly.degree() != 2:
        raise ValueError("Ожидалось квадратное уравнение")
    return tuple(simplify(poly.coeff_monomial(term)) for term in (x**2, x, 1))


def solve_quadratic_discriminant(eq):
    a, b, c = get_coeffs(eq)
    D = simplify(b**2 - 4*a*c)
    steps = [
        ("ШАГ 1 · Коэффициенты", f"a = {a},  b = {b},  c = {c}"),
        ("ШАГ 2 · Дискриминант", f"D = b² − 4ac\nD = ({b})² − 4·{a}·{c}\nD = {D}"),
    ]
    if D.is_positive:
        root_d = sqrt(D)
        r1 = simplify((-b - root_d) / (2*a))
        r2 = simplify((-b + root_d) / (2*a))
        steps.extend([
            ("ШАГ 3 · Формула корней", "D > 0 → два действительных корня\nx₁,₂ = (−b ± √D) / 2a"),
            ("ШАГ 4 · Подстановка", f"x₁ = {format_sympy(r1)}\nx₂ = {format_sympy(r2)}"),
        ])
        answer = f"x₁ = {format_sympy(r1)},  x₂ = {format_sympy(r2)}"
    elif D.is_zero:
        root = simplify(-b / (2*a))
        steps.append(("ШАГ 3 · Один корень", f"D = 0 → x = −b / 2a = {format_sympy(root)}"))
        answer = f"x = {format_sympy(root)}"
    elif D.is_negative:
        steps.append(("ШАГ 3 · Действительных корней нет", "D < 0 → действительных корней нет."))
        answer = "Действительных корней нет (D < 0)"
    else:
        return None, None
    return steps, answer


def solve_quadratic_vieta(eq):
    a, b, c = get_coeffs(eq)
    if simplify(a - 1) != 0:
        return None, None
    roots = solve(eq, x)
    if not roots:
        return None, None
    steps = [
        ("ШАГ 1 · Проверка", "a = 1 → можно применить теорему Виета"),
        ("ШАГ 2 · Сумма и произведение", f"x₁ + x₂ = {-b}\nx₁ · x₂ = {c}"),
        ("ШАГ 3 · Подбор корней", "Подбираем два числа с указанной суммой и произведением.\n" + "; ".join(format_sympy(r) for r in roots)),
    ]
    answer = ",  ".join(f"x{idx+1} = {format_sympy(root)}" for idx, root in enumerate(roots))
    return steps, answer


def solve_quadratic_factor(eq):
    a, _, _ = get_coeffs(eq)
    if simplify(a - 1) != 0:
        return None, None
    polynomial = simplify(eq.lhs - eq.rhs)
    factored = factor(polynomial)
    roots = solve(eq, x)
    steps = [
        ("ШАГ 1 · Записываем уравнение", f"{polynomial} = 0"),
        ("ШАГ 2 · Раскладываем на множители", f"{factored} = 0"),
        ("ШАГ 3 · Приравниваем множители к нулю", "Произведение равно нулю, если хотя бы один множитель равен нулю."),
    ]
    answer = ",  ".join(f"x = {format_sympy(root)}" for root in roots) or "Действительных корней нет"
    return steps, answer


def solve_quadratic_square(eq):
    a, b, c = get_coeffs(eq)
    if simplify(a - 1) != 0:
        return None, None
    half_b = simplify(b / 2)
    right = simplify(half_b**2 - c)
    roots = solve(eq, x)
    steps = [
        ("ШАГ 1 · Уравнение", f"x² + ({b})x + ({c}) = 0"),
        ("ШАГ 2 · Выделяем полный квадрат", f"(x + ({format_sympy(half_b)}))² − ({format_sympy(half_b)})² + ({c}) = 0"),
        ("ШАГ 3 · Переносим", f"(x + ({format_sympy(half_b)}))² = {format_sympy(right)}"),
    ]
    answer = ",  ".join(f"x = {format_sympy(root)}" for root in roots) or "Действительных корней нет"
    return steps, answer


def solve_linear(eq):
    expression = simplify(eq.lhs - eq.rhs)
    coefficient = simplify(expression.coeff(x))
    constant = simplify(expression.subs(x, 0))
    if coefficient == 0:
        answer = "Бесконечно много решений" if constant == 0 else "Решений нет"
        return [("ШАГ 1 · Упрощаем", str(expression)), ("ШАГ 2 · Ответ", answer)], answer
    root = simplify(-constant / coefficient)
    steps = [
        ("ШАГ 1 · Уравнение", f"{eq.lhs} = {eq.rhs}"),
        ("ШАГ 2 · Переносим и приводим подобные", f"{coefficient}x = {-constant}"),
        ("ШАГ 3 · Делим на коэффициент при x", f"x = {format_sympy(root)}"),
    ]
    return steps, f"x = {format_sympy(root)}"


def solve_fraction(eq):
    expression = together(eq.lhs - eq.rhs)
    denominator = denom(expression)
    numerator = expression.as_numer_denom()[0]
    steps = [("ШАГ 1 · ОДЗ", f"Знаменатель не должен равняться нулю: {denominator} ≠ 0")]
    roots = solve(numerator, x)
    valid = []
    for root in roots:
        try:
            if simplify(denominator.subs(x, root)) != 0 and root.is_real is not False:
                valid.append(root)
        except Exception:
            continue
    steps.append(("ШАГ 2 · Убираем знаменатель", f"Решаем уравнение {numerator} = 0"))
    checks = "\n".join(f"x = {format_sympy(root)} — подходит" for root in valid) or "Подходящих корней нет."
    steps.append(("ШАГ 3 · Проверяем ОДЗ", checks))
    answer = ",  ".join(f"x = {format_sympy(root)}" for root in valid) or "Корней нет с учётом ОДЗ"
    return steps, answer


def _solve_system(equations):
    try:
        return solve(equations, [x, y], dict=True)
    except Exception:
        return []


def solve_system_subst(eqs):
    solutions = _solve_system(eqs)
    steps = [
        ("ШАГ 1 · Система", f"{eqs[0]}\n{eqs[1]}"),
        ("ШАГ 2 · Выражаем переменную", "Выразим одну переменную из первого уравнения и подставим её во второе."),
        ("ШАГ 3 · Находим первую переменную", "Решаем полученное уравнение."),
        ("ШАГ 4 · Находим вторую переменную", "Подставляем найденное значение обратно в одно из уравнений."),
    ]
    answer = _format_system_solutions(solutions)
    return steps, answer


def solve_system_add(eqs):
    solutions = _solve_system(eqs)
    steps = [
        ("ШАГ 1 · Система", f"{eqs[0]}\n{eqs[1]}"),
        ("ШАГ 2 · Подготавливаем уравнения", "Умножаем уравнения при необходимости, чтобы коэффициенты одной переменной стали противоположными."),
        ("ШАГ 3 · Складываем уравнения", "Складываем левые и правые части: одна переменная исключается."),
        ("ШАГ 4 · Находим вторую переменную", "Подставляем найденное значение в исходное уравнение."),
    ]
    return steps, _format_system_solutions(solutions)


def _format_system_solutions(solutions):
    if not solutions:
        return "Решений нет или система имеет особый вид."
    return ";  ".join(
        ", ".join(f"{name} = {format_sympy(value)}" for name, value in solution.items())
        for solution in solutions
    )


def solve_system(eqs, method: str):
    if method == "system_subst":
        return solve_system_subst(eqs)
    if method == "system_add":
        return solve_system_add(eqs)
    return None, None


def _parse_user_number(value):
    value = value.strip().replace("х", "x").replace("Х", "x").replace(",", ".")
    value = re.sub(r"^x\d*=?", "", value)
    value = value.replace("√", "sqrt")
    if not value:
        raise ValueError("Пустое значение")
    if not re.fullmatch(r"[0-9xXyY+\-*/().\s]+", value):
        raise ValueError("Недопустимый ответ")
    return simplify(sympify(value, locals={"x": x, "y": y}))


def check_answer(task_text: str, user_answer: str) -> bool:
    """Проверяет числовые корни и ответы для систем, не сравнивая строки буквально."""
    if not isinstance(user_answer, str) or not user_answer.strip():
        return False
    equations = parse_system(task_text) if ";" in task_text else None
    if equations:
        solutions = _solve_system(equations)
        if not solutions:
            return False
        user = user_answer.lower().replace(" ", "").replace("х", "x")
        for solution in solutions:
            try:
                matches = True
                for name, value in solution.items():
                    match = re.search(rf"{name}\s*=\s*([^,;]+)", user)
                    if not match or simplify(_parse_user_number(match.group(1)) - value) != 0:
                        matches = False
                        break
                if matches:
                    return True
            except Exception:
                continue
        return False

    equation = parse_equation(task_text)
    if equation is None:
        return False
    correct_roots = solve(equation, x)
    if not correct_roots:
        return False
    pieces = [piece for piece in re.split(r"[,;\s]+", user_answer.replace("х", "x")) if piece]
    try:
        user_roots = [_parse_user_number(piece) for piece in pieces]
    except Exception:
        # Поддержка записи вида «x1=3, x2=4».
        try:
            user_roots = [_parse_user_number(piece) for piece in re.findall(r"x\d*\s*=\s*([^,;]+)", user_answer.lower())]
        except Exception:
            return False
    if not user_roots:
        return False
    return len(user_roots) == len(correct_roots) and all(
        any(simplify(user_root - correct_root) == 0 for correct_root in correct_roots)
        for user_root in user_roots
    )
