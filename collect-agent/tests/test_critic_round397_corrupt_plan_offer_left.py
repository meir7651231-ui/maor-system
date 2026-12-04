"""מבקר סבב 397 (LLLLL 🟠): 610 משחרר הסדר פגום (`_release_corrupt_plan` ⇒ superseded + כרטיס «התזכורות חוזרות»),
אבל לא מחזיר את השיחה ל-idle. ההצעה שנשלחה ללקוח נשארת `awaiting_plan_reply` ⇒ הלקוח עונה «מאשר» ⇒
plan_accept על הסדר שלא קיים: הלקוח **מושהה שוב** (`paused_reason='plan_accept'` — החוב קופא שוב, בניגוד לכרטיס),
כרטיס «✅ אישר/ה את הצעת הפריסה (3 תשלומים…)» וטיוטה ללקוח «ההסדר הועבר לאישור סופי…».
זו בדיוק הרגרסיה של מבקר 204 (`_clear_plan_offer`) — ו-`_clear_plan_offer` גם מדלג כשההסדר פגום (`items is None`),
כך שקריאה אליו לבדה לא תספיק. הצעה: בשחרור הסדר פגום — שיחה שההצעה בה נוצרה מההסדר הזה (או שאינה ניתנת להשוואה)
⇒ idle."""
from dataclasses import replace
from datetime import timedelta

import pytest


@pytest.fixture
def offered(svc, fake_gi):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbound("sms", c["phone"], "אפשר לפרוס את זה לתשלומים?")
    pid = svc.db.one("SELECT id FROM plans WHERE customer_id=? ORDER BY id DESC", (c["id"],))["id"]
    svc.approve_plan(pid)
    conv = svc.db.one("SELECT state FROM conversations WHERE customer_id=?", (c["id"],))
    assert conv["state"] == "awaiting_plan_reply"
    svc.db.x("UPDATE plans SET installments='{not json' WHERE id=?", (pid,))
    svc.plan()
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "superseded"   # 610 ✓
    return c


@pytest.mark.xfail(strict=True, reason="LLLLL: השיחה נשארת awaiting_plan_reply אחרי שחרור הסדר פגום")
def test_conversation_idle_after_corrupt_release(svc, offered):
    assert svc.db.one("SELECT state FROM conversations WHERE customer_id=?", (offered["id"],))["state"] == "idle"


@pytest.mark.xfail(strict=True, reason="LLLLL: «מאשר» אחרי השחרור ⇒ plan_accept + השהיה על הסדר שלא קיים")
def test_accept_after_release_not_plan_accept(svc, offered):
    r = svc.inbound("sms", offered["phone"], "מאשר")
    paused = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (offered["id"],))["paused_reason"]
    assert r["intent"] != "plan_accept" and paused != "plan_accept", (r["intent"], paused)


# --- KKKKK (396) — נסגר ב-611 כולל מחרוזות שאינן ISO (הבדיקות רגילות).
# הרחבה מתחום 397 (עמודות תאריך מקלט חיצוני): גם `at` **מחרוזת** שאינה ISO מפילה את הדשבורד —
# תיקון בסגנון `_txt` (בדיקת סוג בלבד, 607) לא יספיק; צריך אימות fromisoformat. שאר כותבי התאריכים אומתו:
# invoices.due (מקורות ⇒ date, CSV ⇒ _parse_date, תיקון ידני ⇒ YYYY-MM-DD), dsr/users/morning ⇒ נכתבים ע״י המערכת.
@pytest.mark.parametrize("at", ["yesterday", "2026-13-45", "04/12/2026"])
def test_non_iso_string_at_does_not_break_dashboard(svc, at):
    from tests.test_critic_round396_restore_paid_at import _mark
    _mark(svc, at)
    svc.dashboard()
