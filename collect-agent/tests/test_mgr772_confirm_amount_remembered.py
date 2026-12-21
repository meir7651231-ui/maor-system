"""מנהל 772 ℹ️ → הכרעת מוצר (Grok 21.12): אחרי אישור מפורש (`confirm_amount`) של סכום חריג, השלב **הבא** של
התזכורת על אותה חשבונית ואותו סכום שוב נחסם ב-`amount_check` ודרש confirm_amount — **בלי כרטיס** (הכרטיס `amt:id:סכום`
סגור סופית מהאישור) ⇒ בעל העסק נתקע מול 422 בלי הסבר. ההכרעה: האישור נזכר לחשבונית **ולסכום הזה** (audit
`amount_confirmed`). סכום שהשתנה (גם לסכום חריג אחר) ⇒ שואלים שוב, עם כרטיס חדש.
"""
from datetime import timedelta

import pytest

from app.service import AMOUNT_CHECK
from tests.conftest import gi_doc


def _setup(svc, fake_gi):
    fake_gi.docs[:] = [gi_doc(1, amount="120.00", client_id="A"), gi_doc(3, amount="130.00", client_id="A"),
                       gi_doc(5, amount="12000.00", client_id="A")]
    svc.sync()
    rid = svc.plan()[0]
    assert svc._reminder(rid)["block_reason"] == AMOUNT_CHECK
    return rid


def _send_and_next(svc, clock, rid, fake_gi=None, new_amount=None):
    """שולחים את התזכורת שאושרה ומקדמים את השעון עד שהשלב הבא נבנה."""
    for _ in range(48):
        svc.dispatch()
        if svc._reminder(rid)["status"].startswith("sent"):
            break
        clock.now += timedelta(minutes=30)
    assert svc._reminder(rid)["status"].startswith("sent")
    if new_amount:
        fake_gi.docs[2]["amount"] = new_amount
    for _ in range(30):
        clock.now += timedelta(days=1)
        svc.sync()
        nxt = [r for r in svc.plan() if r != rid]
        if nxt:
            return nxt[0]
    raise AssertionError("השלב הבא לא נבנה")


def _cards(svc, open_only=True):
    rows = svc.db.q("SELECT * FROM messages WHERE intent='amount_check' ORDER BY id")
    return [r for r in rows if r["needs_owner"]] if open_only else rows


def test_next_step_after_confirm_not_blocked(svc, fake_gi, clock):
    rid = _setup(svc, fake_gi)
    svc.approve(rid, confirm_amount=True)
    nxt = _send_and_next(svc, clock, rid)
    assert svc._reminder(nxt)["block_reason"] != AMOUNT_CHECK
    svc.approve(nxt)                    # בלי confirm_amount — האישור נזכר
    assert svc._reminder(nxt)["status"] == "approved"
    assert _cards(svc) == []
    a = svc.db.one("SELECT actor, detail FROM audit WHERE action='amount_confirmed'")
    assert a and '"amount": 1200000' in a["detail"]


def test_changed_amount_asks_again_with_card(svc, fake_gi, clock):
    rid = _setup(svc, fake_gi)
    svc.approve(rid, confirm_amount=True)
    nxt = _send_and_next(svc, clock, rid, fake_gi, "9000.00")   # אחרי השליחה: עדיין חריג, סכום אחר
    assert svc._reminder(nxt)["block_reason"] == AMOUNT_CHECK
    live = _cards(svc)
    assert len(live) == 1 and "9,000 ₪" in live[0]["body"]
    with pytest.raises(ValueError, match="confirm_amount"):
        svc.approve(nxt)


def test_without_confirm_still_requires(svc, fake_gi):
    rid = _setup(svc, fake_gi)
    with pytest.raises(ValueError, match="confirm_amount"):
        svc.approve(rid)
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='amount_confirmed'")


def test_confirm_is_per_invoice_not_per_customer(svc, fake_gi):
    """אישור על חשבונית 1005 לא מכשיר חשבונית חריגה אחרת של אותו לקוח."""
    rid = _setup(svc, fake_gi)
    svc.approve(rid, confirm_amount=True)
    fake_gi.docs.append(gi_doc(9, amount="13000.00", client_id="A"))
    svc.sync()
    inv = svc.db.one("SELECT * FROM invoices WHERE number='1009'")
    assert svc._amount_outliers([inv])
