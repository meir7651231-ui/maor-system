"""מבקר סבב 419 · בסיס `dbb7ea1b`.

✓ אימות: מנהל 646 ⇒ SSSSSS ✓ (ז״ל/המנוח/«כבר לא איתנו»/late ⇒ deceased) · TTTTTT ✓ · UUUUUU ✓ («נפטר מהחוב» ⇒
paid_claim; «נפטרה מסרטן» ⇒ deceased). PPPPPP 🟠 / QQQQQQ 🟡 — עדיין פתוחים.
✓ תקיפת 646 — אין זיהוי-יתר: «late payment», «I'm late with the payment, will pay friday» (⇒ promise), «sorry for the
late reply, I paid», «late fee? I already paid», «כמו שאמר המנוח סבי… אשלם מחר» (⇒ promise), «המנוח השאיר צוואה,
עורך הדין יפנה» (⇒ legal), «שילמתי. בברכה, נגריית יוסף ז"ל» (⇒ paid_claim בלי deceased).

VVVVVV 🟡 · `app/conversation.py`/`app/service.py` → זיהוי הפטירה של 646 (ז״ל): «חנות אבי ז״ל — שילמתי» (שם עסק
שהלקוחה קיבלה מאביה; היא חיה ומשלמת) ⇒ `paused_reason='deceased'` (ר-6, בעלים בלבד, הלקוחה מסומנת כנפטרת),
בעוד «…נגריית יוסף ז"ל» כחתימה ⇒ paid_claim. ז״ל אחרי «אבי/אמי» בתוך כינוי-עסק ≠ פטירת בעלת החוב.
הצעה: ז״ל ⇒ deceased רק כשהוא מתאר את בעל/ת הקו/החשבון («זה הטלפון של…», «החשבון של…»), לא ככינוי.

WWWWWW 🟡 · דומיין חדש · `app/morning.py` → `_summary` (סיכום הבוקר «מה דורש אותך היום»): `needs_owner` סופר רק
`messages.needs_owner=1`. «הסר» ⇒ טיוטת אישור-הסרה ממתינה לאישור (`drafts.status='pending_approval'`, נספרת
ב-`_open_urgent_count` = 1 ובמייל הדחוף) — אבל הסיכום: `needs_owner: 0`, `pending_approval: 0` (רק תזכורות) ⇒
«אין מה לעשות היום». וגם: אין בסיכום ספירת דחופים — מצוקה/קטין/פטירה נספרים 1 כמו «מה?». הצעה: לספור טיוטות
פתוחות (`drafts` pending_approval/needs_owner) ולהוסיף `urgent` = `_open_urgent_count()`.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.morning import _summary


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _send(svc, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    return svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"]


@pytest.mark.parametrize("text,reason", [("late payment", None),
                                         ("I'm late with the payment, will pay friday", "promise"),
                                         ("sorry for the late reply, I paid", "paid_claim"),
                                         ("late fee? I already paid", "paid_claim"),
                                         ("כמו שאמר המנוח סבי, משלמים בזמן. אשלם מחר", "promise"),
                                         ("המנוח השאיר צוואה, עורך הדין יפנה", "legal"),
                                         ("שילמתי. בברכה, נגריית יוסף ז\"ל", "paid_claim"),
                                         ("הוא נפטר מהחוב, שילם הכל בשבוע שעבר", "paid_claim")])
def test_646_no_overreach_control(svc, fake_gi, text, reason):
    got = _send(svc, text)
    assert got != "deceased"
    assert (got or "").startswith(reason) if reason else got is None


@pytest.mark.parametrize("text", ["היא נפטרה מסרטן", "my late husband's account, I'll pay"])
def test_646_real_death_control(svc, fake_gi, text):
    assert _send(svc, text) == "deceased"


@pytest.mark.parametrize("text", ["אני במצוקה", "שילמתי", "אני בן 15"])
def test_morning_counts_owner_cards_control(svc, fake_gi, text):
    _send(svc, text)
    assert _summary(svc)["needs_owner"] >= 1


@pytest.mark.xfail(strict=True, reason="VVVVVV 🟡 «חנות אבי ז״ל — שילמתי» ⇒ deceased")
def test_zl_business_name_not_death(svc, fake_gi):
    assert _send(svc, "חנות אבי ז״ל — שילמתי") != "deceased"


@pytest.mark.xfail(strict=True, reason="WWWWWW 🟡 סיכום הבוקר: אישור-הסרה ממתין ⇒ 0")
def test_morning_counts_pending_optout_draft(svc, fake_gi):
    _send(svc, "הסר")
    s = _summary(svc)
    assert s["needs_owner"] + s["pending_approval"] >= 1


@pytest.mark.xfail(strict=True, reason="WWWWWW 🟡 סיכום הבוקר בלי ספירת דחופים")
def test_morning_reports_urgent(svc, fake_gi):
    _send(svc, "אני במצוקה")
    assert _summary(svc).get("urgent", 0) >= 1
