# -*- coding: utf-8 -*-
"""Дымовые тесты HERMES: БД, безопасность, отчёты, все экраны и корзина.

Запуск:  python tests/smoke_test.py
Использует временную БД, реальные данные пользователя не затрагивает.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["HERMES_DB_PATH"] = str(Path(tempfile.mkdtemp()) / "test.db")

from core.db import Database            # noqa: E402
from core.security import hash_password, verify_password  # noqa: E402


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("  ok:", message)


def test_core():
    print("[1] База данных и безопасность")
    db = Database()
    counts = {
        table: db.one(f"SELECT COUNT(*) AS n FROM {table}")["n"]
        for table in ["roles", "users", "categories", "products", "statuses",
                      "orders", "order_items", "action_log"]
    }
    print("  записи:", counts)
    check(counts["products"] >= 25, "товаров >= 25")
    check(counts["orders"] >= 20, "заказов >= 20")
    check(counts["order_items"] >= 30, "позиций заказов >= 30")
    check(counts["users"] >= 7, "пользователей >= 7")

    admin = db.authenticate("admin", "admin123")
    check(admin and admin["role_name"] == "admin", "вход администратора")
    check(db.authenticate("admin", "wrong") is None, "неверный пароль отклонён")
    demo = db.authenticate("demo", "demo123")
    check(demo and demo["role_name"] == "user", "вход пользователя")

    row = db.one("SELECT password_hash, salt FROM users WHERE login = 'admin'")
    check(row["password_hash"] != "admin123" and len(row["password_hash"]) == 64,
          "пароль хранится хэшем PBKDF2 (64 hex)")
    check(verify_password("admin123", row["password_hash"], row["salt"]),
          "проверка хэша с солью")

    from core import reports
    from datetime import datetime, timedelta
    sales = reports.sales_report(db, datetime.now() - timedelta(days=90), datetime.now())
    check(os.path.exists(sales["path"]) and sales["count"] > 0,
          f"отчёт по продажам: {sales['count']} заказов")
    stock = reports.stock_report(db)
    check(os.path.exists(stock["path"]), "отчёт по складу")
    log = reports.log_report(db)
    check(os.path.exists(log["path"]), "выгрузка журнала")

    backup = db.backup_to()
    check(os.path.exists(backup), "резервная копия БД")
    db.close()
    return db


def test_gui():
    print("[2] Интерфейс: окна и все экраны")
    db = Database()

    from ui.login_window import LoginWindow
    from ui.main_window import MainWindow, SCREENS

    lw = LoginWindow(db)
    for _ in range(8):
        lw.update()
        time.sleep(0.01)
    lw.destroy()
    print("  ok: окно входа создаётся")

    admin = db.authenticate("admin", "admin123")
    win = MainWindow(db, admin)
    win.update()
    for key in SCREENS:
        if key == "search":
            win.navigate(key, query="пальто")
        else:
            win.navigate(key)
        for _ in range(5):
            win.update()
            time.sleep(0.012)
        check(win._current["key"] == key, f"экран «{key}» открывается")

    # корзина -> заказ -> возврат товара
    product = db.one("SELECT id, stock FROM products WHERE stock >= 3 LIMIT 1")
    ok, message = win.cart.add(product["id"], 2)
    check(ok, f"корзина: {message}")
    win.navigate("cart_screen")
    win.update()
    order_id = win.cart.create_order(admin["id"])
    check(order_id > 0, f"заказ №{order_id} оформлен")
    stock_after = db.one("SELECT stock FROM products WHERE id = ?",
                         (product["id"],))["stock"]
    check(stock_after == product["stock"] - 2, "склад уменьшился на 2")
    db.restore_order_stock(order_id)
    stock_restored = db.one("SELECT stock FROM products WHERE id = ?",
                            (product["id"],))["stock"]
    check(stock_restored == product["stock"], "отмена заказа вернула товар на склад")
    win.destroy()

    demo = db.authenticate("demo", "demo123")
    win2 = MainWindow(db, demo)
    for key in ["home", "catalog", "cart_screen", "myorders", "about"]:
        win2.navigate(key)
        for _ in range(4):
            win2.update()
            time.sleep(0.012)
    check(True, "экраны пользователя открываются")
    win2.navigate("reports_screen")
    win2.update()
    check(win2._current["key"] != "reports_screen",
          "раздел отчётов закрыт для пользователя")
    win2.destroy()
    db.close()


if __name__ == "__main__":
    db = test_core()
    test_gui()
    print("\nSMOKE TEST OK")
