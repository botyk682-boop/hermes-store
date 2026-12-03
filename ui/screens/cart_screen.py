# -*- coding: utf-8 -*-
"""Корзина: изменение количества, расчёт скидки, оформление заказа.

Расчёт (требование №10): на каждую позицию с количеством 3+ шт. — скидка 5%.
"""
import tkinter as tk
from tkinter import messagebox

from core.cart import StockError

from .. import theme
from ..widgets import AnimatedButton, ScrollFrame
from .base import PanelScreen


class CartScreen(PanelScreen):
    key = "cart_screen"
    title = "Корзина"
    subtitle = "Изменяйте количество: 3+ шт. одной позиции — скидка 5%"
    crumbs = (("Главная", "home"), ("Каталог", "catalog"), ("Корзина", None))

    def build(self):
        self.tool_button("Продолжить покупки", lambda: self.app.navigate("catalog"))
        self.tool_button("Очистить корзину", self._clear, kind="danger")

        self.scroll = ScrollFrame(self.body)
        self.scroll.pack(side="left", fill="both", expand=True)

        # боковая панель итогов
        self.summary = tk.Frame(self.body, bg=theme.COLORS["card"],
                                highlightthickness=1, highlightbackground=theme.COLORS["line"],
                                width=300)
        self.summary.pack(side="right", fill="y", padx=(14, 0))
        self.summary.pack_propagate(False)
        tk.Label(self.summary, text="ИТОГИ ЗАКАЗА", bg=theme.COLORS["card"],
                 fg=theme.COLORS["orange"], font=theme.FONTS["h3"]).pack(
            anchor="w", padx=18, pady=(16, 10))
        tk.Frame(self.summary, bg=theme.COLORS["line"], height=1).pack(fill="x", padx=18)

        self.sum_subtotal = tk.Label(self.summary, text="", bg=theme.COLORS["card"],
                                     fg=theme.COLORS["text"], font=theme.FONTS["body"])
        self.sum_subtotal.pack(anchor="e", padx=18, pady=(14, 2))
        self.sum_discount = tk.Label(self.summary, text="", bg=theme.COLORS["card"],
                                     fg=theme.COLORS["success"], font=theme.FONTS["body"])
        self.sum_discount.pack(anchor="e", padx=18, pady=2)
        tk.Frame(self.summary, bg=theme.COLORS["line"], height=1).pack(fill="x", padx=18, pady=8)
        self.sum_total = tk.Label(self.summary, text="", bg=theme.COLORS["card"],
                                  fg=theme.COLORS["cream"], font=theme.FONTS["h2"])
        self.sum_total.pack(anchor="e", padx=18, pady=(0, 6))
        self.checkout_btn = AnimatedButton(self.summary, "Оформить заказ", self._checkout,
                                           kind="primary", size="lg")
        self.checkout_btn.pack(fill="x", padx=18, pady=(10, 8))
        tk.Label(self.summary, text="Нажимая кнопку, вы подтверждаете заказ.\n"
                                    "Скидка 5% на позиции от 3 шт.",
                 bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"], justify="left").pack(anchor="w", padx=18)

        self._row_refs = []

    # ------------------------------------------------------------------ отрисовка
    def refresh(self):
        for w in self._row_refs:
            w.destroy()
        self._row_refs = []
        totals = self.app.cart.totals()
        lines = totals["lines"]

        holder = self.scroll.inner
        if not lines:
            self.sum_subtotal.config(text="—")
            self.sum_discount.config(text="—")
            self.sum_total.config(text="Корзина пуста")
            self.checkout_btn.pack_forget()
            self.empty_state("Корзина пуста — откройте каталог и выберите товары")
            return
        self.checkout_btn.pack(fill="x", padx=18, pady=(10, 8))

        for line in lines:
            self._row_refs.append(self._make_row(holder, line))
        holder.configure(height=len(lines) * 84 + 20)

        self.sum_subtotal.config(text=f"Товары ({totals['count']} шт.): "
                                      f"{theme.fmt_money(totals['subtotal'])}")
        self.sum_discount.config(
            text=f"Скидка: −{theme.fmt_money(totals['discount'])}" if totals["discount"] else "Скидка: нет")
        self.sum_total.config(text=theme.fmt_money(totals["total"]))

    def _make_row(self, parent, line):
        row = tk.Frame(parent, bg=theme.COLORS["card"],
                       highlightthickness=1, highlightbackground=theme.COLORS["line"])
        row.pack(fill="x", padx=4, pady=6)

        left = tk.Frame(row, bg=theme.COLORS["card"])
        left.pack(side="left", fill="x", expand=True, padx=14, pady=12)
        tk.Label(left, text=line["name"], bg=theme.COLORS["card"], fg=theme.COLORS["cream"],
                 font=theme.FONTS["body_b"], anchor="w").pack(fill="x")
        tk.Label(left, text=f"{line['category_name']} · {theme.fmt_money(line['price'])} / шт.",
                 bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(anchor="w")
        if line["qty"] >= 3:
            tk.Label(left, text=f"Скидка 5% на позицию: −{theme.fmt_money(line['line_discount'])}",
                     bg=theme.COLORS["card"], fg=theme.COLORS["success"],
                     font=theme.FONTS["small"]).pack(anchor="w")

        # степпер количества
        stepper = tk.Frame(row, bg=theme.COLORS["card"])
        stepper.pack(side="left", padx=10)
        AnimatedButton(stepper, "−", command=lambda: self._change_qty(line["id"], line["qty"] - 1),
                       kind="secondary", size="sm").pack(side="left")
        qty_label = tk.Label(stepper, text=f"{line['qty']} шт.", bg=theme.COLORS["card"],
                             fg=theme.COLORS["cream"], font=theme.FONTS["body_b"],
                             width=6)
        qty_label.pack(side="left", padx=8)
        AnimatedButton(stepper, "+", command=lambda: self._change_qty(line["id"], line["qty"] + 1),
                       kind="secondary", size="sm").pack(side="left")

        right = tk.Frame(row, bg=theme.COLORS["card"])
        right.pack(side="left", padx=14)
        tk.Label(right, text=theme.fmt_money(line["line_sum"]), bg=theme.COLORS["card"],
                 fg=theme.COLORS["orange"], font=theme.FONTS["body_b"]).pack(anchor="e")
        AnimatedButton(right, "Убрать", command=lambda: self._remove(line["id"]),
                       kind="danger", size="sm").pack(anchor="e", pady=(6, 0))
        return row

    # ------------------------------------------------------------------ действия
    def _change_qty(self, product_id, new_qty):
        product = self.db.one("SELECT stock FROM products WHERE id = ?", (product_id,))
        if new_qty > product["stock"]:
            self.app.toast.show(f"На складе только {product['stock']} шт.", "error")
            return
        self.app.cart.set_qty(product_id, new_qty)
        self.refresh()
        self.app.refresh_cart_badge()

    def _remove(self, product_id):
        self.app.cart.remove(product_id)
        self.refresh()
        self.app.refresh_cart_badge()

    def _clear(self):
        if self.app.cart.is_empty():
            return
        if messagebox.askyesno("Подтверждение", "Очистить корзину полностью?",
                               icon="warning", parent=self):
            self.app.cart.clear()
            self.refresh()
            self.app.refresh_cart_badge()
            self.app.toast.show("Корзина очищена", "info")

    def _checkout(self):
        if self.app.cart.is_empty():
            return
        totals = self.app.cart.totals()
        if not messagebox.askyesno(
            "Подтверждение заказа",
            f"Оформить заказ на {totals['count']} шт. "
            f"на сумму {theme.fmt_money(totals['total'])}?",
            parent=self,
        ):
            return
        try:
            order_id = self.app.cart.create_order(self.user["id"])
        except StockError as e:
            messagebox.showerror("Ошибка склада", str(e), parent=self)
            self.refresh()
            return
        self.db.log_action(self.user["id"], "ЗАКАЗ_СОЗДАН",
                           f"Заказ №{order_id}: {totals['count']} шт., "
                           f"{theme.fmt_money(totals['total'])}")
        self.app.refresh_cart_badge()
        self.app.toast.show(f"Заказ №{order_id} оформлен!", "success")
        self.app.navigate("myorders")
