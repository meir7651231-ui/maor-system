"""מנהל 1069 · מבקר 876 🟠 + שארית 1067 (א): אי-יכולת בזמן עתיד ⇒ CANT_PAY (כרטיס קושי), לא «❓ לא זיהיתי».

הבאג: «אני לא יכול לשלם החודש» ⇒ CANT_PAY, אבל אותו משפט בעתיד — «לא אוכל / נוכל / אצליח / נצליח לשלם החודש» ⇒
UNKNOWN, בלי כרטיס קושי ובלי טיוטת פריסה. התיקון שמרני: רק כשהפסוקית נגמרת אחרי הפועל (+ מושא קצר / מילת זמן).
הבקרות נועלות את מה שלא השתנה: מועד («לפני פסח»), קישור, אמצעי תשלום, דחייה בלי התחייבות (1067), מחלוקת, תנאי.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "לא אוכל לשלם החודש", "לא נוכל לשלם החודש", "לא אצליח לשלם השבוע", "לא נצליח לשלם השבוע",
    "לא אוכל לשלם בזמן", "לא אוכל לשלם", "לא נוכל לשלם", "לא נצליח לשלם.",
    "לא אוכל לשלם את החשבון החודש", "לא נוכל לשלם את זה כרגע, מצטערים",
    "לא אוכל להעביר החודש", "לא אוכל לעמוד בזה", "שלום, לא אוכל לשלם החודש",
])
def test_future_inability_is_hardship(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY, (d.intent, d.tags)
    assert "abusive" not in d.tags


@pytest.mark.parametrize("text,intent", [
    ("לא אוכל לשלם לפני פסח", Intent.PROMISE),
    ("לא אוכל לשלם עד יום שני", Intent.PROMISE),
    ("לא אוכל לשלם השבוע, בשבוע הבא", Intent.PROMISE),
    ("לא אוכל לשלם היום, אשלם מחר", Intent.PROMISE),
    ("לא אוכל לשלם בלי הקישור", Intent.HOW_TO_PAY),
    ("לא אוכל לשלם באשראי, אפשר בביט?", Intent.HOW_TO_PAY),
    ("לא אוכל לשלם כי החשבון שגוי", Intent.DISPUTE),
])
def test_unchanged_neighbours(text, intent):
    assert _d(text).intent == intent


@pytest.mark.parametrize("text", [
    "אם לא אוכל לשלם מה יקרה?",                 # תנאי / שאלה היפותטית
    "לא אוכל לשלם על שירות שלא קיבלתי",          # מחלוקת מוסווית — לא כרטיס קושי
    "לא נוכל לשלם את זה, לא הזמנו",
    "לא אוכל לשלם הכול, רק חצי",                 # הצעה חלקית
    "ברור שאוכל לשלם",
])
def test_not_hardship(text):
    assert _d(text).intent != Intent.CANT_PAY


@pytest.mark.parametrize("text", ["לא אוכל לשלם היום, אולי מחר", "לא אוכל לשלם היום, מחר נדבר"])
def test_deferral_no_commitment_1067_kept(text):
    d = _d(text)
    assert d.intent == Intent.UNKNOWN and "deferral_no_commitment" in d.tags
