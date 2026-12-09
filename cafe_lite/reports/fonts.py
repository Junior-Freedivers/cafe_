"""Подключение TTF-шрифта с кириллицей (DejaVu Sans) к Qt для PDF."""
from __future__ import annotations

from PyQt6.QtGui import QFontDatabase, QGuiApplication

from cafe_lite.config import FONTS_DIR
from cafe_lite.services.errors import ServiceError

FAMILY = "DejaVu Sans"
_FILES = ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf")
_loaded = False


def ensure_fonts() -> str:
    """Регистрирует шрифты в Qt (один раз) и возвращает имя семейства."""
    global _loaded
    if _loaded:
        return FAMILY
    if QGuiApplication.instance() is None:
        raise ServiceError("Для формирования PDF нужно запущенное приложение Qt.")
    for filename in _FILES:
        path = FONTS_DIR / filename
        if not path.is_file():
            raise ServiceError(
                f"Не найден шрифт {filename} в папке {FONTS_DIR}. Без него PDF не будет отображать кириллицу."
            )
        if QFontDatabase.addApplicationFont(str(path)) < 0:
            raise ServiceError(f"Не удалось загрузить шрифт {filename}.")
    _loaded = True
    return FAMILY
