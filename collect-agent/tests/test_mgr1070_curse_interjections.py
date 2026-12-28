"""מנהל 1070 · 🔴 (קיים מהגרסה הראשונה, המשך סריקת רשימת הקללות — שארית 1068 (ה)): «חרא» / «לעזאזל» בדיבור יומיומי.

הבאג: שתי המילים היו ברשימת הקללות כמילה שלמה. «המצב שלי חרא כרגע», «יצא לי חודש חרא בעבודה», «איפה לעזאזל
הקישור?», «לעזאזל, הכרטיס שלי נחסם» ⇒ «השיב/ה בגסות. לא נשלחה תשובה» (ABUSIVE) — לקוח/ה שמבקש/ת קישור או מספר/ת
על קושי לא נענה/תה; «אני במצב חרא, אין לי כסף», «לעזאזל שכחתי, אשלם מחר» ⇒ סווגו נכון אבל עם תג abusive.
התיקון (`_AMBIG_CURSE_1070`): «חרא» אינו קללה כשהוא מתאר מצב / תקופה / הרגשה; «לעזאזל» קללה רק אחרי פועל הליכה,
לפני «איתכם / אתם / עם», או כשהיא כל ההודעה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


INNOCENT = [
    "אני במצב חרא, אין לי כסף", "היה לי חודש חרא, אשלם בשבוע הבא", "מרגיש חרא, אני חולה, אשלם מחר",
    "המצב שלי חרא כרגע", "יצא לי חודש חרא בעבודה", "איזה חרא של חודש, אשלם ביום ראשון",
    "המצב חרא, אין לי איך לשלם", "יום חרא, אשלם מחר", "הייתה לי תקופה של חרא", "מרגישה ממש חרא היום",
    "לעזאזל, שכחתי לשלם! משלם עכשיו", "לעזאזל שכחתי, אשלם מחר", "איפה לעזאזל הקישור?",
    "אוי לעזאזל, שילמתי פעמיים", "מה לעזאזל הסכום הזה?", "לעזאזל, הכרטיס שלי נחסם",
    "איך לעזאזל משלמים פה?", "למה לעזאזל קיבלתי את זה שוב"]


@pytest.mark.parametrize("text", INNOCENT)
def test_everyday_sense_is_not_abusive(text):
    d = _d(text)
    assert d.intent is not Intent.ABUSIVE and "abusive" not in d.tags, (d.intent, d.tags)
    assert Intent.ABUSIVE not in d.secondary and "בגסות" not in (d.owner_summary or "")


@pytest.mark.parametrize("text,intent", [
    ("אני במצב חרא, אין לי כסף", Intent.CANT_PAY), ("המצב חרא, אין לי איך לשלם", Intent.CANT_PAY),
    ("היה לי חודש חרא, אשלם בשבוע הבא", Intent.PROMISE), ("לעזאזל שכחתי, אשלם מחר", Intent.PROMISE),
    ("איפה לעזאזל הקישור?", Intent.HOW_TO_PAY), ("לעזאזל, הכרטיס שלי נחסם", Intent.HOW_TO_PAY),
    ("אוי לעזאזל, שילמתי פעמיים", Intent.PAID_CLAIM)])
def test_real_reading_survives(text, intent):
    assert _d(text).intent is intent


def test_blocked_card_keeps_payment_failed_tag():
    assert "payment_failed" in _d("לעזאזל, הכרטיס שלי נחסם").tags


# לא חל — קללה כמו קודם
@pytest.mark.parametrize("text", [
    "חרא", "אתם חרא", "שירות חרא", "חרא של שירות", "חרא של חברה", "חתיכת חרא", "אתם חארות",
    "לעזאזל", "לכו לעזאזל", "לך לעזאזל", "שתלכו לעזאזל", "לכו כולכם לעזאזל", "לעזאזל איתכם",
    "מה לעזאזל אתם רוצים ממני", "אתם נוכלים מסריחים, לכו לעזאזל", "לכו לעזאזל עם ההודעות שלכם",
    "עופו לעזאזל", "לעזאזל עם החשבון שלכם"])
def test_directed_curse_still_abusive(text):
    assert _d(text).intent is Intent.ABUSIVE


def test_curse_next_to_everyday_use_still_tagged():
    d = _d("היה לי חודש חרא, ואתם חרא של חברה")
    assert d.intent is Intent.ABUSIVE or "abusive" in d.tags


# שארית 1070 (BACKLOG): מילת הקריאה שוברת את תבנית «איך משלמים» ⇒ «לא זיהיתי» במקום קישור.
@pytest.mark.xfail(reason="שארית 1070 (א): «איך לעזאזל משלמים פה?» ⇒ UNKNOWN, לא HOW_TO_PAY", strict=True)
def test_interjection_inside_how_to_pay():
    assert _d("איך לעזאזל משלמים פה?").intent is Intent.HOW_TO_PAY
