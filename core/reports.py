# -*- coding: utf-8 -*-
"""Отчёты HERMES: выгрузка в CSV (открывается в Excel).

Формат: разделитель «;», кодировка UTF-8 с BOM — кириллица в Excel
отображается корректно без настройки импорта.
"""
import csv
import os
import tempfile
from datetime import datetime
from pathlib import Path

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"


def _ensure_dir(path) -> Path:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _save(path, header, rows, footer_lines=()):
    """Атомарно записать CSV: не оставлять обрезанный/битый отчёт при ошибке."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";", lineterminator="\n")
            writer.writerow(["HERMES — магазин одежды"])
            writer.writerow([f"Отчёт сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"])
            writer.writerow([])
            writer.writerow(header)
            writer.writerows(rows)
            if footer_lines:
                writer.writerow([])
                for line in footer_lines:
                    writer.writerow([line])
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return str(path)


def _fmt_money(value) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


# --------------------------------------------------------------------- отчёт 1
def sales_report(db, date_from: datetime, date_to: datetime, out_path=None) -> dict:
    """Отчёт по продажам за период. Возвращает {path, rows, totals}."""
    rows = db.query(
        "SELECT o.id, o.created_at, u.login, s.name AS status_name, o.total, "
        "  (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS items_count "
        "FROM orders o "
        "JOIN users u ON u.id = o.user_id "
        "JOIN statuses s ON s.id = o.status_id "
        "WHERE o.created_at BETWEEN ? AND ? "
        "ORDER BY o.created_at, o.id",
        (date_from.strftime("%Y-%m-%d 00:00:00"), date_to.strftime("%Y-%m-%d 23:59:59")),
    )
    # в выручку не входят отменённые заказы
    revenue = sum(r["total"] for r in rows if r["status_name"] != "Отменён")
    csv_rows = [
        [
            r["id"],
            datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M:%S").strftime("%d.%m.%Y %H:%M"),
            r["login"],
            r["status_name"],
            r["items_count"],
            _fmt_money(r["total"]),
        ]
        for r in rows
    ]
    if out_path is None:
        out_path = _ensure_dir(REPORTS_DIR) / (
            f"Отчёт_продажи_{date_from.strftime('%Y%m%d')}_{date_to.strftime('%Y%m%d')}.csv"
        )
    path = _save(
        out_path,
        ["№ заказа", "Дата", "Покупатель", "Статус", "Позиций", "Сумма, Br"],
        csv_rows,
        footer_lines=[
            f"Заказов за период: {len(rows)}",
            f"Выручка (без отменённых): {_fmt_money(revenue)} Br",
        ],
    )
    return {"path": path, "rows": rows, "revenue": revenue, "count": len(rows)}


# --------------------------------------------------------------------- отчёт 2
def stock_report(db, category_id=None, out_path=None) -> dict:
    """Отчёт по складу: остатки и стоимость. Возвращает {path, rows}."""
    where, params = "", ()
    if category_id:
        where = "WHERE p.category_id = ?"
        params = (category_id,)
    rows = db.query(
        "SELECT p.name, c.name AS category_name, p.price, p.stock, p.price * p.stock AS stock_value "
        "FROM products p JOIN categories c ON c.id = p.category_id "
        f"{where} ORDER BY c.name, p.name, p.id",
        params,
    )
    def stock_state(stock):
        if stock == 0:
            return "Нет в наличии"
        return "Мало" if stock < 5 else "В наличии"

    csv_rows = [
        [
            r["name"],
            r["category_name"],
            _fmt_money(r["price"]),
            r["stock"],
            _fmt_money(r["stock_value"]),
            stock_state(r["stock"]),
        ]
        for r in rows
    ]
    total_value = sum(r["stock_value"] for r in rows)
    if out_path is None:
        out_path = _ensure_dir(REPORTS_DIR) / "Отчёт_склад.csv"
    path = _save(
        out_path,
        ["Товар", "Категория", "Цена, Br", "Остаток, шт.", "Стоимость остатка, Br", "Состояние"],
        csv_rows,
        footer_lines=[
            f"Позиций: {len(rows)}",
            f"Общая стоимость остатков: {_fmt_money(total_value)} Br",
        ],
    )
    return {"path": path, "rows": rows, "total_value": total_value}


# --------------------------------------------------------------------- отчёт 3 (бонус)
def log_report(db, out_path=None) -> dict:
    """Выгрузка журнала действий (для администратора)."""
    rows = db.query(
        "SELECT a.id, a.created_at, COALESCE(u.login, 'система') AS login, a.action, a.details "
        "FROM action_log a LEFT JOIN users u ON u.id = a.user_id "
        "ORDER BY a.created_at DESC, a.id DESC LIMIT 2000"
    )
    csv_rows = [
        [
            datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M:%S").strftime("%d.%m.%Y %H:%M:%S"),
            r["login"],
            r["action"],
            r["details"] or "",
        ]
        for r in rows
    ]
    if out_path is None:
        out_path = _ensure_dir(REPORTS_DIR) / "Отчёт_журнал_действий.csv"
    path = _save(
        out_path,
        ["Дата и время", "Пользователь", "Действие", "Подробности"],
        csv_rows,
        footer_lines=[f"Всего записей: {len(rows)}"],
    )
    return {"path": path, "rows": rows}


def open_file(path: str) -> bool:
    """Открыть файл в системном приложении (Excel/Блокнот), не ломая отчёт."""
    if not path or not os.path.exists(path):
        return False
    try:
        os.startfile(path)  # noqa: Windows-only, как и весь проект
        return True
    except OSError:
        return False
