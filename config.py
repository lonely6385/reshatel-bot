import os

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = "reshatel.db"

TOPIC_MIN_GRADE = {
    "linear":           7,
    "quadratic_disc":   8,
    "quadratic_vieta":  8,
    "quadratic_factor": 8,
    "quadratic_square": 9,
    "system_subst":     8,
    "system_add":       8,
    "system_graphic":   9,
    "fractions":        8,
}

METHOD_NAMES = {
    "quadratic_disc":   "Через дискриминант",
    "quadratic_vieta":  "По теореме Виета",
    "quadratic_factor": "Разложение на множители",
    "quadratic_square": "Выделение полного квадрата",
    "system_subst":     "Метод подстановки",
    "system_add":       "Метод сложения",
    "system_graphic":   "Графический метод",
}

def mark_emoji(method: str, user_grade: int) -> str:
    need = TOPIC_MIN_GRADE.get(method, 8)
    if need <= user_grade:
        return "🟢"
    if need == user_grade + 1:
        return "🟡"
    return "🔴"

def available_methods(method: str, user_grade: int) -> bool:
    need = TOPIC_MIN_GRADE.get(method, 8)
    return need <= user_grade + 1

def grade_label(method: str) -> str:
    need = TOPIC_MIN_GRADE.get(method, 8)
    return f"{need} класс"
