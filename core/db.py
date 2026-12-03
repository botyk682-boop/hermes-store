# -*- coding: utf-8 -*-
"""Слой данных HERMES: SQLite, схема БД, тестовые данные, журнал действий.

Схема (8 таблиц, все связи через внешние ключи):
    roles        справочник ролей (Администратор / Пользователь)
    users        пользователи  -> roles(id)          [пароль = PBKDF2-хэш + соль]
    categories   справочник категорий товаров
    products     товары        -> categories(id)
    statuses     справочник статусов заказов
    orders       заказы        -> users(id), statuses(id)
    order_items  позиции       -> orders(id), products(id)  [каскадное удаление]
    action_log   журнал действий -> users(id)
"""
import os
import random
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from .security import hash_password, verify_password

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.environ.get("HERMES_DB_PATH") or (PROJECT_ROOT / "data" / "hermes.db")
BACKUP_DIR = PROJECT_ROOT / "backups"
BACKUP_PREFIX = "hermes_backup_"

SCHEMA = """
CREATE TABLE IF NOT EXISTS roles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    role_id       INTEGER NOT NULL REFERENCES roles(id),
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    price       REAL NOT NULL CHECK (price >= 0),
    stock       INTEGER NOT NULL CHECK (stock >= 0),
    description TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS statuses (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    status_id  INTEGER NOT NULL REFERENCES statuses(id),
    created_at TEXT NOT NULL,
    total      REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS order_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    price      REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS action_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER REFERENCES users(id),
    action     TEXT NOT NULL,
    details    TEXT,
    created_at TEXT NOT NULL
);
"""

# ------------------------------------------------------------- тестовые данные
ROLES = [
    ("admin", "Администратор: полный доступ, управление данными и пользователями"),
    ("user", "Пользователь: каталог, корзина и личные заказы"),
]

STATUSES = ["Новый", "Обрабатывается", "Отправлен", "Завершён", "Отменён"]

CATEGORIES = [
    ("Верхняя одежда", "Пальто, плащи и куртки"),
    ("Рубашки и топы", "Рубашки, блузки и лонгсливы"),
    ("Брюки и джинсы", "Классические и повседневные"),
    ("Платья", "Повседневные и вечерние"),
    ("Обувь", "Кроссовки, лоферы и ботинки"),
    ("Аксессуары", "Платки, ремни и перчатки"),
]

# (название, категория (индекс с 1), цена, остаток, описание)
PRODUCTS = [
    ("Пальто «Версаль»", 1, 24990, 8, "Двубортное шерстяное пальто с подплечниками"),
    ("Пальто кашемировое «Елисей»", 1, 31990, 4, "Кашемир 100%, прямой крой"),
    ("Тренч «Сена»", 1, 18990, 12, "Классический тренч с поясом"),
    ("Бомбер «Марс»", 1, 12990, 15, "Стёганый бомбер на весну"),
    ("Плащ «Лувр»", 1, 15990, 10, "Лёгкий непромокаемый плащ"),
    ("Рубашка «Монмартр»", 2, 5990, 25, "Оксфорд, длинный рукав"),
    ("Рубашка шёлковая «Опера»", 2, 8990, 14, "Шёлк с отложным воротником"),
    ("Лонгслив «Тюильри»", 2, 3990, 30, "Хлопок с начёсом"),
    ("Топ «Риволи»", 2, 3490, 22, "Трикотажный топ с круглым вырезом"),
    ("Блузка «Сорбонна»", 2, 6490, 0, "Шифоновая блузка с воланами"),
    ("Брюки «Конкорд»", 3, 7990, 18, "Классические шерстяные брюки"),
    ("Джинсы «Латинский квартал»", 3, 8490, 20, "Прямые, тёмный деним"),
    ("Чиносы «Бастилия»", 3, 6490, 16, "Хлопковые чиносы"),
    ("Шорты «Пляс»", 3, 4290, 9, "Льняные шорты"),
    ("Брюки костюмные «Грев»", 3, 9490, 11, "Зауженные со стрелками"),
    ("Платье «Мадлен»", 4, 13990, 7, "Трикотажное платье миди"),
    ("Платье вечернее «Гранд-Пале»", 4, 21990, 0, "Вечернее платье в пол"),
    ("Платье-миди «Пантеон»", 4, 11990, 9, "Платье с запáхом"),
    ("Сарафан «Марэ»", 4, 8990, 13, "Летний сарафан на бретелях"),
    ("Кроссовки «Рон-Пуан»", 5, 11990, 17, "Кожаные сникеры"),
    ("Лоферы «Сен-Жермен»", 5, 15990, 6, "Кожаные лоферы с пряжкой"),
    ("Ботинки «Шанз-Элизе»", 5, 17990, 8, "Челси на рифлёной подошве"),
    ("Балетки «Пасси»", 5, 9490, 3, "Замшевые балетки"),
    ("Платок шёлковый «Каре»", 6, 12990, 2, "Ручная роспись по шёлку"),
    ("Ремень «Медор»", 6, 8990, 12, "Кожа с H-пряжкой"),
    ("Сумка «Болида»", 6, 45990, 0, "Кожаная сумка-шоппер"),
    ("Шарф «Лион»", 6, 6990, 19, "Шерстяной шарф с бахромой"),
    ("Перчатки «Гренель»", 6, 5490, 5, "Кожаные перчатки с подкладкой"),
]

