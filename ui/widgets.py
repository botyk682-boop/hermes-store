# -*- coding: utf-8 -*-
"""Переиспользуемые виджеты HERMES.

    AnimatedButton  — кнопка с анимацией наведения и нажатия (требование №4);
    LinkLabel       — текстовая «ссылка» (хлебные крошки, подвал);
    Field           — поле ввода с подписью, валидацией и выводом ошибки;
    PlaceholderEntry— поле ввода с серой подсказкой;
    Table           — тёмная таблица Treeview с зеброй и скроллом;
    StatCard        — карточка статистики с анимацией счётчика;
    ToastManager    — всплывающие уведомления;
    ScrollFrame     — прокручиваемая область (каталог).
"""
import tkinter as tk
from tkinter import ttk

from . import theme
from .anim import animate
from . import anim as _anim


# --------------------------------------------------------------------- кнопки
_BUTTON_KINDS = {
    #        фон            hover            press           текст
    "primary": (theme.COLORS["orange"], theme.COLORS["orange_hover"],
                theme.COLORS["orange_press"], "#141414"),
    "secondary": (theme.COLORS["panel2"], "#2C3442", "#1C222C", theme.COLORS["cream"]),
    "danger": (theme.COLORS["danger"], theme.COLORS["danger_hover"],
               theme.COLORS["danger_press"], "#FFFFFF"),
    "success": (theme.COLORS["success"], "#4EE39B", "#2FA36C", "#0F1C14"),
    "gold": (theme.COLORS["gold"], theme.COLORS["gold_hover"], "#9C7D1E", "#141414"),
}
_BUTTON_SIZES = {"sm": ("small_b", 12, 5), "md": ("body_b", 16, 7),
                 "lg": ("body_b", 22, 10)}


class AnimatedButton(tk.Button):
    """Кнопка с анимацией наведения, нажатия и «утопления» текста.

    kind: primary (оранжевая) / secondary / danger / success / gold
    """

    def __init__(self, master, text, command=None, kind="primary", size="md",
                 enabled=True, **kw):
        base, hover, press, fg = _BUTTON_KINDS[kind]
        font_key, padx, pady = _BUTTON_SIZES[size]
        font = theme.FONTS.get(font_key) or ("Segoe UI", 10)
        if not enabled:
            base = hover = press = theme.COLORS["panel2"]
            fg = theme.COLORS["muted"]
        super().__init__(
            master, text=text, command=command if enabled else None,
            bg=base, activebackground=press, activeforeground=fg,
            fg=fg, disabledforeground=theme.COLORS["muted"],
            font=font, bd=0, relief="flat", cursor="hand2" if enabled else "arrow",
            takefocus=0, padx=padx, pady=pady, **kw
        )
        self._base, self._hover, self._press, self._fg = base, hover, press, fg
        self._enabled = enabled
        self._padx, self._pady = padx, pady
        if enabled:
            self.bind("<Enter>", lambda e: self._set_hover())
            self.bind("<Leave>", lambda e: self._set_base())
            self.bind("<ButtonPress-1>", lambda e: self._set_press())
            self.bind("<ButtonRelease-1>", lambda e: self._set_hover())

    def _set_hover(self):
        self.configure(bg=self._hover, padx=self._padx, pady=self._pady)

    def _set_base(self):
        self.configure(bg=self._base, padx=self._padx, pady=self._pady)

    def _set_press(self):
        # нажатие: темнее фон + текст «утапливается» на пиксель вниз
        self.configure(bg=self._press, padx=self._padx, pady=self._pady - 1)

    def set_palette(self, base, hover, press, fg):
        """Сменить цвета кнопки (активный пункт навигации)."""
        self._base, self._hover, self._press, self._fg = base, hover, press, fg
        self.configure(bg=base, fg=fg, activebackground=press, activeforeground=fg)


class LinkLabel(tk.Label):
    """Кликабельный текст-ссылка с подсветкой при наведении."""

    def __init__(self, master, text, command=None, fg=None, font=None, **kw):
        super().__init__(
            master, text=text, fg=fg or theme.COLORS["muted"],
            font=font or theme.FONTS["small"], cursor="hand2" if command else "xterm",
            bg=kw.pop("bg", theme.COLORS["bg2"]), takefocus=0, **kw
        )
        self._command = command
        self._fg = fg or theme.COLORS["muted"]
        if command:
            self.bind("<Enter>", lambda e: self.configure(fg=theme.COLORS["orange"]))
            self.bind("<Leave>", lambda e: self.configure(fg=self._fg))
            self.bind("<Button-1>", lambda e: command())


