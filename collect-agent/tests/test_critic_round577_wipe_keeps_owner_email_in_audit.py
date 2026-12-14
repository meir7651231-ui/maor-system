"""מבקר סבב 577 · ZZZZZZZZZZZZ 🟡 «גבייה סוכן» — אחרי `app.wipe` המייל של בעל העסק נשאר ביומן הוספה-בלבד.

`wipe.py` מבטיח: audit/access_log נשארים «תוכן ללא PII», ו-critic סבב 10 תיקן בדיוק את זה לעובדת (`users.actor` ⇒
`user:<id>` כי «מייל שנכתב בהם נשאר לנצח, גם אחרי מחיקת העסק»). אבל שינוי הגדרות רגישות כותב ל-audit את
הערכים עצמם: `settings_sensitive_changed {"field": "email_reply_to", "from": <מייל>, "to": <מייל>}`, ו-
`settings_changed_email_sent/failed {"to": <מייל בעל העסק>}`. audit שורד את ה-wipe (טריגרים) ⇒ כתובת המייל
(לרוב פרטית — gmail של בעל העסק) נשארת בקובץ אחרי «מחיקה מלאה» של שער בטא 8.

רכיב: app/service.py → `_notify_sensitive_settings` / `_email_owner_settings_changed` (ערכים גולמיים ב-audit) ;
app/wipe.py (ההבטחה «ללא PII»). תיקון מוצע: ב-audit לרשום גיבוב/מסוכה של כתובות (כמו suppressions), או לשמור את
הערכים בטבלה שנמחקת ולהשאיר ב-audit רק הפניה.
"""
import pytest

from app.wipe import wipe_all

OWNER = "dana.owner.private@gmail.example"


def test_control_wipe_removes_settings_table(svc):
    svc.update_settings({"email_reply_to": OWNER}, actor="owner")
    wipe_all(svc.db.conn)
    assert svc.db.one("SELECT COUNT(*) c FROM business_settings")["c"] == 0


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZ: מייל בעל העסק נשאר ב-audit אחרי wipe (ערכי הגדרות גולמיים)")
def test_owner_email_gone_after_wipe(svc):
    svc.update_settings({"email_reply_to": OWNER}, actor="owner")
    svc.update_settings({"payment_link": "https://www.greeninvoice.co.il/pay/other"}, actor="user:7")
    wipe_all(svc.db.conn)
    dump = "\n".join(svc.db.conn.iterdump())
    assert "dana.owner.private" not in dump
