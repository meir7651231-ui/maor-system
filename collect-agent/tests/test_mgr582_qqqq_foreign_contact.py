"""מנהל 582 · סגירת QQQQ (מבקר 374): חלון 7 הימים של 581 לא מבדיל לבדו בין הלקוחה לזר.

באג: זר כתב «אפשר בשלושה תשלומים? רונית, 054-7777777» ואחרי 10 ימים ענה «מספר שגוי» ⇒ הפער שבר את השרשרת ⇒
שם וטלפון של צד שלישי נמסרו בעיון של הלקוחה.
תיקון: מעבר לפער — הודעה עם טלפון/מייל שאינם של הלקוחה ⇒ מוסתרת; השאר גלוי ומסומן ב-review_before_handover
(בלי תוכן) כדי שבעל העסק יבדוק לפני המסירה. אסמכתא ארוכה שאינה טלפון לא מסתירה טענת תשלום.
"""
from __future__ import annotations

from datetime import timedelta


def _cid(svc):
    return svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]


def _start(svc):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()


def test_foreign_email_beyond_gap_masked(svc, clock):
    _start(svc)
    svc.inbound("sms", "050-1234567", "תכתבו לי ל-ronit@example.org")
    clock.now += timedelta(days=12)
    svc.inbound("sms", "050-1234567", "מספר שגוי")
    exp = svc.customer_data_export(_cid(svc))
    assert not any("ronit@" in (m["body"] or "") for m in exp["messages"])
    # מנהל 587: ההודעה המוסתרת מסומנת לבעל העסק («הוסתרה — לוודא»), בלי התוכן עצמו
    rv = exp["review_before_handover"]
    assert len(rv) == 1 and rv[0]["hidden"] is True
    assert 'ronit@' not in str(rv)


def test_own_claim_beyond_gap_visible_and_flagged(svc, clock):
    _start(svc)
    svc.inbound("sms", "050-1234567", "שילמתי בהעברה, אסמכתא 123456789")
    clock.now += timedelta(days=60)
    svc.inbound("sms", "050-1234567", "זה מספר שגוי")
    exp = svc.customer_data_export(_cid(svc))
    kept = [m for m in exp["messages"] if "אסמכתא 123456789" in (m["body"] or "")]
    assert len(kept) == 1
    rv = exp["review_before_handover"]
    assert [r["message_id"] for r in rv] == [kept[0]["id"]]
    assert "אסמכתא" not in rv[0]["note"]


def test_own_email_in_body_not_foreign(svc, clock):
    """המייל של הלקוחה בגוף ההודעה אינו «זר» ⇒ נשאר גלוי (ומסומן לבדיקה)."""
    _start(svc)
    svc.inbound("sms", "050-1234567", "שילמתי, הקבלה ל-c1@example.com")
    clock.now += timedelta(days=30)
    svc.inbound("sms", "050-1234567", "מספר שגוי")
    exp = svc.customer_data_export(_cid(svc))
    assert any("שילמתי" in (m["body"] or "") for m in exp["messages"])


def test_blocked_number_in_body_masked(svc, clock):
    """הכתובת שנחסמה (של מי שענה «מספר שגוי») מוסתרת בייצוא (critic 164) ⇒ גם כשהיא בגוף הודעה ישנה."""
    _start(svc)
    svc.inbound("sms", "050-1234567", "תחזרו אליי ל-050-1234567")
    clock.now += timedelta(days=30)
    svc.inbound("sms", "050-1234567", "מספר שגוי")
    exp = svc.customer_data_export(_cid(svc))
    assert not any("תחזרו אליי" in (m["body"] or "") for m in exp["messages"])


def test_no_wrong_number_no_review(svc, clock):
    _start(svc)
    svc.inbound("sms", "050-1234567", "רונית, 054-7777777")
    exp = svc.customer_data_export(_cid(svc))
    assert exp["review_before_handover"] == []
    assert any("054-7777777" in (m["body"] or "") for m in exp["messages"])
