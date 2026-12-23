"""מבקר 787 · BBBBBBBBBBBBBBBBBBBBB 🟠: «we agreed I'd pay next week» ⇒ UNKNOWN — הבטחה מוסכמת אובדת, תזכורות ממשיכות.

27227cde (מנהל 966) סגר את הצד העברי («סיכמנו שאשלם ביום שישי» ⇒ PROMISE), אבל באנגלית רק «Friday» עובר:
«we agreed I'd pay next week» / «we agreed I would pay tomorrow» / «we agreed I'd pay at the end of the month» /
«we said I'd pay next week» ⇒ «❓ הודעה שלא זיהיתי», Stop.NONE, בלי promise_date — ההבטחה לא נרשמת.
בקרות: «we agreed I'd pay Friday» ⇒ 13.11, «we agreed that I'll pay next week» ⇒ 19.11,
«I'll pay at the end of the month» ⇒ 22.11.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

AGREED = [("we agreed I'd pay next week", "2026-11-19"), ("we agreed I would pay tomorrow", "2026-11-09"),
          ("we agreed I'd pay at the end of the month", "2026-11-22"), ("we said I'd pay next week", "2026-11-19")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBBBBB: «we agreed I'd pay next week» ⇒ UNKNOWN")
@pytest.mark.parametrize(("text", "date"), AGREED)
def test_we_agreed_id_pay_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "date"), [("we agreed I'd pay Friday", "2026-11-13"),
                                            ("we agreed that I'll pay next week", "2026-11-19"),
                                            ("I'll pay at the end of the month", "2026-11-22")])
def test_control_promise_with_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date
