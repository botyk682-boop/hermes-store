# -*- coding: utf-8 -*-
"""Модель корзины: подсчёт сумм, скидки и оформление заказа.

Правило расчёта: на каждую позицию с количеством 3 шт. и более
действует скидка 5% на эту позицию.
"""
from .security import v_qty


class StockError(Exception):
    """Товара на складе меньше, чем запрошено в корзине."""


class Cart:
    def __init__(self, db):
        self.db = db
        self._items = {}  # product_id -> quantity

    # -------------------------------------------------------------- операции
    def add(self, product_id: int, qty: int = 1):
        """Добавить товар (проверяя склад). Возвращает (ok, сообщение)."""
        product = self.db.one(
            "SELECT p.*, c.name AS category_name FROM products p "
            "JOIN categories c ON c.id = p.category_id WHERE p.id = ?",
            (product_id,),
        )
        if not product:
            return False, "Товар не найден"
        in_cart = self._items.get(product_id, 0)
        if in_cart + qty > product["stock"]:
            return False, f"На складе только {product['stock']} шт. «{product['name']}»"
        self._items[product_id] = in_cart + qty
        return True, f"Добавлено: {product['name']}"

    def set_qty(self, product_id: int, qty: int):
        if qty <= 0:
            self._items.pop(product_id, None)
            return
        err = v_qty(str(qty))
        if err:
            return
        self._items[product_id] = qty

    def remove(self, product_id: int):
        self._items.pop(product_id, None)

    def clear(self):
        self._items.clear()

    def count(self) -> int:
        """Общее количество штук в корзине (для бейджа в шапке)."""
        return sum(self._items.values())

    def qty_of(self, product_id: int) -> int:
        """Сколько штук конкретного товара лежит в корзине."""
        return self._items.get(product_id, 0)

    def is_empty(self) -> bool:
        return not self._items

    # -------------------------------------------------------------- выборки
    def lines(self) -> list:
        """Позиции корзины с актуальными ценами и остатками из БД."""
        if not self._items:
            return []
        marks = ",".join("?" * len(self._items))
        rows = self.db.query(
            f"SELECT p.*, c.name AS category_name FROM products p "
            f"JOIN categories c ON c.id = p.category_id "
            f"WHERE p.id IN ({marks}) ORDER BY p.name",
            tuple(self._items),
        )
        result = []
        for row in rows:
            qty = self._items[row["id"]]
            line_sum = row["price"] * qty
            discount = line_sum * 0.05 if qty >= 3 else 0.0
            result.append(
                {
                    **row,
                    "qty": qty,
                    "line_sum": line_sum,
                    "line_discount": discount,
                }
            )
        return result

    def totals(self) -> dict:
        """Итоги корзины: сумма, скидка, к оплате, количество позиций."""
        lines = self.lines()
        subtotal = sum(l["line_sum"] for l in lines)
        discount = sum(l["line_discount"] for l in lines)
        return {
            "lines": lines,
            "subtotal": subtotal,
            "discount": discount,
            "total": subtotal - discount,
            "count": sum(l["qty"] for l in lines),
        }

    # -------------------------------------------------------------- оформление
    def create_order(self, user_id: int) -> int:
        """Создать заказ в БД (транзакция). Возвращает номер заказа.

        Бросает StockError, если товар уже раскупили, пока он лежал в корзине.
        """
        totals = self.totals()
        lines = totals["lines"]
        if not lines:
            raise StockError("Корзина пуста")
        for line in lines:  # свежая проверка остатков
            if line["qty"] > line["stock"]:
                raise StockError(
                    f"«{line['name']}»: на складе осталось {line['stock']} шт."
                )
        with self.db.transaction() as conn:
            order_id = conn.execute(
                "INSERT INTO orders (user_id, status_id, created_at, total) "
                "VALUES (?, 1, datetime('now', 'localtime'), ?)",
                (user_id, totals["total"]),
            ).lastrowid
            for line in lines:
                conn.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, price) "
                    "VALUES (?,?,?,?)",
                    (order_id, line["id"], line["qty"], line["price"]),
                )
                conn.execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ?",
                    (line["qty"], line["id"]),
                )
        self.clear()
        return order_id
