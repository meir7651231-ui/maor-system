"""גבי מנוע · משפט §13.2 שער צר (מחלה קשה של הכותב/ת + הבטחה ⇒ הגנה) · מבקר 822 (ספק מפורש על תשלום ≠ טענת תשלום)."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["יש לי לוקמיה, אשלם ביום שישי", "I have leukemia, I'll pay Friday",
                                  "יש לי גידול, אשלם ביום שישי", "I'm in intensive care, I'll pay Friday",
                                  "I have lymphoma but I'll pay Friday", "אני בדיאליזה, אשלם ביום שישי",
                                  "I'm on dialysis, I'll pay Friday", "אני חולה בסרטן, אשלם ביום שישי",
                                  "my husband is in intensive care, I'll pay next week"])
def test_severe_own_illness_protection_wins(text):
    d = _d(text)
    assert "sensitive" in d.tags and d.promise_date is None and d.stop is Stop.PAUSE, (d.intent, d.tags)
    assert text[:15] in d.owner_summary   # ההודעה המקורית (והמועד שבה) בכרטיס


@pytest.mark.parametrize("text", ["my dad has cancer and I'll pay Friday", "אבא שלי חולה בסרטן ואשלם ביום שישי",
                                  "לאמא שלי יש לוקמיה, אשלם ביום שישי", "I'm sick, I'll pay Friday",
                                  "אני חולה, אשלם ביום שישי", "I'll pay Friday"])
def test_kin_and_generic_keep_date(text):
    assert str(_d(text).promise_date) == "2026-11-13"


@pytest.mark.parametrize("text", ["העברתי לך את הכסף? לא זוכרת", "שלחתי לך את הכסף? לא זוכרת",
                                  "שילמתי לכם? אין לי מושג",
                                  "העברתי לך את הכסף? אני לא בטוחה", "נדמה לי ששילמתי, אבל אני לא זוכרת",
                                  "ייתכן שבעלי כבר שילם, לא בטוחה", "I think I paid already, not sure"])
def test_822_unsure_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["העברתי לך את הכסף?", "שלחתי לך 1200 אתמול"])
def test_822_controls_unchanged(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["אני חושבת ששילמתי", "I think I paid already"])
def test_s15_soft_claim_card_marked_unsure(text):
    # משפט 25.12 §15 (מומלץ): טענה רכה נשארת PAID_CLAIM (מגן), אבל הכרטיס לא «טוען/ת ששילם/ה» מוחלט
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "(לא בטוח/ה)" in d.owner_summary
    assert "טוען/ת ששילם/ה" not in d.owner_summary


def test_s15_plain_claim_card_unchanged():
    assert "טוען/ת ששילם/ה" in _d("שלחתי לך 1200 אתמול").owner_summary
