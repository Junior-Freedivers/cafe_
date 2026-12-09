"""Приходно-кассовый ордер (ПКО) в PDF средствами Qt."""
from __future__ import annotations

from html import escape
from pathlib import Path

from cafe_lite.formatting import format_money
from cafe_lite.models import Order
from cafe_lite.reports.money_words import amount_in_words
from cafe_lite.reports.qt_pdf import html_to_pdf
from cafe_lite.services.errors import ServiceError

ORGANIZATION = "Кафе"


def receipt_filename(order: Order) -> str:
    receipt = order.receipt
    assert receipt is not None
    return f"ПКО_{receipt.number}_заказ_{order.id}_{receipt.created_at:%d-%m-%Y}.pdf"


def receipt_html(order: Order) -> str:
    receipt = order.receipt
    assert receipt is not None
    rows = [
        ("Номер ПКО", str(receipt.number)),
        ("Дата и время", f"{receipt.created_at:%d.%m.%Y %H:%M}"),
        ("Номер заказа", f"№ {order.id}"),
        ("Столик", f"№ {order.table.number}"),
        ("Сумма", format_money(receipt.amount_kop)),
        ("Сумма прописью", amount_in_words(receipt.amount_kop)),
        ("Способ оплаты", f"{receipt.payment_method.label} расчёт"),
        ("Официант", receipt.waiter.full_name),
    ]
    info = "".join(
        f"<tr><td width='28%'>{escape(k)}</td><td><b>{escape(v)}</b></td></tr>" for k, v in rows
    )
    items = "".join(
        f"<tr><td>{escape(i.menu_item.name)}</td><td align='right'>{format_money(i.unit_price_kop)}</td>"
        f"<td align='right'>{i.quantity}</td><td align='right'>{format_money(i.line_total_kop)}</td></tr>"
        for i in order.items
    )
    return f"""
<html><body style="font-size:10pt">
<p align="center" style="color:#616161; font-size:9pt">{escape(ORGANIZATION)}</p>
<p align="center" style="font-size:15pt"><b>ПРИХОДНЫЙ КАССОВЫЙ ОРДЕР № {receipt.number}</b></p>
<br>
<table width="100%" cellspacing="0" cellpadding="4">
{info}
</table>
<p><b>Основание: оплата заказа</b></p>
<table width="100%" cellspacing="0" cellpadding="3" border="1" style="border-collapse: collapse; border-color: #9e9e9e">
<thead><tr bgcolor="#e0e0e0"><th align="left" width="54%">Блюдо</th><th align="left">Цена</th>
<th align="left">Кол-во</th><th align="left">Сумма</th></tr></thead>
{items}
<tr><td colspan="3"><b>Итого</b></td><td align="right"><b>{format_money(order.total_kop)}</b></td></tr>
</table>
<br><br><br>
<p>Принял: ______________________ / {escape(receipt.waiter.short_name)} /</p>
</body></html>"""


def write_receipt_pdf(order: Order, path: Path) -> None:
    if order.receipt is None:
        raise ServiceError("Заказ не оплачен: ПКО отсутствует.")
    html_to_pdf(receipt_html(order), path, title=f"ПКО № {order.receipt.number}",
                author=order.receipt.waiter.full_name, landscape=False)
