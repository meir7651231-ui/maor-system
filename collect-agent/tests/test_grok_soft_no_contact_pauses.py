"""הכרעת Grok 15.12 (QA סט 31b · q31-b-5, ⚖️ חוק התקשורת 30א(ה)): «אל תפנו אליי» בניסוח מסויג — «I'd rather not be
contacted by you at all», «מעדיפה שלא תפנו אליי», «לא מעוניינת שתפנו אליי» — היה unknown + כרטיס **בלי השהיה**
(`paused_reason=None`) ⇒ התזכורות המשיכו לצאת עד שבעל העסק טיפל בכרטיס. ההחלטה: ברירת מחדל שמרנית — השהיה מיידית של
כל התזכורות ללקוח/ה עד הכרעת בעל העסק (לא הסרה לצמיתות: הניסוח מסויג). legal יאשר מול 30א; אם יפסוק אחרת — נשנה.
בקרות: ציווי מפורש («אל תפנו אליי») נשאר הסרה; «מעדיפה שתפנו אליי בוואטסאפ» = העדפת ערוץ; «I'd rather pay by card»
ו«לא רוצה שתתקשרו לבעלי» — לא השהיית no-contact.
"""
from __future__ import annotations

import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx

SOFT = ["I'd rather not be contacted by you for now", "I would prefer not to be contacted",
        "I don't want you contacting me anymore",
        "אני מעדיפה שלא תפנו אליי", "עדיף לי שלא תשלחו לי", "לא מעוניינת שתפנו אליי", "אני לא רוצה שתתקשרו אליי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", SOFT)
def test_soft_no_contact_pauses_until_owner(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and d.pause_until is None, (d.stop, d.pause_until)
    assert d.escalate != Escalation.NONE and "soft_no_contact" in d.tags
    assert d.promise_date is None


@pytest.mark.parametrize("text,tag", [("אני מעדיפה שתפנו אליי בוואטסאפ", "channel_pref"),
                                      ("I'd rather pay by card", None), ("לא רוצה שתתקשרו לבעלי", None),
                                      ("I don't want to pay now", None)])
def test_controls_are_not_soft_no_contact(text, tag):
    d = _d(text)
    assert "soft_no_contact" not in d.tags
    if tag:
        assert tag in d.tags


@pytest.mark.parametrize("text", ["אל תפנו אליי", "Please leave me alone"])
def test_explicit_requests_still_permanent_optout(text):
    assert _d(text).stop == Stop.PERMANENT


@pytest.mark.parametrize("text", ["I'd rather not be contacted by you for now", "לא מעוניינת שתפנו אליי"])
def test_end_to_end_paused_not_removed_and_no_reminder_goes_out(svc, text):
    svc.sync()
    before = svc.db.one("SELECT paused_reason FROM customers WHERE phone='050-1234567'")
    assert not before["paused_reason"]
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
    row = svc.db.one("SELECT id, opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not row["opted_out"] and row["paused_reason"], dict(row)
    svc.plan()
    assert not svc.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                        "WHERE i.customer_id=? AND r.status IN ('approved','pending_approval','sending')",
                        (row["id"],))
