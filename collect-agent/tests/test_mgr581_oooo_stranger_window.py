"""מנהל 581 · סגירת OOOO (מבקר 373): הסתרת ההודעות שקדמו ל«מספר שגוי» (578) מוגבלת לאותה התכתבות.

באג: הלולאה של 578 הלכה אחורה בלי גבול זמן ⇒ «שילמתי אתמול בהעברה» של הלקוחה עצמה, 60 יום לפני שזר במספר כתב
«מספר שגוי», הוחלפה בייצוא העיון שלה ב«הודעה ממספר שאינו של הלקוח». טענת תשלום = מידע עליה (סעיף 13).
תיקון: ההליכה נעצרת בפער של יותר מ-STRANGER_CHAIN_GAP_DAYS בין הודעות נכנסות רצופות באותו ערוץ.
"""
from __future__ import annotations

from datetime import timedelta

from app.service import CollectService


def _cid(svc):
    return svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]


def _bodies(svc):
    return [m["body"] or "" for m in svc.customer_data_export(_cid(svc))["messages"]]


def _start(svc):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()


def test_chain_within_window_still_masked(svc, clock):
    _start(svc)
    svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים?")
    clock.now += timedelta(days=5)
    svc.inbound("sms", "050-1234567", "מה עם התשובה?")
    clock.now += timedelta(days=5)
    svc.inbound("sms", "050-1234567", "זה מספר שגוי")
    bodies = _bodies(svc)
    assert not any("שלושה תשלומים" in b or "מה עם התשובה" in b for b in bodies)


def test_gap_stops_chain_older_kept(svc, clock):
    _start(svc)
    svc.inbound("sms", "050-1234567", "שילמתי אתמול בהעברה, תבדקו בבקשה")
    clock.now += timedelta(days=CollectService.STRANGER_CHAIN_GAP_DAYS + 1)
    svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים?")
    clock.now += timedelta(hours=2)
    svc.inbound("sms", "050-1234567", "זה מספר שגוי")
    bodies = _bodies(svc)
    assert any("שילמתי אתמול" in b for b in bodies)
    assert not any("שלושה תשלומים" in b for b in bodies)


def test_own_message_keeps_offered_plan_logic(svc, clock):
    """השורה של הלקוחה נשמרת, אבל stranger_from מתחיל בהודעת הזר — לא בהודעה הישנה שלה."""
    _start(svc)
    svc.inbound("sms", "050-1234567", "שילמתי אתמול בהעברה")
    clock.now += timedelta(days=30)
    svc.inbound("sms", "050-1234567", "זה מספר שגוי")
    msgs = svc.customer_data_export(_cid(svc))["messages"]
    assert sum(1 for m in msgs if m["direction"] == "in") == 2
    assert any("שילמתי אתמול" in (m["body"] or "") for m in msgs)
