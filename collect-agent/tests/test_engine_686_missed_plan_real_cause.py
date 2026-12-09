"""גבי מנוע · מנהל 686 (הכרעת Grok 9.12: בעלות מנוע). לקוח שכתב משהו מגן **לפני** ההסדר (הדמו «דנה»: «שילמתי» ⇒
«אפשר בתשלומים?» ⇒ הסדר ⇒ הוחמץ): השהיית ההסדר לא משתחררת (`_protective_since_resume` — נכון: fuzz ב׳ זרע 5170,
תזכורת למי שטען ששילם), אבל הכרטיס אמר «ללקוח יש השהיה נוספת (למשל «שילמתי» או מחלוקת)» — בעל העסק לא ידע מה לבדוק.
הכרעה: לא משחררים (בספק המגן מנצח) — מנסחים לפי הסיבה האמיתית + התאריך + «לפני ההסדר»."""
from __future__ import annotations

from datetime import timedelta

from app.service import plan_corrupt_text, plan_missed_text

DANA = "050-1234567"


def _approved(svc):
    svc.sync()
    pid = svc.propose_plan(1, 2)
    svc.approve_plan(pid, confirm_amount=True)
    return pid


def _miss(svc, clock):
    clock.now += timedelta(days=20)
    svc.sync()
    svc.plan()


def _card(svc, pid):
    return svc.db.one("SELECT body FROM messages WHERE message_id=?", (f"plan_missed:{pid}",))["body"]


def test_protective_before_plan_names_real_cause(svc, clock):
    svc.sync()
    svc.inbound("sms", DANA, "שילמתי את הכל")
    clock.now += timedelta(hours=1)
    svc.inbound("sms", DANA, "אפשר בתשלומים?")          # השהיית ההסדר (plan_request) דורסת את «שילמתי» הרך
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"].startswith("plan_request")
    clock.now += timedelta(hours=1)
    pid = _approved(svc)
    _miss(svc, clock)
    body = _card(svc, pid)
    assert "(למשל «שילמתי» או מחלוקת)" not in body
    assert "ששילם/ה («שילמתי»)" in body and "לפני ההסדר" in body and "נכתב ב-" in body
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"]   # ההשהיה נשארת — מגן


def test_protective_after_plan_names_cause_without_before(svc, clock):
    pid = _approved(svc)
    clock.now += timedelta(hours=2)
    svc.inbound("sms", DANA, "הסכום לא נכון")
    _miss(svc, clock)
    body = _card(svc, pid)
    assert "מחלוקת על החוב" in body and "לפני ההסדר" not in body and "(למשל" not in body


def test_control_no_hold_card_unchanged(svc, clock):
    pid = _approved(svc)
    _miss(svc, clock)
    body = _card(svc, pid)
    assert "חוזרות לאישורכם" in body and "השהיה נוספת" not in body


def test_texts_bit_identical_without_cause():
    for kw in ({}, {"exhausted": True}):
        a = plan_missed_text("דנה", 1, 3, 10000, "2026-12-01", 30000, still_paused=True, **kw)
        assert "(למשל «שילמתי» או מחלוקת)" in a
        assert a == plan_missed_text("דנה", 1, 3, 10000, "2026-12-01", 30000, still_paused=True, pause_cause=None, **kw)
        b = plan_corrupt_text("דנה", "approved", still_paused=True, **kw)
        assert "(למשל «שילמתי» או מחלוקת)" in b
    assert "השהיה נוספת: מצוקה" in plan_corrupt_text("דנה", "approved", still_paused=True, pause_cause="מצוקה")
