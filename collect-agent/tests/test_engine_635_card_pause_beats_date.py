"""גבי מנוע 23.12 · משפט 23.12 §3 (635): השהיה רכה עם מועד שהייתה קודם — כל עוד כרטיס «אל תפנו אליי» מכתובת משותפת
פתוח, אף תזכורת לא יוצאת לכתובת. השהיית הכרטיס גוברת על כל מועד קודם (הבטחה עם until).
לפני: דנה («אשלם ב-12» ⇒ promise:until=13.11) קיבלה 6 תזכורות אחרי 13.11 בזמן שהכרטיס פתוח."""
from tests.conftest import gi_doc
from tests.test_legal_shared_soft_nobody_861 import _days


def _setup(svc, fake_gi, first):
    svc.sync()
    svc.inbound("sms", "050-1234567", first)
    fake_gi.docs.append(gi_doc(8, name="אבי כהן", client_id="cl8"))   # אותו נייד כמו דנה (לקוח 1)
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "אני מעדיפה שלא תפנו אליי")
    assert r["intent"] == "shared_contact_urgent", r
    return r


def test_card_pause_beats_earlier_promise_date(svc, clock, fake_gi):
    r = _setup(svc, fake_gi, "אשלם ב-12")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] == "shared_contact_urgent"
    assert _days(svc, clock, r["linked_customers"], n=12) == {c: 0 for c in r["linked_customers"]}


def test_hard_pause_not_replaced(svc, clock, fake_gi):
    _setup(svc, fake_gi, "יש לי עורך דין, תפנו אליו")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] != "shared_contact_urgent"
