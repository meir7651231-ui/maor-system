"""מנהל 1068 · 🔴 (קיים מהגרסה הראשונה, נמצא בסריקת רשימת הקללות אחרי 1067): מילים יומיומיות נקראו כקללה.

הבאג: «מפגר / מפגרים», «אפסים», «גנב», «סתום» היו ברשימת הקללות כמילה שלמה. «אני מפגר בתשלום» (= מאחר),
«יש יותר מדי אפסים בסכום», «מישהו גנב לי את הכרטיס», «הביוב עדיין סתום» ⇒ «השיב/ה בגסות. לא נשלחה תשובה» (ABUSIVE)
או תג abusive. התיקון (`_AMBIG_INSULT_1068`): כל אחת נספרת כקללה רק מחוץ להקשר התמים שלה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


INNOCENT = [
    "אני מפגר בתשלומים, אשלם מחר", "אני יודע שאני מפגר בתשלום", "אנחנו מפגרים בתשלומים, סליחה",
    "אני מפגר קצת עם התשלום, סליחה", "סליחה שאני מפגר, אשלם מחר", "מפגר בתשלום כבר חודשיים, מצטער",
    "מפגרים קצת בתשלומים החודש", "מישהו גנב לי את הכרטיס, אשלם בשבוע הבא", "הפורץ גנב את הארנק שלי",
    "הכיור עדיין סתום, לא אשלם", "הביוב סתום שוב", "הניקוז סתום לגמרי", "יש יותר מדי אפסים בסכום",
    "הוספתם שני אפסים לחשבון", "חסרים אפסים בסכום שכתבתם"]


@pytest.mark.parametrize("text", INNOCENT)
def test_everyday_sense_is_not_abusive(text):
    d = _d(text)
    assert d.intent is not Intent.ABUSIVE and "abusive" not in d.tags, (d.intent, d.tags)
    assert Intent.ABUSIVE not in d.secondary and "בגסות" not in (d.owner_summary or "")


def test_promise_and_dispute_readings_survive():
    assert _d("מישהו גנב לי את הכרטיס, אשלם בשבוע הבא").intent is Intent.PROMISE
    assert _d("סליחה שאני מפגר, אשלם מחר").intent is Intent.PROMISE
    assert _d("הכיור עדיין סתום, לא אשלם").intent is Intent.DISPUTE


# לא חל — קללה כמו קודם
@pytest.mark.parametrize("text", [
    "אתם מפגרים", "מפגרים", "איזה מפגר", "שירות מפגר", "אתה גנב", "גנב", "יא גנב", "אתה גנב לי כסף", "גנבים",
    "סתום את הפה", "סתום", "אתה סתום", "יא סתום", "תסתום", "אתם אפסים", "חבורת אפסים", "אפסים!"])
def test_still_abusive(text):
    d = _d(text)
    assert d.intent is Intent.ABUSIVE or "abusive" in d.tags, (d.intent, d.tags)


# שארית 1068 (ב): שם עצם של צנרת שמופרד מ«סתום» בפסוקית — עדיין נקרא קללה.
@pytest.mark.xfail(strict=True, reason="שארית 1068 (ב): «הצינור שתיקנתם סתום» ⇒ abusive")
def test_residue_plumbing_noun_at_distance():
    assert "abusive" not in _d("הצינור שתיקנתם סתום").tags
