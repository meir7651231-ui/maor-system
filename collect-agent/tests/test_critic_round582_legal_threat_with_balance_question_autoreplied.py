"""מבקר סבב 582 · EEEEEEEEEEEEE 🟠 (גבי מנוע) — איום משפטי / ייצוג + שאלת-יתרה ⇒ תשובה אוטומטית עם סכום וקישור.

`app/conversation.py` (~שורה 5347): «עו"ד שממליץ לשלם + כוונת תשלום ⇒ לא איום» — `if Intent.LEGAL in found and
(Intent.HOW_TO_PAY in found or …) and not _s(_KEEPS_LEGAL, t): found.discard(Intent.LEGAL)`. אבל HOW_TO_PAY נדלק גם על
**שאלת-יתרה** («כמה אני חייב?», ומאז תיקון 551 גם «מה גובה החוב?», «כמה נשאר לשלם?») — שאלה, לא הסכמה לשלם.
התוצאה: «אני פונה לעורך דין. מה גובה החוב?» / «כמה אני חייב? עורך הדין שלי יחזור אליכם» ⇒ LEGAL נמחק ⇒ HOW_TO_PAY ⇒
גבי עונה אוטומטית «אפשר לשלם (1,200 ₪) בקישור המאובטח» — לאדם שאיים בהליך / שמיוצג ע״י עו״ד (פנייה ישירה
למיוצג, בדיוק מה ש-_KEEPS_LEGAL אמור למנוע), ובלי עצירה ובלי כרטיס לבעל העסק. סדר המשפטים קובע: «מה החוב? אני
פונה לעורך דין» ⇒ LEGAL כרגיל.
ביקורת: האיום לבדו ⇒ LEGAL; «מה החוב? אני פונה לעורך דין» ⇒ LEGAL; «עו"ד אמר לי לשלם, תשלחו קישור» ⇒ לא LEGAL (לא נפגע).
רכיב: app/conversation.py → כלל «עו"ד שממליץ לשלם» (LEGAL + HOW_TO_PAY ⇒ discard) — HOW_TO_PAY של שאלה אינו כוונת תשלום.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אני פונה לעורך דין", "עורך הדין שלי יחזור אליכם", "מה החוב? אני פונה לעורך דין"])
def test_control_threat_is_legal(text):
    d = _d(text)
    assert d.intent == Intent.LEGAL and not d.reply


def test_control_lawyer_said_pay_is_not_legal():
    assert _d("רואה החשבון ועורכת הדין שלי אמרו לי לשלם, תשלחו קישור").intent != Intent.LEGAL


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEE: איום/ייצוג + שאלת יתרה ⇒ LEGAL נמחק ⇒ תשובת סכום אוטומטית")
@pytest.mark.parametrize("text", ["אני פונה לעורך דין. מה גובה החוב?", "כמה אני חייב? אני פונה לעורך דין",
                                  "כמה אני חייב? עורך הדין שלי יחזור אליכם",
                                  "הנושא אצל עורך הדין שלי. כמה נשאר לשלם?"])
def test_legal_with_balance_question_stays_legal(text):
    d = _d(text)
    assert d.intent == Intent.LEGAL and "1,200" not in (d.reply or ""), (d.intent, d.reply)
