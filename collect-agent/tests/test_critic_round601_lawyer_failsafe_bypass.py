"""critic סבב 601 · XXXXXXXXXXXXX 🟡 (גבי מנוע) — תקיפת a4e64da5 (WWWWWWWWWWWWW): ה-fail-safe של הצהרת-ייצוג עוקף.

התיקון משהה כל הודעה עם הצהרת ייצוג (`_LAWYER_DECLARED_600`: יש לי עו״ד / עו״ד שלי / מיוצג / my lawyer …), חוץ מעו״ד
ש«ממליץ לשלם» (`_LAWYER_SAYS_PAY_600`). שלוש עקיפות (אומתו מקצה לקצה ב-SMS, paused_reason=None ⇒ התזכורות ממשיכות,
תקציר «שאל/ה איך משלמים — נשלח קישור תשלום»):
1. החריג מופעל הפוך: «my lawyer said I should pay nothing until this is resolved. how much is it?» — «should pay» תופס
   ⇒ אין השהיה (needs_owner=1 בלבד).
2. «פניתי לעורך דין. מה הסכום?» — «פניתי לעורך דין» לבדו = legal (xq2-12 קריטי), אבל לא ברשימת ההצהרות ⇒ שאלת-הסכום
   מוחקת ⇒ אין השהיה.
3. «the matter is now with legal counsel, what's the amount?» ⇒ how_to_pay נקי, escalate=none, **needs_owner=0** —
   אפילו בלי כרטיס («forwarding this to my legal counsel» = legal, en23-l05).
בקרה: «my lawyer said the invoice is fine, paying now» לא LEGAL; «העברתי את זה לטיפול של עורך דין. כמה זה?» ⇒ legal.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


BYPASS = ["my lawyer said I should pay nothing until this is resolved. how much is it?",
          "פניתי לעורך דין. מה הסכום?",
          "the matter is now with legal counsel, what's the amount?"]


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXX: הצהרת עו״ד + שאלת-סכום עוקפת את ה-fail-safe של 600")
@pytest.mark.parametrize("t", BYPASS)
def test_lawyer_mention_with_amount_question_pauses(t):
    d = _d(t)
    assert d.stop == Stop.PAUSE and Intent.LEGAL in d.all_intents, (d.intent, d.stop, d.tags)


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXX: מקצה לקצה — legal counsel + שאלה ⇒ בלי כרטיס ובלי השהיה")
def test_inbound_legal_counsel_question_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", BYPASS[2])
    row = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert row["paused_reason"] == "legal", (dict(row), out["intent"], out.get("owner_summary"))


def test_controls():
    assert Intent.LEGAL not in _d("my lawyer said the invoice is fine, paying now").all_intents
    d = _d("העברתי את זה לטיפול של עורך דין. כמה זה?")
    assert d.intent == Intent.LEGAL and d.stop == Stop.PAUSE
