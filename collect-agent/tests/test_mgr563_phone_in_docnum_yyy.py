"""מנהל 563 (מבקר 361 · YYY): טלפון במספר החשבונית לא מגיע לחייב.

באג: «1001 התקשרו 050-9999999» כמספר חשבונית ⇒ SMS «חשבונית 1001 התקשרו 050-9999999 ע"ס…» (מספר זר + הנחיה),
וגם בקישור התשלום הסטטי (`invoice=…050-9999999`), בעמוד /p/ ובתשובות השיחה. כמו HHH בשם הלקוח (347).
תיקון: `security.customer_doc_number` — צורת-טלפון ישראלית ⇒ "" בכל משטח שמוצג לחייב. המפתח ב-DB לא משתנה.
"""
from __future__ import annotations

import pytest

from app.security import clean_doc_number, customer_doc_number

PHONEY = ["1001 התקשרו 050-9999999", "050-9999999", "0509999999", "+972-50-9999999", "972509999999",
          "1001 tel 03-6123456", "INV 1001 / 02 6123456", "077-1234567 1001", "1001 (050) 999 9999"]
KEEP = ["1001", "INV-2026/0012", "א-1234", "123456789012345678901234567890", "2026-000123", "1001/2026",
        "INV 1001", "50999999", "12-3456789", "0012", "20261201-0001"]


@pytest.mark.parametrize("n", PHONEY)
def test_phone_shaped_number_hidden_from_customer(n):
    assert customer_doc_number(n) == ""
    assert clean_doc_number(n) != ""          # המפתח ב-DB נשמר (איחוד CSV↔API לא משתנה)


@pytest.mark.parametrize("n", KEEP)
def test_regular_numbers_unchanged(n):
    assert customer_doc_number(n) == clean_doc_number(n) != ""


def _setup(svc, fake_gi, number):
    from tests.conftest import gi_doc
    d = gi_doc(1)
    d["number"] = number
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()
    return svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])


def test_sms_and_email_and_link_clean(svc, fake_gi):
    pv = _setup(svc, fake_gi, "1001 התקשרו 050-9999999")
    assert pv["messages"]
    for m in pv["messages"]:
        assert "9999999" not in m["body"] and "התקשרו" not in m["body"]
        assert "חשבונית  " not in m["body"]          # בלי רווח כפול (116)
    # בעל העסק עדיין רואה את המספר המקורי
    assert svc.db.one("SELECT number FROM invoices")["number"] == "1001 התקשרו 050-9999999"


def test_regular_number_bit_identical(svc, fake_gi):
    pv = _setup(svc, fake_gi, "1001")
    sms = [m for m in pv["messages"] if m["channel"] == "sms"][0]["body"]
    assert "חשבונית 1001 ע\"ס" in sms
    email = [m for m in pv["messages"] if m["channel"] == "email"][0]["body"]
    assert "invoice=1001" in email


def test_conversation_numbers_hide_phone():
    from types import SimpleNamespace

    from app.conversation import _numbers
    ctx = SimpleNamespace(invoices=[SimpleNamespace(number="1001 התקשרו 050-9999999")])
    assert _numbers(ctx) == ""
    ctx = SimpleNamespace(invoices=[SimpleNamespace(number="050-9999999"), SimpleNamespace(number="1002")])
    assert _numbers(ctx) == "חשבונית 1002"


def test_pay_page_source_uses_customer_number():
    """הגנת-מקור: עמוד /p/ מציג את המספר דרך customer_doc_number (שני המקומות)."""
    from pathlib import Path
    src = Path(__file__).resolve().parents[1].joinpath("app", "main.py").read_text(encoding="utf-8")
    assert src.count('num = security.customer_doc_number(info["number"])') == 1
    assert src.count('security.customer_doc_number(i["number"])') == 1
