# -*- coding: utf-8 -*-
"""Диалоговые окна HERMES (отдельные Toplevel-окна, требование №5).

    UserDialog          — создание/редактирование пользователя;
    PasswordDialog      — сброс пароля;
    ProductDialog       — создание/редактирование товара;
    CategoriesDialog    — управление справочником категорий;
    OrderDetailsWindow  — состав заказа.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from core.security import (
    v_login, v_password, v_price, v_stock, v_required,
    hash_password, parse_price, parse_int,
)
from . import theme
from .anim import fade_window
from .widgets import AnimatedButton, Field, Table


class BaseDialog(tk.Toplevel):
    """Базовое модальное окно: шапка, тело, подвал, плавное появление."""

    def __init__(self, app, title, width=480, height=560):
        super().__init__(app)
        self.app = app
        self.db = app.db
        self.title(f"HERMES — {title}")
        self.configure(bg=theme.COLORS["panel"])
        self.resizable(False, False)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        head = tk.Frame(self, bg=theme.COLORS["header"], height=52)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text=title, bg=theme.COLORS["header"], fg=theme.COLORS["cream"],
                 font=theme.FONTS["h3"]).pack(side="left", padx=20)
        tk.Label(head, text="HERMES", bg=theme.COLORS["header"], fg=theme.COLORS["orange"],
                 font=theme.FONTS["small_b"]).pack(side="right", padx=20)

        self.body = tk.Frame(self, bg=theme.COLORS["panel"])
        self.body.pack(fill="both", expand=True, padx=22, pady=14)

        self.footer = tk.Frame(self, bg=theme.COLORS["panel"])
        self.footer.pack(fill="x", padx=22, pady=(0, 16))

        self.geometry(f"{width}x{height}")
        self._center(width, height)
        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        fade_window(self, 0.0, 1.0, 200)
        self.bind("<Escape>", lambda e: self.destroy())

    def _center(self, w, h):
        self.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - w) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - h) // 3
        self.geometry(f"+{max(0, x)}+{max(0, y)}")

    def add_buttons(self, on_save, save_text="Сохранить"):
        AnimatedButton(self.footer, "Отмена", self.destroy, kind="secondary",
                       size="md").pack(side="right", padx=(8, 0))
        AnimatedButton(self.footer, save_text, on_save, kind="primary",
                       size="md").pack(side="right")


# --------------------------------------------------------------------- пользователь
class UserDialog(BaseDialog):
    def __init__(self, app, screen, user_row=None):
        self.screen = screen
        self.user_row = user_row
        editing = user_row is not None
        super().__init__(app, "Пользователь: " + user_row["login"] if editing
                         else "Новый пользователь", width=480, height=620)
        self._build(editing)
        self.add_buttons(self._save)

    def _build(self, editing):
        self.f_login = Field(self.body, "Логин (латиница, цифры, _)",
                             validator=v_login)
        self.f_login.pack(fill="x", pady=6)
        self.f_name = Field(self.body, "ФИО",
                            validator=lambda v: v_required(v, "ФИО", 5, 100))
        self.f_name.pack(fill="x", pady=6)

        tk.Label(self.body, text="Роль", bg=theme.COLORS["panel"],
                 fg=theme.COLORS["muted"], font=theme.FONTS["small_b"]).pack(anchor="w")
        self.role_var = tk.StringVar(value="Пользователь")
        roles = ttk.Combobox(self.body, textvariable=self.role_var, state="readonly",
                             values=["Пользователь", "Администратор"],
                             font=theme.FONTS["body"])
        roles.pack(fill="x", pady=(2, 8))

        self.f_password = Field(
            self.body,
            "Пароль" + (" (оставьте пустым — не менять)" if editing else " (минимум 6 символов)"),
            validator=(lambda v: None if (editing and not v) else v_password(v)),
            show="•",
        )
        self.f_password.pack(fill="x", pady=6)

        self.active_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            self.body, text="Активен (может входить в систему)", variable=self.active_var,
            bg=theme.COLORS["panel"], fg=theme.COLORS["text"],
            activebackground=theme.COLORS["panel"], activeforeground=theme.COLORS["cream"],
            selectcolor=theme.COLORS["entry_bg"], font=theme.FONTS["body"],
        ).pack(anchor="w", pady=(10, 0))

        if editing:
            self.f_login.set(self.user_row["login"])
            self.f_name.set(self.user_row["full_name"])
            self.role_var.set("Администратор" if self.user_row["role_id"] == 1
                              else "Пользователь")
            self.active_var.set(bool(self.user_row["is_active"]))
            self.f_login.focus()

    def _save(self):
        ok = self.f_login.validate()
        ok = self.f_name.validate() and ok
        ok = self.f_password.validate() and ok
        if not ok:
            return
        role_id = 1 if self.role_var.get() == "Администратор" else 2
        active = 1 if self.active_var.get() else 0
        db, me = self.app.db, self.app.user

        # нельзя снять с себя роль администратора / деактивировать себя
        if self.user_row and self.user_row["id"] == me["id"]:
            if role_id != 1 or not active:
                messagebox.showerror("Ограничение", "Нельзя снять права администратора "
                                     "или деактивировать собственную учётную запись.",
                                     parent=self)
                return

        try:
            if self.user_row:
                db.execute(
                    "UPDATE users SET login=?, full_name=?, role_id=?, is_active=? WHERE id=?",
                    (self.f_login.get(), self.f_name.get(), role_id, active,
                     self.user_row["id"]))
                if self.f_password.get():
                    digest, salt = hash_password(self.f_password.get())
                    db.execute("UPDATE users SET password_hash=?, salt=? WHERE id=?",
                               (digest, salt, self.user_row["id"]))
                db.log_action(me["id"], "ПОЛЬЗОВАТЕЛЬ_ИЗМЕНЁН", self.f_login.get())
                self.app.toast.show("Пользователь обновлён", "success")
            else:
                if db.one("SELECT id FROM users WHERE login = ?", (self.f_login.get(),)):
                    messagebox.showerror("Ошибка", "Такой логин уже существует", parent=self)
                    return
                digest, salt = hash_password(self.f_password.get())
                db.execute(
                    "INSERT INTO users (login, password_hash, salt, full_name, role_id, "
                    "is_active, created_at) VALUES (?,?,?,?,?,?,datetime('now','localtime'))",
                    (self.f_login.get(), digest, salt, self.f_name.get(), role_id, active))
                db.log_action(me["id"], "ПОЛЬЗОВАТЕЛЬ_СОЗДАН", self.f_login.get())
                self.app.toast.show("Пользователь создан", "success")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Ошибка", str(e), parent=self)
            return
        self.screen.refresh()
        self.destroy()


class PasswordDialog(BaseDialog):
    """Быстрый сброс пароля пользователя (только администратор)."""

    def __init__(self, app, screen, user_row):
        self.screen = screen
        self.user_row = user_row
        super().__init__(app, f"Сброс пароля: {user_row['login']}", width=440, height=280)
        tk.Label(self.body, text=user_row["full_name"], bg=theme.COLORS["panel"],
                 fg=theme.COLORS["cream"], font=theme.FONTS["body_b"]).pack(anchor="w")
        tk.Label(self.body, text="Новый пароль будет сохранён в виде хэша (PBKDF2).",
                 bg=theme.COLORS["panel"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(anchor="w", pady=(2, 10))
        self.f_password = Field(self.body, "Новый пароль", validator=v_password, show="•")
        self.f_password.pack(fill="x")
        self.f_password.focus()
        self.add_buttons(self._save, "Сбросить")

    def _save(self):
        if not self.f_password.validate():
            return
        digest, salt = hash_password(self.f_password.get())
        self.app.db.execute("UPDATE users SET password_hash=?, salt=? WHERE id=?",
                            (digest, salt, self.user_row["id"]))
        self.app.db.log_action(self.app.user["id"], "ПАРОЛЬ_СБРОШЕН",
                               self.user_row["login"])
        self.app.toast.show("Пароль обновлён", "success")
        self.destroy()


# --------------------------------------------------------------------- товар
class ProductDialog(BaseDialog):
    def __init__(self, app, screen, product_row=None):
        self.screen = screen
        self.product_row = product_row
        editing = product_row is not None
        super().__init__(app, "Товар: " + product_row["name"] if editing
                         else "Новый товар", width=520, height=680)
        self._build(editing)
        self.add_buttons(self._save)

    def _build(self, editing):
        self.f_name = Field(self.body, "Название товара",
                            validator=lambda v: v_required(v, "Название", 3, 100))
        self.f_name.pack(fill="x", pady=5)

        tk.Label(self.body, text="Категория", bg=theme.COLORS["panel"],
                 fg=theme.COLORS["muted"], font=theme.FONTS["small_b"]).pack(anchor="w")
        self.categories = self.app.db.query("SELECT id, name FROM categories ORDER BY name")
        self.cat_var = tk.StringVar()
        box = ttk.Combobox(self.body, textvariable=self.cat_var, state="readonly",
                           values=[c["name"] for c in self.categories],
                           font=theme.FONTS["body"])
        box.pack(fill="x", pady=(2, 8))

        self.f_price = Field(self.body, "Цена, Br", validator=v_price)
        self.f_price.pack(fill="x", pady=5)
        self.f_stock = Field(self.body, "Остаток на складе, шт.", validator=v_stock)
        self.f_stock.pack(fill="x", pady=5)

        tk.Label(self.body, text="Описание", bg=theme.COLORS["panel"],
                 fg=theme.COLORS["muted"], font=theme.FONTS["small_b"]).pack(anchor="w")
        self.desc = tk.Text(self.body, height=5, bg=theme.COLORS["entry_bg"],
                            fg=theme.COLORS["text"], insertbackground=theme.COLORS["cream"],
                            relief="flat", bd=0, font=theme.FONTS["body"],
                            highlightthickness=1, highlightbackground=theme.COLORS["line"],
                            highlightcolor=theme.COLORS["orange"], wrap="word")
        self.desc.pack(fill="x", pady=(2, 4))

        if editing:
            self.f_name.set(self.product_row["name"])
            self.cat_var.set(self.product_row["category_name"])
            self.f_price.set(str(self.product_row["price"]))
            self.f_stock.set(str(self.product_row["stock"]))
            self.desc.insert("1.0", self.product_row["description"] or "")
        else:
            self.cat_var.set(self.categories[0]["name"] if self.categories else "")
            self.f_stock.set("0")
        self.f_name.focus()

    def _save(self):
        ok = self.f_name.validate()
        ok = self.f_price.validate() and ok
        ok = self.f_stock.validate() and ok
        if not ok:
            return
        category = next((c for c in self.categories if c["name"] == self.cat_var.get()), None)
        if not category:
            messagebox.showerror("Ошибка", "Выберите категорию", parent=self)
            return
        values = (
            self.f_name.get(), category["id"], parse_price(self.f_price.get()),
            parse_int(self.f_stock.get()), self.desc.get("1.0", "end").strip(),
        )
        db = self.app.db
        try:
            if self.product_row:
                db.execute(
                    "UPDATE products SET name=?, category_id=?, price=?, stock=?, "
                    "description=? WHERE id=?", values + (self.product_row["id"],))
                db.log_action(self.app.user["id"], "ТОВАР_ИЗМЕНЁН", self.f_name.get())
                self.app.toast.show("Товар обновлён", "success")
            else:
                db.execute(
                    "INSERT INTO products (name, category_id, price, stock, description, "
                    "created_at) VALUES (?,?,?,?,?,datetime('now','localtime'))", values)
                db.log_action(self.app.user["id"], "ТОВАР_ДОБАВЛЕН", self.f_name.get())
                self.app.toast.show("Товар добавлен", "success")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Ошибка", str(e), parent=self)
            return
        self.screen.refresh()
        self.destroy()


# --------------------------------------------------------------------- категории
class CategoriesDialog(BaseDialog):
    def __init__(self, app, screen):
        self.screen = screen
        super().__init__(app, "Справочник категорий", width=520, height=560)
        self._build()
        self.add_buttons(self._add, "Добавить категорию")
        self.refresh()

    def _build(self):
        self.f_name = Field(self.body, "Название категории (для добавления/переименования)",
                            validator=lambda v: v_required(v, "Название", 2, 60))
        self.f_name.pack(fill="x", pady=(0, 8))
        row = tk.Frame(self.body, bg=theme.COLORS["panel"])
        row.pack(fill="x", pady=(0, 8))
        AnimatedButton(row, "Переименовать выбранную", self._rename,
                       kind="secondary", size="sm").pack(side="left")
        AnimatedButton(row, "Удалить выбранную", self._delete,
                       kind="danger", size="sm").pack(side="left", padx=8)
        self.table = Table(self.body, columns=[
            ("name", "Категория", 260, "w"),
            ("products", "Товаров", 90, "e"),
        ], height=10)
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        rows = self.db.query(
            "SELECT c.id, c.name, COUNT(p.id) AS products FROM categories c "
            "LEFT JOIN products p ON p.category_id = c.id "
            "GROUP BY c.id ORDER BY c.name")
        self.table.set_rows(rows)

    def _add(self):
        if not self.f_name.validate():
            return
        name = self.f_name.get()
        if self.db.one("SELECT id FROM categories WHERE name = ?", (name,)):
            messagebox.showerror("Ошибка", "Категория уже существует", parent=self)
            return
        self.db.execute("INSERT INTO categories (name, description) VALUES (?, '')", (name,))
        self.db.log_action(self.app.user["id"], "КАТЕГОРИЯ_ДОБАВЛЕНА", name)
        self.f_name.set("")
        self.refresh()
        self.screen.refresh()
        self.app.toast.show("Категория добавлена", "success")

    def _selected(self):
        row = self.table.selected()
        return row if row else None

    def _rename(self):
        row = self._selected()
        if not row:
            self.app.toast.show("Выберите категорию в таблице", "error")
            return
        if not self.f_name.validate():
            return
        new_name = self.f_name.get()
        self.db.execute("UPDATE categories SET name = ? WHERE id = ?", (new_name, row["id"]))
        self.db.log_action(self.app.user["id"], "КАТЕГОРИЯ_ИЗМЕНЕНА",
                           f"{row['name']} → {new_name}")
        self.f_name.set("")
        self.refresh()
        self.screen.refresh()
        self.app.toast.show("Категория переименована", "success")

    def _delete(self):
        row = self._selected()
        if not row:
            self.app.toast.show("Выберите категорию в таблице", "error")
            return
        if int(row["products"]) > 0:
            messagebox.showerror(
                "Нельзя удалить",
                f"В категории «{row['name']}» {row['products']} товаров.\n"
                "Сначала перенесите или удалите их.", parent=self)
            return
        if not messagebox.askyesno("Подтверждение",
                                   f"Удалить категорию «{row['name']}»?",
                                   icon="warning", parent=self):
            return
        self.db.execute("DELETE FROM categories WHERE id = ?", (row["id"],))
        self.db.log_action(self.app.user["id"], "КАТЕГОРИЯ_УДАЛЕНА", row["name"])
        self.refresh()
        self.screen.refresh()
        self.app.toast.show("Категория удалена", "info")


# --------------------------------------------------------------------- детали заказа
class OrderDetailsWindow(BaseDialog):
    def __init__(self, app, order_id):
        self.order_id = order_id
        super().__init__(app, f"Заказ №{order_id}", width=760, height=600)
        self._build()
        AnimatedButton(self.footer, "Закрыть", self.destroy, kind="secondary",
                       size="md").pack(side="right")

    def _build(self):
        order = self.app.db.one(
            "SELECT o.*, u.login, u.full_name, s.name AS status_name FROM orders o "
            "JOIN users u ON u.id = o.user_id JOIN statuses s ON s.id = o.status_id "
            "WHERE o.id = ?", (self.order_id,))
        if not order:
            tk.Label(self.body, text="Заказ не найден", bg=theme.COLORS["panel"],
                     fg=theme.COLORS["danger"], font=theme.FONTS["body"]).pack()
            return
        info = tk.Frame(self.body, bg=theme.COLORS["panel"])
        info.pack(fill="x", pady=(0, 10))
        for label, value in [
            ("Дата", theme.fmt_dt(order["created_at"])),
            ("Покупатель", f"{order['full_name']} ({order['login']})"),
            ("Статус", order["status_name"]),
            ("Сумма", theme.fmt_money(order["total"])),
        ]:
            line = tk.Frame(info, bg=theme.COLORS["panel"])
            line.pack(fill="x", pady=2)
            tk.Label(line, text=label, bg=theme.COLORS["panel"], fg=theme.COLORS["muted"],
                     font=theme.FONTS["small_b"], width=14, anchor="w").pack(side="left")
            tk.Label(line, text=value, bg=theme.COLORS["panel"], fg=theme.COLORS["text"],
                     font=theme.FONTS["body"]).pack(side="left")

        items = self.app.db.query(
            "SELECT oi.id, p.name, c.name AS category_name, oi.price, oi.quantity, "
            "  oi.price * oi.quantity AS line_sum "
            "FROM order_items oi JOIN products p ON p.id = oi.product_id "
            "JOIN categories c ON c.id = p.category_id WHERE oi.order_id = ?",
            (self.order_id,))
        rows = [{
            "id": it["id"], "name": it["name"], "category_name": it["category_name"],
            "price": theme.fmt_money(it["price"]), "quantity": it["quantity"],
            "line_sum": theme.fmt_money(it["line_sum"]),
        } for it in items]
        table = Table(self.body, columns=[
            ("name", "Товар", 300, "w"),
            ("category_name", "Категория", 160, "w"),
            ("price", "Цена", 110, "e"),
            ("quantity", "Кол-во", 80, "e"),
            ("line_sum", "Сумма", 120, "e"),
        ], height=10)
        table.pack(fill="both", expand=True)
        table.set_rows(rows)
