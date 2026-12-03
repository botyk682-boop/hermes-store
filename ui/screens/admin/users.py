# -*- coding: utf-8 -*-
"""Администрирование: пользователи (создание, изменение, удаление,
сброс пароля, активация). Только роль «admin»."""
import tkinter as tk
from tkinter import ttk, messagebox

from ... import theme
from ...widgets import PlaceholderEntry, Table
from ..base import PanelScreen


class AdminUsersScreen(PanelScreen):
    key = "admin_users"
    title = "Пользователи"
    subtitle = "Управление учётными записями и ролями"
    crumbs = (("Главная", "home"), ("Администрирование", None), ("Пользователи", None))
    roles = ("admin",)

    def build(self):
        self.search = PlaceholderEntry(self.tools, placeholder="Логин или ФИО…",
                                       width=18, on_return=self.refresh)
        self.search.pack(side="left", padx=(0, 6))

        self.role_var = tk.StringVar(value="Все роли")
        box = ttk.Combobox(self.tools, textvariable=self.role_var, state="readonly",
                           width=14, font=theme.FONTS["body"])
        box["values"] = ["Все роли", "Администратор", "Пользователь"]
        box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        box.pack(side="left", padx=(0, 8))

        self.tool_button("Добавить", self._add, kind="primary")
        self.tool_button("Изменить", self._edit)
        self.tool_button("Пароль", self._reset_password)
        self.tool_button("Удалить", self._delete, kind="danger")
        self.tool_button("Вкл/Выкл", self._toggle_active)

        self.table = Table(self.body, columns=[
            ("id", "ID", 50, "w"),
            ("login", "Логин", 120, "w"),
            ("full_name", "ФИО", 260, "w"),
            ("role_name", "Роль", 130, "w"),
            ("active", "Активен", 80, "center"),
            ("orders_count", "Заказов", 80, "e"),
            ("created_at", "Создан", 120, "w"),
        ], height=15, on_double=self._edit)
        self.table.pack(fill="both", expand=True)
        self.table.set_row_tag_color("blocked", theme.COLORS["panel"], theme.COLORS["muted"])

    # ------------------------------------------------------------------ данные
    def refresh(self):
        where, params = [], []
        q = self.search.get()
        if q:
            where.append("(u.login LIKE ? OR u.full_name LIKE ?)")
            params += [f"%{q}%"] * 2
        role = self.role_var.get()
        if role != "Все роли":
            where.append("r.name = ?")
            params.append("admin" if role == "Администратор" else "user")
        rows = self.db.query(
            "SELECT u.id, u.login, u.full_name, u.created_at, u.is_active, "
            "       r.name AS role_name, "
            "       (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.id) AS orders_count "
            "FROM users u JOIN roles r ON r.id = u.role_id "
            + ("WHERE " + " AND ".join(where) + " " if where else "")
            + "ORDER BY u.id", tuple(params))
        for r in rows:
            r["role_name"] = "Администратор" if r["role_name"] == "admin" else "Пользователь"
            r["active"] = "Да" if r["is_active"] else "Нет"
            r["created_at"] = theme.fmt_dt(r["created_at"], with_time=False)
        self.table.set_rows(rows)
        self._rows_by_id = {str(r["id"]): r for r in rows}

    def _selected(self):
        row = self.table.selected()
        if not row:
            self.app.toast.show("Выберите пользователя в таблице", "info")
            return None
        return self._rows_by_id.get(row["id"])

    # ------------------------------------------------------------------ действия
    def _add(self):
        from ...dialogs import UserDialog
        UserDialog(self.app, self, None)

    def _edit(self, _row=None):
        row = self._selected()
        if row:
            from ...dialogs import UserDialog
            UserDialog(self.app, self, row)

    def _reset_password(self):
        row = self._selected()
        if row:
            from ...dialogs import PasswordDialog
            PasswordDialog(self.app, self, row)

    def _toggle_active(self):
        row = self._selected()
        if not row:
            return
        if row["id"] == self.user["id"]:
            messagebox.showerror("Ограничение", "Нельзя деактивировать себя", parent=self)
            return
        new_state = 0 if row["is_active"] else 1
        self.db.execute("UPDATE users SET is_active = ? WHERE id = ?",
                        (new_state, row["id"]))
        self.db.log_action(self.user["id"],
                           "ПОЛЬЗОВАТЕЛЬ_АКТИВИРОВАН" if new_state else "ПОЛЬЗОВАТЕЛЬ_ЗАБЛОКИРОВАН",
                           row["login"])
        self.app.toast.show(
            f"{row['login']}: {'активирован' if new_state else 'заблокирован'}", "info")
        self.refresh()

    def _delete(self):
        row = self._selected()
        if not row:
            return
        if row["id"] == self.user["id"]:
            messagebox.showerror("Ограничение", "Нельзя удалить собственную учётную запись",
                                 parent=self)
            return
        if int(row["orders_count"]) > 0:
            messagebox.showwarning(
                "Удаление невозможно",
                f"У пользователя {row['orders_count']} заказов (внешний ключ orders.user_id).\n"
                "Используйте блокировку вместо удаления.", parent=self)
            return
        if not messagebox.askyesno(
            "Подтверждение удаления",
            f"Удалить пользователя «{row['login']}» ({row['full_name']})?\n"
            "Действие необратимо.", icon="warning", parent=self):
            return
        self.db.execute("DELETE FROM users WHERE id = ?", (row["id"],))
        self.db.log_action(self.user["id"], "ПОЛЬЗОВАТЕЛЬ_УДАЛЁН", row["login"])
        self.app.toast.show("Пользователь удалён", "info")
        self.refresh()
