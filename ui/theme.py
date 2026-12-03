# -*- coding: utf-8 -*-
"""Дизайн-система HERMES.

Палитра «тёмный люкс» (обоснование — в README и на экране «О программе»):
    фон        #101318  — глубокий графит, премиальный «вечерний» шёлк
    панель     #1B2028  — карточки и таблицы, чуть светлее фона
    оранжевый  #F37021  — фирменный цвет HERMES, энергия и акцент действия
    золото     #C9A227  — вторичный акцент, «фурнитура» интерфейса
    кремовый   #F3EEE3  — тёплый текст, контраст без «стерильного» белого

Шрифтовая пара:
    Georgia (serif)  — заголовки: классика люкса, как у модных домов
    Segoe UI (sans) — текст интерфейса: нейтральная читаемость, шрифт Windows
"""
from datetime import datetime

import tkinter as tk
import tkinter.font as tkfont

COLORS = {
    "bg": "#101318",
    "bg2": "#151922",
    "panel": "#1B2028",
    "panel2": "#222834",
    "card": "#242B36",
    "line": "#2E3644",
    "orange": "#F37021",
    "orange_hover": "#FF8A3D",
    "orange_press": "#C95912",
    "orange_dim": "#7A3D14",
    "gold": "#C9A227",
    "gold_hover": "#E0BC3C",
    "cream": "#F3EEE3",
    "text": "#E8E6E1",
    "muted": "#98A0AB",
    "danger": "#E5484D",
    "danger_hover": "#F26D71",
    "danger_press": "#B2363A",
    "success": "#3DD68C",
    "entry_bg": "#12161C",
    "header": "#141821",
    "adminbar": "#0E1116",
    "footer": "#12151C",
}

# акцентные цвета категорий (для «карточек» товаров на canvas)
CATEGORY_COLORS = [
    "#F37021", "#C9A227", "#5B8DEF", "#4FB3A9",
    "#B07BD5", "#E4657A", "#7BC462",
]

FONTS = {}


def init_fonts(root: tk.Tk):
    """Именованные шрифты (единая точка изменения типографики)."""
    global FONTS
    FONTS = {
        "h1": tkfont.Font(family="Georgia", size=34),
        "h2": tkfont.Font(family="Georgia", size=20),
        "h3": tkfont.Font(family="Georgia", size=13),
        "body": tkfont.Font(family="Segoe UI", size=10),
        "body_b": tkfont.Font(family="Segoe UI", size=10, weight="bold"),
        "small": tkfont.Font(family="Segoe UI", size=9),
        "small_b": tkfont.Font(family="Segoe UI", size=9, weight="bold"),
        "mono": tkfont.Font(family="Consolas", size=10),
    }
    return FONTS


def setup_style(root: tk.Tk):
    """Тёмная тема для ttk-виджетов (Treeview, Combobox, Scrollbar)."""
    import tkinter.ttk as ttk

    init_fonts(root)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    c = COLORS

    # --- Treeview (таблицы данных)
    style.configure(
        "Treeview",
        background=c["panel"],
        fieldbackground=c["panel"],
        foreground=c["text"],
        rowheight=30,
        font=FONTS["body"],
        borderwidth=0,
    )
    style.map(
        "Treeview",
        background=[("selected", c["orange"])],
        foreground=[("selected", "#141414")],
    )
    style.configure(
        "Treeview.Heading",
        background=c["panel2"],
        foreground=c["cream"],
        font=FONTS["small_b"],
        relief="flat",
        borderwidth=0,
    )
    style.map(
        "Treeview.Heading",
        background=[("active", c["panel2"])],
    )

    # --- Combobox
    style.configure(
        "TCombobox",
        fieldbackground=c["entry_bg"],
        background=c["panel2"],
        foreground=c["text"],
        arrowcolor=c["cream"],
        bordercolor=c["line"],
        lightcolor=c["panel2"],
        darkcolor=c["panel2"],
        insertcolor=c["cream"],
        padding=6,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", c["entry_bg"])],
        foreground=[("readonly", c["text"])],
        bordercolor=[("focus", c["orange"])],
    )
    # выпадающий список
    root.option_add("*TCombobox*Listbox.background", c["panel2"])
    root.option_add("*TCombobox*Listbox.foreground", c["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", c["orange"])
    root.option_add("*TCombobox*Listbox.selectForeground", "#141414")
    root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 10))
    root.option_add("*TCombobox*Listbox.relief", "flat")

    # --- Скроллбар
    style.configure(
        "Vertical.TScrollbar",
        background=c["panel2"],
        troughcolor=c["bg2"],
        bordercolor=c["bg2"],
        arrowcolor=c["muted"],
        relief="flat",
    )
    style.configure(
        "Horizontal.TScrollbar",
        background=c["panel2"],
        troughcolor=c["bg2"],
        bordercolor=c["bg2"],
        arrowcolor=c["muted"],
        relief="flat",
    )


def fmt_money(value) -> str:
    """14990.0 -> «14 990 Br»; 23740.5 -> «23 740,50 Br» (белорусские рубли)."""
    value = float(value)
    if abs(value - round(value)) < 0.005:
        text = f"{int(round(value)):,}".replace(",", " ")
    else:
        text = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return text + " Br"


def fmt_dt(iso: str, with_time=True) -> str:
    """ISO из БД -> «05.11.2026 14:30»."""
    try:
        dt = datetime.strptime(iso[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return iso
    return dt.strftime("%d.%m.%Y %H:%M" if with_time else "%d.%m.%Y")
