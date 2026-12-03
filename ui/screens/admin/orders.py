# -*- coding: utf-8 -*-
"""Администрирование: заказы — смена статуса с корректной работой склада."""
import tkinter as tk
from tkinter import ttk, messagebox

from ... import theme
from ...widgets import PlaceholderEntry, Table
from ..base import PanelScreen


class AdminOrdersScreen(PanelScreen):
    key = "admin_orders"
    title = "Заказы"
    subtitle = "Все заказы магазина: статусы, детали, склад"
    crumbs = (("Главная", "home"), ("Администрирование", None), ("Заказы", None))
    roles = ("admin",)

    def build(self):
        self.search = PlaceholderEntry(self.tools, placeholder="№ заказа или логин…",
                                       width=18, on_return=self.refresh)
        self.search.pack(side="left", padx=(0, 6))

        self.status_filter = tk.StringVar(value="Все статусы")
        box = ttk.Combobox(self.tools, textvariable=self.status_filter, state="readonly",
                           width=16, font=theme.FONTS["body"])
        box["values"] = ["Все статусы"] + [
            r["name"] for r in self.db.query("SELECT name FROM statuses ORDER BY id")]
        box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        box.pack(side="left", padx=(0, 8))

        self.tool_button("Детали", self._details)
        self.tool_button("Обновить", self.refresh)

        # панель смены статуса
        bar = tk.Frame(self.body, bg=theme.COLORS["panel"])
        bar.pack(fill="x", pady=(0, 8))
        tk.Label(bar, text="Новый статус выбранного заказа:", bg=theme.COLORS["panel"],
                 fg=theme.COLORS["muted"], font=theme.FONTS["small_b"]).pack(side="left")
        self.new_status = tk.StringVar(value="Новый")
        self.status_box = ttk.Combobox(bar, textvariable=self.new_status, state="readonly",
                                       width=18, font=theme.FONTS["body"])
        self.status_box["values"] = [
            r["name"] for r in self.db.query("SELECT name FROM statuses ORDER BY id")]
        self.status_box.pack(side="left", padx=8)
        self.tool_button_on(bar, "Применить", self._apply_status, kind="gold")

        self.table = Table(self.body, columns=[
            ("id", "№", 60, "w"),
            ("created_at", "Дата", 130, "w"),
            ("login", "Покупатель", 130, "w"),
            ("status_name", "Статус", 130, "w"),
            ("items_count", "Позиций", 80, "e"),
            ("total", "Сумма", 120, "e"),
        ], height=14, on_double=self._details)
        self.table.pack(fill="both", expand=True)
        for status, color in [
            ("Новый", theme.COLORS["orange"]),
            ("Обрабатывается", theme.COLORS["gold"]),
            ("Отправлен", theme.COLORS["success"]),
            ("Завершён", theme.COLORS["muted"]),
            ("Отменён", theme.COLORS["danger"]),
        ]:
            self.table.set_row_tag_color(status, theme.COLORS["panel"], color)

    def tool_button_on(self, parent, text, command, kind="secondary"):
        from ...widgets import AnimatedButton
        btn = AnimatedButton(parent, text=text, command=command, kind=kind, size="sm")
        btn.pack(side="left")
        return btn

    # ------------------------------------------------------------------ данные
    def refresh(self):
        where, params = [], []
        q = self.search.get()
        if q:
            where.append("(CAST(o.id AS TEXT) LIKE ? OR u.login LIKE ?)")
            params += [f"%{q}%", f"%{q}%"]
        if self.status_filter.get() != "Все статусы":
            where.append("s.name = ?")
            params.append(self.status_filter.get())
        rows = self.db.query(
            "SELECT o.id, o.created_at, o.total, u.login, s.name AS status_name, "
            "  (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS items_count "
            "FROM orders o JOIN users u ON u.id = o.user_id "
            "JOIN statuses s ON s.id = o.status_id "
            + ("WHERE " + " AND ".join(where) + " " if where else "")
            + "ORDER BY o.id DESC", tuple(params))
        for r in rows:
            r["created_at"] = theme.fmt_dt(r["created_at"])
            r["total"] = theme.fmt_money(r["total"])
        self.table.set_rows(rows, tag_key="status_name")
        self._rows_by_id = {str(r["id"]): r for r in rows}

    def _selected(self):
        row = self.table.selected()
        if not row:
            self.app.toast.show("Выберите заказ в таблице", "info")
            return None
        return self._rows_by_id.get(row["id"])

    # ------------------------------------------------------------------ действия
    def _details(self, _row=None):
        row = self._selected()
        if row:
            from ...dialogs import OrderDetailsWindow
            OrderDetailsWindow(self.app, int(row["id"]))

    def _apply_status(self):
        row = self._selected()
        if not row:
            return
        new_status = self.new_status.get()
        old_status = row["status_name"]
        if new_status == old_status:
            self.app.toast.show("Статус не изменился", "info")
            return

        if new_status == "Отменён" and old_status != "Отменён":
            if not messagebox.askyesno(
                "Отмена заказа",
                f"Перевести заказ №{row['id']} в статус «Отменён»?\n"
                "Товары вернутся на склад.", icon="warning", parent=self):
                return
            self.db.restore_order_stock(int(row["id"]))
        elif old_status == "Отменён" and new_status != "Отменён":
            ok, message = self.db.consume_order_stock(int(row["id"]))
            if not ok:
                messagebox.showerror("Недостаточно товара", message, parent=self)
                return

        self.db.execute(
            "UPDATE orders SET status_id = (SELECT id FROM statuses WHERE name = ?) "
            "WHERE id = ?", (new_status, int(row["id"])))
        self.db.log_action(self.user["id"], "СТАТУС_ЗАКАЗА",
                           f"Заказ №{row['id']}: {old_status} → {new_status}")
        self.app.toast.show(f"Заказ №{row['id']}: статус «{new_status}»", "success")
        self.refresh()
