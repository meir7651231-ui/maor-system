"""BACKLOG (משפט 21.12, `team/legal-rulings-2026-12-21.md` §8 + §22–23) — חלון זמן **חוזר** ⇒ השהיה + כרטיס, לא הסרה.

היה: «אל תשלחו לי הודעות בשבת / בלילה» ו-«do not text me at night» ⇒ הסרה לצמיתות, בעוד «Never text me on Shabbat» ⇒
השהיה. הפסיקה: שתי הדרכים חוקיות; האיחוד להשהיה **מומלץ** (גבי ממילא לא שולח בשבת ובלילה — ההגנה לא יורדת, והלקוח לא
מוסר על משהו שלא ביקש). חובה בהשהיה: בלי מועד שחרור (`pause_until=None`), בלי מענה אוטומטי, כרטיס `time_window`.
לילה/ערב: הכרטיס אומר שגבי שולח עד 20:00 ובעל העסק מחליט (§23).
נשאר הסרה: «… ובכלל / ואף פעם / יותר», בקשת הסרה נוספת, בלי חלון, «or ever».
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

CTX = build_ctx({"total": 120000, "name": "דנה כהן"})

WINDOW = ["אל תשלחו לי הודעות בשבת", "אל תשלחו לי הודעות בלילה", "do not text me at night", "Never text me on Shabbat",
          "אל תשלחו לי הודעות בשבת, אחרי זה אפשר", "אל תשלחו לי הודעות ביום שישי", "אל תשלחו לי הודעות בערב בבקשה",
          "dont text me in the evening", "אל תשלחו לי הודעות בסופ\"ש", "אל תשלחו לי תזכורות בחגים"]
NIGHT = ["אל תשלחו לי הודעות בלילה", "do not text me at night", "אל תשלחו לי הודעות בערב בבקשה",
         "dont text me in the evening"]
REMOVAL = ["אל תשלחו לי הודעות בשבת ובכלל", "אל תשלחו לי הודעות בשבת ואף פעם", "אל תשלחו לי הודעות בלילה יותר",
           "תסירו אותי, אל תשלחו לי הודעות בשבת", "אל תשלחו לי הודעות בשבת. תסירו אותי",
           "do not text me at night or ever",
           "Stop. do not text me at night", "אל תשלחו לי הודעות",
           "אל תפנו אליי בשבת או בכלל", "do not text me"]


@pytest.mark.parametrize("text", WINDOW)
def test_recurring_window_pauses_with_card_no_release_no_reply(text):
    d = respond(text, CTX)
    assert d.intent is not Intent.OPT_OUT and d.stop is Stop.PAUSE, (d.intent, d.stop)
    assert d.pause_until is None and not d.auto_send and not d.reply
    assert "time_window" in d.tags
    assert any("להחליט מתי לחדש" in a for a in d.owner_actions), d.owner_actions


@pytest.mark.parametrize("text", NIGHT)
def test_night_card_says_gabi_sends_until_20(text):
    d = respond(text, CTX)
    assert "time_window_night" in d.tags and any("20:00" in a for a in d.owner_actions), d.owner_actions


@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות בשבת", "Never text me on Shabbat"])
def test_non_night_card_has_no_20_note(text):
    assert not any("20:00" in a for a in respond(text, CTX).owner_actions)


@pytest.mark.parametrize("text", REMOVAL)
def test_forever_extra_stop_or_no_window_is_removal(text):
    d = respond(text, CTX)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT, (d.intent, d.stop)
