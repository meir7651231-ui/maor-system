"""critic סבב 600 · WWWWWWWWWWWWW 🟡 (גבי מנוע) — תקיפת c1b2b174 (HHHHHHHHHHHHH): `_BALANCE_Q_585` = עוד רשימה סגורה.

התיקון מסיר שאלות-יתרה מוכרות («כמה אני חייב», «מה גובה החוב», «מה היתרה», «how much do I owe», «what's the total»)
לפני שבודקים אם HOW_TO_PAY מוחק את LEGAL. שאלת-סכום בניסוח אחר עוברת: «יש לי עורך דין. מה הסכום?», «… מה הסכום
שאתם דורשים?», «… כמה עולה לי כל הסיפור?», «I have a lawyer now. how much is it?» ⇒ how_to_pay (רק protective_floor).
מקצה לקצה (SMS, אומת): בלי השהיה (paused_reason=None ⇒ התזכורות ממשיכות ללקוח מיוצג), תקציר «שאל/ה איך משלמים —
נשלח קישור תשלום» (עורך הדין לא מוזכר), טיוטת קישור-תשלום pending_approval. בקרה: «… כמה אני חייב?» ⇒ legal + השהיה.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


BYPASS = ["יש לי עורך דין. מה הסכום?", "יש לי עורך דין. מה הסכום שאתם דורשים?",
          "יש לי עורך דין. כמה עולה לי כל הסיפור?", "I have a lawyer now. how much is it?"]


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWW: שאלת-סכום מחוץ ל-_BALANCE_Q_585 מוחקת את LEGAL")
@pytest.mark.parametrize("t", BYPASS)
def test_represented_amount_question_stays_legal(t):
    d = _d(t)
    assert d.intent == Intent.LEGAL and d.escalate == Escalation.URGENT, (d.intent, d.escalate, d.tags)


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWW: מקצה לקצה — לא מושהה, תקציר בלי עורך הדין")
def test_inbound_represented_amount_question_paused(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", BYPASS[0])
    row = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert row["paused_reason"] == "legal", (dict(row), out["intent"], out.get("owner_summary"))


def test_control_listed_question_stays_legal():
    d = _d("יש לי עורך דין. כמה אני חייב?")
    assert d.intent == Intent.LEGAL and d.escalate == Escalation.URGENT
