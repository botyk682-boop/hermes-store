# -*- coding: utf-8 -*-
"""Базовый класс экрана-панели.

Все экраны (кроме «Главной») — панели со скруглённым фоном, которые
маршрутизатор MainWindow размещает на общем canvas поверх анимированного
фона. Переход между экранами — анимация скольжения (см. main_window.py).
"""
import tkinter as tk

from .. import theme
from ..widgets import AnimatedButton


class PanelScreen(tk.Frame):
    key = ""            # идентификатор экрана в маршрутизаторе
    title = ""          # заголовок экрана
    subtitle = ""       # серая подпись под заголовком
    crumbs = ()         # «хлебные крошки»: [(текст, ключ перехода или None)]
    roles = None        # None = все роли, иначе кортеж ролей

    def __init__(self, app):
        super().__init__(
            app.canvas,
            bg=theme.COLORS["panel"],
            highlightthickness=1,
            highlightbackground=theme.COLORS["line"],
        )
        self.app = app          # MainWindow: db, user, cart, navigate(), toast
        self.db = app.db
        self.user = app.user

        self._title_bar()
        self.build()
        self.refresh()

    # ------------------------------------------------------------------ каркас
    def _title_bar(self):
        bar = tk.Frame(self, bg=theme.COLORS["panel"])
        bar.pack(fill="x", padx=24, pady=(20, 4))
        left = tk.Frame(bar, bg=theme.COLORS["panel"])
        left.pack(side="left")
        tk.Label(left, text=self.title, bg=theme.COLORS["panel"],
                 fg=theme.COLORS["cream"], font=theme.FONTS["h2"]).pack(anchor="w")
        if self.subtitle:
            tk.Label(left, text=self.subtitle, bg=theme.COLORS["panel"],
                     fg=theme.COLORS["muted"], font=theme.FONTS["small"]).pack(anchor="w")
        self.tools = tk.Frame(bar, bg=theme.COLORS["panel"])
        self.tools.pack(side="right")
        self.body = tk.Frame(self, bg=theme.COLORS["panel"])
        self.body.pack(fill="both", expand=True, padx=24, pady=(8, 20))

    def tool_button(self, text, command, kind="secondary", size="sm"):
        btn = AnimatedButton(self.tools, text=text, command=command,
                             kind=kind, size=size)
        btn.pack(side="left", padx=(6, 0))
        return btn

    # ----------------------------------------------------------- для потомков
    def build(self):
        """Построение содержимого. Вызывается один раз при создании."""

    def refresh(self):
        """Актуализация данных (фильтры, таблицы). Вызывается при создании
        и может вызываться повторно кнопкой «Обновить»."""

    # ------------------------------------------------------------ утилиты
    def empty_state(self, text):
        box = tk.Frame(self.body, bg=theme.COLORS["panel"])
        box.pack(fill="both", expand=True)
        tk.Label(box, text="∅", bg=theme.COLORS["panel"], fg=theme.COLORS["orange"],
                 font=theme.FONTS["h1"]).pack(pady=(60, 5))
        tk.Label(box, text=text, bg=theme.COLORS["panel"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["body"]).pack()
        return box
