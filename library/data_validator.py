"""
data_validator.py — Модуль проверки валидности данных
Система управления библиотекой (Вариант №18)
СФУ ИКИТ, Практическая работа №3.2

Реализует три режима валидации:
    Режим 1 (ручной)       — validate_reader_manual, validate_book_manual, validate_rental_manual
    Режим 2 (авто)         — validate_reader_row_auto, validate_rental_row_auto, validate_json_structure_auto
    Режим 3 (полуавто)     — validate_and_fix_reader_row, validate_and_fix_date, validate_and_fix_price
"""

import re
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
# Класс результата валидации (единый для всех трёх режимов)
# ─────────────────────────────────────────────────────────────────────────────

class ValidationResult:
    """
    Единый объект результата для всех трёх режимов валидации.

    Атрибуты:
        errors   (list[str]) — критические ошибки → запрещают сохранение
        warnings (list[str]) — предупреждения     → допускают сохранение
        fixed    (list[str]) — что исправлено автоматически
    """
    def __init__(self):
        self.errors   = []
        self.warnings = []
        self.fixed    = []

    @property
    def ok(self) -> bool:
        """True если нет критических ошибок."""
        return len(self.errors) == 0

    def add_error(self, msg: str):
        """Добавить критическую ошибку."""
        self.errors.append(msg)

    def add_warning(self, msg: str):
        """Добавить предупреждение."""
        self.warnings.append(msg)

    def add_fix(self, msg: str):
        """Зафиксировать автоматическое исправление."""
        self.fixed.append(msg)

    def __repr__(self):
        return (f"ValidationResult(ok={self.ok}, "
                f"errors={self.errors}, "
                f"warnings={self.warnings}, "
                f"fixed={self.fixed})")


# ─────────────────────────────────────────────────────────────────────────────
# Вспомогательные функции
# ─────────────────────────────────────────────────────────────────────────────

VALID_CATEGORIES = {"обычный", "студент", "пенсионер", "ветеран"}
DATE_FORMATS = ["%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"]


def _is_valid_phone(phone: str) -> bool:
    """Проверка телефона: 7–11 цифр, любой формат разделителей."""
    digits = re.sub(r'\D', '', phone)
    return 7 <= len(digits) <= 11


def _normalize_phone(phone: str) -> str:
    """
    Приведение к единому формату 8XXXXXXXXXX.
    +7(912)345-67-89  →  89123456789
    """
    digits = re.sub(r'\D', '', phone)
    if len(digits) == 11 and digits[0] == '7':
        digits = '8' + digits[1:]
    return digits


def _normalize_name(name: str) -> str:
    """
    Приведение имён к формату Title Case.
    «СМИРНОВ» / «смирнов»  →  «Смирнов»
    """
    return name.strip().title()


def _normalize_date(date_str: str) -> str:
    """
    Распознавание форматов YYYY-MM-DD, DD/MM/YYYY → ДД.ММ.ГГГГ.
    Возвращает исходную строку, если формат не распознан.
    """
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str.strip(), fmt).strftime("%d.%m.%Y")
        except ValueError:
            continue
    return date_str.strip()


def _is_valid_date(date_str: str) -> bool:
    """Проверка корректности даты в трёх поддерживаемых форматах."""
    for fmt in DATE_FORMATS:
        try:
            datetime.strptime(date_str.strip(), fmt)
            return True
        except ValueError:
            continue
    return False


def _safe_float(value, default=0.0) -> float:
    """Безопасный разбор числа с плавающей точкой. default=0.0 при ошибке."""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def _only_letters(s: str) -> bool:
    """Проверка: строка содержит только буквы, пробелы и дефисы."""
    return bool(re.match(r'^[А-ЯЁа-яёA-Za-z\s\-]+$', s.strip()))


# ─────────────────────────────────────────────────────────────────────────────
# РЕЖИМ 1: Ручной ввод (GUI)
# ─────────────────────────────────────────────────────────────────────────────

