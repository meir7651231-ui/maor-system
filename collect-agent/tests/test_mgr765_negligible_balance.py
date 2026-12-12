"""מנהל 765 (מבקר 340🟡 ZZ): יתרה זניחה מהמקור (שארית עיגול) — חשבונית פתוחה על 0.01 ₪ / 0.50 ₪ קיבלה תזכורת
«חשבונית 1001 ע"ס 0.01 ₪ טרם סומנה כשולמה». עכשיו: יתרה חיובית מתחת ליחידת מטבע אחת (`NEGLIGIBLE_BALANCE_AGOROT`)
⇒ אין תזכורת (גם לא בתוך תזכורת מאוחדת), כרטיס אחד לחשבונית לבעל העסק, וטיוטה שהיתרה בה ירדה לשארית לא ניתנת
לאישור ומבוטלת בתכנון הבא. החשבונית עצמה לא נסגרת והסכום לא משתנה — ההכרעה אצל בעל העסק."""
import pytest

from app.policy import NEGLIGIBLE_BALANCE_AGOROT, negligible_balance
from app.service import negligible_balance_text
from tests.conftest import gi_doc

INTENT = "negligible_balance"


def _cards(svc):
    return svc.db.q("SELECT * FROM messages WHERE intent=? ORDER BY id", (INTENT,))


def _reminder_amounts(svc, statuses=("pending_approval", "approved")):
    return sorted(i["amount_agorot"] for r in svc.db.q("SELECT id, status FROM reminders") if r["status"] in statuses
                  for i in (svc._invoice(x) for x in svc.reminder_invoice_ids(r["id"])))


@pytest.mark.parametrize(("amount", "expect"), [
    (1, True), (50, True), (NEGLIGIBLE_BALANCE_AGOROT - 1, True),
    (NEGLIGIBLE_BALANCE_AGOROT, False), (120000, False), (0, False), (-5, False), (None, False), (True, False),
    ("50", False),
])
def test_threshold_is_pure_and_strict(amount, expect):
    assert negligible_balance(amount) is expect


def test_card_text_names_invoice_amount_and_threshold():
    t = negligible_balance_text("1001", "דנה כהן", 1, "ILS")
    assert "1001" in t and "דנה כהן" in t and "0.01 ₪" in t and "פחות מ-1 ₪" in t and "שולם" in t
    usd = negligible_balance_text("7", None, 50, "USD")
    assert "$0.50" in usd and "פחות מ-$1" in usd and "לקוח" in usd


def test_negligible_invoices_get_card_not_reminder(svc, fake_gi):
    """המקרה של המבקר כלשונו: 0.01 ₪ ו-0.50 ₪ פתוחות ⇒ אפס תזכורות, כרטיס לכל חשבונית."""
    fake_gi.docs[0]["amount"] = "0.01"
    fake_gi.docs[1]["amount"] = "0.50"
    svc.sync()
    assert svc.plan() == []
    assert svc.db.one("SELECT COUNT(*) n FROM reminders")["n"] == 0
    cards = _cards(svc)
    assert len(cards) == 2 and all(c["needs_owner"] and c["direction"] == "system" for c in cards)
    assert "0.01 ₪" in cards[0]["body"] and "0.50 ₪" in cards[1]["body"]
    # החשבוניות לא נסגרו והסכום לא שונה
    assert [r["amount_agorot"] for r in svc.db.q("SELECT amount_agorot FROM invoices WHERE status='open' "
                                                 "ORDER BY id")] == [1, 50]
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=?", (INTENT,))["n"] == 2


def test_one_card_per_invoice_across_plan_runs(svc, fake_gi):
    fake_gi.docs[0]["amount"] = "0.01"
    svc.sync()
    for _ in range(3):
        svc.plan()
    assert len(_cards(svc)) == 1


def test_exactly_one_unit_still_gets_reminder(svc, fake_gi):
    """הסף עצמו (1.00 ₪) הוא חוב רגיל — רק מתחתיו «זניח»."""
    fake_gi.docs[0]["amount"] = "1.00"
    svc.sync()
    svc.plan()
    assert 100 in _reminder_amounts(svc) and not _cards(svc)


def test_negligible_excluded_from_combined_reminder(svc, fake_gi):
    """לאותה לקוחה 1,200 ₪ + 0.50 ₪ ⇒ התזכורת על 1,200 בלבד, והכרטיס על השארית."""
    fake_gi.docs[:] = [gi_doc(1), gi_doc(4, amount="0.50", client_id="cl1")]
    svc.sync()
    (rid,) = svc.plan()
    assert _reminder_amounts(svc) == [120000]
    r = svc.db.one("SELECT * FROM reminders WHERE id=?", (rid,))
    assert r["amount_agorot"] == 120000 and "0.50" not in r["payload"] and "1004" not in r["payload"]
    (card,) = _cards(svc)
    assert "1004" in card["body"]


def test_pending_draft_whose_balance_dropped_cannot_be_approved_and_is_cancelled(svc, fake_gi):
    """טיוטה על 1,200 ₪; במקור היתרה ירדה ל-0.01 ₪ ⇒ האישור נדחה בהסבר, והתכנון הבא מבטל + כרטיס."""
    fake_gi.docs[:] = [gi_doc(1)]
    svc.sync()
    (rid,) = svc.plan()
    iid = svc.db.one("SELECT invoice_id FROM reminders WHERE id=?", (rid,))["invoice_id"]
    svc.db.x("UPDATE invoices SET amount_agorot=1 WHERE id=?", (iid,))
    with pytest.raises(ValueError, match="יתרה זניחה"):
        svc.approve(rid)
    assert svc.db.one("SELECT status FROM reminders WHERE id=?", (rid,))["status"] == "pending_approval"
    assert svc.plan() == []
    r = svc.db.one("SELECT status, block_reason FROM reminders WHERE id=?", (rid,))
    assert (r["status"], r["block_reason"]) == ("cancelled", INTENT)
    assert len(_cards(svc)) == 1


def test_amount_corrected_at_source_resumes_reminders(svc, fake_gi):
    """בעל העסק תיקן את הסכום במקור ⇒ התזכורת נבנית כרגיל (הכרטיס הישן לא חוסם)."""
    fake_gi.docs[:] = [gi_doc(1, amount="0.50")]
    svc.sync()
    assert svc.plan() == []
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    assert len(svc.plan()) == 1 and _reminder_amounts(svc) == [50000]


def test_ui_title_and_audit_label_registered():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    assert "negligible_balance: { icon" in (root / "web/src/lib/notices.ts").read_text(encoding="utf-8")
    assert "negligible_balance:" in (root / "web/src/lib/auditLog.ts").read_text(encoding="utf-8")
    assert '"negligible_balance":{"icon"' in (root / "app/ui.html").read_text(encoding="utf-8")
