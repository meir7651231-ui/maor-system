"""מנהל 566 · המשך AAAA (565): מספר חשבונית שהוא עצמו לחץ לא מפיל את התזכורת — הוא מוסתר והתזכורת יוצאת.

565 פטר מזהי ERP («ORDER-12») מבדיקת ה«צעקה», אבל מספר כמו «URGENT-12», «FINAL-NOTICE-3», «תביעה 5», «דחוף 12» עדיין
חסם את התזכורת כולה (block_reason=compliance, 0 הודעות). כמו GGG בשם: ניסיון נוסף **בלי המספר** («חשבונית ע"ס…»,
השם נשמר) והקישור הסטטי בלי `invoice=`. המספר-הלוחץ לא מגיע לחייב; המפתח ב-DB ביט-זהה.
"""
from __future__ import annotations

import pytest

from app import compliance
from tests.conftest import gi_doc

ERP = ["ORDER-12", "INVOICE-2026-1", "SALES-001", "PROJ-12", "DEMO-5", "TEST-1", "WORK-2026-3", "ABCD"]
SHOUT = ["URGENT-12", "PAYNOW-3", "תביעה 5", "דחוף 12"]


def _pv(svc, fake_gi, *nums, name="דנה כהן"):
    fake_gi.docs[:] = []
    for i, n in enumerate(nums, 1):
        d = gi_doc(i, client_id="cl1", name=name)
        d["number"] = n
        fake_gi.docs.append(d)
    svc.sync()
    svc.plan()
    return svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])


def _bodies(pv, ch):
    return [m["body"] for m in pv["messages"] if m["channel"] == ch]


@pytest.mark.parametrize("num", ERP)
def test_erp_number_shown_sms_and_email(svc, fake_gi, num):
    pv = _pv(svc, fake_gi, num)
    assert pv["block_reason"] is None
    assert any(f"חשבונית {num} " in b for b in _bodies(pv, "sms"))
    assert any(num in b for b in _bodies(pv, "email"))
    assert "דנה" in _bodies(pv, "sms")[0]                # השם לא הושמט בגלל המספר


@pytest.mark.parametrize("num", SHOUT)
def test_shouting_number_hidden_reminder_sent(svc, fake_gi, num):
    pv = _pv(svc, fake_gi, num)
    assert pv["block_reason"] is None and pv["messages"]
    for b in _bodies(pv, "sms") + _bodies(pv, "email"):
        assert num not in b
    assert "דנה" in _bodies(pv, "sms")[0]                # השם נשמר — רק המספר הוסר
    assert svc.db.q("SELECT number FROM invoices")[0]["number"] == num   # מפתח ה-DB ביט-זהה


def test_multi_invoice_erp_numbers(svc, fake_gi):
    pv = _pv(svc, fake_gi, "ORDER-12", "ORDER-13")
    assert pv["block_reason"] is None
    assert pv["messages"]
    mail = _bodies(pv, "email")[0]                      # הנוסח המאוחד ב-SMS לא מפרט מספרים; המייל כן
    assert "ORDER-12" in mail and "ORDER-13" in mail


def test_real_shouting_text_still_blocked():
    r = compliance.Rules(business="סטודיו", doc_numbers=("ORDER-12",))
    assert "pressure" in compliance.violations("חשבונית ORDER-12 URGENT", r)
    assert "pressure" in compliance.violations("חשבונית ORDER-12 שלמו מיד ATTENTION", r)
    assert "pressure" not in compliance.violations("חשבונית ORDER-12 ע\"ס 100 ₪", r)
    # מספר שהוא עצמו לחץ לא פטור
    r2 = compliance.Rules(business="סטודיו", doc_numbers=("URGENT-12",))
    assert "pressure" in compliance.violations("חשבונית URGENT-12 ע\"ס 100 ₪", r2)
    # בלי doc_numbers — ההתנהגות הישנה ביט-זהה
    assert "pressure" in compliance.violations("חשבונית ORDER-12", compliance.Rules(business="סטודיו"))


def test_ggg_name_fallback_unchanged(svc, fake_gi):
    pv = _pv(svc, fake_gi, "1001", name="משה תביעה")
    assert pv["block_reason"] is None
    sms = _bodies(pv, "sms")[0]
    assert "תביעה" not in sms and "חשבונית 1001 " in sms