def validate_reader_manual(last_name: str, first_name: str,
                           patronymic: str = "", phone: str = "",
                           category: str = "обычный") -> ValidationResult:
    """
    Режим 1. Валидация данных читателя при вводе через форму GUI.

    Правила:
        last_name  — обязательное, только буквы и дефис         → ОШИБКА
        first_name — обязательное, только буквы и дефис         → ОШИБКА
        patronymic — необязательное, только буквы               → ПРЕДУПРЕЖДЕНИЕ
        phone      — 7–11 цифр, любой разделитель               → ПРЕДУПРЕЖДЕНИЕ
        category   — одно из допустимых значений                 → ОШИБКА
    """
    r = ValidationResult()

    # Фамилия
    if not last_name.strip():
        r.add_error("Фамилия обязательна для заполнения")
    elif not _only_letters(last_name):
        r.add_error("Фамилия содержит недопустимые символы (допустимы буквы и дефис)")

    # Имя
    if not first_name.strip():
        r.add_error("Имя обязательно для заполнения")
    elif not _only_letters(first_name):
        r.add_error("Имя содержит недопустимые символы (допустимы буквы и дефис)")

    # Отчество (необязательное)
    if patronymic.strip() and not _only_letters(patronymic):
        r.add_warning("Отчество содержит нестандартные символы")

    # Телефон
    if phone.strip():
        if not _is_valid_phone(phone):
            r.add_warning(f"Нестандартный формат телефона: «{phone}»")
    else:
        r.add_warning("Телефон не указан")

    # Категория
    if category.lower() not in VALID_CATEGORIES:
        r.add_error(f"Недопустимая категория: «{category}». "
                    f"Допустимые: {', '.join(sorted(VALID_CATEGORIES))}")

    return r


def validate_book_manual(title: str, author: str = "",
                         deposit: str = "0", base_price: str = "0") -> ValidationResult:
    """
    Режим 1. Валидация данных книги при вводе через форму GUI.

    Правила:
        title      — обязательное, длина 2–300 символов          → ОШИБКА
        author     — рекомендуется заполнить                     → ПРЕДУПРЕЖДЕНИЕ
        deposit    — число ≥ 0                                   → ОШИБКА
        base_price — число > 0                                   → ОШИБКА
    """
    r = ValidationResult()

    # Название
    if not title.strip():
        r.add_error("Название книги обязательно для заполнения")
    elif len(title.strip()) < 2:
        r.add_error("Название слишком короткое (минимум 2 символа)")
    elif len(title.strip()) > 300:
        r.add_error("Название слишком длинное (максимум 300 символов)")

    # Автор
    if not author.strip():
        r.add_warning("Автор не указан")

    # Залог
    try:
        dep = float(deposit)
        if dep < 0:
            r.add_error("Залог не может быть отрицательным")
    except (ValueError, TypeError):
        r.add_error(f"Залог должен быть числом, получено: «{deposit}»")

    # Цена за день
    try:
        price = float(base_price)
        if price <= 0:
            r.add_error("Цена за день должна быть больше 0")
    except (ValueError, TypeError):
        r.add_error(f"Цена за день должна быть числом, получено: «{base_price}»")

    return r


def validate_rental_manual(reader_id, book_id,
                            issue_date: str, expected_return: str) -> ValidationResult:
    """
    Режим 1. Валидация данных выдачи книги при вводе через форму GUI.

    Правила:
        reader_id       — выбран (не None/0)                     → ОШИБКА
        book_id         — выбран (не None/0)                     → ОШИБКА
        issue_date      — формат дд.мм.гггг                      → ОШИБКА
        expected_return — формат дд.мм.гггг, не раньше выдачи   → ОШИБКА
    """
    r = ValidationResult()

    if not reader_id:
        r.add_error("Читатель не выбран")
    if not book_id:
        r.add_error("Книга не выбрана")

    # Дата выдачи
    d1 = None
    if not issue_date.strip():
        r.add_error("Дата выдачи не указана")
    elif not _is_valid_date(issue_date):
        r.add_error(f"Неверный формат даты выдачи: «{issue_date}» (ожидается дд.мм.гггг)")
    else:
        try:
            d1 = datetime.strptime(issue_date.strip(), "%d.%m.%Y")
        except ValueError:
            pass

    # Дата ожидаемого возврата
    if not expected_return.strip():
        r.add_error("Дата ожидаемого возврата не указана")
    elif not _is_valid_date(expected_return):
        r.add_error(f"Неверный формат даты возврата: «{expected_return}» (ожидается дд.мм.гггг)")
    else:
        if d1:
            try:
                d2 = datetime.strptime(expected_return.strip(), "%d.%m.%Y")
                if d2 < d1:
                    r.add_error("Дата возврата не может быть раньше даты выдачи")
            except ValueError:
                pass

    return r


# ─────────────────────────────────────────────────────────────────────────────
# РЕЖИМ 2: Автоматический ввод (импорт CSV / JSON)
# ─────────────────────────────────────────────────────────────────────────────

