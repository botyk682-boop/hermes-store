# -*- coding: utf-8 -*-
"""HERMES — магазин одежды. Точка входа.

Запуск:  python main.py
Требования: Python 3.10+ (стандартная библиотека, внешних зависимостей нет).

Сценарий работы окна: вход -> главное окно -> выход -> снова вход
(учётные записи переключаются без перезапуска программы).
"""
import ctypes
import traceback

from core.db import Database
from ui.login_window import LoginWindow
from ui.main_window import MainWindow


def enable_dpi_awareness():
    """Чёткий текст на мониторах с масштабированием (Windows)."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass


def run_login(db):
    window = LoginWindow(db)
    window.mainloop()
    return window.result_user


def run_main(db, user):
    window = MainWindow(db, user)
    window.mainloop()
    return window.logged_out


def main():
    enable_dpi_awareness()
    db = Database()
    try:
        while True:
            user = run_login(db)
            if not user:
                break
            if not run_main(db, user):
                break
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    main()
