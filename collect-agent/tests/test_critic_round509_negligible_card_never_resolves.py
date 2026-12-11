"""מבקר סבב 509 · בסיס `e567797e`.

✓ LLLLLLLLLL (766, נתקף): `delivery_category` נשמר; כשל סופי אחרי 747 פותח כרטיס אחד; זמני אחרי סופי לא דורס
(גם ב-`dlr_pending`); «נמסר» אחרי זמני ⇒ נמסר; כפילות כרטיס נחסמת (אחרי הסופי — סופי).

NNNNNNNNNN 🟡 · `app/service.py` → `_notify_negligible` (765): כרטיס «יתרה זניחה» (`tiny:{id}`) נפתח פעם אחת ולעולם
לא יורד לבד — אין מקבילה ל-`_resolve_paid_mark_cards` של 763. בעל העסק עושה בדיוק מה שהכרטיס מבקש:
(א) מתקן את הסכום במקור (0.50 ⇒ 500) — התזכורת נבנית על 500 ₪, והכרטיס עדיין אומר «גבי לא שולחת תזכורת על
    יתרה של פחות מ-1 ₪… נשארה יתרה של 0.50 ₪» ⇒ שני משטחים סותרים;
(ב) סוגר את החשבונית במקור — הכרטיס נשאר ב«דורש טיפול שלך» (וב-`needs_owner` של סיכום הבוקר) על חשבונית סגורה.
הצעה: כמו 763 — אחרי סנכרון/תכנון, כרטיס `negligible_balance` שהחשבונית שלו כבר לא פתוחה או שהיתרה כבר לא זניחה
⇒ `needs_owner=0` + audit.
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _card(svc, iid):
    return svc.db.one("SELECT needs_owner FROM messages WHERE intent='negligible_balance' AND message_id=?",
                      (f"tiny:{iid}",))


def _setup(svc, fake_gi):
    fake_gi.docs[:] = [gi_doc(1, amount="0.50"), gi_doc(2, phone="+972-52-7654321", name="יוסי לוי", amount="0.30")]
    svc.sync()
    svc.plan()
    assert _card(svc, 1)["needs_owner"] == 1 and _card(svc, 2)["needs_owner"] == 1   # בקרה: שני כרטיסים


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNN: כרטיס «יתרה זניחה» נשאר אחרי תיקון הסכום — סותר את התזכורת")
def test_card_resolves_after_amount_corrected(svc, fake_gi):
    _setup(svc, fake_gi)
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    assert svc.plan()                         # התזכורת נבנתה על 500 ₪
    assert _card(svc, 1)["needs_owner"] == 0


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNN: כרטיס «יתרה זניחה» נשאר על חשבונית שנסגרה במקור")
def test_card_resolves_after_closed_at_source(svc, fake_gi):
    _setup(svc, fake_gi)
    fake_gi.docs[1]["status"] = 2
    svc.sync()
    svc.plan()
    assert svc.db.one("SELECT status FROM invoices WHERE id=2")["status"] == "closed"
    assert _card(svc, 2)["needs_owner"] == 0
