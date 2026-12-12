"""מנהל 772 (ה«לידיעה» של 769): כרטיס «סכום חריג» (123, `amt:{id}:{סכום}`) נפתח פעם אחת ולא ירד לבד — גם אחרי שבעל
העסק תיקן את הסכום במקור, סגר את החשבונית, או אישר במפורש שהסכום נכון (ואז «גבי לא תשלח את התזכורת עד שתאשרו»
נשאר מעל תזכורת שכבר אושרה). עכשיו `_resolve_amount_check_cards`: לא פתוחה / לא קיימת / הסכום שונה / כבר לא חריג ⇒
`needs_owner=0` + audit; אישור עם confirm_amount ⇒ יורד וסופי. כרטיס שירד לבד נפתח מחדש אם הסכום שוב חריג."""
import pytest

from app.service import AMOUNT_CHECK
from tests.conftest import gi_doc


def _cards(svc, open_only=False):
    rows = svc.db.q("SELECT * FROM messages WHERE intent='amount_check' ORDER BY id")
    return [r for r in rows if r["needs_owner"]] if open_only else rows


def _resolved(svc):
    return [r["detail"] for r in svc.db.q("SELECT detail FROM audit WHERE action='amount_card_resolved' ORDER BY id")]


def _setup(svc, fake_gi):
    fake_gi.docs[:] = [gi_doc(1, amount="120.00", client_id="A"), gi_doc(3, amount="130.00", client_id="A"),
                       gi_doc(5, amount="12000.00", client_id="A")]
    svc.sync()
    rid = svc.plan()[0]
    assert svc._reminder(rid)["block_reason"] == AMOUNT_CHECK
    assert len(_cards(svc, True)) == 1
    return rid


def test_amount_fixed_at_source_resolves_already_in_sync(svc, fake_gi):
    _setup(svc, fake_gi)
    fake_gi.docs[2]["amount"] = "120.00"
    svc.sync()
    assert _cards(svc, True) == []
    assert len(_cards(svc)) == 1   # נשאר בהיסטוריה
    assert len(_resolved(svc)) == 1 and '"why": "amount_changed"' in _resolved(svc)[0]
    svc.plan()
    assert _cards(svc, True) == [] and len(_resolved(svc)) == 1   # לא נרשם פעמיים, לא נפתח כרטיס חדש


def test_fixed_to_another_unusual_amount_swaps_the_card(svc, fake_gi):
    """12,000 ⇒ 9,000: עדיין חריג. הכרטיס הישן (עם 12,000) יורד, ובתכנון נפתח כרטיס על הסכום של עכשיו."""
    _setup(svc, fake_gi)
    fake_gi.docs[2]["amount"] = "9000.00"
    svc.sync()
    svc.plan()
    live = _cards(svc, True)
    assert len(live) == 1 and "9,000 ₪" in live[0]["body"] and "12,000" not in live[0]["body"]
    assert len(_cards(svc)) == 2


def test_closed_at_source_resolves_not_open(svc, fake_gi):
    _setup(svc, fake_gi)
    fake_gi.docs[2]["status"] = 2
    svc.sync()
    assert _cards(svc, True) == [] and '"why": "not_open"' in _resolved(svc)[0]


def test_owner_marks_paid_resolves_immediately(svc, fake_gi):
    _setup(svc, fake_gi)
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1005'")["id"]
    svc.mark_paid_outside(iid)
    assert _cards(svc, True) == [] and '"why": "not_open"' in _resolved(svc)[0]


def test_history_changed_so_amount_is_no_longer_unusual(svc, fake_gi):
    """שאר החשבוניות של הלקוח תוקנו במקור (גם הן באלפים) ⇒ 12,000 כבר לא חריג ⇒ הכרטיס יורד."""
    _setup(svc, fake_gi)
    fake_gi.docs[0]["amount"] = "11000.00"
    fake_gi.docs[1]["amount"] = "13000.00"
    svc.sync()
    assert _cards(svc, True) == [] and '"why": "not_unusual"' in _resolved(svc)[0]


def test_still_unusual_card_stays(svc, fake_gi):
    _setup(svc, fake_gi)
    for _ in range(2):
        svc.sync()
        svc.plan()
    assert len(_cards(svc, True)) == 1 and _resolved(svc) == []


def test_explicit_confirm_resolves_and_is_final(svc, fake_gi):
    rid = _setup(svc, fake_gi)
    with pytest.raises(ValueError, match="confirm_amount"):
        svc.approve(rid)
    assert len(_cards(svc, True)) == 1   # אישור שנדחה לא מוריד
    svc.approve(rid, confirm_amount=True)
    assert _cards(svc, True) == [] and '"why": "confirmed"' in _resolved(svc)[0]
    assert _cards(svc)[0]["payload"] is None   # בלי סימון «ירד לבד» ⇒ לא נפתח מחדש
    svc.sync()
    svc.plan()
    assert _cards(svc, True) == [] and len(_cards(svc)) == 1


