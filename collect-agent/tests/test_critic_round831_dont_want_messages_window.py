"""מבקר 831 · UUUUUUUUUUUUUUUUUUUUUU 🟡: «אני לא רוצה לקבל הודעות בשבת» ⇒ OPT_OUT קבוע, וחלון-הזמן אובד.

«אני לא רוצה לקבל הודעות בשבת» / «אני לא רוצה הודעות בלילה» / «לא רוצה לקבל הודעות אחרי 10 בלילה» / «I don't want
messages on Saturday» / «תפסיקו לשלוח לי הודעות בשבת» ⇒ OPT_OUT PERMANENT בלי time_window — הלקוח/ה ביקש/ה רק לא בשבת /
בלילה, ונחסם/ה לגמרי (ובעלים לא רואה שזו הייתה העדפת-זמן). המקבילות «אל תשלחו לי הודעות בשבת» / «אל תכתבו לי בשבת» /
«stop texting me on Saturdays» ⇒ time_window (תקין). קיים מזמן (HEAD~60). הבדיקה דורשת רק שחלון-הזמן יישמר בתגיות
(הכרעת opt-out מלא או השהיה — של המנוע).
בקרות: «אל תשלחו לי הודעות בשבת» ⇒ time_window; «אני לא רוצה לקבל הודעות» ⇒ OPT_OUT.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אני לא רוצה לקבל הודעות בשבת", "אני לא רוצה הודעות בלילה", "I don't want messages on Saturday",
         "תפסיקו לשלוח לי הודעות בשבת"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUUUUUU: «אני לא רוצה לקבל הודעות בשבת» ⇒ חלון אבד")
@pytest.mark.parametrize("text", CASES)
def test_time_window_kept(text):
    d = _d(text)
    assert "time_window" in d.tags, (d.intent, d.tags)


def test_control_window():
    assert "time_window" in _d("אל תשלחו לי הודעות בשבת").tags


def test_control_plain_opt_out():
    assert _d("אני לא רוצה לקבל הודעות").intent is Intent.OPT_OUT
