# -*- coding: utf-8 -*-
"""Главное окно HERMES: шапка, подвал, хлебные крошки, сквозной поиск,
маршрутизация экранов с анимацией скольжения и живой фон.

Структура окна:
    ┌ header: логотип · навигация · поиск · пользователь · выход ┐
    │ admin bar (только для администратора)                      │
    │ breadcrumbs: Главная › Каталог …                 часы      │
    │ canvas: анимированный фон + текущий экран                  │
    │ footer: © · разработчик · контакты / о программе           │
    └────────────────────────────────────────────────────────────┘
"""
import importlib
import traceback
import tkinter as tk
from datetime import datetime
from functools import partial

from core.cart import Cart
from . import theme
from .anim import ParticleField, cancel_all_afters, fade_window, rounded_points, rounded_rect, slide_item
from .widgets import AnimatedButton, LinkLabel, PlaceholderEntry, ToastManager

# key -> (модуль, класс, допустимые роли или None)
SCREENS = {
    "home": ("ui.screens.home", "HomeScreen", None),
    "catalog": ("ui.screens.catalog", "CatalogScreen", None),
    "cart_screen": ("ui.screens.cart_screen", "CartScreen", None),
    "myorders": ("ui.screens.myorders", "MyOrdersScreen", None),
    "reports_screen": ("ui.screens.reports_screen", "ReportsScreen", ("admin",)),
    "about": ("ui.screens.about", "AboutScreen", None),
    "search": ("ui.screens.search", "SearchScreen", None),
    "admin_users": ("ui.screens.admin.users", "AdminUsersScreen", ("admin",)),
    "admin_products": ("ui.screens.admin.products", "AdminProductsScreen", ("admin",)),
    "admin_orders": ("ui.screens.admin.orders", "AdminOrdersScreen", ("admin",)),
    "admin_log": ("ui.screens.admin.log", "AdminLogScreen", ("admin",)),
}

NAV = [
    ("home", "Главная"),
    ("catalog", "Каталог"),
    ("cart_screen", "Корзина"),
    ("myorders", "Мои заказы"),
    ("reports_screen", "Отчёты"),
    ("about", "О программе"),
]
ADMIN_NAV = [
    ("admin_users", "Пользователи"),
    ("admin_products", "Товары"),
    ("admin_orders", "Заказы"),
    ("admin_log", "Журнал действий"),
]

PANEL_MARGIN = 18