def validate_reader_row_auto(row: dict, row_num: int) -> ValidationResult:
    """
    Режим 2. Валидация строки CSV с данными читателя при импорте.

    Проверяет: id > 0, last_name/first_name не пусты,
               формат телефона, допустимость категории.
    """
    r = ValidationResult()
    prefix = f"Строка {row_num}"

    # ID
    try:
        rid = int(row.get("id", 0))
        if rid <= 0:
            r.add_error(f"{prefix}: id должен быть положительным числом, получено «{row.get('id')}»")
    except (ValueError, TypeError):
        r.add_error(f"{prefix}: id не является числом: «{row.get('id')}»")

    # Обязательные поля
    for field in ("last_name", "first_name"):
        if not str(row.get(field, "")).strip():
            r.add_error(f"{prefix}: поле «{field}» обязательно и не может быть пустым")

    # Телефон
    phone = str(row.get("phone", "")).strip()
    if phone and not _is_valid_phone(phone):
        r.add_warning(f"{prefix}: нестандартный формат телефона «{phone}»")

    # Категория
    cat = str(row.get("category", "обычный")).strip().lower()
    if cat not in VALID_CATEGORIES:
        r.add_error(f"{prefix}: недопустимая категория «{cat}»")

    return r


def validate_rental_row_auto(row: dict, row_num: int,
                              known_readers: set, known_books: set) -> ValidationResult:
    """
    Режим 2. Валидация строки CSV с данными аренды при импорте.

    Проверяет: reader_id ∈ БД, book_id ∈ БД,
               формат дат, fine ≥ 0.
    """
    r = ValidationResult()
    prefix = f"Строка {row_num}"

    # reader_id — ссылочная целостность
    try:
        rid = int(row.get("reader_id", 0))
        if rid not in known_readers:
            r.add_error(f"{prefix}: reader_id={rid} не найден в базе данных")
    except (ValueError, TypeError):
        r.add_error(f"{prefix}: reader_id не является числом: «{row.get('reader_id')}»")

    # book_id — ссылочная целостность
    try:
        bid = int(row.get("book_id", 0))
        if bid not in known_books:
            r.add_error(f"{prefix}: book_id={bid} не найден в базе данных")
    except (ValueError, TypeError):
        r.add_error(f"{prefix}: book_id не является числом: «{row.get('book_id')}»")

    # Дата выдачи
    issue = str(row.get("issue_date", "")).strip()
    if not issue:
        r.add_error(f"{prefix}: дата выдачи не указана")
    elif not _is_valid_date(issue):
        r.add_error(f"{prefix}: неверный формат даты выдачи «{issue}»")

    # Дата ожидаемого возврата
    exp = str(row.get("expected_return", "")).strip()
    if not exp:
        r.add_error(f"{prefix}: дата ожидаемого возврата не указана")
    elif not _is_valid_date(exp):
        r.add_error(f"{prefix}: неверный формат даты возврата «{exp}»")

    # Штраф
    try:
        fine = float(row.get("fine", 0))
        if fine < 0:
            r.add_warning(f"{prefix}: штраф отрицательный ({fine}), установлен 0")
    except (ValueError, TypeError):
        r.add_warning(f"{prefix}: штраф не является числом, установлен 0")

    return r


def validate_json_structure_auto(data: dict) -> ValidationResult:
    """
    Режим 2. Проверка структуры JSON-файла до загрузки данных.

    Проверяет: наличие ключей books, readers, rentals, next_ids;
               types: books/readers/rentals — dict, next_ids — dict.
    """
    r = ValidationResult()

    required_keys = {"books", "readers", "rentals", "next_ids"}
    for key in required_keys:
        if key not in data:
            r.add_error(f"Отсутствует обязательный ключ «{key}»")

    if r.ok:
        for key in ("books", "readers", "rentals"):
            if not isinstance(data[key], dict):
                r.add_error(f"«{key}» должен быть объектом (dict), "
                            f"получено: {type(data[key]).__name__}")

        if not isinstance(data.get("next_ids"), dict):
            r.add_error("«next_ids» должен быть объектом (dict)")
        else:
            for sub in ("book", "reader", "rental"):
                val = data["next_ids"].get(sub)
                if val is None:
                    r.add_warning(f"next_ids['{sub}'] отсутствует")
                else:
                    try:
                        if int(val) < 1:
                            r.add_error(f"next_ids['{sub}'] должен быть ≥ 1")
                    except (ValueError, TypeError):
                        r.add_error(f"next_ids['{sub}'] не является числом")

        # Проверяем наличие export_info (не критично)
        if "export_info" not in data:
            r.add_warning("Поле export_info отсутствует "
                          "(файл создан вне системы или старой версией)")

    return r


