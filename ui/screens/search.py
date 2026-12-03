# -*- coding: utf-8 -*-
"""Сквозной поиск по приложению (требование №11).

Ищет товары, заказы, пользователей и журнал (для администратора).
Двойной клик по результату открывает соответствующий раздел.
"""
from .. import theme
from ..widgets import Table
from .base import PanelScreen


class SearchScreen(PanelScreen):
    key = "search"
    title = "Поиск"
    subtitle = "Сквозной поиск по товарам, заказам и пользователям"
    crumbs = (("Главная", "home"), ("Поиск", None))

    def __init__(self, app, query=""):
        self.query = (query or "").strip()
        if self.query:
            self.subtitle = f"Результаты по запросу «{self.query}»"
        super().__init__(app)

    def build(self):
        self.table = Table(
            self.body,
            columns=[
                ("kind", "Раздел", 130, "w"),
                ("title", "Название", 340, "w"),
                ("info", "Подробности", 420, "w"),
            ],
            height=18,
            on_double=self._open,
        )
        self.table.pack(fill="both", expand=True)
        self.table.set_row_tag_color("Товар", theme.COLORS["panel"], theme.COLORS["orange"])
        self.table.set_row_tag_color("Заказ", theme.COLORS["panel"], theme.COLORS["gold"])
        self.table.set_row_tag_color("Пользователь", theme.COLORS["panel"], theme.COLORS["success"])
        self.table.set_row_tag_color("Журнал", theme.COLORS["panel"], theme.COLORS["muted"])

    # ------------------------------------------------------------------ данные
    def refresh(self):
        q = f"%{self.query}%"
        rows = []
        for r in self.db.query(
            "SELECT p.id, p.name, p.price, p.stock, c.name AS category_name "
            "FROM products p JOIN categories c ON c.id = p.category_id "
            "WHERE p.name LIKE ? OR c.name LIKE ? OR p.description LIKE ? "
            "ORDER BY p.name LIMIT 30", (q, q, q)
        ):
            rows.append({
                "kind": "Товар", "title": r["name"], "id": r["id"],
                "info": f"{r['category_name']} · {theme.fmt_money(r['price'])} · "
                        f"остаток {r['stock']} шт.",
            })
        for r in self.db.query(
            "SELECT o.id, o.created_at, o.total, u.login, s.name AS status_name "
            "FROM orders o JOIN users u ON u.id = o.user_id "
            "JOIN statuses s ON s.id = o.status_id "
            "WHERE CAST(o.id AS TEXT) LIKE ? OR u.login LIKE ? OR u.full_name LIKE ? "
            "ORDER BY o.id DESC LIMIT 30", (q, q, q)
        ):
            rows.append({
                "kind": "Заказ", "title": f"Заказ №{r['id']}", "id": r["id"],
                "info": f"{theme.fmt_dt(r['created_at'])} · {r['login']} · "
                        f"{theme.fmt_money(r['total'])} · {r['status_name']}",
            })
        if self.user["role_name"] == "admin":
            for r in self.db.query(
                "SELECT id, login, full_name, role_id FROM users "
                "WHERE login LIKE ? OR full_name LIKE ? ORDER BY login LIMIT 30", (q, q)
            ):
                rows.append({
                    "kind": "Пользователь", "title": r["login"], "id": r["id"],
                    "info": f"{r['full_name']} · "
                            f"{'Администратор' if r['role_id'] == 1 else 'Пользователь'}",
                })
            for r in self.db.query(
                "SELECT a.action, a.details, a.created_at, COALESCE(u.login, '—') AS login "
                "FROM action_log a LEFT JOIN users u ON u.id = a.user_id "
                "WHERE a.action LIKE ? OR a.details LIKE ? "
                "ORDER BY a.id DESC LIMIT 20", (q, q)
            ):
                rows.append({
                    "kind": "Журнал", "title": r["action"], "id": r["action"],
                    "info": f"{theme.fmt_dt(r['created_at'])} · {r['login']} · {r['details'] or ''}",
                })
        self.table.set_rows(rows, tag_key="kind")
        if not rows:
            self.empty_state(f"По запросу «{self.query}» ничего не найдено")
        self.db.log_action(self.user["id"], "ПОИСК",
                           f"Запрос: {self.query} · найдено {len(rows)}")

    # ------------------------------------------------------------------ переходы
    def _open(self, row):
        if not row:
            return
        kind = row["kind"]
        if kind == "Товар":
            self.app.navigate("catalog")
        elif kind == "Заказ":
            self.app.navigate("admin_orders" if self.user["role_name"] == "admin"
                              else "myorders")
        elif kind == "Пользователь":
            self.app.navigate("admin_users")
        elif kind == "Журнал":
            self.app.navigate("admin_log")
