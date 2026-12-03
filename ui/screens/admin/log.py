# -*- coding: utf-8 -*-
"""Администрирование: журнал действий (аудит) с фильтрами и выгрузкой."""
import tkinter as tk
from tkinter import ttk, messagebox

from core import reports
from ... import theme
from ...widgets import PlaceholderEntry, Table
from ..base import PanelScreen


class AdminLogScreen(PanelScreen):
    key = "admin_log"
    title = "Журнал действий"
    subtitle = "Аудит: входы, изменения данных, отчёты и резервные копии"
    crumbs = (("Главная", "home"), ("Администрирование", None), ("Журнал", None))
    roles = ("admin",)

    def build(self):
        self.search = PlaceholderEntry(self.tools, placeholder="Пользователь или детали…",
                                       width=20, on_return=self.refresh)
        self.search.pack(side="left", padx=(0, 6))

        self.action_var = tk.StringVar(value="Все действия")
        box = ttk.Combobox(self.tools, textvariable=self.action_var, state="readonly",
                           width=22, font=theme.FONTS["body"])
        self.action_box = box
        box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        box.pack(side="left", padx=(0, 8))

        self.tool_button("Обновить", self.refresh)
        self.tool_button("Экспорт CSV", self._export)
        self.tool_button("Очистить журнал", self._clear, kind="danger")

        self.table = Table(self.body, columns=[
            ("id", "ID", 60, "w"),
            ("created_at", "Дата и время", 150, "w"),
            ("login", "Пользователь", 130, "w"),
            ("action", "Действие", 190, "w"),
            ("details", "Подробности", 420, "w"),
        ], height=16)
        self.table.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ данные
    def refresh(self):
        actions = [r["action"] for r in self.db.query(
            "SELECT DISTINCT action FROM action_log ORDER BY action")]
        self.action_box["values"] = ["Все действия"] + actions

        where, params = [], []
        q = self.search.get()
        if q:
            where.append("(u.login LIKE ? OR a.details LIKE ?)")
            params += [f"%{q}%"] * 2
        if self.action_var.get() != "Все действия":
            where.append("a.action = ?")
            params.append(self.action_var.get())
        rows = self.db.query(
            "SELECT a.id, a.created_at, a.action, a.details, "
            "       COALESCE(u.login, 'система') AS login "
            "FROM action_log a LEFT JOIN users u ON u.id = a.user_id "
            + ("WHERE " + " AND ".join(where) + " " if where else "")
            + "ORDER BY a.id DESC LIMIT 500", tuple(params))
        for r in rows:
            r["created_at"] = theme.fmt_dt(r["created_at"])
        self.table.set_rows(rows)

    # ------------------------------------------------------------------ действия
    def _export(self):
        import os
        try:
            result = reports.log_report(self.db)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Не удалось выгрузить журнал", str(e), parent=self)
            return
        try:
            self.db.log_action(self.user["id"], "ОТЧЁТ_ЖУРНАЛ",
                               f"Записей: {len(result['rows'])}")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Выгрузка сохранена, но действие не записано в журнал",
                                 str(e), parent=self)
        self.app.toast.show(f"Журнал выгружен: {os.path.basename(result['path'])}",
                            "success")

    def _clear(self):
        total = self.db.one("SELECT COUNT(*) AS n FROM action_log")["n"]
        if not messagebox.askyesno(
            "Очистка журнала",
            f"Удалить все записи журнала ({total} шт.)?\nДействие необратимо.",
            icon="warning", parent=self):
            return
        self.db.execute("DELETE FROM action_log")
        self.db.log_action(self.user["id"], "ЖУРНАЛ_ОЧИЩЕН", f"Удалено записей: {total}")
        self.app.toast.show("Журнал очищен", "info")
        self.refresh()
