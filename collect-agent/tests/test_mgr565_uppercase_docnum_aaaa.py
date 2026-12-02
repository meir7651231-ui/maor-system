"""מנהל 565 · AAAA (מבקר 363): מספר חשבונית עם קידומת 4+ אותיות גדולות («ORDER-12», «SALES-001») הפיל את התזכורת
כולה — כלל הצעקה `\\b[A-Z]{4,}\\b` תפס את מזהה המקור. תיקון: `Rules.doc_numbers` — המספר **כפי שהוצג**
(`templates.shown_doc_number`) פטור מבדיקת האותיות הגדולות בלבד, כמו שם העסק (356 RRR). מילת לחץ באנגלית בתוך
המספר («URGENT-1», «PAYNOW-5», «ASAP-3») עדיין חוסמת; צעקה בשאר הנוסח — עדיין חוסמת.
"""
from __future__ import annotations

import pytest

from app import compliance
from tests.conftest import gi_doc


def _pv(svc, fake_gi, nums):
    docs = []
    for i, n in enumerate(nums, start=1):
        d = gi_doc(i)
        d["number"] = n
        docs.append(d)
    fake_gi.docs[:] = docs
    svc.sync()
    svc.plan()
    rid = svc.db.q("SELECT id FROM reminders ORDER BY id")[0]["id"]
    return svc.preview(rid)


@pytest.mark.parametrize("num", ["ORDER-12", "INVOICE-2026-1", "SALES-001", "DEMO-5", "TEST-1", "PROJ-12"])
def test_uppercase_docnum_shown_and_not_blocked(svc, fake_gi, num):
    pv = _pv(svc, fake_gi, [num])
    assert pv["block_reason"] is None
    assert any(f"חשבונית {num} " in m["body"] for m in pv["messages"])


@pytest.mark.parametrize("num", ["URGENT-1", "PAYNOW-5", "ASAP-3"])
def test_pressure_word_in_docnum_still_blocks(svc, fake_gi, num):
    # מנהל 566: מילת הלחץ במספר עדיין נתפסת — אבל במקום לחסום את כל התזכורת, המספר מוסתר (כמו GGG בשם)
    pv = _pv(svc, fake_gi, [num])
    assert pv["block_reason"] is None and pv["messages"]
    assert all(num not in m["body"] for m in pv["messages"])


def test_exemption_is_only_for_the_number_itself():
    r = compliance.Rules(business="סטודיו מאיר", doc_numbers=("ORDER-12",))
    assert "pressure" not in compliance.violations("סטודיו מאיר: חשבונית ORDER-12 ע\"ס 100 ₪", r)
    assert "pressure" in compliance.violations("סטודיו מאיר: חשבונית ORDER-12 PAYMENT DUE", r)
    assert "pressure" in compliance.violations("סטודיו מאיר: ORDER-12 שלמו TODAY", r)
    # בלי doc_numbers — ההתנהגות הקודמת ביט-זהה
    plain = compliance.Rules(business="סטודיו מאיר")
    assert "pressure" in compliance.violations("סטודיו מאיר: חשבונית ORDER-12", plain)


def test_multi_invoice_numbers_exempt(svc, fake_gi):
    from app import templates
    assert templates.shown_doc_number(" SALES-001 ") == "SALES-001"
    r = compliance.Rules(business="x", doc_numbers=("SALES-001", "ORDER-12"))
    assert "pressure" not in compliance.violations("x: חשבוניות SALES-001, ORDER-12", r)
