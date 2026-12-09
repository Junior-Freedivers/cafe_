"""Отчёт в PDF: HTML-разметка, которую Qt печатает в PDF со шрифтом DejaVu Sans."""
from __future__ import annotations

from html import escape
from pathlib import Path

from cafe_lite.formatting import format_money
from cafe_lite.reports.data import ReportData
from cafe_lite.reports.qt_pdf import html_to_pdf

# ширина колонок в процентах; «Состав» получает остаток
_WIDTHS = [7, 9, 6, 12, 8, 0, 9, 9]
_PAYMENT_WIDTHS = [9, 5]


def report_html(report: ReportData) -> str:
    widths = _WIDTHS + (_PAYMENT_WIDTHS if report.with_payment else [])
    widths[5] = 100 - sum(widths)
    head = "".join(
        f"<th width='{w}%' align='left' bgcolor='#e0e0e0'>{escape(c)}</th>" for c, w in zip(report.columns, widths)
    )
    rows = []
    for i, r in enumerate(report.rows):
        bg = "#ffffff" if i % 2 == 0 else "#f5f5f5"
        cells = [
            str(r.number), f"{r.created_at:%d.%m %H:%M}", str(r.table), escape(r.waiter), str(r.guests),
            escape(r.composition), escape(r.status),
        ]
        tds = "".join(f"<td>{c}</td>" for c in cells)
        tds += f"<td align='right'>{format_money(r.amount_kop)}</td>"
        if report.with_payment:
            tds += f"<td>{escape(r.payment or '')}</td><td>{r.receipt_number or ''}</td>"
        rows.append(f"<tr bgcolor='{bg}'>{tds}</tr>")
    empty = "<p>Заказов нет.</p>" if not report.rows else ""
    totals = "".join(
        f"<tr><td width='70%'>{escape(t.label)}</td><td align='right'><b>{escape(t.value)}</b></td></tr>"
        for t in report.totals
    )
    return f"""
<html><body style="font-size:9pt">
<p style="font-size:16pt"><b>{escape(report.title)}</b></p>
<p style="font-size:10pt"><b>Смена:</b> {escape(report.shift)}<br>
<b>Дата формирования:</b> {report.generated_at:%d.%m.%Y %H:%M}<br>
<b>Сформировал:</b> {escape(report.author)}</p>
<table width="100%" border="1" cellspacing="0" cellpadding="3" style="border-collapse: collapse; border-color: #9e9e9e">
<thead><tr>{head}</tr></thead>
{''.join(rows)}
</table>
{empty}
<p style="font-size:10pt"><b>Итоги</b></p>
<table width="55%" cellspacing="0" cellpadding="3" style="font-size:10pt">{totals}</table>
</body></html>"""


def write_pdf(report: ReportData, path: Path) -> None:
    html_to_pdf(report_html(report), path, title=report.title, author=report.author, landscape=True)
