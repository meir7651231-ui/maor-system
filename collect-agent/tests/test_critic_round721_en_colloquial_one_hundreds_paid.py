"""מבקר 721 (NNNNNNNNNNNNNNNNNN 🔴): שארית 717 (5ed53ad5) — מאות בדיבור שמתחילות ב-«one» ⇒ עדיין מלא / 100.
5ed53ad5 תיקן «two fifty» ⇒ 250, «six seventy-five» ⇒ 675. אבל עם «one»: «I paid one fifty», «I paid one-fifty»,
«I paid one twenty» ⇒ בלי סכום ובלי partial — «טוען/ת ששילם/ה 1,200 ₪» (מלא); ו«I paid one ninety-nine» ⇒ 100 ₪
(במקום 199) — כנראה «one» נקרא כמספר בפני עצמו.
מנהל 273 (`test_mgr273_paid_amount_words`) קבע ש«I paid one fifty» לא מחלץ סכום (עמום) — מכבד: אין דרישה לסכום,
רק שלא ידווח כתשלום מלא של 1,200 ₪ (אחרי ש-«two fifty» כבר נקרא 250), ושלא ייחלץ סכום שגוי (100 במקום 199).
בקרות: «I paid two fifty» ⇒ 25000; «I paid six seventy-five» ⇒ 67500; «I paid one hundred fifty» ⇒ 15000.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNN: «one fifty» ⇒ מלא / 100")
@pytest.mark.parametrize("text,amt", [("I paid one fifty", 15000), ("I paid one-fifty", 15000),
                                      ("I paid one twenty", 12000), ("I paid one ninety-nine", 19900)])
def test_one_colloquial_amount(text, amt):
    d = _d(text)
    assert d.paid_agorot in (None, amt) and "ששילם/ה 1,200" not in _pre(d), (d.paid_agorot, _pre(d))


@pytest.mark.parametrize("text,amt", [("I paid two fifty", 25000), ("I paid six seventy-five", 67500),
                                      ("I paid one hundred fifty", 15000)])
def test_control_amounts(text, amt):
    assert _d(text).paid_agorot == amt


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNN")
def test_end_to_end_one_fifty(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid one fifty")
    assert "ששילם/ה 1,200" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_two_fifty(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid two fifty")
    assert "חלק (250" in (out.get("owner_summary") or "").split("ההודעה:")[0]
