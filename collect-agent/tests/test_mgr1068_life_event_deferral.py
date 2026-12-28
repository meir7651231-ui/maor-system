"""מנהל 1068 · מבקר 875 🔴: «לא אשלם עכשיו, אשלם אחרי <אירוע-חיים>» נרשם «חולק/ת על החוב».

הבאג: 1066 קיבל אחרי «לא אשלם עכשיו / היום» רק המשך שנקרא PROMISE עם תג vague_date (משכורת / חגים). «אחרי הלידה /
הניתוח / המילואים / החתונה», «כשאמצא עבודה», «כשאצא מבית החולים» — ההמשך לבדו נקרא נכון (הבטחה בלי תאריך, או מצב
רגיש / מילואים עם השהיה), אבל אחרי «לא אשלם עכשיו» נשאר DISPUTE + עצירת תזכורות. דווקא לקוחות במצוקה סומנו כמתכחשים.
התיקון: רשימה סגורה של אירועי-חיים (`_LIFE_EVENT_875`) ⇒ מתקבלת הקריאה של ההמשך לבדו.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PLAIN = ["לא אשלם עכשיו, אשלם אחרי הלידה", "לא אשלם עכשיו, אשלם אחרי החתונה", "לא אשלם עכשיו, אשלם כשאמצא עבודה",
         "לא אשלם היום, אשלם כשאצא מבית החולים", "לא אשלם לכם עכשיו, אשלם אחרי הלידה",
         "לא אשלם כרגע, אשלם אחרי חופשת הלידה", "לא אשלם עכשיו, אשלם כשאחזור לעבוד",
         "I won't pay now, I'll pay after the surgery", "I won't pay now, I'll pay when I find a job",
         "I won't pay now, I'll pay after the birth"]


@pytest.mark.parametrize("text", PLAIN)
def test_life_event_is_undated_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is None, (d.intent, d.tags)
    assert d.stop is Stop.PAUSE and d.pause_until is not None
    assert "חולק" not in (d.owner_summary or "") and text[:20] in (d.owner_summary or "")


@pytest.mark.parametrize("text,tag", [
    ("לא אשלם עכשיו, אשלם אחרי הניתוח", "sensitive"), ("לא אשלם כרגע, אשלם אחרי השבעה", "sensitive"),
    ("לא אשלם עכשיו, אשלם אחרי המילואים", "reservist"), ("לא אשלם עכשיו, אשלם כשאשתחרר מהמילואים", "reservist")])
def test_sensitive_and_reservist_keep_standalone_reading(text, tag):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and tag in d.tags, (d.intent, d.tags)
    assert d.stop is Stop.PAUSE and "חולק" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", PLAIN[:4] + ["לא אשלם עכשיו, אשלם אחרי הניתוח", "לא אשלם עכשיו, אשלם אחרי המילואים"])
def test_same_reading_as_continuation_alone(text):
    whole, alone = _d(text), _d(text.split(", ", 1)[1])
    assert (whole.intent, whole.stop, whole.pause_until, whole.tags) == (alone.intent, alone.stop, alone.pause_until,
                                                                       alone.tags)


# לא חל — נשאר מחלוקת כמו קודם
@pytest.mark.parametrize("text", [
    "לא אשלם עכשיו, אשלם אחרי המשפט", "לא אשלם עכשיו, אשלם אחרי שאקבל את הסחורה", "לא אשלם עכשיו, אשלם אחר כך",
    "לא אשלם עכשיו, אשלם", "לא אשלם עכשיו, אשלם אחרי הלידה אם בכלל", "לא אשלם לכם, אשלם אחרי הלידה",
    "לא אשלם, אשלם אחרי הלידה", "לא אשלם עכשיו כי החשבון שגוי, אשלם אחרי הלידה",
    "לא אשלם עכשיו, אשלם אחרי הלידה, החשבון שגוי", "לא אשלם עכשיו, אשלם אחרי החתונה שלכם, גנבים",
    "לא אשלם עכשיו, אשלם אחרי שתתקנו ואחרי הלידה", "לא אשלם לך בכלל"])
def test_still_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_1066_vague_date_unchanged():
    d = _d("לא אשלם עכשיו, אשלם אחרי המשכורת")
    assert d.intent is Intent.PROMISE and "vague_date" in d.tags


# שארית 1068 (א): «הניתוח של הרכב» נקרא «מצב רגיש» גם לבדו («אשלם אחרי הניתוח של הרכב») — קריאת ההמשך, לא של 875.
@pytest.mark.xfail(strict=True, reason="שארית 1068 (א): «ניתוח» של חפץ נקרא מצב רגיש")
def test_residue_surgery_of_object_not_sensitive():
    assert "sensitive" not in _d("אשלם אחרי הניתוח של הרכב").tags
