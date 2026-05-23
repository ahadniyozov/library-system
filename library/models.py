"""
models.py — Модели данных и хранилище (результат рефакторинга)
Система управления библиотекой (Вариант №18)
СФУ ИКИТ, Практическая работа №3.4

Выделено из main.py: классы Book, Reader, Rental, DataStore.
Слой данных теперь не зависит от GUI (tkinter).
"""

import json
import os
from datetime import datetime

DATA_FILE = "library_data.json"

# ──────────────────────────────────────────────
# Модели данных
# ──────────────────────────────────────────────

class Book:
    def __init__(self, id, title, author, genre, deposit, base_price, available=True):
        self.id         = id
        self.title      = title
        self.author     = author
        self.genre      = genre
        self.deposit    = deposit
        self.base_price = base_price
        self.available  = available

    def to_dict(self):
        return {
            "id": self.id, "title": self.title, "author": self.author,
            "genre": self.genre, "deposit": self.deposit,
            "base_price": self.base_price, "available": self.available
        }

    @staticmethod
    def from_dict(d):
        return Book(d["id"], d["title"], d["author"], d["genre"],
                    d["deposit"], d["base_price"], d.get("available", True))


class Reader:
    def __init__(self, id, last_name, first_name, patronymic,
                 address, phone, category="обычный"):
        self.id         = id
        self.last_name  = last_name
        self.first_name = first_name
        self.patronymic = patronymic
        self.address    = address
        self.phone      = phone
        self.category   = category

    @property
    def full_name(self):
        return f"{self.last_name} {self.first_name} {self.patronymic}"

    def discount(self):
        discounts = {"студент": 0.10, "пенсионер": 0.15,
                     "ветеран": 0.20, "обычный": 0.0}
        return discounts.get(self.category, 0.0)

    def to_dict(self):
        return {
            "id": self.id, "last_name": self.last_name,
            "first_name": self.first_name, "patronymic": self.patronymic,
            "address": self.address, "phone": self.phone,
            "category": self.category
        }

    @staticmethod
    def from_dict(d):
        return Reader(d["id"], d["last_name"], d["first_name"],
                      d.get("patronymic", ""), d["address"],
                      d["phone"], d.get("category", "обычный"))


class Rental:
    def __init__(self, id, reader_id, book_id, issue_date, expected_return,
                 actual_return=None, fine=0.0, paid=False):
        self.id              = id
        self.reader_id       = reader_id
        self.book_id         = book_id
        self.issue_date      = issue_date
        self.expected_return = expected_return
        self.actual_return   = actual_return
        self.fine            = fine
        self.paid            = paid

    def rental_days(self):
        fmt  = "%d.%m.%Y"
        d1   = datetime.strptime(self.issue_date, fmt).date()
        d2s  = self.actual_return if self.actual_return else self.expected_return
        d2   = datetime.strptime(d2s, fmt).date()
        return max(1, (d2 - d1).days)

    def calc_price(self, book: Book, reader: Reader):
        days     = self.rental_days()
        price    = book.base_price * days * (1 - reader.discount())
        return round(price, 2)

    def to_dict(self):
        return {
            "id": self.id, "reader_id": self.reader_id, "book_id": self.book_id,
            "issue_date": self.issue_date, "expected_return": self.expected_return,
            "actual_return": self.actual_return, "fine": self.fine, "paid": self.paid
        }

    @staticmethod
    def from_dict(d):
        return Rental(d["id"], d["reader_id"], d["book_id"],
                      d["issue_date"], d["expected_return"],
                      d.get("actual_return"), d.get("fine", 0.0),
                      d.get("paid", False))


# ──────────────────────────────────────────────
# Хранилище данных (JSON)
# ──────────────────────────────────────────────

