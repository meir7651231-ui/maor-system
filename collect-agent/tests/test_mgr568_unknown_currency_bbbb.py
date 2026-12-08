"""מנהל 568 (מבקר 364 · BBBB): קוד מטבע שאינו ISO 4217 פעיל ⇒ לא מגיע לחייב.

הבאג: `parse_currency` קיבל כל 3 אותיות לטיניות ⇒ «XYZ» מה-API של חשבונית ירוקה נקלט כמו שהוא ⇒
SMS «חשבונית 1001 ע"ס XYZ 1,200 טרם סומנה כשולמה». ב-CSV אותו דבר (השורה לא נדחתה).
עכשיו: רק קודי מטבע פעילים (רשימה סגורה); כל השאר ⇒ ValueError ⇒ API: מסמך פגום + כרטיס לבעל העסק
(`doc_malformed`) · CSV: השורה נדחית עם הודעה. מטבעות אמיתיים (CHF/JPY/CAD…) ביט-זהים."""
from __future__ import annotations

import pytest

from app import csv_import
from app.integrations.base import parse_currency
from app.integrations.ezcount import map_ezcount_doc
from app.integrations.icount import map_icount_doc
from tests.conftest import gi_doc, no_links

BAD = ["XYZ", "xyz", "XXX", "XTS", "XAU", "ABC", "FOO", "BTC", "PAY", "WIN", "SMS"]
GOOD = ["CHF", "jpy", "CAD", "AUD", "TRY", "XAF", "XOF", "ZAR", "SEK"]


@pytest.mark.parametrize("raw", BAD)
def test_non_currency_codes_rejected(raw):
    with pytest.raises(ValueError):
        parse_currency(raw)


@pytest.mark.parametrize("raw", GOOD)
def test_real_codes_kept(raw):
    assert parse_currency(raw) == raw.upper()


def test_api_unknown_currency_malformed_card_no_reminder(svc, fake_gi):
    ok, bad = gi_doc(1), gi_doc(2)
    bad["currency"] = "XYZ"
    fake_gi.docs[:] = [ok, bad]
    svc.sync()
    svc.plan()
    assert [r["currency"] for r in svc.db.q("SELECT currency FROM invoices")] == ["ILS"]
    bodies = [no_links(m["body"]) for r in svc.db.q("SELECT id FROM reminders")   # 684: בלי הטוקן האקראי
              for m in svc.preview(r["id"])["messages"]]
    assert bodies and not any("XYZ" in b for b in bodies)
    assert svc.db.one("SELECT 1 FROM messages WHERE intent='doc_malformed'")


def test_api_real_foreign_currency_unchanged(svc, fake_gi):
    d = gi_doc(1)
    d["currency"] = "CHF"
    fake_gi.docs[:] = [d]
    svc.sync()
    assert svc.db.one("SELECT currency FROM invoices")["currency"] == "CHF"


def test_csv_unknown_currency_row_rejected():
    csv = ("מספר מסמך,שם לקוח,טלפון,סכום,תאריך,תאריך לתשלום,מטבע\n"
           "1,דנה כהן,050-1234567,100,2026-09-01,2026-10-01,ILS\n"
           "2,דנה כהן,050-1234567,100,2026-09-01,2026-10-01,XYZ\n")
    r = csv_import.parse(csv)
    assert [i.number for i in r.invoices] == ["1"]
    assert r.errors and r.errors[0]["row"] == 3 and "מטבע" in r.errors[0]["error"]


def test_icount_ezcount_unknown_currency_rejected():
    ic = {"doc_id": "9", "docnum": "9", "doctype": "invoice", "client_id": "1", "client_name": "א",
          "dateissued": "2026-09-01", "duedate": "2026-10-01", "currency_code": "XYZ",
          "totalwithvat": "100", "remainingsum": "100"}
    ez = {"doc_uuid": "u1", "doc_number": "1", "doc_type": 305, "date": "2026-09-01",
          "pay_until": "2026-10-01", "main_currency_iso": "XYZ", "price_total": 100, "balance": 100}
    for fn, d in ((map_icount_doc, ic), (map_ezcount_doc, ez)):
        with pytest.raises(ValueError):
            fn(d)
