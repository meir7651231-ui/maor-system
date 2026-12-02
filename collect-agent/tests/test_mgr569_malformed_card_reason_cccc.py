"""מנהל 569 · CCCC (מבקר 365): כרטיס «מסמך פגום» מציין את הסיבה האמיתית ואת מספר המסמך.

הבאג: מסמך שנדחה בגלל מטבע לא מוכר (568) קיבל כרטיס «…נתון לא תקין (סכום או תאריך)…» בלי מספר מסמך —
בעל העסק בודק סכום/תאריך תקינים ולא מוצא את הבעיה.
"""
from __future__ import annotations

from tests.conftest import gi_doc


def _card(svc, fake_gi, docs):
    fake_gi.docs[:] = docs
    svc.sync()
    return svc.db.one("SELECT body FROM messages WHERE intent='doc_malformed'")["body"]


def test_currency_reason_and_number(svc, fake_gi):
    d = gi_doc(1)
    d["currency"] = "XYZ"
    body = _card(svc, fake_gi, [d])
    assert "(מטבע)" in body and "סכום או תאריך" not in body
    assert "1001" in body and "מטבע לא מוכר" in body


def test_amount_reason_unchanged_wording(svc, fake_gi):
    body = _card(svc, fake_gi, [gi_doc(2, amount="abc")])
    assert "(סכום או תאריך)" in body and "1002" in body and "מטבע" not in body


def test_mixed_reasons_both_listed(svc, fake_gi):
    d = gi_doc(1)
    d["currency"] = "BTC"
    body = _card(svc, fake_gi, [d, gi_doc(2, amount="abc"), gi_doc(3)])
    assert body.startswith("2 מסמכים") and "(מטבע / סכום או תאריך)" in body
    assert "1001" in body and "1002" in body and "1003" not in body
    assert svc.db.one("SELECT count(*) n FROM invoices")["n"] == 1


def test_unsafe_number_not_echoed(svc, fake_gi):
    d = gi_doc(1)
    d["currency"] = "XYZ"
    d["number"] = "https://evil.example/pay now"
    body = _card(svc, fake_gi, [d])
    assert "evil" not in body and "מספרי מסמך" not in body and "(מטבע)" in body


def test_many_numbers_truncated(svc, fake_gi):
    docs = []
    for i in range(1, 8):
        d = gi_doc(i)
        d["currency"] = "XYZ"
        docs.append(d)
    body = _card(svc, fake_gi, docs)
    assert "1001, 1002, 1003, 1004, 1005 ועוד 2" in body and "1006" not in body
