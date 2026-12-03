# -*- coding: utf-8 -*-
"""Мои заказы: список, фильтр по статусу, детали, отмена нового заказа."""
import tkinter as tk
from tkinter import ttk, messagebox

from .. import theme
from ..widgets import Table, AnimatedButton
from .base import PanelScreen


class MyOrdersScreen(PanelScreen):
    key = "myorders"
    title = "Мои заказы"
    subtitle = "История покупок: просмотр, детали, отмена"
    crumbs = (("Главная", "home"), ("Мои заказы", None))

    def build(self):
        self.status_var = tk.StringVar(value="Все статусы")
        box = ttk.Combobox(self.tools, textvariable=self.status_var, state="readonly",
                           width=18, font=theme.FONTS["body"])
        box["values"] = ["Все статусы"] + [
            r["name"] for r in self.db.query("SELECT name FROM statuses ORDER BY id")
        ]
        box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        box.pack(side="left", padx=(0, 8))

        self.btn_details = self.tool_button("Детали заказа", self._details)
        self.btn_cancel = self.tool_button("Отменить заказ", self._cancel, kind="danger")
        self.tool_button("Обновить", self.refresh)

        self.table = Table(
            self.body,
            columns=[
                ("id", "№", 60, "w"),
                ("created_at", "Дата", 140, "w"),
                ("status_name", "Статус", 150, "w"),
                ("items_count", "Позиций", 80, "e"),
                ("total", "Сумма", 120, "e"),
            ],
            height=16,
            on_select=self._toggle_buttons,
            on_double=self._details,
        )
        self.table.pack(fill="both", expand=True)
        self.table.set_row_tag_color("Новый", theme.COLORS["panel"], theme.COLORS["orange"])
        self.table.set_row_tag_color("Отправлен", theme.COLORS["panel"], theme.COLORS["success"])
        self.table.set_row_tag_color("Отменён", theme.COLORS["panel"], theme.COLORS["danger"])
        self.table.set_row_tag_color("Завершён", theme.COLORS["panel"], theme.COLORS["muted"])

    # ------------------------------------------------------------------ данные
    def _fetch(self):
        where, params = "", (self.user["id"],)
        if self.status_var.get() != "Все статусы":
            where = "AND s.name = ?"
            params = (self.user["id"], self.status_var.get())
        return self.db.query(
            "SELECT o.id, o.created_at, s.name AS status_name, o.total, "
            "  (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS items_count "
            "FROM orders o JOIN statuses s ON s.id = o.status_id "
            f"WHERE o.user_id = ? {where} ORDER BY o.id DESC",
            params,
        )

    def refresh(self):
        rows = self._fetch()
        for r in rows:
            r["created_at"] = theme.fmt_dt(r["created_at"])
            r["total"] = theme.fmt_money(r["total"])
        self.table.set_rows(rows, tag_key="status_name")
        self._toggle_buttons(None)

    # ------------------------------------------------------------------ действия
    def _selected_id(self):
        row = self.table.selected()
        return int(row["id"]) if row else None

    def _toggle_buttons(self, _event=None):
        row = self.table.selected()
        can_cancel = bool(row) and row["status_name"] == "Новый"
        self.btn_cancel.configure(
            state="normal" if can_cancel else "disabled",
            cursor="hand2" if can_cancel else "arrow",
        )

    def _details(self, _row=None):
        order_id = self._selected_id()
        if not order_id:
            return
        from ..dialogs import OrderDetailsWindow
        OrderDetailsWindow(self.app, order_id)

    def _cancel(self):
        order_id = self._selected_id()
        if not order_id:
            return
        if not messagebox.askyesno(
            "Подтверждение",
            f"Отменить заказ №{order_id}? Товары вернутся на склад.",
            icon="warning", parent=self,
        ):
            return
        self.db.execute(
            "UPDATE orders SET status_id = (SELECT id FROM statuses WHERE name = 'Отменён') "
            "WHERE id = ?", (order_id,))
        self.db.restore_order_stock(order_id)
        self.db.log_action(self.user["id"], "ЗАКАЗ_ОТМЕНЁН", f"Заказ №{order_id}")
        self.app.toast.show(f"Заказ №{order_id} отменён", "info")
        self.refresh()
