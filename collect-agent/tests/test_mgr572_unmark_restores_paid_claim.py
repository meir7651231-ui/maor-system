"""מנהל 572 (תקיפה עצמית של 570): «שילמתי» ⇒ השהיית paid_claim + כרטיס «לבדוק מול הרישומים». «שולם» ידני הוריד את
הכרטיס; ביטול הסימון פתח את החשבונית אבל לא החזיר את הכרטיס ⇒ חוב פתוח, לקוח מושהה לתמיד (paid_claim בלי תאריך),
ושום דבר ב«דורש טיפול». שוחזר: 11 ימי תכנון — אפס טיוטות ואפס כרטיסים. עכשיו הכרטיס חוזר."""
import json
from dataclasses import replace
from datetime import timedelta

from tests.test_critic_round235_plan_accept_after_csv_change import DANA, H


def _claimed(svc, clock, rows=None):
    svc.s = replace(svc.s, source_system="csv")
    svc.db.x("DELETE FROM invoices")
    rows = rows or [f"9001,דנה כהן,{DANA},d@x.example,1200,פתוח,01/10/26,15/10/26"]
    svc.import_csv((H + "\n".join(rows) + "\n").encode())
    clock.now += timedelta(days=1)
    rids = svc.plan()
    svc.approve(rids[0], confirm_open=True)
    svc.dispatch()
    r = svc.inbound("sms", DANA, "שילמתי אתמול בהעברה")
    assert r["intent"] == "paid_claim"
    assert svc.db.one("SELECT paused_reason FROM customers")["paused_reason"] == "paid_claim"
    clock.now += timedelta(hours=1)
    return r


def _cards(svc):
    return [m["id"] for m in svc.db.q("SELECT id FROM messages WHERE needs_owner=1 AND intent='paid_claim'")]


def _audits(svc, action):
    return [json.loads(r["detail"]) for r in svc.db.q("SELECT detail FROM audit WHERE action=? ORDER BY id", (action,))]


def _inv(svc, number="9001"):
    return svc.db.one("SELECT id FROM invoices WHERE number=?", (number,))["id"]


def test_unmark_brings_paid_claim_card_back(svc, clock):
    _claimed(svc, clock)
    card = _cards(svc)
    assert len(card) == 1
    iid = _inv(svc)
    svc.mark_paid_outside(iid, "owner")
    assert _cards(svc) == []
    clock.now += timedelta(hours=1)
    svc.plan()
    svc.reopen_invoice(iid, "owner")
    assert _cards(svc) == card   # הטענה «שילמתי» שוב לא נבדקה ⇒ ב«דורש טיפול»
    assert _audits(svc, "paid_claim_reopened_after_unmark") == [{"message": card[0], "customer": 1}]
    assert svc.db.one("SELECT paused_reason FROM customers")["paused_reason"] == "paid_claim"


def test_unmark_twice_does_not_duplicate(svc, clock):
    _claimed(svc, clock)
    iid = _inv(svc)
    svc.mark_paid_outside(iid, "owner")
    svc.reopen_invoice(iid, "owner")
    clock.now += timedelta(minutes=5)
    svc.mark_paid_outside(iid, "owner")
    assert _cards(svc) == []
    svc.reopen_invoice(iid, "owner")
    assert len(_cards(svc)) == 1
    assert len(_audits(svc, "paid_claim_reopened_after_unmark")) == 2


def test_card_handled_by_owner_before_mark_stays_closed(svc, clock):
    """בעל העסק טיפל בכרטיס בעצמו (לפני הסימון) ⇒ ביטול הסימון לא מחזיר אותו."""
    _claimed(svc, clock)
    card = _cards(svc)[0]
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (card,))
    iid = _inv(svc)
    svc.mark_paid_outside(iid, "owner")
    svc.reopen_invoice(iid, "owner")
    assert _cards(svc) == []
    assert not _audits(svc, "paid_claim_reopened_after_unmark")


def test_card_still_open_when_other_invoice_open(svc, clock):
    """שתי חשבוניות: סימון אחת לא הוריד את הכרטיס (השנייה פתוחה) ⇒ הביטול לא נוגע ואין audit."""
    _claimed(svc, clock, [f"9001,דנה כהן,{DANA},d@x.example,1200,פתוח,01/10/26,15/10/26",
                          f"9002,דנה כהן,{DANA},d@x.example,300,פתוח,01/10/26,15/10/26"])
    card = _cards(svc)
    iid = _inv(svc)
    svc.mark_paid_outside(iid, "owner")
    assert _cards(svc) == card
    svc.reopen_invoice(iid, "owner")
    assert _cards(svc) == card
    assert not _audits(svc, "paid_claim_reopened_after_unmark")


def test_no_claim_unmark_bit_identical(svc, clock):
    svc.s = replace(svc.s, source_system="csv")
    svc.db.x("DELETE FROM invoices")
    svc.import_csv((H + f"9001,דנה כהן,{DANA},d@x.example,1200,פתוח,01/10/26,15/10/26\n").encode())
    iid = _inv(svc)
    svc.mark_paid_outside(iid, "owner")
    svc.reopen_invoice(iid, "owner")
    assert _cards(svc) == []
    assert not _audits(svc, "paid_claim_reopened_after_unmark")
