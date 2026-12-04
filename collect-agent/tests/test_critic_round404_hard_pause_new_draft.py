"""מבקר סבב 404 (TTTTT 🟠): `app/inbox.py` → יצירת טיוטה ב-inbound תחת השהיה קשה (`_HARD_PAUSES`) + `approve_draft`.
הרחבה של SSSSS (403, השהיות בעלים ר-6) להשהיות הקשות שמנוע השיחה עצמו קובע: `distress` (מצוקה), `legal` (עו״ד /
הליך), `dispute` (מחלוקת). לקוח שבהשהיה כזו כותב «איך אפשר לשלם?» ⇒ טיוטת how_to_pay עם **קישור תשלום** נוצרת
`pending_approval` — בלי תג, בלי escalate ובלי מילה על ההשהיה בסיכום — ו«אישור» שולח מיד. בבקשת פריסה אותו מצב כבר
מסומן (`plan_held_protected`, inbox:645) — כאן לא. קישור תשלום למי שבמצוקה / מול עו״ד, בלי שבעל העסק יודע שזה המצב.
הצעה: טיוטת גבייה תחת `_HARD_PAUSES` ⇒ תג ההשהיה (כמו plan_held_protected) + שורת אזהרה בסיכום, ו-`approve_draft`
דורש אישור מפורש (או דוחה כמו 359). הבדיקה מקבלת כל אחד מהם: סימון גלוי לפני האישור, או אישור שנדחה."""
from dataclasses import replace
from datetime import timedelta

import pytest


@pytest.mark.parametrize("pause,disputed", [("distress", 0), ("legal", 1), ("dispute", 1)])
@pytest.mark.xfail(strict=True, reason="TTTTT: קישור תשלום תחת השהיה קשה — בלי סימון, נשלח באישור רגיל")
def test_payment_link_under_hard_pause_flagged_or_blocked(svc, fake_gi, pause, disputed):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.db.x("UPDATE customers SET paused_reason=?, disputed=? WHERE id=?", (pause, disputed, c["id"]))
    svc.inbound("sms", c["phone"], "איך אפשר לשלם?")
    d = svc.db.one("SELECT * FROM drafts WHERE customer_id=? AND intent='how_to_pay'", (c["id"],))
    assert d is not None   # בקרה: נוצרה טיוטה עם קישור
    flagged = pause in (d["tags"] or "") or "protected" in (d["tags"] or "") or "⚠" in (d["owner_summary"] or "")
    if flagged:
        return
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(d["id"])


# --- UUUUU 🟡 (תקיפת 621 · SSSSS): `app/inbox.py` → `_is_money_text` / `_hold_blocks` ---
# 621 מצהיר ש-`approve_draft` חוסם גם נוסח **שבעל העסק כותב** עם סכום/קישור ללקוח מסומן ר-6 — אבל מזהה סכום רק
# לפי «₪» (וקישור רק לפי payment_link / /p/). «היתרה 1,200 ש״ח» / «1,200 שקלים» / הוראות העברה בנקאית ⇒ נשלח לקטין/ה.
# אותו דפוס «תיקון חלקי» (607→KKKKK, 614→OOOOO). הצעה: זיהוי סכום גם לפי ש״ח/ש"ח/שקל/שקלים/NIS/ILS + ספרות,
# ואולי כל נוסח ערוך תחת ר-6 ⇒ אישור מפורש (`confirm_hold`). בקרה: «₪» נחסם.
@pytest.mark.parametrize("body", ["היתרה היא 1,200 ש״ח, נשמח לתשלום", 'היתרה היא 1,200 ש"ח', "היתרה 1,200 שקלים",
                                  "אפשר לשלם בהעברה בנקאית, יתרה 1200 NIS"])
@pytest.mark.xfail(strict=True, reason="UUUUU: סכום בלי ₪ עוקף את חסימת 621 ללקוח מסומן ר-6")
def test_owner_written_amount_without_shekel_sign_blocked_under_hold(svc, fake_gi, body):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.set_hold(c["id"], "minor")
    svc.inbound("sms", c["phone"], "איך אפשר לשלם?")
    d = svc.db.one("SELECT id FROM drafts WHERE customer_id=? ORDER BY id DESC", (c["id"],))
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(d["id"], body=body)


def test_owner_written_shekel_sign_blocked_under_hold_control(svc, fake_gi):
    """בקרה (621 מחזיק): «₪» בנוסח ערוך ⇒ נחסם."""
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.set_hold(c["id"], "minor")
    svc.inbound("sms", c["phone"], "איך אפשר לשלם?")
    d = svc.db.one("SELECT id FROM drafts WHERE customer_id=? ORDER BY id DESC", (c["id"],))
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(d["id"], body="היתרה 1,200 ₪")
