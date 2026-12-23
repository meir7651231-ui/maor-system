"""⚖️ גבי משפט 23.12.2026 §3 (team/legal-rulings-2026-12-23.md) — שארית 861: «אל תפנו אליי» מנייד משותף (דנה + אבי).

שיוך לדנה ⇒ אבי מוחזק דינמית (`shared_contact_hold`) כל עוד דנה מושהית ✅ (הטענה ב-BACKLOG לא משתחזרת — נעול).
«אף אחד מהם» ⇒ היום כולם משתחררים מיד; הכרעה: מי שביקש הוא צד שלישי על הכתובת ⇒ הכתובת עצורה לכל המקושרים
(§30א(ד) + פרטיות, 22.12 §2) — יושם (גבי backend 23.12): הכתובת לרשימת ההסרה לכל המקושרים.
"""
from datetime import timedelta

from tests.conftest import gi_doc
from tests.test_paid_never_reminded import _approve_all


def _out(svc, cid):
    return svc.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='out' AND customer_id=?", (cid,))["n"]


def _card(svc, fake_gi):
    fake_gi.docs.append(gi_doc(8, name="אבי כהן", client_id="cl8"))     # אותו נייד כמו דנה (לקוח 1)
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "אני מעדיפה שלא תפנו אליי")
    assert r["intent"] == "shared_contact_urgent" and r["detected"] == "soft_no_contact"
    return r["card_id"], r["linked_customers"]


def _days(svc, clock, ids, n=10):
    n0 = {c: _out(svc, c) for c in ids}
    for _ in range(n):
        clock.now += timedelta(days=1)
        svc.sync()
        _approve_all(svc, svc.plan())
        svc.dispatch()
    return {c: _out(svc, c) - n0[c] for c in ids}


def test_assign_to_requester_holds_other_on_same_phone(svc, clock, fake_gi):
    card, ids = _card(svc, fake_gi)
    svc.inbox.assign_shared_card(card, 1)
    assert _days(svc, clock, ids) == {c: 0 for c in ids}


def _out_ch(svc, cid, ch):
    return svc.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='out' AND customer_id=? AND channel=?",
                      (cid, ch))["n"]


def test_nobody_keeps_shared_address_stopped(svc, clock, fake_gi):
    """«אף אחד מהם» ⇒ אף SMS לנייד המשותף, לאף מקושר. לפי לשון הפסיקה «ערוצים אחרים של אותם לקוחות (מייל משלהם)
    לא נפגעים» ⇒ המייל של כל אחד ממשיך (הבדיקה המקורית ב-xfail ציפתה ל-0 בכל הערוצים — מחמיר מהפסיקה)."""
    card, ids = _card(svc, fake_gi)
    sms0 = {c: _out_ch(svc, c, "sms") for c in ids}
    mail0 = {c: _out_ch(svc, c, "email") for c in ids}
    svc.inbox.assign_shared_card(card, None)
    _days(svc, clock, ids)
    assert {c: _out_ch(svc, c, "sms") - sms0[c] for c in ids} == {c: 0 for c in ids}
    assert all(_out_ch(svc, c, "email") > mail0[c] for c in ids), "המייל של כל לקוח לא נפגע"
    assert svc.suppressed("sms", "050-1234567")


def test_nobody_old_card_without_hash_blocks_shared_phone(svc, clock, fake_gi):
    """כרטיס מלפני שדה addr_hash ⇒ הכתובת נגזרת מהנייד המשותף של המקושרים."""
    import json
    card, ids = _card(svc, fake_gi)
    p = json.loads(svc.db.one("SELECT payload FROM messages WHERE id=?", (card,))["payload"])
    p.pop("addr_hash")
    svc.db.x("UPDATE messages SET payload=? WHERE id=?", (json.dumps(p), card))
    svc.inbox.assign_shared_card(card, None)
    assert svc.suppressed("sms", "050-1234567")
    assert not svc.suppressed("sms", "+972-52-7654321")   # לקוח לא מקושר — לא נפגע


def test_nobody_on_other_shared_cards_unchanged(svc, clock, fake_gi):
    """רק כרטיס «אל תפנו אליי» (soft_no_contact) חוסם; «שילמתי» מכתובת משותפת + «אף אחד» ⇒ ללא חסימה."""
    fake_gi.docs.append(gi_doc(8, name="אבי כהן", client_id="cl8"))
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "שילמתי")
    svc.inbox.assign_shared_card(r["card_id"], None)
    assert not svc.suppressed("sms", "050-1234567")
