# -*- coding: utf-8 -*-
"""Главный экран HERMES.

Особенность: экран рисуется прямо на общем canvas поверх анимированного
фона — частицы видны между карточками. Здесь:
    · «набегающая» статистика (count_up);
    · каскадное появление карточек (stagger_windows);
    · вращающийся орнамент-дуга и растущая линия под логотипом.
"""
import tkinter as tk
from datetime import datetime

from .. import theme
from ..anim import animate, stagger_windows
from ..widgets import AnimatedButton, StatCard


class HomeScreen:
    key = "home"
    title = "Главная"
    crumbs = (("Главная", "home"),)

    CARD_W, CARD_H = 212, 116

    def __init__(self, app):
        self.app = app
        self.canvas = app.canvas
        self.tag = "screen_home"
        self._cards = []          # StatCard-фреймы
        self._card_items = []      # canvas window items
        self._buttons = None
        self._angle = 0
        self._spin_job = None

    # ------------------------------------------------------------------ данные
    def _stats(self):
        db, cart = self.app.db, self.app.cart
        if self.app.user["role_name"] == "admin":
            return [
                ("ТОВАРЫ В КАТАЛОГЕ", db.one("SELECT COUNT(*) AS n FROM products")["n"],
                 "позиций ассортимента", None),
                ("ЗАКАЗЫ", db.one("SELECT COUNT(*) AS n FROM orders")["n"],
                 "за всё время работы", None),
                ("ВЫРУЧКА", db.one(
                    "SELECT COALESCE(SUM(o.total), 0) AS n FROM orders o "
                    "JOIN statuses s ON s.id = o.status_id WHERE s.name != 'Отменён'")["n"],
                 "без учёта отменённых", theme.fmt_money),
                ("ПОЛЬЗОВАТЕЛИ", db.one(
                    "SELECT COUNT(*) AS n FROM users WHERE is_active = 1")["n"],
                 "активных аккаунтов", None),
            ]
        uid = self.app.user["id"]
        return [
            ("ТОВАРЫ В КАТАЛОГЕ", db.one(
                "SELECT COUNT(*) AS n FROM products WHERE stock > 0")["n"],
             "доступны к заказу", None),
            ("В КОРЗИНЕ", cart.count(), "штук товаров", None),
            ("МОИ ЗАКАЗЫ", db.one(
                "SELECT COUNT(*) AS n FROM orders WHERE user_id = ?", (uid,))["n"],
             "за всё время", None),
            ("МОИ ПОКУПКИ", db.one(
                "SELECT COALESCE(SUM(o.total), 0) AS n FROM orders o "
                "JOIN statuses s ON s.id = o.status_id "
                "WHERE o.user_id = ? AND s.name NOT IN ('Отменён')", (uid,))["n"],
             "сумма заказов", theme.fmt_money),
        ]

    # ------------------------------------------------------------------ сборка
    def build(self, w, h):
        c, app, tag = self.canvas, self.app, self.tag
        user = app.user

        hour = datetime.now().hour
        greet = "Доброе утро" if hour < 12 else ("Добрый день" if hour < 18 else "Добрый вечер")

        self._t_title = c.create_text(
            w / 2, h * 0.13, text="HERMES", fill=theme.COLORS["orange"],
            font=theme.FONTS["h1"], tags=tag)
        self._t_sub = c.create_text(
            w / 2, h * 0.13 + 34, text="М А Г А З И Н   О Д Е Ж Д Ы",
            fill=theme.COLORS["muted"], font=theme.FONTS["small_b"], tags=tag)
        self._underline = c.create_line(
            w / 2, h * 0.13 + 48, w / 2, h * 0.13 + 48,
            fill=theme.COLORS["gold"], width=2, tags=tag)
        self._t_greet = c.create_text(
            w / 2, h * 0.13 + 78, text=f"{greet}, {user['full_name']}!",
            fill=theme.COLORS["cream"], font=theme.FONTS["h3"], tags=tag)
        self._t_role = c.create_text(
            w / 2, h * 0.13 + 104,
            text=f"Роль: {user['role_name'].capitalize()}   ·   Сегодня: "
                 f"{datetime.now().strftime('%d.%m.%Y')}",
            fill=theme.COLORS["muted"], font=theme.FONTS["small"], tags=tag)

        # статистика: карточки поверх анимированного фона
        for title, value, sub, formatter in self._stats():
            card = StatCard(c, title, value, sub, formatter=formatter,
                            highlightthickness=1, highlightbackground=theme.COLORS["line"])
            item = c.create_window(
                -999, -999, window=card, width=self.CARD_W, height=self.CARD_H,
                anchor="center", tags=tag)
            self._cards.append(card)
            self._card_items.append(item)

        # кнопки быстрых действий
        self._buttons = tk.Frame(c, bg=theme.COLORS["bg"])
        AnimatedButton(self._buttons, "Открыть каталог", lambda: app.navigate("catalog"),
                      kind="primary", size="lg").pack(side="left", padx=8)
        AnimatedButton(self._buttons, "Корзина", lambda: app.navigate("cart_screen"),
                      kind="secondary", size="lg").pack(side="left", padx=8)
        if user["role_name"] == "admin":
            AnimatedButton(self._buttons, "Отчёты",
                          lambda: app.navigate("reports_screen"),
                          kind="secondary", size="lg").pack(side="left", padx=8)
        self._btn_item = c.create_window(
            w / 2, h * 0.92, window=self._buttons, anchor="center", tags=tag)

        # вращающиеся орнаменты-дуги
        self._arc_r = c.create_arc(
            0, 0, 1, 1, start=0, extent=280, style="arc",
            outline=theme.COLORS["gold"], width=2, dash=(10, 16), tags=tag)
        self._arc_l = c.create_arc(
            0, 0, 1, 1, start=90, extent=280, style="arc",
            outline=theme.COLORS["orange_dim"], width=2, dash=(8, 14), tags=tag)

        self.relayout(w, h)
        self._animate_entrance(w, h)
        self._spin()

    # ------------------------------------------------------------------ раскладка
    def relayout(self, w, h):
        c = self.canvas
        n = len(self._card_items)
        gap = 18
        total = n * self.CARD_W + (n - 1) * gap
        x0 = (w - total) / 2 + self.CARD_W / 2
        y_cards = h * 0.52
        for i, item in enumerate(self._card_items):
            c.coords(item, x0 + i * (self.CARD_W + gap), y_cards)
        c.coords(self._t_title, w / 2, h * 0.13)
        c.coords(self._t_sub, w / 2, h * 0.13 + 34)
        uy = h * 0.13 + 48
        c.coords(self._underline, w / 2 - 150, uy, w / 2 + 150, uy)
        c.coords(self._t_greet, w / 2, h * 0.13 + 78)
        c.coords(self._t_role, w / 2, h * 0.13 + 104)
        c.coords(self._btn_item, w / 2, h * 0.92)

        rr = min(70, w * 0.07)
        c.coords(self._arc_r, w - rr - 44, h * 0.17 - rr, w - 44, h * 0.17 + rr)
        c.coords(self._arc_l, 44, h * 0.78 - rr, 44 + 2 * rr, h * 0.78 + rr)

    def _animate_entrance(self, w, h):
        c = self.canvas
        uy = h * 0.13 + 48

        def grow(k):  # линия под логотипом «разрастается»
            half = 150 * k
            c.coords(self._underline, w / 2 - half, uy, w / 2 + half, uy)

        animate(c, 700, grow)
        stagger_windows(c, self._card_items)
        for card in self._cards:
            card.reveal()

        bx, by = w / 2, h * 0.92  # кнопки всплывают снизу
        c.move(self._btn_item, 0, 30)
        animate(c, 320, lambda k: c.coords(self._btn_item, bx, by - 30 * (1 - k)))

    def _spin(self):
        try:
            if not self.canvas.winfo_exists():
                return
        except Exception:
            return
        self._angle = (self._angle + 1.6) % 360
        self.canvas.itemconfigure(self._arc_r, start=self._angle)
        self.canvas.itemconfigure(self._arc_l, start=270 - self._angle)
        self._spin_job = self.canvas.after(50, self._spin)

    # ------------------------------------------------------------------ жизненный цикл
    def refresh(self):
        """Пересобрать статистику (вызывается при возврате на главную)."""
        for card, (_t, value, _s, _f) in zip(self._cards, self._stats()):
            card.update_value(value)

    def destroy(self):
        if self._spin_job:
            try:
                self.canvas.after_cancel(self._spin_job)
            except Exception:
                pass
        self.canvas.delete(self.tag)
        for card in self._cards:
            card.destroy()
        if self._buttons:
            self._buttons.destroy()