def test_confirm_on_reminder_without_outlier_touches_nothing(svc, fake_gi):
    """confirm_amount שנשלח סתם (אין חריגה אצל הלקוח הזה) לא מוריד כרטיס של לקוח אחר."""
    _setup(svc, fake_gi)
    fake_gi.docs.append(gi_doc(7, phone="+972-52-7654321", name="יוסי לוי", client_id="B"))
    svc.sync()
    other = [r for r in svc.plan() if svc._reminder(r)["block_reason"] != AMOUNT_CHECK]
    assert other
    svc.approve(other[0], confirm_amount=True)
    assert len(_cards(svc, True)) == 1 and _resolved(svc) == []


def test_auto_resolved_card_reopens_when_same_amount_returns(svc, fake_gi):
    _setup(svc, fake_gi)
    fake_gi.docs[2]["amount"] = "120.00"
    svc.sync()
    svc.plan()
    assert _cards(svc, True) == []
    fake_gi.docs[2]["amount"] = "12000.00"
    svc.sync()
    svc.plan()
    assert len(_cards(svc, True)) == 1 and len(_cards(svc)) == 1   # אותו כרטיס, לא כפול
    assert _cards(svc)[0]["payload"] is None
    again = svc.db.q("SELECT detail FROM audit WHERE action='amount_check' ORDER BY id")
    assert '"again": true' in again[-1]["detail"]


def test_owner_done_is_final_and_not_audited_as_resolved(svc, fake_gi):
    """«טופל» ידני: לא נפתח מחדש כשהסכום עדיין חריג, ואין audit «ירד לבד» כשהחשבונית נסגרת אחר כך."""
    _setup(svc, fake_gi)
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE intent='amount_check'")
    svc.sync()
    svc.plan()
    assert _cards(svc, True) == []
    fake_gi.docs[2]["status"] = 2
    svc.sync()
    assert _resolved(svc) == [] and len(_cards(svc)) == 1


def test_owner_done_stays_closed_when_same_amount_returns(svc, fake_gi):
    """«טופל» ידני ⇒ הסכום תוקן וחזר לאותו ערך חריג: הכרטיס לא נפתח מחדש (רק כרטיס שירד לבד נפתח)."""
    _setup(svc, fake_gi)
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE intent='amount_check'")
    for amount in ("120.00", "12000.00"):
        fake_gi.docs[2]["amount"] = amount
        svc.sync()
        svc.plan()
    assert _cards(svc, True) == [] and len(_cards(svc)) == 1 and _resolved(svc) == []


def test_other_invoice_and_malformed_keys_untouched(svc, fake_gi):
    """`only` מדויק (1 לא נוגע ב-11), ומפתח שבור / כרטיס בלי מפתח לא מפילים את הסבב."""
    _setup(svc, fake_gi)
    cid = svc.db.one("SELECT id FROM customers LIMIT 1")["id"]
    for key in ("amt:x:1", "amt:3", "other:3:1200000", None):
        svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,created_at) "
                 "VALUES(?,'system','owner','x','amount_check',1,?,'2026-11-01T10:00:00+02:00')", (cid, key))
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1005'")["id"]
    assert svc._resolve_amount_check_cards(iid * 10 + 1) == 0
    assert svc._resolve_amount_check_cards(iid, confirmed=True) == 1
    assert len(_cards(svc, True)) == 4
    svc.sync()
    assert len(_cards(svc, True)) == 4


def test_confirmed_without_only_does_not_sweep_everything(svc, fake_gi):
    _setup(svc, fake_gi)
    assert svc._resolve_amount_check_cards(confirmed=True) == 0
    assert len(_cards(svc, True)) == 1


def test_paid_in_still_open_list_resolves_immediately(svc, fake_gi):
    _setup(svc, fake_gi)
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1005'")["id"]
    svc.confirm_open_list([], [iid])
    assert _cards(svc, True) == [] and '"why": "not_open"' in _resolved(svc)[0]


def test_plan_resolves_without_sync(svc, fake_gi):
    """גם בלי סנכרון (הסכום תוקן ישירות ב-DB, למשל ייבוא CSV) — התכנון מוריד את הכרטיס."""
    _setup(svc, fake_gi)
    svc.db.x("UPDATE invoices SET amount_agorot=12500 WHERE number='1005'")
    svc.plan()
    assert _cards(svc, True) == [] and '"why": "amount_changed"' in _resolved(svc)[0]
