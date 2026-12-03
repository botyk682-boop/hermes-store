# -*- coding: utf-8 -*-
"""Администрирование: товары и справочник категорий."""
import tkinter as tk
from tkinter import ttk, messagebox

from ... import theme
from ...widgets import PlaceholderEntry, Table
from ..base import PanelScreen


class AdminProductsScreen(PanelScreen):
    key = "admin_products"
    title = "Товары"
    subtitle = "Управление ассортиментом и складскими остатками"
    crumbs = (("Главная", "home"), ("Администрирование", None), ("Товары", None))
    roles = ("admin",)

    def build(self):
        self.search = PlaceholderEntry(self.tools, placeholder="Название товара…",
                                       width=18, on_return=self.refresh)
        self.search.pack(side="left", padx=(0, 6))

        self.cat_var = tk.StringVar(value="Все категории")
        box = ttk.Combobox(self.tools, textvariable=self.cat_var, state="readonly",
                           width=18, font=theme.FONTS["body"])
        box["values"] = ["Все категории"] + [
            r["name"] for r in self.db.query("SELECT name FROM categories ORDER BY name")]
        box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        box.pack(side="left", padx=(0, 8))

        self.tool_button("Добавить", self._add, kind="primary")
        self.tool_button("Изменить", self._edit)
        self.tool_button("Удалить", self._delete, kind="danger")
        self.tool_button("Категории", self._categories)

        self.table = Table(self.body, columns=[
            ("id", "ID", 50, "w"),
            ("name", "Товар", 280, "w"),
            ("category_name", "Категория", 140, "w"),
            ("price", "Цена", 110, "e"),
            ("stock", "Остаток", 80, "e"),
            ("value", "Стоимость остатка", 140, "e"),
            ("created_at", "Добавлен", 110, "w"),
        ], height=15, on_double=self._edit)
        self.table.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ данные
    def refresh(self):
        where, params = [], []
        q = self.search.get()
        if q:
            where.append("(p.name LIKE ? OR p.description LIKE ?)")
            params += [f"%{q}%"] * 2
        if self.cat_var.get() != "Все категории":
            where.append("c.name = ?")
            params.append(self.cat_var.get())
        rows = self.db.query(
            "SELECT p.id, p.name, p.created_at, p.description, p.price, p.stock, "
            "       c.name AS category_name, c.id AS category_id, p.price * p.stock AS value "
            "FROM products p JOIN categories c ON c.id = p.category_id "
            + ("WHERE " + " AND ".join(where) + " " if where else "")
            + "ORDER BY p.id", tuple(params))
        for r in rows:
            r["price"] = theme.fmt_money(r["price"])
            r["value"] = theme.fmt_money(r["value"])
            r["created_at"] = theme.fmt_dt(r["created_at"], with_time=False)
        self.table.set_rows(rows)
        self._rows_by_id = {str(r["id"]): r for r in rows}

    def _selected(self):
        row = self.table.selected()
        if not row:
            self.app.toast.show("Выберите товар в таблице", "info")
            return None
        return self._rows_by_id.get(row["id"])

    # ------------------------------------------------------------------ действия
    def _add(self):
        from ...dialogs import ProductDialog
        ProductDialog(self.app, self, None)

    def _edit(self, _row=None):
        row = self._selected()
        if row:
            from ...dialogs import ProductDialog
            ProductDialog(self.app, self, row)

    def _delete(self):
        row = self._selected()
        if not row:
            return
        in_orders = self.db.one(
            "SELECT COUNT(*) AS n FROM order_items WHERE product_id = ?", (row["id"],))["n"]
        if in_orders:
            messagebox.showwarning(
                "Удаление невозможно",
                f"Товар входит в {in_orders} позиций заказов (внешний ключ "
                "order_items.product_id).\nУстановите остаток 0 вместо удаления.",
                parent=self)
            return
        if not messagebox.askyesno(
            "Подтверждение удаления",
            f"Удалить товар «{row['name']}»?\nДействие необратимо.",
            icon="warning", parent=self):
            return
        self.db.execute("DELETE FROM products WHERE id = ?", (row["id"],))
        self.db.log_action(self.user["id"], "ТОВАР_УДАЛЁН", row["name"])
        self.app.toast.show("Товар удалён", "info")
        self.refresh()

    def _categories(self):
        from ...dialogs import CategoriesDialog
        CategoriesDialog(self.app, self)
