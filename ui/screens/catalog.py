# -*- coding: utf-8 -*-
"""Каталог товаров: живой поиск, фильтр по категориям, сортировка,
карточки с анимацией каскадного появления, добавление в корзину."""
import tkinter as tk
from tkinter import ttk, messagebox

from .. import theme
from ..widgets import AnimatedButton, PlaceholderEntry, ScrollFrame
from .base import PanelScreen

SORTS = {
    "По умолчанию": "p.id",
    "Цена: по возрастанию": "p.price",
    "Цена: по убыванию": "p.price DESC",
    "Название: А–Я": "p.name COLLATE NOCASE",
    "Новинки": "p.id DESC",
}

CARD_H = 192
GAP = 12


class CatalogScreen(PanelScreen):
    key = "catalog"
    title = "Каталог"
    subtitle = "Фильтруйте, сортируйте, добавляйте товары в корзину"
    crumbs = (("Главная", "home"), ("Каталог", None))

    def build(self):
        # ---------------------------------------------------------- инструменты
        self.search = PlaceholderEntry(self.tools, placeholder="Поиск в каталоге…",
                                       width=22, on_return=self.refresh)
        self.search.pack(side="left", padx=(0, 6))
        AnimatedButton(self.tools, "Найти", command=self.refresh,
                       kind="secondary", size="sm").pack(side="left", padx=(0, 10))

        self.category_var = tk.StringVar(value="Все категории")
        cat_box = ttk.Combobox(self.tools, textvariable=self.category_var, state="readonly",
                               width=20, font=theme.FONTS["body"])
        cat_box["values"] = ["Все категории"] + [
            r["name"] for r in self.db.query("SELECT name FROM categories ORDER BY name")
        ]
        cat_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        cat_box.pack(side="left", padx=(0, 10))

        self.sort_var = tk.StringVar(value="По умолчанию")
        sort_box = ttk.Combobox(self.tools, textvariable=self.sort_var, state="readonly",
                                width=24, font=theme.FONTS["body"])
        sort_box["values"] = list(SORTS)
        sort_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        sort_box.pack(side="left", padx=(0, 10))

        self.count_label = tk.Label(self.tools, text="", bg=theme.COLORS["panel"],
                                    fg=theme.COLORS["muted"], font=theme.FONTS["small"])
        self.count_label.pack(side="right")

        # ---------------------------------------------------------- область карточек
        self.scroll = ScrollFrame(self.body)
        self.scroll.pack(fill="both", expand=True)
        self.grid = self.scroll.inner
        self.grid.bind("<Configure>", self._on_grid_configure)
        self._cards = []
        self._rows = []
        self._last_width = None
        self._stagger_gen = 0
        self._stagger_jobs = []
        # высота карточки зависит от системного масштаба шрифтов (DPI):
        # фиксированные 192 px на 125–150 % обрезали строку с ценой
        self.card_h = max(CARD_H, self._measure_card_height())

    @staticmethod
    def _measure_card_height():
        """Высота карточки по метрикам шрифтов + отступы раскладки."""
        t = theme.FONTS["h3"].metrics("linespace")
        s = theme.FONTS["small"].metrics("linespace")
        b = theme.FONTS["body_b"].metrics("linespace")
        sb = theme.FONTS["small_b"].metrics("linespace")
        top = 12 + (2 * t + 6) + (s + 6)      # название в 2 строки + категория
        mid = 6 + (b + 6)                     # цена и остаток
        desc = 4 + (2 * s + 6)                # описание в 2 строки
        bottom = 18 + (sb + 10 + 5)           # кнопки «В корзину» / «Подробнее»
        return top + mid + desc + bottom + 16  # + рамка и запас под округление DPI

    # ------------------------------------------------------------------ запрос
    def _fetch(self):
        where, params = [], []
        q = self.search.get()
        if q:
            where.append("(p.name LIKE ? OR c.name LIKE ? OR p.description LIKE ?)")
            params += [f"%{q}%"] * 3
        category = self.category_var.get()
        if category != "Все категории":
            where.append("c.name = ?")
            params.append(category)
        order = SORTS[self.sort_var.get()]
        sql = (
            "SELECT p.*, c.name AS category_name FROM products p "
            "JOIN categories c ON c.id = p.category_id "
            + ("WHERE " + " AND ".join(where) + " " if where else "")
            + f"ORDER BY {order}"
        )
        return self.db.query(sql, tuple(params))

    # ------------------------------------------------------------------ отрисовка
    def refresh(self):
        self._rows = self._fetch()
        self._cancel_stagger()
        for card in self._cards:
            card.destroy()
        self._cards = []

        if not self._rows:
            self.count_label.config(text="Ничего не найдено")
            self.empty_state("Попробуйте изменить запрос или фильтры")
            return
        self.count_label.config(text=f"Товаров: {len(self._rows)}")

        for row in self._rows:
            self._cards.append(self._make_card(row))
        self._relayout(animate_in=True)

    def _make_card(self, row):
        card = tk.Frame(self.grid, bg=theme.COLORS["card"],
                        highlightthickness=1, highlightbackground=theme.COLORS["line"])
        card.product = row
        stock = row["stock"]

        # нижняя панель с кнопками фиксируется ПЕРВОЙ (side="bottom"),
        # поэтому она всегда видна, сколько бы строк ни заняло название
        bottom = tk.Frame(card, bg=theme.COLORS["card"])
        bottom.pack(side="bottom", fill="x", padx=14, pady=(6, 12))
        AnimatedButton(bottom, "В корзину" if stock > 0 else "Нет в наличии",
                       command=lambda r=row: self._add_to_cart(r),
                       kind="primary", size="sm", enabled=stock > 0).pack(side="left")
        AnimatedButton(bottom, "Подробнее", command=lambda r=row: self._details(r),
                       kind="secondary", size="sm").pack(side="left", padx=(8, 0))
        qty_var = tk.StringVar(value=self._qty_text(row["id"]))
        tk.Label(bottom, textvariable=qty_var, bg=theme.COLORS["card"],
                 fg=theme.COLORS["gold"], font=theme.FONTS["small_b"]).pack(side="right")
        card.qty_var = qty_var

        # описание — над кнопками, всегда ровно две строки
        # (пакуется последним: при нехватке места ужмётся оно, а не цена)
        desc_text = (row["description"] or "").strip()
        desc_label = tk.Label(
            card, text=desc_text + ("…" if len(desc_text) > 70 else ""),
            bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
            font=theme.FONTS["small"], justify="left", anchor="nw",
            height=2, wraplength=300,
        )

        # верх карточки: цветной чип категории + название + категория
        top = tk.Frame(card, bg=theme.COLORS["card"])
        top.pack(side="top", fill="x", padx=14, pady=(12, 0))
        color = theme.CATEGORY_COLORS[(row["category_id"] - 1) % len(theme.CATEGORY_COLORS)]
        chip = tk.Canvas(top, width=40, height=40, bg=color, highlightthickness=0)
        chip.pack(side="left")
        chip.create_text(20, 20, text=row["name"][:1].upper(), fill="#141414",
                         font=theme.FONTS["h3"])

        head = tk.Frame(top, bg=theme.COLORS["card"])
        head.pack(side="left", fill="x", expand=True, padx=(10, 0))
        title_text = row["name"] if len(row["name"]) <= 46 else row["name"][:45] + "…"
        title = tk.Label(head, text=title_text, bg=theme.COLORS["card"],
                         fg=theme.COLORS["cream"], font=theme.FONTS["h3"],
                         justify="left", anchor="nw", height=2, wraplength=230)
        title.pack(fill="x")
        title.bind("<Double-Button-1>", lambda e, r=row: self._details(r))
        tk.Label(head, text=row["category_name"], bg=theme.COLORS["card"],
                 fg=theme.COLORS["muted"], font=theme.FONTS["small"]).pack(anchor="w")

        mid = tk.Frame(card, bg=theme.COLORS["card"])
        mid.pack(fill="x", padx=14, pady=(6, 0))
        tk.Label(mid, text=theme.fmt_money(row["price"]), bg=theme.COLORS["card"],
                 fg=theme.COLORS["orange"], font=theme.FONTS["body_b"]).pack(side="left")
        if stock == 0:
            stock_text, stock_fg = "Нет в наличии", theme.COLORS["danger"]
        elif stock < 5:
            stock_text, stock_fg = f"Мало: {stock} шт.", theme.COLORS["gold"]
        else:
            stock_text, stock_fg = f"В наличии: {stock} шт.", theme.COLORS["muted"]
        tk.Label(mid, text=stock_text, bg=theme.COLORS["card"], fg=stock_fg,
                 font=theme.FONTS["small"]).pack(side="right")

        desc_label.pack(side="bottom", fill="x", padx=14, pady=(4, 0))

        card._title = title
        card._desc = desc_label
        return card

    def _qty_text(self, product_id) -> str:
        qty = self.app.cart.qty_of(product_id)
        return f"×{qty}" if qty else ""

    def _add_to_cart(self, row):
        ok, message = self.app.cart.add(row["id"], 1)
        self.app.toast.show(message, "success" if ok else "error")
        if ok:
            self.app.refresh_cart_badge()
            for card in self._cards:
                if card.product["id"] == row["id"]:
                    card.qty_var.set(self._qty_text(row["id"]))

    def _details(self, row):
        messagebox.showinfo(
            row["name"],
            f"Категория: {row['category_name']}\n"
            f"Цена: {theme.fmt_money(row['price'])}\n"
            f"Остаток: {row['stock']} шт.\n\n"
            f"{row['description'] or 'Описание отсутствует.'}",
            parent=self,
        )

    # ------------------------------------------------------------------ сетка
    def _on_grid_configure(self, event):
        """Пересчёт только при смене ширины: высоту меняем мы сами."""
        if event.width == self._last_width:
            return
        self._last_width = event.width
        self._relayout(animate_in=False)

    def _cancel_stagger(self):
        """Остановить каскадную анимацию (перед пересборкой или закрытием)."""
        self._stagger_gen += 1
        for job in self._stagger_jobs:
            try:
                self.after_cancel(job)
            except Exception:  # noqa: BLE001
                pass
        self._stagger_jobs = []

    def _relayout(self, animate_in=False):
        if not self._cards:
            return
        width = self.grid.winfo_width()
        if width < 300:  # первое построение — размер ещё не известен
            width = max(self.app.canvas.winfo_width() - 120, 800)
        cols = max(2, min(4, width // 300))
        cw = (width - GAP * (cols + 1)) // cols

        self._cancel_stagger()
        positions = []
        for i, card in enumerate(self._cards):
            r, c = divmod(i, cols)
            x = GAP + c * (cw + GAP)
            y = GAP + r * (self.card_h + GAP)
            # позиции считаются по формуле, а не по winfo_y(): карточки
            # никогда не «наезжают» друг на друга и не теряют кнопки
            card.place(x=x, y=y, width=cw, height=self.card_h)
            card._title.configure(wraplength=max(120, cw - 88))
            card._desc.configure(wraplength=max(140, cw - 32))
            positions.append((card, x, y, cw))

        rows = (len(self._cards) + cols - 1) // cols
        self.grid.configure(height=GAP + rows * (self.card_h + GAP) + 8)
        if animate_in:
            self._stagger(positions)

    def _stagger(self, positions):
        """Каскадное появление карточек снизу вверх, без накопления сдвигов."""
        gen = self._stagger_gen
        for i, (card, x, y, cw) in enumerate(positions[:15]):
            def start(card=card, x=x, y=y, cw=cw):
                if gen != self._stagger_gen:
                    return
                steps = 10

                def tick(n):
                    if gen != self._stagger_gen:
                        return
                    try:
                        if not card.winfo_exists():
                            return
                        k = 1 - (1 - n / steps) ** 3
                        card.place(x=x, y=int(y + 16 * (1 - k)),
                                   width=cw, height=self.card_h)
                    except tk.TclError:
                        return
                    if n < steps:
                        self._stagger_jobs.append(
                            self.after(16, lambda: tick(n + 1)))

                tick(0)

            try:
                self._stagger_jobs.append(self.after(40 + i * 30, start))
            except tk.TclError:
                pass

    def destroy(self):
        self._cancel_stagger()
        super().destroy()
