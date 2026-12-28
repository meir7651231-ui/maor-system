"""מנהל 1018 (מבקר 831 · UUUUUUUUUUUUUUUUUUUUUU 🟡): העדפת-זמן בניסוח «לא רוצה» / «תפסיקו» אינה הסרה לצמיתות.

היה: «אני לא רוצה לקבל הודעות בשבת» / «אני לא רוצה הודעות בלילה» / «תפסיקו לשלוח לי הודעות בשבת» / «I don't want
messages on Saturday» ⇒ OPT_OUT + PERMANENT — לקוח/ה שביקש/ה רק שקט בשבת נחסם/ה לגמרי, ובעל העסק לא ראה שזו העדפת-זמן.
עכשיו: אותו דין של «אל תשלחו לי הודעות בשבת» (798) — השהיה, כרטיס `time_window`, בלי מענה אוטומטי.
נשאר הסרה: בלי חלון, מילת-תמידיות («ובכלל», «or ever», «anymore»), «יותר» בפתח, בקשת הסרה נוספת, חלון חד-פעמי באנגלית.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

WINDOW = [
    "אני לא רוצה לקבל הודעות בשבת", "לא רוצה לקבל הודעות בשבת", "אני לא רוצה הודעות בלילה",
    "אנחנו לא רוצים לקבל תזכורות בסופ\"ש", "אני לא מעוניינת בהודעות בשבת", "לא מעוניין בהודעות בערב",
    "אני לא רוצה שתשלחו לי הודעות בשבת", "לא רוצה שתכתבו לי בלילה", "אני לא רוצה לקבל הודעות ביום שישי",
    "תפסיקו לשלוח לי הודעות בשבת", "תפסיקו להציק לי בלילה", "די להציק לי בשבת", "נא להפסיק לשלוח הודעות בחגים",
    "אני לא רוצה לקבל הודעות בשבת בבקשה",
    "לא רוצה לקבל הודעות אחרי 10 בלילה", "לא רוצה הודעות אחרי 22:00", "אני לא רוצה לקבל הודעות לפני 8 בבוקר",
    "I don't want messages on Saturday", "I don't want to get texts at night", "i dont want messages on saturdays",
    "I do not want to receive any more texts on weekends", "We don't want reminders on Shabbat",
    "stop sending me messages on Saturday", "please stop sending texts at night",
]
NIGHT = ["אני לא רוצה הודעות בלילה", "תפסיקו להציק לי בלילה", "לא רוצה לקבל הודעות אחרי 10 בלילה",
         "I don't want to get texts at night", "please stop sending texts at night"]
STILL_OPT_OUT = [
    "אני לא רוצה לקבל הודעות", "אני לא רוצה לקבל יותר הודעות", "תפסיקו לשלוח לי הודעות",
    "אני לא רוצה לקבל הודעות בשבת ובכלל", "לא רוצה יותר הודעות בשבת", "אני לא רוצה לקבל הודעות בשבת, תסירו אותי",
    "אני לא רוצה הודעות בלילה ואף פעם", "I don't want messages", "I don't want messages on Saturday or ever",
    "I don't want messages on Saturday anymore", "I don't want messages until Sunday",
    "stop sending reminders until Friday", "I don't want messages on Saturday. Unsubscribe me.",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", WINDOW)
def test_time_preference_is_pause_with_card_not_permanent_opt_out(text):
    d = _d(text)
    assert d.intent is not Intent.OPT_OUT, (d.intent, d.tags)
    assert d.stop is Stop.PAUSE, d.stop          # לא ממשיכים לשלוח — וגם לא חוסמים לצמיתות
    assert "time_window" in d.tags, d.tags
    assert d.reply is None and d.auto_send is False   # שום מענה לא יוצא לבד
    assert d.pause_until is None                 # אדם מחליט מתי לחדש
    assert any("לא לפנות בזמן מסוים" in a for a in d.owner_actions), d.owner_actions


@pytest.mark.parametrize("text", NIGHT)
def test_night_preference_gets_night_tag(text):
    assert "time_window_night" in _d(text).tags


@pytest.mark.parametrize("text", STILL_OPT_OUT)
def test_real_opt_out_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT, (d.intent, d.stop, d.tags)
    assert "time_window" not in d.tags


@pytest.mark.parametrize("text", ["אני לא רוצה לשלם בשבת", "לא רוצה לדבר בלילה", "I don't want to pay at night"])
def test_not_about_messages_no_window(text):
    assert "time_window" not in _d(text).tags


def test_window_with_promise_keeps_promise_and_pauses():
    d = _d("אני לא רוצה לקבל הודעות בשבת, אשלם ביום ראשון")
    assert d.intent is Intent.PROMISE and d.stop is Stop.PAUSE and "time_window" in d.tags


def test_existing_el_tishlechu_hour_form_unchanged():
    # «אל תשלחו… אחרי 10 בלילה» — הפתח הוותיק לא קיבל את חלון-השעה (שארית 1018). נסגר ע״י גבי מנוע 27.12 (הכרעת
    # ראש-הצוות «בשמונה בערב» = חלון): גם שעה בספרות בפתח «אל תשלחו» ⇒ time_window, עדיין השהיה ולא הסרה.
    d = _d("אל תשלחו לי הודעות אחרי 10 בלילה")
    assert d.stop is Stop.PAUSE and "time_window" in d.tags and d.intent is not Intent.OPT_OUT
