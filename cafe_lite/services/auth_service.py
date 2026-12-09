"""Вход в систему и работа с паролями.

Пароли хранятся в виде хеша PBKDF2-HMAC-SHA256 со случайной солью. Хеш вычисляет Qt
(QPasswordDigestor из PyQt6.QtNetwork), поэтому сторонние библиотеки не нужны.
Формат строки в БД: pbkdf2_sha256$<итерации>$<соль hex>$<хеш hex>.
"""
from __future__ import annotations

import logging
import os

from PyQt6.QtCore import QByteArray, QCryptographicHash
from PyQt6.QtNetwork import QPasswordDigestor

from cafe_lite.db import Database
from cafe_lite.models import EmployeeStatus, User
from cafe_lite.repositories import UserRepository
from cafe_lite.services.errors import AuthenticationError

log = logging.getLogger(__name__)

ALGORITHM = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 300_000
SALT_BYTES = 16
KEY_BYTES = 32
MAX_PASSWORD_BYTES = 1024


def _derive(password: str, salt: bytes, iterations: int) -> bytes:
    key = QPasswordDigestor.deriveKeyPbkdf2(
        QCryptographicHash.Algorithm.Sha256, QByteArray(password.encode("utf-8")),
        QByteArray(salt), iterations, KEY_BYTES,
    )
    return bytes(key)


def _equal(a: bytes, b: bytes) -> bool:
    """Сравнение за постоянное время (не зависит от того, где различие)."""
    if len(a) != len(b):
        return False
    diff = 0
    for x, y in zip(a, b):
        diff |= x ^ y
    return diff == 0


def hash_password(password: str) -> str:
    salt = os.urandom(SALT_BYTES)
    key = _derive(password, salt, PBKDF2_ITERATIONS)
    return f"{ALGORITHM}${PBKDF2_ITERATIONS}${salt.hex()}${key.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, key_hex = password_hash.split("$")
        if algorithm != ALGORITHM:
            return False
        expected = bytes.fromhex(key_hex)
        return _equal(_derive(password, bytes.fromhex(salt_hex), int(iterations)), expected)
    except ValueError:
        return False


class AuthService:
    def __init__(self, db: Database) -> None:
        self._db = db

    def needs_first_admin(self) -> bool:
        """True, если в БД ещё нет ни одного сотрудника."""
        with self._db.read() as conn:
            return UserRepository(conn).count() == 0

    def login(self, login: str, password: str) -> User:
        login = (login or "").strip()
        if not login or not password:
            raise AuthenticationError("Введите логин и пароль.")
        with self._db.read() as conn:
            user = UserRepository(conn).get_by_login(login)
        if user is None or not verify_password(password, user.password_hash):
            log.info("Неудачная попытка входа: %s", login)
            raise AuthenticationError("Неверный логин или пароль.")
        if user.status == EmployeeStatus.FIRED:
            log.info("Попытка входа уволенного сотрудника: %s", login)
            raise AuthenticationError("Вход запрещён: сотрудник уволен.")
        log.info("Вход: %s (%s)", user.login, user.role)
        return user