class DataStore:
    def __init__(self, path=DATA_FILE):
        self.path     = path
        self.books    = {}
        self.readers  = {}
        self.rentals  = {}
        self.next_ids = {"book": 1, "reader": 1, "rental": 1}
        self.load()

    def load(self):
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.books    = {int(k): Book.from_dict(v)
                             for k, v in data.get("books", {}).items()}
            self.readers  = {int(k): Reader.from_dict(v)
                             for k, v in data.get("readers", {}).items()}
            self.rentals  = {int(k): Rental.from_dict(v)
                             for k, v in data.get("rentals", {}).items()}
            self.next_ids = data.get("next_ids",
                                     {"book": 1, "reader": 1, "rental": 1})
        else:
            self._seed()

    def save(self):
        data = {
            "books":    {str(k): v.to_dict() for k, v in self.books.items()},
            "readers":  {str(k): v.to_dict() for k, v in self.readers.items()},
            "rentals":  {str(k): v.to_dict() for k, v in self.rentals.items()},
            "next_ids": self.next_ids
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_book(self, **kw):
        id = self.next_ids["book"]
        self.books[id] = Book(id, **kw)
        self.next_ids["book"] += 1
        self.save()
        return self.books[id]

    def add_reader(self, **kw):
        id = self.next_ids["reader"]
        self.readers[id] = Reader(id, **kw)
        self.next_ids["reader"] += 1
        self.save()
        return self.readers[id]

    def add_rental(self, **kw):
        id = self.next_ids["rental"]
        self.rentals[id] = Rental(id, **kw)
        self.next_ids["rental"] += 1
        self.books[kw["book_id"]].available = False
        self.save()
        return self.rentals[id]

    def return_book(self, rental_id, actual_date, fine=0.0):
        r = self.rentals[rental_id]
        r.actual_return = actual_date
        r.fine = fine
        r.paid = True
        self.books[r.book_id].available = True
        self.save()

    def _seed(self):
        self.add_book(title="Мастер и Маргарита", author="Булгаков М.А.",
                      genre="Роман", deposit=500.0, base_price=30.0)
        self.add_book(title="1984", author="Оруэлл Дж.",
                      genre="Антиутопия", deposit=400.0, base_price=25.0)
        self.add_book(title="Война и мир", author="Толстой Л.Н.",
                      genre="Роман", deposit=600.0, base_price=35.0)
        self.add_book(title="Преступление и наказание", author="Достоевский Ф.М.",
                      genre="Роман", deposit=450.0, base_price=28.0)
        self.add_book(title="Мёртвые души", author="Гоголь Н.В.",
                      genre="Поэма", deposit=380.0, base_price=22.0)

        self.add_reader(last_name="Иванов",  first_name="Иван",  patronymic="Иванович",
                        address="ул. Ленина 10", phone="89001112233", category="обычный")
        self.add_reader(last_name="Петрова", first_name="Мария", patronymic="Сергеевна",
                        address="пр. Мира 5",   phone="89002223344", category="студент")
        self.add_reader(last_name="Сидоров", first_name="Олег",  patronymic="Павлович",
                        address="ул. Советская 3", phone="89003334455", category="пенсионер")
        self.add_reader(last_name="Козлова", first_name="Анна",  patronymic="Дмитриевна",
                        address="ул. Кирова 7", phone="89004445566", category="ветеран")

        r1 = self.add_rental(reader_id=1, book_id=1,
                             issue_date="01.03.2026", expected_return="08.03.2026")
        self.return_book(r1.id, actual_date="08.03.2026", fine=0.0)
        r2 = self.add_rental(reader_id=2, book_id=2,
                             issue_date="05.03.2026", expected_return="15.03.2026")
        self.return_book(r2.id, actual_date="15.03.2026", fine=100.0)
        self.add_rental(reader_id=3, book_id=3,
                        issue_date="01.03.2026", expected_return="15.03.2026")
        self.add_rental(reader_id=4, book_id=4,
                        issue_date="25.03.2026", expected_return="04.04.2026")
        self.add_rental(reader_id=1, book_id=5,
                        issue_date="15.04.2026", expected_return="25.04.2026")
