# -*- coding: utf-8 -*-
"""Экран «О программе»: данные разработчика, контакты и дизайн-система.

Разделы требований: №8 (шапка/подвал/контакты с ФИО и группой) и №6
(умение объяснить палитру и шрифтовую пару — свотчи прямо в интерфейсе).
"""
import tkinter as tk

from .. import theme
from ..widgets import AnimatedButton
from .base import PanelScreen

DEVELOPER = "Шинько Сергей Владимирович"
GROUP = "22О"
VERSION = "1.0.0"

# контакты: интернет-магазин, вымышленные данные (белорусский номер,
# физического адреса нет — торговля ведётся онлайн)
CONTACTS = [
    ("E-mail", "info@hermes-shop.example"),
    ("Телефон", "+375 (25) 737-75-45"),
    ("Формат", "Интернет-магазин"),
    ("Часы работы", "Ежедневно"),
]

PALETTE = [
    ("#101318", "Фон", "глубокий графит — «вечерний шёлк»"),
    ("#1B2028", "Панель", "карточки и таблицы"),
    ("#F37021", "Оранжевый", "фирменный цвет HERMES — акцент действия"),
    ("#C9A227", "Золото", "вторичный акцент, «фурнитура» интерфейса"),
    ("#F3EEE3", "Кремовый", "тёплый текст вместо стерильного белого"),
    ("#E5484D", "Красный", "ошибки и опасные действия"),
    ("#3DD68C", "Зелёный", "успешные операции"),
]


class AboutScreen(PanelScreen):
    key = "about"
    title = "О программе"
    subtitle = "Сведения о проекте, разработчике и дизайн-системе"
    crumbs = (("Главная", "home"), ("О программе", None))

    def build(self):
        body = self.body
        body.configure(bg=theme.COLORS["panel"])

        row = tk.Frame(body, bg=theme.COLORS["panel"])
        row.pack(fill="both", expand=True)
        left = tk.Frame(row, bg=theme.COLORS["panel"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right = tk.Frame(row, bg=theme.COLORS["panel"])
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))

        self._card_about(left)
        self._card_contacts(right)
        self._card_design(body)

    def _card(self, parent, title):
        card = tk.Frame(parent, bg=theme.COLORS["card"],
                        highlightthickness=1, highlightbackground=theme.COLORS["line"])
        card.pack(fill="both", expand=True)
        tk.Label(card, text=title, bg=theme.COLORS["card"], fg=theme.COLORS["orange"],
                 font=theme.FONTS["h3"]).pack(anchor="w", padx=18, pady=(14, 8))
        tk.Frame(card, bg=theme.COLORS["line"], height=1).pack(fill="x", padx=18)
        return card

    # ------------------------------------------------------------------ о программе
    def _card_about(self, parent):
        card = self._card(parent, "HERMES — магазин одежды")
        inner = tk.Frame(card, bg=theme.COLORS["card"])
        inner.pack(fill="both", expand=True, padx=18, pady=12)

        info = [
            ("Версия", VERSION),
            ("Стек", "Python 3 · Tkinter · SQLite (стандартная библиотека)"),
            ("База данных", "8 связанных таблиц, внешние ключи, журнал действий"),
        ]
        for label, value in info:
            line = tk.Frame(inner, bg=theme.COLORS["card"])
            line.pack(fill="x", pady=3)
            tk.Label(line, text=label, bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                     font=theme.FONTS["small_b"], width=16, anchor="w").pack(side="left")
            tk.Label(line, text=value, bg=theme.COLORS["card"], fg=theme.COLORS["text"],
                     font=theme.FONTS["small"], wraplength=380, justify="left",
                     anchor="w").pack(side="left", fill="x", expand=True)

        tk.Frame(inner, bg=theme.COLORS["line"], height=1).pack(fill="x", pady=(10, 6))
        tk.Label(inner, text="РАЗРАБОТЧИК", bg=theme.COLORS["card"],
                 fg=theme.COLORS["muted"], font=theme.FONTS["small_b"]).pack(anchor="w")
        tk.Label(inner, text=DEVELOPER, bg=theme.COLORS["card"], fg=theme.COLORS["cream"],
                 font=theme.FONTS["h2"]).pack(anchor="w", pady=(4, 0))
        tk.Label(inner, text=f"Учебная группа {GROUP} · 2026 год", bg=theme.COLORS["card"],
                 fg=theme.COLORS["gold"], font=theme.FONTS["body_b"]).pack(anchor="w")
        tk.Label(inner, text="Учебный проект. Все данные и контакты вымышлены.",
                 bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(anchor="w", pady=(8, 0))

    # ------------------------------------------------------------------ контакты
    def _card_contacts(self, parent):
        card = self._card(parent, "Контакты")
        inner = tk.Frame(card, bg=theme.COLORS["card"])
        inner.pack(fill="both", expand=True, padx=18, pady=12)
        for label, value in CONTACTS:
            line = tk.Frame(inner, bg=theme.COLORS["card"])
            line.pack(fill="x", pady=6)
            tk.Label(line, text=label, bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                     font=theme.FONTS["small_b"], width=14, anchor="w").pack(side="left")
            tk.Label(line, text=value, bg=theme.COLORS["card"], fg=theme.COLORS["text"],
                     font=theme.FONTS["body"]).pack(side="left")

        AnimatedButton(inner, "Написать на e-mail",
                       command=lambda: self._open_mail(),
                       kind="secondary", size="sm").pack(anchor="w", pady=(10, 0))

    @staticmethod
    def _open_mail():
        import webbrowser
        webbrowser.open("mailto:info@hermes-shop.example?subject=HERMES")

    # ------------------------------------------------------------------ дизайн
    def _card_design(self, parent):
        card = self._card(parent, "Дизайн-система: палитра и шрифтовая пара")
        card.pack_configure(fill="x", pady=(10, 0))
        inner = tk.Frame(card, bg=theme.COLORS["card"])
        inner.pack(fill="x", padx=18, pady=12)

        swatches = tk.Frame(inner, bg=theme.COLORS["card"])
        swatches.pack(fill="x")
        for hex_color, name, purpose in PALETTE:
            cell = tk.Frame(swatches, bg=theme.COLORS["card"])
            cell.pack(side="left", padx=6, anchor="n")
            tk.Canvas(cell, width=54, height=34, bg=hex_color, highlightthickness=1,
                      highlightbackground=theme.COLORS["line"]).pack()
            tk.Label(cell, text=hex_color, bg=theme.COLORS["card"],
                     fg=theme.COLORS["muted"], font=theme.FONTS["mono"]).pack()
            tk.Label(cell, text=name, bg=theme.COLORS["card"], fg=theme.COLORS["cream"],
                     font=theme.FONTS["small_b"]).pack()
            tk.Label(cell, text=purpose, bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                     font=theme.FONTS["small"], wraplength=90, justify="left").pack()

        fonts = tk.Frame(inner, bg=theme.COLORS["card"])
        fonts.pack(fill="x", pady=(14, 0))
        tk.Label(fonts, text="Georgia — заголовки", bg=theme.COLORS["card"],
                 fg=theme.COLORS["cream"], font=theme.FONTS["h2"]).pack(side="left", padx=8)
        tk.Label(fonts, text="Segoe UI — интерфейс", bg=theme.COLORS["card"],
                 fg=theme.COLORS["text"], font=theme.FONTS["body"]).pack(
            side="left", padx=8, anchor="s", pady=(0, 6))
        tk.Label(fonts, text="Serif + Sans: классика люкса и нейтральная читаемость",
                 bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(side="left", padx=8, anchor="s", pady=(0, 7))
