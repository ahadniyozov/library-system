"""
data_io.py — Модуль импорта и экспорта данных
Система управления библиотекой (Вариант №18)
СФУ ИКИТ, Практическая работа №3.2

Функции:
    export_json / import_json           — полный дамп в JSON
    export_books_csv / import_books_csv — таблица книг CSV
    export_readers_csv / import_readers_csv — таблица читателей CSV
    export_rentals_csv / import_rentals_csv — таблица аренд CSV
    export_report_txt                   — текстовый отчёт
    export_all                          — экспорт всех форматов
"""

import json
import csv
import os
from datetime import datetime

from data_validator import (
    validate_json_structure_auto,
    validate_reader_row_auto,
    validate_rental_row_auto,
    validate_and_fix_date,
    validate_and_fix_price,
)


# ─────────────────────────────────────────────────────────────────────────────
# Вспомогательная функция метаинформации
# ─────────────────────────────────────────────────────────────────────────────

def _export_info() -> dict:
    """Метаинформация: дата создания, версия, источник."""
    return {
        "created_at": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
        "format_version": "1.0",
        "source": "Система управления библиотекой ВУЗа (Вариант №18)",
    }


# ─────────────────────────────────────────────────────────────────────────────
# JSON — полный дамп
# ─────────────────────────────────────────────────────────────────────────────

def export_json(store, path: str) -> tuple:
    """
    Экспорт всей базы данных в JSON-файл с метаинформацией.

    Возвращает (True, path) при успехе, (False, error_msg) при ошибке.
    """
    try:
        data = {
            "export_info": _export_info(),
            "books":    {str(k): v.to_dict() for k, v in store.books.items()},
            "readers":  {str(k): v.to_dict() for k, v in store.readers.items()},
            "rentals":  {str(k): v.to_dict() for k, v in store.rentals.items()},
            "next_ids": store.next_ids,
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True, path
    except Exception as e:
        return False, f"Ошибка экспорта JSON: {e}"


def import_json(store, path: str) -> tuple:
    """
    Импорт всей базы данных из JSON-файла.
    Перед загрузкой проверяет структуру файла.
    Выполняет полную замену данных в хранилище.

    Возвращает (True, статистика) при успехе, (False, error_msg) при ошибке.
    """
    # Используем локальный импорт чтобы избежать циклических зависимостей
    try:
        try:
            from models import Book, Reader, Rental
        except ImportError:
            from main import Book, Reader, Rental
    except ImportError:
        return False, "Не удалось импортировать классы данных из main.py"

    if not os.path.exists(path):
        return False, f"Файл не найден: «{path}»"

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, f"Ошибка разбора JSON: {e}"
    except Exception as e:
        return False, f"Ошибка чтения файла: {e}"

    # Проверка структуры
    result = validate_json_structure_auto(data)
    if not result.ok:
        return False, "Структура JSON некорректна:\n" + "\n".join(result.errors)

    # Загрузка данных
    try:
        store.books   = {int(k): Book.from_dict(v)
                         for k, v in data["books"].items()}
        store.readers = {int(k): Reader.from_dict(v)
                         for k, v in data["readers"].items()}
        store.rentals = {int(k): Rental.from_dict(v)
                         for k, v in data["rentals"].items()}
        store.next_ids = data["next_ids"]
        store.save()

        stats = (f"Загружено: книг={len(store.books)}, "
                 f"читателей={len(store.readers)}, "
                 f"аренд={len(store.rentals)}")
        return True, stats
    except Exception as e:
        return False, f"Ошибка при загрузке данных: {e}"


# ─────────────────────────────────────────────────────────────────────────────
# CSV — Книги
# ─────────────────────────────────────────────────────────────────────────────

BOOKS_FIELDS = ["id", "title", "author", "genre", "deposit", "base_price", "available"]


def export_books_csv(store, path: str) -> tuple:
    """
    Экспорт таблицы книг в CSV-файл.
    Возвращает (True, кол-во строк) или (False, error_msg).
    """
    try:
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=BOOKS_FIELDS)
            writer.writeheader()
            for b in store.books.values():
                writer.writerow(b.to_dict())
        return True, len(store.books)
    except Exception as e:
        return False, f"Ошибка экспорта книг CSV: {e}"