# (логин, пароль, ФИО, роль)
USERS = [
    ("admin", "admin123", "Шинько Сергей Владимирович", "admin"),
    ("demo", "demo123", "Демо Пользователь", "user"),
    ("mkovaleva", "maria123", "Ковалёва Мария Андреевна", "user"),
    ("dpetrov", "petrov123", "Петров Дмитрий Сергеевич", "user"),
    ("asidorova", "sidorova123", "Сидорова Анна Павловна", "user"),
    ("vkuznetsov", "kuznetsov123", "Кузнецов Виктор Олегович", "user"),
    ("ebelova", "belova123", "Белова Елена Ивановна", "user"),
]

# веса статусов заказов для тестовых данных (по индексу STATUSES)
_STATUS_WEIGHTS = [3, 4, 5, 8, 2]


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Database:
    """Обёртка над SQLite: запросы, транзакции, бэкапы, журнал."""

    def __init__(self, path=None):
        self.path = str(path or DB_PATH)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init_schema()
        if self.one("SELECT COUNT(*) AS n FROM users")["n"] == 0:
            self._seed()

    # ------------------------------------------------------------ инфраструктура
    def _init_schema(self):
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def query(self, sql, params=()) -> list:
        """Список словарей (все строки результата)."""
        cur = self.conn.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]

    def one(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None

    def execute(self, sql, params=()) -> int:
        """INSERT/UPDATE/DELETE с коммитом; возвращает lastrowid."""
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur.lastrowid

    @contextmanager
    def transaction(self):
        """Транзакция: всё или ничего (откат при исключении)."""
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def close(self):
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    # ------------------------------------------------------------------ аутентификация
    def authenticate(self, login: str, password: str):
        """Вход по логину и паролю. Возвращает пользователя или None."""
        row = self.one(
            "SELECT u.*, r.name AS role_name FROM users u "
            "JOIN roles r ON r.id = u.role_id WHERE u.login = ?",
            (login.strip(),),
        )
        if not row or not row["is_active"]:
            return None
        if not verify_password(password, row["password_hash"], row["salt"]):
            return None
        row.pop("password_hash")
        row.pop("salt")
        return row

    # ------------------------------------------------------------------ журнал действий
    def log_action(self, user_id, action: str, details: str = ""):
        self.execute(
            "INSERT INTO action_log (user_id, action, details, created_at) VALUES (?,?,?,?)",
            (user_id, action, details, _now_iso()),
        )

    # ------------------------------------------------------------------ склад и заказы
    def restore_order_stock(self, order_id: int):
        """Вернуть товары отменённого заказа на склад (по каждой позиции)."""
        with self.transaction() as conn:
            conn.execute(
                "UPDATE products SET stock = stock + ("
                "  SELECT COALESCE(SUM(oi.quantity), 0) FROM order_items oi"
                "  WHERE oi.order_id = ? AND oi.product_id = products.id) "
                "WHERE id IN (SELECT product_id FROM order_items WHERE order_id = ?)",
                (order_id, order_id),
            )

    def consume_order_stock(self, order_id: int) -> tuple:
        """Снова списать товары (снятие отмены). Возвращает (ok, сообщение)."""
        items = self.query(
            "SELECT p.id, p.stock, p.name, oi.quantity FROM order_items oi "
            "JOIN products p ON p.id = oi.product_id WHERE oi.order_id = ?",
            (order_id,),
        )
        for item in items:
            if item["stock"] < item["quantity"]:
                return False, (f"«{item['name']}»: на складе только {item['stock']} шт. "
                              f"для повторного списания")
        with self.transaction() as conn:
            for item in items:
                conn.execute("UPDATE products SET stock = stock - ? WHERE id = ?",
                             (item["quantity"], item["id"]))
        return True, ""

    # ------------------------------------------------------------------ резервные копии
    def backup_to(self, folder=None) -> str:
        """Резервная копия через API SQLite (консистентная, безопасная)."""
        folder = Path(folder) if folder else BACKUP_DIR
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (
            BACKUP_PREFIX + datetime.now().strftime("%Y-%m-%d_%H%M%S") + ".sqlite"
        )
        dst = sqlite3.connect(str(target))
        with dst:
            self.conn.backup(dst)
        dst.close()
        return str(target)

    def list_backups(self, folder=None) -> list:
        folder = Path(folder) if folder else BACKUP_DIR
        if not folder.exists():
            return []
        return sorted(
            [str(p) for p in folder.glob(BACKUP_PREFIX + "*.sqlite")],
            reverse=True,
        )

    def restore_from(self, backup_path: str):
        """Восстановление из копии: закрываем соединение и заменяем файл."""
        self.conn.close()
        shutil.copy2(backup_path, self.path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init_schema()

    # ------------------------------------------------------------------ наполнение
    def _seed(self):
        """Тестовые данные: 29 товаров, 7 пользователей, 22 заказа и др."""
        rng = random.Random(42)
        now = datetime.now()
        with self.transaction() as conn:
            for name, desc in ROLES:
                conn.execute("INSERT INTO roles (name, description) VALUES (?,?)", (name, desc))
            for name in STATUSES:
                conn.execute("INSERT INTO statuses (name) VALUES (?)", (name,))
            for name, desc in CATEGORIES:
                conn.execute(
                    "INSERT INTO categories (name, description) VALUES (?,?)", (name, desc)
                )
            for name, cat, price, stock, desc in PRODUCTS:
                conn.execute(
                    "INSERT INTO products (name, category_id, price, stock, description, created_at) "
                    "VALUES (?,?,?,?,?,?)",
                    (name, cat, price, stock, desc,
                     (now - timedelta(days=rng.randint(1, 180))).strftime("%Y-%m-%d %H:%M:%S")),
                )
            for login, pwd, fio, role in USERS:
                digest, salt = hash_password(pwd)
                conn.execute(
                    "INSERT INTO users (login, password_hash, salt, full_name, role_id, is_active, created_at) "
                    "VALUES (?,?,?,?,?,1,?)",
                    (login, digest, salt, fio, 1 if role == "admin" else 2,
                     (now - timedelta(days=rng.randint(10, 300))).strftime("%Y-%m-%d %H:%M:%S")),
                )
            # 22 заказа за последние 50 дней
            buyer_ids = [2, 3, 4, 5, 6, 7]  # все, кроме администратора
            for _ in range(22):
                uid = rng.choice(buyer_ids)
                dt = now - timedelta(days=rng.randint(0, 50), minutes=rng.randint(0, 1400))
                status_id = rng.choices([1, 2, 3, 4, 5], weights=_STATUS_WEIGHTS)[0]
                order_date = dt.strftime("%Y-%m-%d %H:%M:%S")
                order_id = conn.execute(
                    "INSERT INTO orders (user_id, status_id, created_at, total) VALUES (?,?,?,0)",
                    (uid, status_id, order_date),
                ).lastrowid
                picks = rng.sample(PRODUCTS, k=rng.randint(1, 4))
                total = 0.0
                for name, _c, price, _s, _d in picks:
                    qty = rng.randint(1, 3)
                    pid = conn.execute(
                        "SELECT id FROM products WHERE name = ?", (name,)
                    ).fetchone()[0]
                    conn.execute(
                        "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?,?,?,?)",
                        (order_id, pid, qty, price),
                    )
                    total += price * qty
                conn.execute("UPDATE orders SET total = ? WHERE id = ?", (total, order_id))
            # журнал: предыстория системы
            for login, action, details, days in [
                ("admin", "ВХОД", "Вход в систему", 12),
                ("demo", "ВХОД", "Вход в систему", 9),
                ("mkovaleva", "ЗАКАЗ_СОЗДАН", "Заказ оформлен через корзину", 8),
                ("dpetrov", "ЗАКАЗ_СОЗДАН", "Заказ оформлен через корзину", 7),
                ("admin", "РЕЗЕРВНАЯ_КОПИЯ", "Создана резервная копия БД", 6),
                ("asidorova", "ЗАКАЗ_ОТМЕНЁН", "Заказ отменён пользователем", 5),
                ("demo", "ПОИСК", "Запрос: пальто", 4),
                ("admin", "ТОВАР_ИЗМЕНЁН", "Обновлена цена: Тренч «Сена»", 3),
                ("vkuznetsov", "ЗАКАЗ_СОЗДАН", "Заказ оформлен через корзину", 2),
                ("ebelova", "ВХОД", "Вход в систему", 1),
            ]:
                uid = conn.execute(
                    "SELECT id FROM users WHERE login = ?", (login,)
                ).fetchone()[0]
                conn.execute(
                    "INSERT INTO action_log (user_id, action, details, created_at) VALUES (?,?,?,?)",
                    (uid, action, details,
                     (now - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")),
                )