# --------------------------------------------------------------------- поля
class Field(tk.Frame):
    """Поле ввода с подписью, валидатором и строкой ошибки."""

    def __init__(self, master, label, validator=None, show=None, width=24,
                 entry_width=None, default="", **kw):
        super().__init__(master, bg=kw.pop("bg", theme.COLORS["panel"]), **kw)
        self._validator = validator
        self._show = show
        tk.Label(self, text=label, bg=self["bg"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small_b"]).pack(anchor="w")
        self.error_label = tk.Label(self, text="", bg=self["bg"], fg=theme.COLORS["danger"],
                                   font=theme.FONTS["small"])
        self.error_label.pack(anchor="w")
        self.entry = tk.Entry(
            self, show=show, width=entry_width or width,
            bg=theme.COLORS["entry_bg"], fg=theme.COLORS["text"],
            insertbackground=theme.COLORS["cream"],
            highlightthickness=1, highlightcolor=theme.COLORS["orange"],
            highlightbackground=theme.COLORS["line"], relief="flat",
            font=theme.FONTS["body"], bd=0,
        )
        # ошибка снизу, поле сверху: перепаковываем порядок
        self.error_label.pack_forget()
        self.entry.pack(anchor="w", fill="x")
        self.error_label.pack(anchor="w")
        if default:
            self.entry.insert(0, default)
        self.entry.bind("<KeyRelease>", lambda e: self.clear_error())

    def get(self) -> str:
        return self.entry.get().strip()

    def set(self, value: str):
        self.entry.delete(0, "end")
        self.entry.insert(0, value)

    def validate(self) -> bool:
        if self._validator is None:
            return True
        error = self._validator(self.get())
        if error:
            self.error_label.config(text=error)
            self.entry.configure(highlightbackground=theme.COLORS["danger"])
            return False
        self.clear_error()
        return True

    def clear_error(self):
        self.error_label.config(text="")
        self.entry.configure(highlightbackground=theme.COLORS["line"])

    def focus(self):
        self.entry.focus_set()


class PlaceholderEntry(tk.Frame):
    """Поле с серой подсказкой («Поиск…»), исчезающей при вводе."""

    def __init__(self, master, placeholder="", width=24, on_return=None, **kw):
        super().__init__(master, bg=kw.pop("bg", theme.COLORS["panel"]), **kw)
        self._placeholder = placeholder
        self._empty = True
        self.entry = tk.Entry(
            self, width=width, bg=theme.COLORS["entry_bg"], fg=theme.COLORS["text"],
            insertbackground=theme.COLORS["cream"], relief="flat", bd=0,
            highlightthickness=1, highlightcolor=theme.COLORS["orange"],
            highlightbackground=theme.COLORS["line"], font=theme.FONTS["body"],
        )
        self.entry.pack(fill="x")
        self.entry.insert(0, placeholder)
        self.entry.configure(fg=theme.COLORS["muted"])
        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", self._focus_out)
        if on_return:
            self.entry.bind("<Return>", lambda e: on_return())

    def _focus_in(self, _e):
        if self._empty:
            self.entry.delete(0, "end")
            self.entry.configure(fg=theme.COLORS["text"])
            self._empty = False

    def _focus_out(self, _e):
        if not self.entry.get():
            self.entry.insert(0, self._placeholder)
            self.entry.configure(fg=theme.COLORS["muted"])
            self._empty = True

    def get(self) -> str:
        return "" if self._empty else self.entry.get().strip()

    def set_text(self, text: str):
        self._focus_in(None)
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.entry.configure(fg=theme.COLORS["text"])
        self._empty = not text

    def clear(self):
        self.entry.delete(0, "end")
        self._empty = True
        self._focus_out(None)


# --------------------------------------------------------------------- таблица
class Table(tk.Frame):
    """Тёмная таблица (ttk.Treeview) с зеброй, скроллом и событиями."""

    def __init__(self, master, columns, height=12, on_select=None, on_double=None, **kw):
        """columns: [(ключ, заголовок, ширина, anchor), ...]"""
        super().__init__(master, bg=kw.pop("bg", theme.COLORS["panel"]), **kw)
        self._keys = [c[0] for c in columns]
        self.tree = ttk.Treeview(
            self, columns=self._keys, show="headings", height=height,
            selectmode="browse",
        )
        for key, header, width, anchor in columns:
            self.tree.heading(key, text=header, anchor=anchor)
            self.tree.column(key, width=width, anchor=anchor, stretch=True)
        self.tree.tag_configure("odd", background=theme.COLORS["panel"])
        self.tree.tag_configure("even", background=theme.COLORS["bg2"])
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")
        self._on_select = on_select
        self._on_double = on_double
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", lambda e: on_select(self.selected()))
        if on_double:
            self.tree.bind("<Double-1>", lambda e: on_double(self.selected()))

    def set_rows(self, rows, tag_key=None):
        """rows: список dict. tag_key: ключ для цветных строк (напр. статус)."""
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            if tag_key and row.get(tag_key):
                tag = (tag, str(row[tag_key]))
            self.tree.insert(
                "", "end", iid=str(row.get("id", i)), values=[row[k] for k in self._keys],
                tags=tag,
            )

    def set_row_tag_color(self, tag, background, foreground=None):
        self.tree.tag_configure(tag, background=background, foreground=foreground)

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            return None
        values = self.tree.item(sel[0], "values")
        return dict(zip(self._keys, values))

    def selected_iid(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def clear(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)


# --------------------------------------------------------------------- карточки
class StatCard(tk.Frame):
    """Карточка статистики: подпись, крупное число (анимация счёта), пояснение."""

    def __init__(self, master, title, value=0, subtitle="", formatter=None, **kw):
        bg = kw.pop("bg", theme.COLORS["panel"])
        super().__init__(master, bg=bg, **kw)
        tk.Frame(self, bg=theme.COLORS["orange"], height=3).pack(fill="x")
        inner = tk.Frame(self, bg=bg)
        inner.pack(fill="both", expand=True, padx=16, pady=(10, 12))
        tk.Label(inner, text=title, bg=bg, fg=theme.COLORS["muted"],
                 font=theme.FONTS["small_b"]).pack(anchor="w")
        self.value_label = tk.Label(inner, text="0", bg=bg, fg=theme.COLORS["cream"],
                                    font=theme.FONTS["h2"])
        self.value_label.pack(anchor="w", pady=(6, 2))
        tk.Label(inner, text=subtitle, bg=bg, fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(anchor="w")
        self._formatter = formatter or (lambda v: str(int(v)))
        self._target = value

    def reveal(self):
        _anim.count_up(self.value_label, self._target, self._formatter)

    def update_value(self, value):
        self._target = value
        self.reveal()


# --------------------------------------------------------------------- уведомления
class ToastManager:
    """Всплывающие уведомления в правом нижнем углу окна (со скольжением)."""

    def __init__(self, window):
        self.window = window
        self._active = 0

    def show(self, text, kind="success"):
        colors = {
            "success": (theme.COLORS["success"], "#0F1C14"),
            "error": (theme.COLORS["danger"], "#FFFFFF"),
            "info": (theme.COLORS["orange"], "#141414"),
        }
        bg, fg = colors.get(kind, colors["info"])
        toast = tk.Label(
            self.window, text="  " + text + "  ", bg=bg, fg=fg,
            font=theme.FONTS["body_b"], padx=14, pady=10,
        )
        offset = self._active
        self._active += 1

        def dispose():
            animate(toast, 220, lambda k: toast.place(
                rely=0.94 - offset * 0.07 + 0.08 * k),
                done=toast.destroy)
            self._active = max(0, self._active - 1)

        toast.place(relx=0.985, rely=1.06, anchor="se")
        animate(toast, 220, lambda k: toast.place(rely=0.94 - offset * 0.07 - 0.12 * (1 - k)))
        self.window.after(2600, dispose)


# --------------------------------------------------------------------- прокрутка
class ScrollFrame(tk.Frame):
    """Прокручиваемая область: canvas + внутренний frame + скроллбар."""

    def __init__(self, master, bg=None, **kw):
        bg = bg or theme.COLORS["panel"]
        super().__init__(master, bg=bg, **kw)
        self.canvas = tk.Canvas(
            self, bg=bg, highlightthickness=0, bd=0, relief="flat",
        )
        self.canvas._wheel_scroll = True  # метка для глобального обработчика колеса
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._win, width=e.width),
        )
        self.canvas.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self.vsb.set)

    def scroll_top(self):
        self.canvas.yview_moveto(0)
