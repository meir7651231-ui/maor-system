"""מבקר סבב 406 (WWWWW 🟡): `app/inbox.py` → `_has_amount` / `_is_money_text` / `_hold_blocks` (מנהל 621 + 622).
תקיפת 622 (UUUUU): זיהוי סכום לפי תבנית לא נסגר — ללקוח מסומן ר-6 (קטין/ה) בעל העסק כותב ונשלח:
«היתרה היא 1200, נשמח שתסדירו» (ספרות בלי מטבע) · «היתרה אלף ומאתיים שקל» (במילים) · «נשארו 1.2K לתשלום» ·
«היתרה 1,200.00». זו הפעם השלישית ברצף (621 ⇒ UUUUU ⇒ 622 ⇒ WWWWW) שמסנן-תבנית דולף — דפוס «תיקון חלקי».
המלצה מבנית (לא עוד regex): תחת ר-6 **כל** נוסח שבעל העסק עורך ⇒ `confirm_hold` מפורש (כמו confirm_pause), כך
שההגנה לא תלויה בזיהוי; ובנוסף סימן חזק — ספרות שמתאימות ליתרה הפתוחה של הלקוח (1200 / 1,200) = גבייה.
בקרה: «1200 ש״ח» נחסם (622 מחזיק)."""
from dataclasses import replace
from datetime import timedelta

import pytest


def _held_draft(svc):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.set_hold(c["id"], "minor")
    svc.inbound("sms", c["phone"], "איך אפשר לשלם?")
    return svc.db.one("SELECT id FROM drafts WHERE customer_id=? ORDER BY id DESC", (c["id"],))["id"]


def test_amount_with_currency_word_blocked_control(svc, fake_gi):
    did = _held_draft(svc)
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did, body='סה"כ לתשלום: 1200 ש״ח')


@pytest.mark.parametrize("body", ["היתרה היא 1200, נשמח שתסדירו", "היתרה אלף ומאתיים שקל", "נשארו 1.2K לתשלום",
                                  "היתרה 1,200.00"])
@pytest.mark.xfail(strict=True, reason="WWWWW: נוסח גבייה בלי תבנית מוכרת עוקף את חסימת ר-6")
def test_collection_text_without_known_pattern_not_sent_to_marked(svc, fake_gi, body):
    did = _held_draft(svc)
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did, body=body)
