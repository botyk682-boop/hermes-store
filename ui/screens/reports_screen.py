# -*- coding: utf-8 -*-
"""Отчёты и резервное копирование (требования №12, №13).

Раздел доступен только администратору: продажи за период, остатки склада,
резервные копии БД. Выгрузка — в CSV (открывается в Excel).
"""
import os
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox

from core import reports
from .. import theme
from ..widgets import AnimatedButton, Table, PlaceholderEntry
from .base import PanelScreen


class ReportsScreen(PanelScreen):
    key = "reports_screen"
    title = "Отчёты и резервное копирование"
    subtitle = "Выгрузка данных в CSV (Excel) и копии базы данных"
    crumbs = (("Главная", "home"), ("Отчёты", None))
    roles = ("admin",)

    def build(self):
        cards = tk.Frame(self.body, bg=theme.COLORS["panel"])
        cards.pack(fill="x")
        self._sales_card(cards)
        self._stock_card(cards)
        self._backup_card(self.body)

    # ------------------------------------------------------------------ карточка-каркас
    def _card(self, parent, title, note):
        card = tk.Frame(parent, bg=theme.COLORS["card"],
                        highlightthickness=1, highlightbackground=theme.COLORS["line"])
        card.pack(fill="x", pady=8, ipadx=4, ipady=4)
        tk.Label(card, text=title, bg=theme.COLORS["card"], fg=theme.COLORS["orange"],
                 font=theme.FONTS["h3"]).pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(card, text=note, bg=theme.COLORS["card"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["small"]).pack(anchor="w", padx=16)
        return card

    # ------------------------------------------------------------------ отчёт по продажам
    def _sales_card(self, parent):
        card = self._card(parent, "Отчёт по продажам (администратор)",
                          "Заказы за период: количество, выручка без отменённых")
        form = tk.Frame(card, bg=theme.COLORS["card"])
        form.pack(fill="x", padx=16, pady=(8, 4))

        month_ago = (datetime.now() - timedelta(days=30)).strftime("%d.%m.%Y")
        today = datetime.now().strftime("%d.%m.%Y")
        self.d_from = PlaceholderEntry(form, placeholder="С даты (ДД.ММ.ГГГГ)", width=18)
        self.d_from.set_text(month_ago)
        self.d_from.pack(side="left", padx=(0, 8))
        self.d_to = PlaceholderEntry(form, placeholder="По дату (ДД.ММ.ГГГГ)", width=18)
        self.d_to.set_text(today)
        self.d_to.pack(side="left", padx=(0, 8))
        AnimatedButton(form, "Сформировать", self._sales_report,
                       kind="primary", size="sm").pack(side="left")

        self.sales_info = tk.Label(card, text="", bg=theme.COLORS["card"],
                                   fg=theme.COLORS["muted"], font=theme.FONTS["small"])
        self.sales_info.pack(anchor="w", padx=16, pady=(0, 6))

    def _sales_report(self):
        from core.security import v_date, parse_date

        if v_date(self.d_from.get()) or v_date(self.d_to.get()):
            self.app.toast.show("Проверьте формат дат: ДД.ММ.ГГГГ", "error")
            return
        date_from = parse_date(self.d_from.get())
        date_to = parse_date(self.d_to.get())
        if date_from > date_to:
            self.app.toast.show("Начальная дата больше конечной", "error")
            return
        try:
            result = reports.sales_report(self.db, date_from, date_to)
        except Exception as e:  # noqa: BLE001
            self._report_error("Не удалось сформировать отчёт по продажам", e)
            return
        try:
            self.db.log_action(self.user["id"], "ОТЧЁТ_ПРОДАЖИ",
                               f"Период {date_from:%d.%m.%Y}–{date_to:%d.%m.%Y}: "
                               f"{result['count']} заказов")
        except Exception as e:  # noqa: BLE001
            self._report_error("Отчёт сохранён, но действие не записано в журнал", e)
        self.sales_info.config(
            text=f"Заказов: {result['count']} · Выручка: {theme.fmt_money(result['revenue'])} · "
                 f"Файл: {os.path.basename(result['path'])}")
        self._offer_open(result["path"])

    # ------------------------------------------------------------------ отчёт по складу
    def _stock_card(self, parent):
        card = self._card(parent, "Отчёт по складу",
                          "Остатки и стоимость товаров, признак «мало / нет в наличии»")
        form = tk.Frame(card, bg=theme.COLORS["card"])
        form.pack(fill="x", padx=16, pady=(8, 4))

        from tkinter import ttk
        self.stock_cat = tk.StringVar(value="Все категории")
        box = ttk.Combobox(form, textvariable=self.stock_cat, state="readonly",
                           width=20, font=theme.FONTS["body"])
        box["values"] = ["Все категории"] + [
            r["name"] for r in self.db.query("SELECT name FROM categories ORDER BY name")
        ]
        box.pack(side="left", padx=(0, 8))
        AnimatedButton(form, "Сформировать", self._stock_report,
                       kind="primary", size="sm").pack(side="left")

        self.stock_info = tk.Label(card, text="", bg=theme.COLORS["card"],
                                   fg=theme.COLORS["muted"], font=theme.FONTS["small"])
        self.stock_info.pack(anchor="w", padx=16, pady=(0, 6))

    def _stock_report(self):
        category_id = None
        if self.stock_cat.get() != "Все категории":
            row = self.db.one("SELECT id FROM categories WHERE name = ?", (self.stock_cat.get(),))
            category_id = row["id"] if row else None
        try:
            result = reports.stock_report(self.db, category_id)
        except Exception as e:  # noqa: BLE001
            self._report_error("Не удалось сформировать отчёт по складу", e)
            return
        try:
            self.db.log_action(self.user["id"], "ОТЧЁТ_СКЛАД",
                               f"Категория: {self.stock_cat.get()} · позиций: {len(result['rows'])}")
        except Exception as e:  # noqa: BLE001
            self._report_error("Отчёт сохранён, но действие не записано в журнал", e)
        self.stock_info.config(
            text=f"Позиций: {len(result['rows'])} · Стоимость остатков: "
                 f"{theme.fmt_money(result['total_value'])} · "
                 f"Файл: {os.path.basename(result['path'])}")
        self._offer_open(result["path"])

    # ------------------------------------------------------------------ резервные копии
    def _backup_card(self, parent):
        card = self._card(parent, "Резервное копирование базы данных (администратор)",
                          "Копии хранятся в папке backups/ и могут быть восстановлены")
        form = tk.Frame(card, bg=theme.COLORS["card"])
        form.pack(fill="x", padx=16, pady=(8, 4))
        AnimatedButton(form, "Создать копию", self._backup, kind="primary",
                       size="sm").pack(side="left", padx=(0, 8))
        self.backup_info = tk.Label(card, text="", bg=theme.COLORS["card"],
                                    fg=theme.COLORS["muted"], font=theme.FONTS["small"])
        self.backup_info.pack(anchor="w", padx=16, pady=(0, 4))

        table = Table(card, columns=[("name", "Файл копии", 420, "w")], height=5,
                      on_double=self._restore)
        table.pack(fill="x", padx=16, pady=(0, 8))
        self.backup_table = table
        self._refresh_backups()

    def _refresh_backups(self):
        rows = [{"name": os.path.basename(p)} for p in self.db.list_backups()]
        self.backup_table.set_rows(rows)

    def _backup(self):
        path = self.db.backup_to()
        self.db.log_action(self.user["id"], "РЕЗЕРВНАЯ_КОПИЯ", os.path.basename(path))
        self.app.toast.show(f"Копия создана: {os.path.basename(path)}", "success")
        self.backup_info.config(text=f"Последняя копия: {os.path.basename(path)}")
        self._refresh_backups()

    def _restore(self, row):
        if not row:
            return
        from core.db import BACKUP_DIR
        path = str(BACKUP_DIR / row["name"])
        if not messagebox.askyesno(
            "Подтверждение восстановления",
            f"Заменить текущую базу данными из копии\n«{row['name']}»?\n"
            "Текущие изменения будут потеряны!",
            icon="warning", parent=self,
        ):
            return
        try:
            self.db.restore_from(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Ошибка восстановления", str(e), parent=self)
            return
        self.db.log_action(self.user["id"], "ВОССТАНОВЛЕНИЕ_БД", row["name"])
        self.app.toast.show("База восстановлена из копии. Рекомендуется перезапустить "
                            "приложение.", "success")

    # ------------------------------------------------------------------ утилиты
    def _report_error(self, title: str, exc: Exception):
        messagebox.showerror(title, f"{title}:\n{exc}", parent=self)

    @staticmethod
    def _offer_open(path):
        if messagebox.askyesno("Отчёт готов", f"Файл сохранён:\n{path}\n\nОткрыть его?",
                               parent=None):
            if not reports.open_file(path):
                messagebox.showerror(
                    "Не удалось открыть файл",
                    f"Файл сохранён:\n{path}\n\n"
                    "Не удалось открыть его в системном приложении. "
                    "Откройте файл вручную из папки reports.",
                    parent=None,
                )