class MainWindow(tk.Tk):
    def __init__(self, db, user):
        super().__init__()
        self.db = db
        self.user = user
        self.cart = Cart(db)
        self.logged_out = False

        theme.setup_style(self)
        self.title(f"HERMES — магазин одежды · {user['login']} "
                   f"({'администратор' if user['role_name'] == 'admin' else 'пользователь'})")
        self.configure(bg=theme.COLORS["bg"])
        self.geometry("1280x800")
        self.minsize(1180, 720)
        self._center(1280, 800)
        self.protocol("WM_DELETE_WINDOW", self._close)

        self._nav_buttons = {}
        self._nav_bg = {}
        self._current = None
        self._build_header()
        if user["role_name"] == "admin":
            self._build_admin_bar()
        self._build_breadcrumbs()
        self._build_canvas()
        self._build_footer()

        self.toast = ToastManager(self)
        self.bind_all("<MouseWheel>", self._on_wheel)

        self.navigate("home")
        self._tick_clock()
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
        fade_window(self, 0.0, 1.0, 300)

    def report_callback_exception(self, exc, val, tb):
        traceback.print_exception(exc, val, tb)

    # ------------------------------------------------------------------ шапка
    def _center(self, w, h):
        self.update_idletasks()
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2 - 20
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")

    def _build_header(self):
        header = tk.Frame(self, bg=theme.COLORS["header"], height=64)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)

        logo = tk.Frame(header, bg=theme.COLORS["header"])
        logo.pack(side="left", padx=(20, 14))
        tk.Label(logo, text="HERMES", bg=theme.COLORS["header"],
                 fg=theme.COLORS["orange"], font=("Georgia", 20)).pack(anchor="w")
        tk.Label(logo, text="м а г а з и н   о д е ж д ы", bg=theme.COLORS["header"],
                 fg=theme.COLORS["muted"], font=("Segoe UI", 7)).pack(anchor="w")

        nav = tk.Frame(header, bg=theme.COLORS["header"])
        nav.pack(side="left", padx=(4, 0))
        for key, label in NAV:
            roles = SCREENS[key][2]
            if roles and self.user["role_name"] not in roles:
                continue
            btn = AnimatedButton(nav, label, partial(self.navigate, key),
                                 kind="secondary", size="sm")
            btn.set_palette(theme.COLORS["header"], theme.COLORS["panel2"],
                            "#1C222C", theme.COLORS["text"])
            btn.pack(side="left", padx=2)
            self._nav_buttons[key] = btn
            self._nav_bg[key] = theme.COLORS["header"]

        # поиск по приложению
        right = tk.Frame(header, bg=theme.COLORS["header"])
        right.pack(side="right", padx=(0, 16))
        AnimatedButton(right, "Выйти", self._logout, kind="danger",
                       size="sm").pack(side="right", padx=(8, 0))
        chip = tk.Frame(right, bg=theme.COLORS["panel2"])
        chip.pack(side="right", padx=(8, 0))
        role = "Администратор" if self.user["role_name"] == "admin" else "Пользователь"
        tk.Label(chip, text=f"  {self.user['login']} · {role}  ",
                 bg=theme.COLORS["panel2"], fg=theme.COLORS["cream"],
                 font=theme.FONTS["small_b"]).pack(pady=6)

        self.search_entry = PlaceholderEntry(right, placeholder="Поиск по приложению…",
                                             width=20, on_return=self._search)
        self.search_entry.pack(side="right", padx=(8, 0))
        AnimatedButton(right, "Найти", self._search, kind="secondary",
                       size="sm").pack(side="right")

    def _build_admin_bar(self):
        bar = tk.Frame(self, bg=theme.COLORS["adminbar"], height=38)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="АДМИНИСТРИРОВАНИЕ", bg=theme.COLORS["adminbar"],
                 fg=theme.COLORS["gold"], font=theme.FONTS["small_b"]).pack(
            side="left", padx=(24, 14))
        for key, label in ADMIN_NAV:
            btn = AnimatedButton(bar, label, partial(self.navigate, key),
                                 kind="secondary", size="sm")
            btn.set_palette(theme.COLORS["adminbar"], theme.COLORS["panel2"],
                            "#1C222C", theme.COLORS["text"])
            btn.pack(side="left", padx=2, pady=6)
            self._nav_buttons[key] = btn
            self._nav_bg[key] = theme.COLORS["adminbar"]

    def _build_breadcrumbs(self):
        bar = tk.Frame(self, bg=theme.COLORS["bg2"], height=36)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)
        self.crumbs_frame = tk.Frame(bar, bg=theme.COLORS["bg2"])
        self.crumbs_frame.pack(side="left", padx=24, pady=7)
        self.clock_label = tk.Label(bar, text="", bg=theme.COLORS["bg2"],
                                    fg=theme.COLORS["muted"], font=theme.FONTS["mono"])
        self.clock_label.pack(side="right", padx=24)

    def _build_canvas(self):
        self.canvas = tk.Canvas(self, bg=theme.COLORS["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.particles = ParticleField(self.canvas).start()
        self.canvas.bind("<Configure>", self._on_canvas_resize)

    def _build_footer(self):
        footer = tk.Frame(self, bg=theme.COLORS["footer"], height=46)
        footer.pack(side="bottom", fill="x")
        footer.pack_propagate(False)
        tk.Label(footer, text="© 2026 HERMES · магазин одежды · учебный проект",
                 bg=theme.COLORS["footer"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(side="left", padx=20)
        tk.Label(footer, text="Разработал: Шинько Сергей Владимирович · группа 22О",
                 bg=theme.COLORS["footer"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(side="left", padx=20)
        LinkLabel(footer, "Контакты · О программе", lambda: self.navigate("about"),
                  fg=theme.COLORS["gold"], bg=theme.COLORS["footer"],
                  font=theme.FONTS["small_b"]).pack(side="right", padx=20)
        tk.Label(footer, text="info@hermes-shop.example · +375 (25) 737-75-45",
                 bg=theme.COLORS["footer"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(side="right", padx=10)

    # ------------------------------------------------------------------ маршрутизация
    def navigate(self, key, **params):
        if key not in SCREENS:
            return
        _module, _cls, roles = SCREENS[key]
        if roles and self.user["role_name"] not in roles:
            self.toast.show("Недостаточно прав для этого раздела", "error")
            return

        if key == "home":
            self._show_home()
        else:
            self._show_panel(key, params)

        self._render_crumbs()
        self._set_nav_active(key)
        self.refresh_cart_badge()

    def _load_screen(self, key, **params):
        module_path, class_name, _roles = SCREENS[key]
        module = importlib.import_module(module_path)
        cls = getattr(module, class_name)
        return cls(self, **params)

    def _show_panel(self, key, params):
        canvas = self.canvas
        w, h = max(canvas.winfo_width(), 800), max(canvas.winfo_height(), 500)
        screen = self._load_screen(key, **params)
        tag = f"screen_{key}_{id(screen)}"
        pw, ph = w - 2 * PANEL_MARGIN, h - 2 * PANEL_MARGIN

        backdrop = rounded_rect(
            canvas, 0, 0, 1, 1, r=22, fill=theme.COLORS["panel"],
            outline=theme.COLORS["line"], tags=tag)
        item = canvas.create_window(
            w / 2, h / 2, window=screen, width=pw, height=ph,
            anchor="center", tags=tag)

        new = {"key": key, "screen": screen, "tag": tag, "item": item,
               "backdrop": backdrop, "home": False, "w": pw, "h": ph}
        self._place_panel(new, w, h)
        self._retire_current()
        self._current = new

        # появление: сдвиг справа
        canvas.move(tag, w, 0)
        slide_item(canvas, tag, -w, 0, 230)

    def _show_home(self):
        canvas = self.canvas
        w, h = max(canvas.winfo_width(), 800), max(canvas.winfo_height(), 500)
        screen = self._load_screen("home")
        screen.build(w, h)
        self._retire_current()
        self._current = {"key": "home", "screen": screen, "tag": screen.tag,
                         "home": True}

    def _retire_current(self):
        old = self._current
        if not old:
            return
        canvas = self.canvas
        w = max(canvas.winfo_width(), 800)

        def cleanup():
            canvas.delete(old["tag"])
            old["screen"].destroy()

        slide_item(canvas, old["tag"], -w, 0, 200, done=cleanup)

    def _place_panel(self, screen_info, w, h):
        """Пересчитать позицию панели и её скруглённый фон."""
        m = PANEL_MARGIN
        pw, ph = w - 2 * m, h - 2 * m
        cx, cy = w / 2, h / 2
        canvas = self.canvas
        canvas.coords(screen_info["item"], cx, cy)
        canvas.itemconfigure(screen_info["item"], width=pw, height=ph)
        canvas.coords(screen_info["backdrop"], *rounded_points(
            cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2, 22))
        screen_info["w"], screen_info["h"] = pw, ph

    # ------------------------------------------------------------------ служебное
    def _render_crumbs(self):
        for child in self.crumbs_frame.winfo_children():
            child.destroy()
        crumbs = getattr(self._current["screen"], "crumbs", (("Главная", "home"),))
        for i, (label, key) in enumerate(crumbs):
            if i:
                tk.Label(self.crumbs_frame, text="›", bg=theme.COLORS["bg2"],
                         fg=theme.COLORS["orange_dim"],
                         font=theme.FONTS["small_b"]).pack(side="left", padx=6)
            if key:
                LinkLabel(self.crumbs_frame, label, partial(self.navigate, key),
                          fg=theme.COLORS["muted"], bg=theme.COLORS["bg2"]).pack(side="left")
            else:
                tk.Label(self.crumbs_frame, text=label, bg=theme.COLORS["bg2"],
                         fg=theme.COLORS["orange"],
                         font=theme.FONTS["small_b"]).pack(side="left")

    def _set_nav_active(self, key):
        for k, btn in self._nav_buttons.items():
            active = k == key
            base = theme.COLORS["orange"] if active else self._nav_bg[k]
            hover = theme.COLORS["orange_hover"] if active else theme.COLORS["panel2"]
            press = theme.COLORS["orange_press"] if active else "#1C222C"
            fg = "#141414" if active else theme.COLORS["text"]
            btn.set_palette(base, hover, press, fg)

    def refresh_cart_badge(self):
        btn = self._nav_buttons.get("cart_screen")
        if not btn:
            return
        count = self.cart.count()
        btn.configure(text=f"Корзина ({count})" if count else "Корзина")

    def _search(self):
        query = self.search_entry.get()
        if not query:
            self.toast.show("Введите поисковый запрос", "info")
            return
        self.navigate("search", query=query)

    def _tick_clock(self):
        try:
            self.clock_label.config(
                text=datetime.now().strftime("%d.%m.%Y · %H:%M:%S"))
        except tk.TclError:
            return
        self.after(1000, self._tick_clock)

    def _on_canvas_resize(self, event):
        self.particles.resize(event.width, event.height)
        cur = self._current
        if not cur:
            return
        if cur.get("home"):
            cur["screen"].relayout(event.width, event.height)
        else:
            self._place_panel(cur, event.width, event.height)

    def _on_wheel(self, event):
        """Прокрутка колесом: ищем ближайший canvas с флагом _wheel_scroll."""
        from tkinter import ttk
        widget = self.winfo_containing(event.x_root, event.y_root)
        while widget is not None:
            if isinstance(widget, ttk.Treeview):
                return  # таблица прокручивается сама
            if getattr(widget, "_wheel_scroll", False):
                widget.yview_scroll(int(-event.delta / 120), "units")
                return
            widget = widget.master

    # ------------------------------------------------------------------ выход
    def _logout(self):
        from tkinter import messagebox
        if not messagebox.askyesno("Выход", "Выйти из учётной записи?",
                                   parent=self):
            return
        self.db.log_action(self.user["id"], "ВЫХОД", "")
        self.logged_out = True
        fade_window(self, 1.0, 0.0, 220, done=self.destroy)

    def _close(self):
        self.logged_out = False
        self.destroy()

    def destroy(self):
        cancel_all_afters(self)
        self.particles.stop()
        super().destroy()
