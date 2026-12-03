# -*- coding: utf-8 -*-
"""Безопасность приложения HERMES.

Пароли НИКОГДА не хранятся в открытом виде: используется PBKDF2-HMAC-SHA256
со случайной солью (16 байт) и 120 000 итераций. Сравнение хэшей —
константное время (hmac.compare_digest), защита от timing-атак.

Здесь же собраны валидаторы ввода: каждая форма приложения проверяет данные
этими функциями перед записью в БД.
"""
import hashlib
import hmac
import os
import re
from datetime import datetime

PBKDF2_ITERATIONS = 120_000


# ------------------------------------------------------------------ пароли
def hash_password(password: str):
    """Сгенерировать пару (хэш, соль) для пароля."""
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS
    ).hex()
    return digest, salt


def verify_password(password: str, digest_hex: str, salt_hex: str) -> bool:
    """Проверить пароль против сохранённого хэша с солью."""
    try:
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), PBKDF2_ITERATIONS
        ).hex()
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, digest_hex)


# --------------------------------------------------------------- валидаторы
# Каждый валидатор возвращает текст ошибки или None (всё в порядке).
def v_required(value, field="Поле", min_len=2, max_len=200):
    value = (value or "").strip()
    if len(value) < min_len:
        return f"{field}: минимум {min_len} симв."
    if len(value) > max_len:
        return f"{field}: максимум {max_len} симв."
    return None


def v_login(value):
    value = (value or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", value):
        return "Логин: 3–20 символов (латиница, цифры, _)"
    return None


def v_password(value):
    value = value or ""
    if len(value) < 6:
        return "Пароль: минимум 6 символов"
    if len(value) > 64:
        return "Пароль: максимум 64 символа"
    return None


def v_price(value):
    value = (value or "").strip().replace(",", ".")
    try:
        price = float(value)
    except ValueError:
        return "Цена: число, например 4990.50"
    if not (0 <= price <= 1_000_000):
        return "Цена: от 0 до 1 000 000"
    return None


def v_stock(value):
    value = (value or "").strip()
    if not value.isdigit():
        return "Остаток: целое неотрицательное число"
    if not (0 <= int(value) <= 100_000):
        return "Остаток: от 0 до 100 000"
    return None


def v_qty(value):
    value = (value or "").strip()
    if not value.isdigit() or not (1 <= int(value) <= 99):
        return "Количество: целое число от 1 до 99"
    return None


def v_date(value):
    try:
        datetime.strptime((value or "").strip(), "%d.%m.%Y")
    except ValueError:
        return "Дата в формате ДД.ММ.ГГГГ"
    return None


# ------------------------------------------------------------------ парсеры
def parse_date(value) -> datetime:
    """Дата из строки ДД.ММ.ГГГГ (валидацию пройти должна заранее)."""
    return datetime.strptime(value.strip(), "%d.%m.%Y")


def parse_price(value) -> float:
    return float((value or "").strip().replace(",", "."))


def parse_int(value) -> int:
    return int((value or "").strip())