def import_books_csv(store, path: str) -> tuple:
    """
    Импорт книг из CSV в режиме MERGE:
        — обновляет существующие записи по id
        — добавляет новые

    Возвращает (True, (added, updated, skipped)) или (False, error_msg).
    """
    try:
        try:
            from models import Book
        except ImportError:
            from main import Book
    except ImportError:
        return False, "Не удалось импортировать класс Book из main.py"

    if not os.path.exists(path):
        return False, f"Файл не найден: «{path}»"

    added = updated = skipped = 0
    errors = []

    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                try:
                    bid = int(row["id"])
                    book = Book(
                        id=bid,
                        title=str(row.get("title", "")).strip(),
                        author=str(row.get("author", "")).strip(),
                        genre=str(row.get("genre", "")).strip(),
                        deposit=float(row.get("deposit", 0)),
                        base_price=float(row.get("base_price", 0)),
                        available=str(row.get("available", "True")).lower() in ("true", "1", "да"),
                    )
                    if not book.title:
                        errors.append(f"Строка {row_num}: название книги пустое — пропущена")
                        skipped += 1
                        continue
                    if bid in store.books:
                        store.books[bid] = book
                        updated += 1
                    else:
                        store.books[bid] = book
                        if bid >= store.next_ids["book"]:
                            store.next_ids["book"] = bid + 1
                        added += 1
                except (ValueError, KeyError) as e:
                    errors.append(f"Строка {row_num}: ошибка данных — {e}")
                    skipped += 1

        store.save()
        msg = f"Добавлено: {added}, обновлено: {updated}, пропущено: {skipped}"
        if errors:
            msg += "\nОшибки:\n" + "\n".join(errors)
        return True, (added, updated, skipped)
    except Exception as e:
        return False, f"Ошибка импорта книг CSV: {e}"


# ─────────────────────────────────────────────────────────────────────────────
# CSV — Читатели
# ─────────────────────────────────────────────────────────────────────────────

READERS_FIELDS = ["id", "last_name", "first_name", "patronymic", "address", "phone", "category"]


def export_readers_csv(store, path: str) -> tuple:
    """
    Экспорт таблицы читателей в CSV-файл.
    Возвращает (True, кол-во строк) или (False, error_msg).
    """
    try:
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=READERS_FIELDS)
            writer.writeheader()
            for r in store.readers.values():
                writer.writerow(r.to_dict())
        return True, len(store.readers)
    except Exception as e:
        return False, f"Ошибка экспорта читателей CSV: {e}"


def import_readers_csv(store, path: str) -> tuple:
    """
    Импорт читателей из CSV в режиме MERGE.
    Проверяет каждую строку через validate_reader_row_auto().
    Возвращает (True, (added, updated, skipped)) или (False, error_msg).
    """
    try:
        try:
            from models import Reader
        except ImportError:
            from main import Reader
    except ImportError:
        return False, "Не удалось импортировать класс Reader из main.py"

    if not os.path.exists(path):
        return False, f"Файл не найден: «{path}»"

    added = updated = skipped = 0
    errors = []

    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                result = validate_reader_row_auto(row, row_num)
                if not result.ok:
                    errors.extend(result.errors)
                    skipped += 1
                    continue
                try:
                    rid = int(row["id"])
                    obj = Reader(
                        id=rid,
                        last_name=str(row.get("last_name", "")).strip(),
                        first_name=str(row.get("first_name", "")).strip(),
                        patronymic=str(row.get("patronymic", "")).strip(),
                        address=str(row.get("address", "")).strip() or "Не указан",
                        phone=str(row.get("phone", "")).strip(),
                        category=str(row.get("category", "обычный")).strip().lower(),
                    )
                    if rid in store.readers:
                        store.readers[rid] = obj
                        updated += 1
                    else:
                        store.readers[rid] = obj
                        if rid >= store.next_ids["reader"]:
                            store.next_ids["reader"] = rid + 1
                        added += 1
                except (ValueError, KeyError) as e:
                    errors.append(f"Строка {row_num}: ошибка данных — {e}")
                    skipped += 1

        store.save()
        return True, (added, updated, skipped)
    except Exception as e:
        return False, f"Ошибка импорта читателей CSV: {e}"


# ─────────────────────────────────────────────────────────────────────────────
# CSV — Аренды
# ─────────────────────────────────────────────────────────────────────────────

RENTALS_FIELDS = ["id", "reader_id", "book_id", "issue_date",
                  "expected_return", "actual_return", "fine", "paid"]


def export_rentals_csv(store, path: str) -> tuple:
    """
    Экспорт таблицы аренд в CSV-файл.
    Возвращает (True, кол-во строк) или (False, error_msg).
    """
    try:
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=RENTALS_FIELDS)
            writer.writeheader()
            for r in store.rentals.values():
                writer.writerow(r.to_dict())
        return True, len(store.rentals)
    except Exception as e:
        return False, f"Ошибка экспорта аренд CSV: {e}"