# ─────────────────────────────────────────────────────────────────────────────
# РЕЖИМ 3: Полуавтоматический ввод (нормализация)
# ─────────────────────────────────────────────────────────────────────────────

def validate_and_fix_reader_row(raw: dict, row_num: int):
    """
    Режим 3. Нормализация строки читателя из внешнего источника.

    Автоматически исправляет:
        last_name / first_name / patronymic → Title Case
        phone       → 8XXXXXXXXXX
        address     → «Не указан» если пустой
        category    → строчные буквы; «обычный» по умолчанию

    Возвращает (fixed_dict, ValidationResult).
    """
    r = ValidationResult()
    prefix = f"Строка {row_num}"
    fixed = dict(raw)

    # Нормализация имён
    for field in ("last_name", "first_name", "patronymic"):
        val = str(fixed.get(field, "")).strip()
        if not val:
            if field in ("last_name", "first_name"):
                r.add_error(f"{prefix}: поле «{field}» обязательно")
            continue
        normalized = _normalize_name(val)
        if normalized != val:
            r.add_fix(f"{prefix}: {field} «{val}» → «{normalized}»")
            fixed[field] = normalized

    # Телефон
    phone = str(fixed.get("phone", "")).strip()
    if phone:
        if _is_valid_phone(phone):
            normalized_phone = _normalize_phone(phone)
            if normalized_phone != phone:
                r.add_fix(f"{prefix}: phone «{phone}» → «{normalized_phone}»")
                fixed["phone"] = normalized_phone
        else:
            r.add_warning(f"{prefix}: нечитаемый формат телефона «{phone}» — сохранён как есть")
    else:
        r.add_warning(f"{prefix}: телефон не указан")

    # Адрес
    address = str(fixed.get("address", "")).strip()
    if not address:
        r.add_fix(f"{prefix}: address пустой → «Не указан»")
        fixed["address"] = "Не указан"

    # Категория
    cat = str(fixed.get("category", "")).strip().lower()
    if cat not in VALID_CATEGORIES:
        if cat:
            r.add_warning(f"{prefix}: неизвестная категория «{cat}» → «обычный»")
        fixed["category"] = "обычный"
    elif str(fixed.get("category", "")).strip() != cat:
        r.add_fix(f"{prefix}: category «{fixed.get('category')}» → «{cat}»")
        fixed["category"] = cat

    return fixed, r


def validate_and_fix_date(date_str: str):
    """
    Режим 3. Нормализация формата даты к ДД.ММ.ГГГГ.

    YYYY-MM-DD  →  «15.03.2026» [ИСПРАВЛЕНО]
    DD/MM/YYYY  →  «15.03.2026» [ИСПРАВЛЕНО]
    DD.MM.YYYY  →  без изменений
    нераспознан →  «январь 2026» [ПРЕДУПРЕЖДЕНИЕ]

    Возвращает (normalized_str, ValidationResult).
    """
    r = ValidationResult()
    s = date_str.strip()

    # Уже в целевом формате
    try:
        datetime.strptime(s, "%d.%m.%Y")
        return s, r
    except ValueError:
        pass

    # Попытка преобразовать из других форматов
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            normalized = datetime.strptime(s, fmt).strftime("%d.%m.%Y")
            r.add_fix(f"Дата «{s}» → «{normalized}» (нормализован формат)")
            return normalized, r
        except ValueError:
            continue

    # Формат не распознан
    r.add_warning(f"Нераспознанный формат даты «{s}» — сохранён как есть")
    return s, r


def validate_and_fix_price(value, field_name: str = "Цена"):
    """
    Режим 3. Нормализация числового значения цены/залога.

    «500.0»  →  500.0  [ИСПРАВЛЕНО если float != int]
    «-25»    →  0      [ПРЕДУПРЕЖДЕНИЕ]
    «дорого» →  ошибка [ОШИБКА]

    Возвращает (float_value, ValidationResult).
    """
    r = ValidationResult()
    s = str(value).strip()

    try:
        num = float(s)
    except (ValueError, TypeError):
        r.add_error(f"«{field_name}»: «{s}» не является числом")
        return 0.0, r

    if num < 0:
        r.add_warning(f"«{field_name}»: отрицательное значение {num} → установлено 0")
        return 0.0, r

    # Если передан вещественный, но эквивалентен целому — фиксируем
    if num == int(num) and '.' in s:
        r.add_fix(f"«{field_name}»: «{s}» (вещественное) → {int(num)} (целое)")
        return float(int(num)), r

    return num, r
