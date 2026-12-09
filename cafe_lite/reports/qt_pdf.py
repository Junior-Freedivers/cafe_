"""Печать HTML-документа в PDF средствами Qt (QTextDocument + QPdfWriter).

Страницы размечаются вручную: так поля страницы задаются точно (QTextDocument.print
добавил бы свои 2 см), а внизу каждой страницы печатается «Стр. N».
"""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QMarginsF, QRectF, QSizeF, Qt
from PyQt6.QtGui import (
    QAbstractTextDocumentLayout,
    QFont,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QTextDocument,
)

from cafe_lite.reports.fonts import ensure_fonts
from cafe_lite.services.errors import ServiceError

RESOLUTION = 300  # точек на дюйм
FOOTER_MM = 7


def html_to_pdf(html: str, path: Path, *, title: str, author: str, landscape: bool) -> None:
    family = ensure_fonts()
    writer = QPdfWriter(str(path))
    writer.setTitle(title)
    writer.setCreator(author)
    writer.setResolution(RESOLUTION)
    writer.setPageLayout(QPageLayout(
        QPageSize(QPageSize.PageSizeId.A4),
        QPageLayout.Orientation.Landscape if landscape else QPageLayout.Orientation.Portrait,
        QMarginsF(12, 12, 12, 8),
        QPageLayout.Unit.Millimeter,
    ))

    painter = QPainter()
    if not painter.begin(writer):
        raise ServiceError(f"Не удалось создать PDF «{path.name}». Проверьте, что файл не открыт в другой программе.")
    try:
        doc = QTextDocument()
        doc.documentLayout().setPaintDevice(writer)  # размеры шрифтов в пунктах — с учётом 300 dpi
        doc.setDefaultFont(QFont(family, 9))
        doc.setDefaultStyleSheet(f"body, table, td, th, p {{ font-family: '{family}'; }}")
        doc.setDocumentMargin(0)
        doc.setHtml(html)

        page = writer.pageLayout().paintRectPixels(RESOLUTION)
        footer = FOOTER_MM / 25.4 * RESOLUTION
        body_height = page.height() - footer
        doc.setPageSize(QSizeF(page.width(), body_height))  # QTextDocument разбивает текст на страницы

        footer_font = QFont(family, 7)
        pages = doc.pageCount()
        for index in range(pages):
            if index:
                writer.newPage()
            painter.save()
            painter.translate(0, -index * body_height)
            context = QAbstractTextDocumentLayout.PaintContext()
            context.clip = QRectF(0, index * body_height, page.width(), body_height)
            painter.setClipRect(context.clip)
            doc.documentLayout().draw(painter, context)
            painter.restore()
            painter.setFont(footer_font)
            painter.drawText(QRectF(0, body_height, page.width(), footer),
                             int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom),
                             f"Стр. {index + 1} из {pages}")
    finally:
        painter.end()
    del writer  # файл дописывается при уничтожении QPdfWriter
    if not path.is_file() or path.stat().st_size == 0:
        raise ServiceError(f"Не удалось записать PDF «{path.name}».")