def import_rentals_csv(store, path: str) -> tuple:
    """
    Импорт аренд из CSV.
    Проверяет ссылочную целостность: reader_id и book_id должны быть в БД.
    Дубликаты (одинаковый id) пропускаются.
    Возвращает (True, (added, skipped)) или (False, error_msg).
    """
    try:
        try:
            from models import Rental
        except ImportError:
            from main import Rental
    except ImportError:
        return False, "Не удалось импортировать класс Rental из main.py"

    if not os.path.exists(path):
        return False, f"Файл не найден: «{path}»"

    known_readers = set(store.readers.keys())
    known_books   = set(store.books.keys())
    added = skipped = 0
    errors = []

    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                result = validate_rental_row_auto(row, row_num, known_readers, known_books)
                if not result.ok:
                    errors.extend(result.errors)
                    skipped += 1
                    continue
                try:
                    rid = int(row["id"])
                    if rid in store.rentals:
                        skipped += 1
                        continue
                    obj = Rental(
                        id=rid,
                        reader_id=int(row["reader_id"]),
                        book_id=int(row["book_id"]),
                        issue_date=str(row.get("issue_date", "")).strip(),
                        expected_return=str(row.get("expected_return", "")).strip(),
                        actual_return=str(row.get("actual_return", "")).strip() or None,
                        fine=float(row.get("fine", 0)),
                        paid=str(row.get("paid", "False")).lower() in ("true", "1", "да"),
                    )
                    store.rentals[rid] = obj
                    if rid >= store.next_ids["rental"]:
                        store.next_ids["rental"] = rid + 1
                    added += 1
                except (ValueError, KeyError) as e:
                    errors.append(f"Строка {row_num}: ошибка данных — {e}")
                    skipped += 1

        store.save()
        return True, (added, skipped)
    except Exception as e:
        return False, f"Ошибка импорта аренд CSV: {e}"


# ─────────────────────────────────────────────────────────────────────────────
# TXT — Текстовый отчёт
# ─────────────────────────────────────────────────────────────────────────────

def export_report_txt(store, path: str) -> tuple:
    """
    Экспорт текстового отчёта: статистика системы, список книг с доступностью,
    список читателей с количеством аренд и средним штрафом.
    Возвращает (True, path) или (False, error_msg).
    """
    try:
        lines = []
        sep = "=" * 52
        lines.append(sep)
        lines.append("  ОТЧЁТ — СИСТЕМА УПРАВЛЕНИЯ БИБЛИОТЕКОЙ ВУЗа")
        lines.append(f"  Сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
        lines.append(sep)

        # Статистика
        books_total  = len(store.books)
        books_avail  = sum(1 for b in store.books.values() if b.available)
        readers_cnt  = len(store.readers)
        rentals_cnt  = len(store.rentals)
        active_cnt   = sum(1 for r in store.rentals.values() if not r.actual_return)
        lines.append("")
        lines.append("СТАТИСТИКА")
        lines.append(f"  Книг всего:         {books_total}")
        lines.append(f"  Книг доступно:      {books_avail}")
        lines.append(f"  Читателей:          {readers_cnt}")
        lines.append(f"  Всего аренд:        {rentals_cnt}")
        lines.append(f"  Сейчас на руках:    {active_cnt}")

        # Книги
        lines.append("")
        lines.append("КНИГИ")
        for b in store.books.values():
            avail = "✓ Доступна" if b.available else "✗ На руках"
            lines.append(f"  [{b.id}] {b.title}")
            lines.append(f"       Автор: {b.author}  |  Жанр: {b.genre}")
            lines.append(f"       Залог: {b.deposit} ₽  |  "
                         f"Цена/день: {b.base_price} ₽  |  {avail}")

        # Читатели
        lines.append("")
        lines.append("ЧИТАТЕЛИ")
        for reader in store.readers.values():
            reader_rentals = [r for r in store.rentals.values()
                              if r.reader_id == reader.id]
            total_rent = len(reader_rentals)
            total_fine = sum(r.fine for r in reader_rentals)
            avg_fine   = round(total_fine / total_rent, 2) if total_rent else 0.0
            disc       = int(reader.discount() * 100)

            lines.append(f"  [{reader.id}] {reader.full_name}  "
                         f"(категория: {reader.category}, скидка: {disc}%)")
            lines.append(f"       Тел.: {reader.phone}  |  "
                         f"Аренд: {total_rent}  |  Средний штраф: {avg_fine} ₽")

        lines.append("")
        lines.append(sep)

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return True, path
    except Exception as e:
        return False, f"Ошибка экспорта TXT: {e}"


# ─────────────────────────────────────────────────────────────────────────────
# export_all — все форматы в одну папку
# ─────────────────────────────────────────────────────────────────────────────

def export_all(store, folder: str) -> dict:
    """
    Экспорт всех форматов в папку с временной меткой.

    Создаёт файлы:
        full_ГГГГММДД_ЧЧММСС.json
        books_ГГГГММДД_ЧЧММСС.csv
        readers_ГГГГММДД_ЧЧММСС.csv
        rentals_ГГГГММДД_ЧЧММСС.csv
        report_ГГГГММДД_ЧЧММСС.txt

    Возвращает словарь {format: (ok, path_or_error)}.
    """
    os.makedirs(folder, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    tasks = {
        "JSON (полный)":      (export_json,         os.path.join(folder, f"full_{ts}.json")),
        "CSV книги":          (export_books_csv,     os.path.join(folder, f"books_{ts}.csv")),
        "CSV читатели":       (export_readers_csv,   os.path.join(folder, f"readers_{ts}.csv")),
        "CSV аренды":         (export_rentals_csv,   os.path.join(folder, f"rentals_{ts}.csv")),
        "TXT отчёт":          (export_report_txt,    os.path.join(folder, f"report_{ts}.txt")),
    }

    results = {}
    for label, (func, path) in tasks.items():
        ok, info = func(store, path)
        results[label] = (ok, path if ok else info)

    return results
