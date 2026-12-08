"""מבקר סבב 449 · תחום: הסדר תשלומים פעיל מול בקשת מחיקה.
נקי: בקשת מחיקה מלאה («תמחקו את הפרטים שלי») ⇒ הסרה + DSR מחיקה פתוח; הצעת פריסה חדשה אחרי כך ⇒ לא נשלחת (rejected).
GGGGGGGG — «תמחקו את הכתובת/המייל **הישן** שלי» (גם «תמשיכו עם הפריסה, אבל…») ⇒ OPT_OUT קבוע (opted_out לצמיתות),
בלי DSR: הלקוח מבקש **תיקון פרט** וממשיך בהסדר, אבל מוסר לצמיתות — התשלומים לא יקבלו תזכורות ובעל העסק מקבל
«הוסר/ה לצמיתות». באנגלית («Please delete my old email, I have a new one») ⇒ לא הסרה (אי-סימטריה).
בעלים: גבי מנוע · `app/conversation.py` → `RX[Intent.OPT_OUT]` (פועל «תמחקו» בלי מושא אישי) / `_DETAIL_FIX`.
בקרות: «תמחקו את הפרטים שלי» / «תמחקו אותי מהרשימה» ⇒ הסרה.
"""
import pytest

from app.conversation import Intent, detect

_DETAIL_DEL = ["תמשיכו עם הפריסה, אבל תמחקו את הכתובת הישנה שלי", "תמחקו את הכתובת הישנה שלי",
               "תמחקו את המייל הישן שלי, יש לי חדש"]


@pytest.mark.xfail(strict=True, reason="GGGGGGGG: מחיקת פרט ישן = הסרה קבועה")
@pytest.mark.parametrize("text", _DETAIL_DEL)
def test_delete_old_detail_not_opt_out(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.xfail(strict=True, reason="GGGGGGGG: הלקוח בהסדר מוסר לצמיתות")
def test_inbound_delete_old_address_keeps_customer(svc):
    svc.sync()
    phone = svc.db.one("SELECT phone FROM customers WHERE id=1")["phone"]
    r = svc.inbound("sms", phone, _DETAIL_DEL[0])
    assert r["stop"] != "permanent"


@pytest.mark.parametrize("text", ["תמחקו את הפרטים שלי", "תמחקו אותי מהרשימה"])
def test_control_full_deletion_is_opt_out(text):
    assert Intent.OPT_OUT in detect(text)


def test_control_plan_proposal_after_deletion_not_sent(svc):
    svc.sync()
    phone = svc.db.one("SELECT phone FROM customers WHERE id=1")["phone"]
    svc.inbound("sms", phone, "אני מבקשת למחוק את כל הפרטים שלי מהמאגר שלכם")
    assert svc.db.one("SELECT kind FROM dsr WHERE customer_id=1")["kind"] == "deletion"
    r = svc.approve_plan(svc.propose_plan(1, 2), confirm_amount=True)
    assert r["message_id"] is None and r["draft_status"] == "rejected"
