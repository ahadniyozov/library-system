"""
Система управления библиотекой (Вариант №18)
Сибирский Федеральный Университет
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import os
from datetime import datetime, date

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library_data.json")

# ──────────────────────────────────────────────
# Модели данных
# ──────────────────────────────────────────────

class Book:
    def __init__(self, id, title, author, genre, deposit, base_price, available=True):
        self.id = id
        self.title = title
        self.author = author
        self.genre = genre
        self.deposit = deposit        # залоговая стоимость
        self.base_price = base_price  # базовая цена за 1 день
        self.available = available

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
    def __init__(self, id, last_name, first_name, patronymic, address, phone, category="обычный"):
        self.id = id
        self.last_name = last_name
        self.first_name = first_name
        self.patronymic = patronymic
        self.address = address
        self.phone = phone
        self.category = category  # обычный / студент / пенсионер / ветеран

    @property
    def full_name(self):
        return f"{self.last_name} {self.first_name} {self.patronymic}"

    def discount(self):
        discounts = {"студент": 0.10, "пенсионер": 0.15, "ветеран": 0.20, "обычный": 0.0}
        return discounts.get(self.category, 0.0)

    def to_dict(self):
        return {
            "id": self.id, "last_name": self.last_name, "first_name": self.first_name,
            "patronymic": self.patronymic, "address": self.address,
            "phone": self.phone, "category": self.category
        }

    @staticmethod
    def from_dict(d):
        return Reader(d["id"], d["last_name"], d["first_name"], d.get("patronymic", ""),
                      d["address"], d["phone"], d.get("category", "обычный"))


class Rental:
    def __init__(self, id, reader_id, book_id, issue_date, expected_return,
                 actual_return=None, fine=0.0, paid=False):
        self.id = id
        self.reader_id = reader_id
        self.book_id = book_id
        self.issue_date = issue_date          # строка "дд.мм.гггг"
        self.expected_return = expected_return
        self.actual_return = actual_return
        self.fine = fine          # штраф за ущерб
        self.paid = paid

    def rental_days(self):
        fmt = "%d.%m.%Y"
        d1 = datetime.strptime(self.issue_date, fmt).date()
        d2_str = self.actual_return if self.actual_return else self.expected_return
        d2 = datetime.strptime(d2_str, fmt).date()
        return max(1, (d2 - d1).days)

    def calc_price(self, book: Book, reader: Reader):
        days = self.rental_days()
        price = book.base_price * days
        discount = reader.discount()
        price = price * (1 - discount)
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
                      d.get("actual_return"), d.get("fine", 0.0), d.get("paid", False))


# ──────────────────────────────────────────────
# Хранилище данных (JSON)
# ──────────────────────────────────────────────

class DataStore:
    def __init__(self, path=DATA_FILE):
        self.path = path
        self.books = {}
        self.readers = {}
        self.rentals = {}
        self.next_ids = {"book": 1, "reader": 1, "rental": 1}
        self.load()

    def load(self):
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.books   = {int(k): Book.from_dict(v)   for k, v in data.get("books", {}).items()}
            self.readers = {int(k): Reader.from_dict(v) for k, v in data.get("readers", {}).items()}
            self.rentals = {int(k): Rental.from_dict(v) for k, v in data.get("rentals", {}).items()}
            self.next_ids = data.get("next_ids", {"book": 1, "reader": 1, "rental": 1})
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
        """Тестовые данные"""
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

        self.add_reader(last_name="Иванов", first_name="Иван", patronymic="Иванович",
                        address="ул. Ленина 10", phone="89001112233", category="обычный")
        self.add_reader(last_name="Петрова", first_name="Мария", patronymic="Сергеевна",
                        address="пр. Мира 5", phone="89002223344", category="студент")
        self.add_reader(last_name="Сидоров", first_name="Олег", patronymic="Павлович",
                        address="ул. Советская 3", phone="89003334455", category="пенсионер")
        self.add_reader(last_name="Козлова", first_name="Анна", patronymic="Дмитриевна",
                        address="ул. Кирова 7", phone="89004445566", category="ветеран")

        # ── Возвращённые аренды ──────────────────────────────────
        # Иванов взял "Мастер и Маргарита" на 7 дней и вернул вовремя
        r1 = self.add_rental(reader_id=1, book_id=1,
                             issue_date="01.03.2026", expected_return="08.03.2026")
        self.return_book(r1.id, actual_date="08.03.2026", fine=0.0)

        # Петрова взяла "1984" на 10 дней, вернула с небольшим штрафом
        r2 = self.add_rental(reader_id=2, book_id=2,
                             issue_date="05.03.2026", expected_return="15.03.2026")
        self.return_book(r2.id, actual_date="15.03.2026", fine=100.0)

        # ── Просроченные аренды (книги до сих пор на руках) ─────
        # Сидоров взял "Война и мир" — должен был вернуть месяц назад
        self.add_rental(reader_id=3, book_id=3,
                        issue_date="01.03.2026", expected_return="15.03.2026")

        # Козлова взяла "Преступление и наказание" — просрочена 2 недели
        self.add_rental(reader_id=4, book_id=4,
                        issue_date="25.03.2026", expected_return="04.04.2026")

        # ── Активная (не просроченная) аренда ───────────────────
        # Иванов взял "Мёртвые души" — срок ещё не истёк
        self.add_rental(reader_id=1, book_id=5,
                        issue_date="15.04.2026", expected_return="25.04.2026")


# ──────────────────────────────────────────────
# GUI — Главное окно выбора роли
# ──────────────────────────────────────────────

class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система управления библиотекой (Вариант №18)")
        self.geometry("560x380")
        self.resizable(False, False)
        self.configure(bg="#1a1a2e")

        tk.Label(self, text="СИСТЕМА УПРАВЛЕНИЯ\nБИБЛИОТЕКОЙ",
                 font=("Arial", 16, "bold"), bg="#1a1a2e", fg="white").pack(pady=20)
        tk.Label(self, text="Вариант №18", font=("Arial", 10),
                 bg="#1a1a2e", fg="#aaaaaa").pack()
        tk.Label(self, text="Выберите роль для входа в систему:",
                 font=("Arial", 11), bg="#1a1a2e", fg="white").pack(pady=15)

        btn_frame = tk.Frame(self, bg="#1a1a2e")
        btn_frame.pack()

        roles = [
            ("📚 БИБЛИОТЕКАРЬ", "#16213e", self.open_librarian),
            ("👤 ЧИТАТЕЛЬ",     "#0f3460", self.open_reader),
            ("⚙️ АДМИНИСТРАТОР","#533483", self.open_admin),
        ]
        for text, color, cmd in roles:
            tk.Button(btn_frame, text=text, font=("Arial", 12, "bold"),
                      bg=color, fg="white", width=26, height=2,
                      relief="flat", cursor="hand2", command=cmd).pack(pady=6)

        tk.Label(self, text="© 2026 | Практическая работа №2 | СФУ | ИКИТ",
                 font=("Arial", 8), bg="#1a1a2e", fg="#555577").pack(side="bottom", pady=8)

        self.store = DataStore()

    def open_librarian(self):
        self.withdraw()
        LibrarianWindow(self, self.store)

    def open_reader(self):
        self.withdraw()
        ReaderSelectWindow(self, self.store)

    def open_admin(self):
        self.withdraw()
        AdminWindow(self, self.store)


# ──────────────────────────────────────────────
# Общие виджеты
# ──────────────────────────────────────────────

HEADER_COLORS = {
    "librarian": "#16213e",
    "reader":    "#0f3460",
    "admin":     "#533483",
}

def make_header(parent, role_label, name, on_logout, color):
    f = tk.Frame(parent, bg=color)
    f.pack(fill="x")
    tk.Label(f, text=name, font=("Arial", 12, "bold"),
             bg=color, fg="white").pack(side="left", padx=12, pady=8)
    tk.Button(f, text="⬅ Выйти", bg=color, fg="white", relief="flat",
              cursor="hand2", command=on_logout).pack(side="right", padx=10)

def styled_table(parent, columns, col_widths):
    frame = tk.Frame(parent)
    frame.pack(fill="both", expand=True, padx=10, pady=5)
    sb = ttk.Scrollbar(frame, orient="vertical")
    sb.pack(side="right", fill="y")
    tv = ttk.Treeview(frame, columns=columns, show="headings", yscrollcommand=sb.set)
    sb.config(command=tv.yview)
    for col, w in zip(columns, col_widths):
        tv.heading(col, text=col)
        tv.column(col, width=w, anchor="center")
    tv.pack(fill="both", expand=True)
    return tv


# ──────────────────────────────────────────────
# Окно библиотекаря
# ──────────────────────────────────────────────

class LibrarianWindow(tk.Toplevel):
    def __init__(self, login_win, store: DataStore):
        super().__init__()
        self.login_win = login_win
        self.store = store
        self.title("Панель библиотекаря")
        self.geometry("900x600")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        make_header(self, "lib", "📚 БИБЛИОТЕКАРЬ", self.on_close, HEADER_COLORS["librarian"])

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=5, pady=5)

        self.tab_books   = tk.Frame(nb); nb.add(self.tab_books,   text="📖 Книги")
        self.tab_readers = tk.Frame(nb); nb.add(self.tab_readers, text="👥 Читатели")
        self.tab_rentals = tk.Frame(nb); nb.add(self.tab_rentals, text="📋 Аренда")
        self.tab_return  = tk.Frame(nb); nb.add(self.tab_return,  text="↩ Возврат")

        self._build_books_tab()
        self._build_readers_tab()
        self._build_rentals_tab()
        self._build_return_tab()

    # ── Книги ──
    def _build_books_tab(self):
        cols = ("ID", "Название", "Автор", "Жанр", "Залог (₽)", "Цена/день (₽)", "Доступна")
        widths = (40, 200, 160, 100, 90, 110, 70)
        self.books_tv = styled_table(self.tab_books, cols, widths)
        self._refresh_books()

        bf = tk.Frame(self.tab_books); bf.pack(pady=4)
        tk.Button(bf, text="➕ Добавить книгу", bg="#16213e", fg="white",
                  command=self._add_book_dialog).pack(side="left", padx=5)
        tk.Button(bf, text="🔄 Обновить", command=self._refresh_books).pack(side="left", padx=5)

    def _refresh_books(self):
        for row in self.books_tv.get_children(): self.books_tv.delete(row)
        for b in self.store.books.values():
            av = "✅ Да" if b.available else "❌ Нет"
            self.books_tv.insert("", "end", values=(b.id, b.title, b.author, b.genre,
                                                     b.deposit, b.base_price, av))

    def _add_book_dialog(self):
        d = tk.Toplevel(self); d.title("Добавление книги"); d.geometry("360x310")
        fields = ["Название", "Автор", "Жанр", "Залог (₽)", "Цена за день (₽)"]
        entries = {}
        for i, f in enumerate(fields):
            tk.Label(d, text=f+":").grid(row=i, column=0, padx=10, pady=6, sticky="e")
            e = tk.Entry(d, width=25); e.grid(row=i, column=1, padx=10, pady=6)
            entries[f] = e

        def save():
            title = entries["Название"].get().strip()
            if not title:
                messagebox.showerror("Ошибка", "Название книги не может быть пустым")
                return
            try:
                deposit    = float(entries["Залог (₽)"].get())
                base_price = float(entries["Цена за день (₽)"].get())
                if deposit < 0 or base_price <= 0:
                    messagebox.showerror("Ошибка", "Залог должен быть ≥ 0, цена за день > 0")
                    return
                self.store.add_book(
                    title=title,
                    author=entries["Автор"].get().strip(),
                    genre=entries["Жанр"].get().strip(),
                    deposit=deposit,
                    base_price=base_price
                )
                self._refresh_books(); d.destroy()
                messagebox.showinfo("Успех", "Книга добавлена!")
            except ValueError:
                messagebox.showerror("Ошибка", "Введите корректные числа для залога и цены")

        tk.Button(d, text="Сохранить", bg="#16213e", fg="white",
                  command=save).grid(row=5, columnspan=2, pady=12)

    # ── Читатели ──
    def _build_readers_tab(self):
        cols = ("ID", "ФИО", "Адрес", "Телефон", "Категория", "Скидка")
        widths = (40, 220, 180, 110, 90, 60)
        self.readers_tv = styled_table(self.tab_readers, cols, widths)
        self._refresh_readers()

        bf = tk.Frame(self.tab_readers); bf.pack(pady=4)
        tk.Button(bf, text="➕ Добавить читателя", bg="#0f3460", fg="white",
                  command=self._add_reader_dialog).pack(side="left", padx=5)
        tk.Button(bf, text="🔄 Обновить", command=self._refresh_readers).pack(side="left", padx=5)

    def _refresh_readers(self):
        for row in self.readers_tv.get_children(): self.readers_tv.delete(row)
        for r in self.store.readers.values():
            disc = f"{int(r.discount()*100)}%"
            self.readers_tv.insert("", "end", values=(r.id, r.full_name, r.address,
                                                        r.phone, r.category, disc))

    def _add_reader_dialog(self):
        d = tk.Toplevel(self); d.title("Добавление читателя"); d.geometry("380x360")
        fields = ["Фамилия", "Имя", "Отчество", "Адрес", "Телефон"]
        entries = {}
        for i, f in enumerate(fields):
            tk.Label(d, text=f+":").grid(row=i, column=0, padx=10, pady=6, sticky="e")
            e = tk.Entry(d, width=25); e.grid(row=i, column=1, padx=10, pady=6)
            entries[f] = e

        tk.Label(d, text="Категория:").grid(row=5, column=0, padx=10, pady=6, sticky="e")
        cat_var = tk.StringVar(value="обычный")
        ttk.Combobox(d, textvariable=cat_var, width=22,
                     values=["обычный", "студент", "пенсионер", "ветеран"],
                     state="readonly").grid(row=5, column=1, pady=6)

        def save():
            ln = entries["Фамилия"].get().strip()
            fn = entries["Имя"].get().strip()
            if not ln or not fn:
                messagebox.showerror("Ошибка", "Фамилия и Имя обязательны"); return
            self.store.add_reader(last_name=ln, first_name=fn,
                                   patronymic=entries["Отчество"].get().strip(),
                                   address=entries["Адрес"].get().strip(),
                                   phone=entries["Телефон"].get().strip(),
                                   category=cat_var.get())
            self._refresh_readers(); d.destroy()
            messagebox.showinfo("Успех", "Читатель добавлен!")

        tk.Button(d, text="Сохранить", bg="#0f3460", fg="white",
                  command=save).grid(row=6, columnspan=2, pady=12)

    # ── Выдача ──
    def _build_rentals_tab(self):
        cols = ("ID", "Читатель", "Книга", "Дата выдачи", "Ожид. возврат", "Стоимость (₽)", "Статус")
        widths = (35, 180, 180, 100, 100, 110, 70)
        self.rentals_tv = styled_table(self.tab_rentals, cols, widths)
        self._refresh_rentals()

        bf = tk.Frame(self.tab_rentals); bf.pack(pady=4)
        tk.Button(bf, text="📤 Выдать книгу", bg="#16213e", fg="white",
                  command=self._issue_dialog).pack(side="left", padx=5)
        tk.Button(bf, text="🔄 Обновить", command=self._refresh_rentals).pack(side="left", padx=5)

    def _refresh_rentals(self):
        for row in self.rentals_tv.get_children(): self.rentals_tv.delete(row)
        for r in self.store.rentals.values():
            reader = self.store.readers.get(r.reader_id)
            book   = self.store.books.get(r.book_id)
            rname  = reader.full_name if reader else "?"
            bname  = book.title if book else "?"
            price  = r.calc_price(book, reader) if (book and reader) else 0
            status = "✅ Возвращена" if r.actual_return else "📖 На руках"
            self.rentals_tv.insert("", "end", values=(r.id, rname, bname,
                                                       r.issue_date, r.expected_return,
                                                       price, status))

    def _issue_dialog(self):
        avail = [b for b in self.store.books.values() if b.available]
        if not avail:
            messagebox.showwarning("Нет книг", "Нет доступных книг"); return

        d = tk.Toplevel(self); d.title("Выдача книги"); d.geometry("400x280")

        tk.Label(d, text="Читатель:").grid(row=0, column=0, padx=10, pady=8, sticky="e")
        reader_var = tk.StringVar()
        reader_map = {f"{r.id}: {r.full_name}": r.id for r in self.store.readers.values()}
        ttk.Combobox(d, textvariable=reader_var, values=list(reader_map.keys()),
                     width=30, state="readonly").grid(row=0, column=1, pady=8)

        tk.Label(d, text="Книга:").grid(row=1, column=0, padx=10, pady=8, sticky="e")
        book_var = tk.StringVar()
        book_map = {f"{b.id}: {b.title}": b.id for b in avail}
        ttk.Combobox(d, textvariable=book_var, values=list(book_map.keys()),
                     width=30, state="readonly").grid(row=1, column=1, pady=8)

        tk.Label(d, text="Дата выдачи (дд.мм.гггг):").grid(row=2, column=0, padx=10, pady=8, sticky="e")
        issue_e = tk.Entry(d, width=15)
        issue_e.insert(0, date.today().strftime("%d.%m.%Y"))
        issue_e.grid(row=2, column=1, sticky="w", pady=8)

        tk.Label(d, text="Ожид. возврат (дд.мм.гггг):").grid(row=3, column=0, padx=10, pady=8, sticky="e")
        ret_e = tk.Entry(d, width=15); ret_e.grid(row=3, column=1, sticky="w", pady=8)

        def save():
            if not reader_var.get() or not book_var.get():
                messagebox.showerror("Ошибка", "Выберите читателя и книгу"); return
            try:
                datetime.strptime(issue_e.get(), "%d.%m.%Y")
                datetime.strptime(ret_e.get(), "%d.%m.%Y")
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты (дд.мм.гггг)"); return
            rid = reader_map[reader_var.get()]
            bid = book_map[book_var.get()]
            self.store.add_rental(reader_id=rid, book_id=bid,
                                  issue_date=issue_e.get(), expected_return=ret_e.get())
            self._refresh_rentals(); self._refresh_books(); d.destroy()
            messagebox.showinfo("Успех", "Книга выдана!")

        tk.Button(d, text="Выдать", bg="#16213e", fg="white",
                  command=save).grid(row=4, columnspan=2, pady=12)

    # ── Возврат ──
    def _build_return_tab(self):
        tk.Label(self.tab_return, text="Книги на руках:", font=("Arial", 11, "bold")).pack(pady=8)
        cols = ("ID аренды", "Читатель", "Книга", "Дата выдачи", "Ожид. возврат")
        widths = (80, 200, 200, 110, 110)
        self.return_tv = styled_table(self.tab_return, cols, widths)
        self._refresh_return_list()

        bf = tk.Frame(self.tab_return); bf.pack(pady=6)
        tk.Button(bf, text="↩ Принять возврат", bg="#16213e", fg="white",
                  command=self._return_dialog).pack(side="left", padx=6)
        tk.Button(bf, text="🔄 Обновить", command=self._refresh_return_list).pack(side="left")

    def _refresh_return_list(self):
        for row in self.return_tv.get_children(): self.return_tv.delete(row)
        for r in self.store.rentals.values():
            if not r.actual_return:
                reader = self.store.readers.get(r.reader_id)
                book   = self.store.books.get(r.book_id)
                self.return_tv.insert("", "end",
                    values=(r.id,
                            reader.full_name if reader else "?",
                            book.title if book else "?",
                            r.issue_date, r.expected_return))

    def _return_dialog(self):
        sel = self.return_tv.selection()
        if not sel:
            messagebox.showwarning("Выбор", "Выберите запись из таблицы"); return
        rental_id = int(self.return_tv.item(sel[0])["values"][0])
        rental = self.store.rentals[rental_id]
        book   = self.store.books[rental.book_id]
        reader = self.store.readers[rental.reader_id]

        d = tk.Toplevel(self); d.title("Возврат книги"); d.geometry("380x260")
        tk.Label(d, text=f"Книга: {book.title}", font=("Arial", 11)).pack(pady=5)
        tk.Label(d, text=f"Читатель: {reader.full_name}").pack()

        tk.Label(d, text="Дата возврата (дд.мм.гггг):").pack(pady=5)
        ret_e = tk.Entry(d, width=15)
        ret_e.insert(0, date.today().strftime("%d.%m.%Y"))
        ret_e.pack()

        tk.Label(d, text="Штраф за ущерб (₽, 0 если нет):").pack(pady=5)
        fine_e = tk.Entry(d, width=10); fine_e.insert(0, "0"); fine_e.pack()

        def confirm():
            try:
                ret_date = ret_e.get().strip()
                datetime.strptime(ret_date, "%d.%m.%Y")
                fine = float(fine_e.get())
            except ValueError:
                messagebox.showerror("Ошибка", "Проверьте дату и штраф"); return

            rental.actual_return = ret_date
            price = rental.calc_price(book, reader)
            total = price + fine
            disc  = int(reader.discount() * 100)
            self.store.return_book(rental_id, ret_date, fine)
            self._refresh_return_list(); self._refresh_rentals(); self._refresh_books()
            d.destroy()
            messagebox.showinfo("Квитанция",
                f"Книга принята!\n\n"
                f"Дней проката: {rental.rental_days()}\n"
                f"Стоимость аренды: {price} ₽\n"
                f"Скидка ({reader.category}): {disc}%\n"
                f"Штраф за ущерб: {fine} ₽\n"
                f"────────────────\n"
                f"ИТОГО к оплате: {total} ₽")

        tk.Button(d, text="Подтвердить возврат", bg="#16213e", fg="white",
                  command=confirm).pack(pady=15)

    def on_close(self):
        self.destroy()
        self.login_win.deiconify()


# ──────────────────────────────────────────────
# Окно читателя
# ──────────────────────────────────────────────

class ReaderSelectWindow(tk.Toplevel):
    def __init__(self, login_win, store):
        super().__init__()
        self.login_win = login_win
        self.store = store
        self.title("Вход для читателя")
        self.geometry("380x260")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        tk.Label(self, text="Выберите вашу учётную запись:",
                 font=("Arial", 12)).pack(pady=20)
        var = tk.StringVar()
        reader_map = {f"{r.id}: {r.full_name}": r.id for r in store.readers.values()}
        self.reader_map = reader_map
        self.var = var
        ttk.Combobox(self, textvariable=var, values=list(reader_map.keys()),
                     width=35, state="readonly").pack(pady=8)
        tk.Button(self, text="Войти", bg="#0f3460", fg="white",
                  width=15, command=self.login).pack(pady=12)
        tk.Button(self, text="Назад", command=self.on_close).pack()

    def login(self):
        if not self.var.get():
            messagebox.showerror("Ошибка", "Выберите учётную запись"); return
        rid = self.reader_map[self.var.get()]
        reader = self.store.readers[rid]
        self.destroy()
        ReaderWindow(self.login_win, self.store, reader)

    def on_close(self):
        self.destroy()
        self.login_win.deiconify()


class ReaderWindow(tk.Toplevel):
    def __init__(self, login_win, store, reader: Reader):
        super().__init__()
        self.login_win = login_win
        self.store = store
        self.reader = reader
        self.title(f"Читатель — {reader.full_name}")
        self.geometry("800x520")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        make_header(self, "reader",
                    f"👤 {reader.full_name}  |  Группа: {reader.category}  |  Скидка: {int(reader.discount()*100)}%",
                    self.on_close, HEADER_COLORS["reader"])

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=5, pady=5)

        tab_cat  = tk.Frame(nb); nb.add(tab_cat,  text="📚 Каталог")
        tab_mine = tk.Frame(nb); nb.add(tab_mine, text="📋 Мои книги")

        # Каталог
        cols = ("ID", "Название", "Автор", "Жанр", "Залог (₽)", "Цена/день (₽)", "Доступна")
        widths = (40, 180, 150, 100, 90, 110, 70)
        self.cat_tv = styled_table(tab_cat, cols, widths)
        for b in store.books.values():
            av = "✅ Да" if b.available else "❌ Нет"
            self.cat_tv.insert("", "end", values=(b.id, b.title, b.author, b.genre,
                                                    b.deposit, b.base_price, av))
        tk.Button(tab_cat, text="🔄 Обновить", command=self._refresh_catalog).pack(pady=4)

        # Мои книги
        cols2 = ("Книга", "Дата выдачи", "Ожид. возврат", "Стоимость (₽)", "Статус")
        widths2 = (200, 110, 110, 120, 100)
        self.mine_tv = styled_table(tab_mine, cols2, widths2)
        self._refresh_mine()

    def _refresh_catalog(self):
        for row in self.cat_tv.get_children(): self.cat_tv.delete(row)
        for b in self.store.books.values():
            av = "✅ Да" if b.available else "❌ Нет"
            self.cat_tv.insert("", "end", values=(b.id, b.title, b.author, b.genre,
                                                    b.deposit, b.base_price, av))

    def _refresh_mine(self):
        for row in self.mine_tv.get_children(): self.mine_tv.delete(row)
        for r in self.store.rentals.values():
            if r.reader_id == self.reader.id:
                book   = self.store.books.get(r.book_id)
                price  = r.calc_price(book, self.reader) if book else 0
                status = "✅ Возвращена" if r.actual_return else "📖 На руках"
                self.mine_tv.insert("", "end", values=(
                    book.title if book else "?",
                    r.issue_date, r.expected_return, price, status))

    def on_close(self):
        self.destroy()
        self.login_win.deiconify()


# ──────────────────────────────────────────────
# Панель администратора
# ──────────────────────────────────────────────

class AdminWindow(tk.Toplevel):
    def __init__(self, login_win, store):
        super().__init__()
        self.login_win = login_win
        self.store = store
        self.title("Панель администратора")
        self.geometry("800x560")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        make_header(self, "admin", "⚙️ ПАНЕЛЬ АДМИНИСТРАТОРА", self.on_close, HEADER_COLORS["admin"])

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=5, pady=5)

        tab_stats = tk.Frame(nb); nb.add(tab_stats, text="📊 Статистика")
        tab_io    = tk.Frame(nb); nb.add(tab_io,    text="💾 Импорт/Экспорт")

        self._build_stats_tab(tab_stats)
        self._build_io_tab(tab_io)

    # ── Вкладка Статистика ────────────────────────────────────────────────
    def _build_stats_tab(self, parent):
        stats_frame = tk.LabelFrame(parent, text="Состояние системы", padx=10, pady=10)
        stats_frame.pack(fill="x", padx=12, pady=10)

        books_total = len(self.store.books)
        books_avail = sum(1 for b in self.store.books.values() if b.available)
        readers_cnt = len(self.store.readers)
        rentals_cnt = len(self.store.rentals)
        active_cnt  = sum(1 for r in self.store.rentals.values() if not r.actual_return)

        stats = [
            (f"📖 Книг всего: {books_total}", f"✅ Доступно: {books_avail}"),
            (f"👥 Читателей: {readers_cnt}",  f"📋 Всего аренд: {rentals_cnt}"),
            (f"📖 Сейчас на руках: {active_cnt}", f"💾 Файл: {DATA_FILE}"),
        ]
        for row, (l, r2) in enumerate(stats):
            tk.Label(stats_frame, text=l,  font=("Arial", 10)).grid(row=row, column=0, sticky="w", padx=20, pady=4)
            tk.Label(stats_frame, text=r2, font=("Arial", 10)).grid(row=row, column=1, sticky="w", padx=40, pady=4)

        btn_frame = tk.Frame(parent); btn_frame.pack(pady=10)
        for txt, cmd in [("📊 Отчёт по просроченным", self._overdue_report),
                         ("📈 Отчёт по доходам",       self._income_report)]:
            tk.Button(btn_frame, text=txt, bg="#533483", fg="white",
                      width=30, height=2, command=cmd).pack(pady=5)

    # ── Вкладка Импорт/Экспорт ────────────────────────────────────────────
    def _build_io_tab(self, parent):
        try:
            from data_io import export_json, import_json, export_all, export_report_txt
            self._io_available = True
            self._export_json_fn = export_json
            self._import_json_fn = import_json
            self._export_all_fn  = export_all
            self._export_txt_fn  = export_report_txt
        except ImportError:
            self._io_available = False

        exp_frame = tk.LabelFrame(parent, text="⬆ Экспорт данных", padx=8, pady=8)
        exp_frame.pack(fill="x", padx=12, pady=(10, 4))

        tk.Button(exp_frame, text="📄 Экспорт данных в JSON",
                  bg="#1a5276", fg="white", width=36, height=2,
                  command=self._do_export_json).pack(pady=4)
        tk.Button(exp_frame, text="📦 Экспорт всех форматов (JSON + CSV + TXT)",
                  bg="#1a5276", fg="white", width=36, height=2,
                  command=self._do_export_all).pack(pady=4)
        tk.Button(exp_frame, text="🗂 Создать резервную копию",
                  bg="#1e8449", fg="white", width=36, height=2,
                  command=self._do_backup).pack(pady=4)

        imp_frame = tk.LabelFrame(parent, text="⬇ Импорт данных", padx=8, pady=8)
        imp_frame.pack(fill="x", padx=12, pady=(4, 6))

        tk.Button(imp_frame, text="📂 Импорт данных из JSON",
                  bg="#7d6608", fg="white", width=36, height=2,
                  command=self._do_import_json).pack(pady=4)
        tk.Button(imp_frame, text="🔄 Восстановить из резервной копии",
                  bg="#7d6608", fg="white", width=36, height=2,
                  command=self._do_restore_backup).pack(pady=4)

        log_frame = tk.LabelFrame(parent, text="Журнал операций", padx=6, pady=4)
        log_frame.pack(fill="both", expand=True, padx=12, pady=4)

        self._log = tk.Text(log_frame, height=5, state="disabled",
                            font=("Consolas", 9), bg="#1a1a2e", fg="#aaffaa", wrap="word")
        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self._log.yview)
        self._log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self._log.pack(fill="both", expand=True)
        self._log_write("Система готова к операциям импорта/экспорта.")

    def _log_write(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self._log.configure(state="normal")
        self._log.insert("end", f"[{ts}] {msg}\n")
        self._log.see("end")
        self._log.configure(state="disabled")

    def _do_export_json(self):
        from tkinter.filedialog import asksaveasfilename
        path = asksaveasfilename(defaultextension=".json",
                                 filetypes=[("JSON файл","*.json")],
                                 initialfile="library_export.json",
                                 title="Сохранить JSON")
        if not path: return
        if not self._io_available:
            messagebox.showerror("Ошибка", "Модуль data_io.py не найден"); return
        ok, info = self._export_json_fn(self.store, path)
        if ok:
            self._log_write(f"✅ Экспорт JSON: {path}")
            messagebox.showinfo("Экспорт", f"Данные экспортированы в:\n{path}")
        else:
            self._log_write(f"❌ Ошибка: {info}")
            messagebox.showerror("Ошибка", info)

    def _do_export_all(self):
        from tkinter.filedialog import askdirectory
        folder = askdirectory(title="Выберите папку для экспорта")
        if not folder: return
        if not self._io_available:
            messagebox.showerror("Ошибка", "Модуль data_io.py не найден"); return
        results = self._export_all_fn(self.store, folder)
        ok_cnt = sum(1 for ok, _ in results.values() if ok)
        for label, (ok, info) in results.items():
            self._log_write(f"{'✅' if ok else '❌'} {label}: {os.path.basename(info) if ok else info}")
        messagebox.showinfo("Экспорт завершён",
                            f"Успешно: {ok_cnt}/{len(results)} файлов\nПапка: {folder}")

    def _do_backup(self):
        import shutil
        ts    = datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"backup_{ts}.json")
        if os.path.exists(DATA_FILE):
            shutil.copy(DATA_FILE, fname)
            self._log_write(f"✅ Резервная копия: {os.path.basename(fname)}")
            messagebox.showinfo("Резервная копия", f"Данные сохранены:\n{fname}")
        else:
            self._log_write("❌ Файл данных не найден")
            messagebox.showwarning("Предупреждение", "Файл данных не найден")

    def _do_import_json(self):
        from tkinter.filedialog import askopenfilename
        path = askopenfilename(filetypes=[("JSON файл","*.json")],
                               title="Выбрать JSON для импорта")
        if not path: return
        if not self._io_available:
            messagebox.showerror("Ошибка", "Модуль data_io.py не найден"); return
        confirm = messagebox.askyesno("Подтверждение импорта",
                                      "⚠ Импорт заменит все текущие данные!\nПродолжить?")
        if not confirm:
            self._log_write(f"⚠ Импорт отменён: {os.path.basename(path)}")
            messagebox.showinfo("Импорт отменён",
                                "Импорт данных был отменён.\nТекущие данные остались без изменений.")
            return
        ok, msg = self._import_json_fn(self.store, path)
        if ok:
            self._log_write(f"✅ Импорт успешен: {msg}")
            messagebox.showinfo("Импорт", f"Данные загружены:\n{msg}")
        else:
            self._log_write(f"❌ Ошибка импорта: {msg}")
            messagebox.showerror("Ошибка импорта", msg)

    def _do_restore_backup(self):
        from tkinter.filedialog import askopenfilename
        path = askopenfilename(filetypes=[("JSON резервная копия","backup_*.json"),
                                          ("JSON файл","*.json")],
                               title="Выбрать резервную копию")
        if not path: return
        if not self._io_available:
            messagebox.showerror("Ошибка", "Модуль data_io.py не найден"); return
        confirm = messagebox.askyesno("Восстановление",
                                      f"⚠ Текущие данные будут заменены!\nВосстановить из:\n{os.path.basename(path)}?")
        if not confirm:
            self._log_write(f"⚠ Восстановление отменено: {os.path.basename(path)}")
            messagebox.showinfo("Восстановление отменено",
                                "Восстановление из резервной копии было отменено.\nТекущие данные остались без изменений.")
            return
        ok, msg = self._import_json_fn(self.store, path)
        if ok:
            self._log_write(f"✅ Восстановление успешно: {msg}")
            messagebox.showinfo("Восстановление", f"Данные восстановлены:\n{msg}")
        else:
            self._log_write(f"❌ Ошибка: {msg}")
            messagebox.showerror("Ошибка", msg)

    def _overdue_report(self):
        today = date.today()
        overdue = []
        for r in self.store.rentals.values():
            if not r.actual_return:
                exp = datetime.strptime(r.expected_return, "%d.%m.%Y").date()
                if exp < today:
                    reader = self.store.readers.get(r.reader_id)
                    book   = self.store.books.get(r.book_id)
                    days   = (today - exp).days
                    overdue.append(f"  • {book.title if book else '?'} — {reader.full_name if reader else '?'} "
                                   f"(просрочено {days} дн.)")
        if overdue:
            messagebox.showinfo("Просроченные книги", "\n".join(overdue))
        else:
            messagebox.showinfo("Просроченные книги", "Просроченных книг нет ✅")

    def _income_report(self):
        total = 0.0
        for r in self.store.rentals.values():
            if r.actual_return:
                book   = self.store.books.get(r.book_id)
                reader = self.store.readers.get(r.reader_id)
                if book and reader:
                    total += r.calc_price(book, reader) + r.fine
        messagebox.showinfo("Доход", f"Общий доход от проката: {total:.2f} ₽")

    def on_close(self):
        self.destroy()
        self.login_win.deiconify()


# ──────────────────────────────────────────────
# Точка входа
# ──────────────────────────────────────────────

if __name__ == "__main__":
    import traceback
    try:
        app = LoginWindow()
        app.mainloop()
    except Exception as e:
        error_text = traceback.format_exc()
        log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(error_text)
        try:
            import tkinter.messagebox as mb
            import tkinter as _tk
            root = _tk.Tk(); root.withdraw()
            mb.showerror("Ошибка запуска",
                         f"Подробности в файле error.log:\n\n{error_text[:500]}")
            root.destroy()
        except Exception:
            pass
