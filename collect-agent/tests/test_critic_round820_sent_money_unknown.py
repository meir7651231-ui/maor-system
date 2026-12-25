"""מבקר 820 · IIIIIIIIIIIIIIIIIIIIII 🟠: «שלחתי לך 1200 / את הכסף / בביט» ⇒ UNKNOWN.

«שלחתי לך 1200 אתמול» / «שלחתי לך את הכסף אתמול» / «שלחתי 1200 בביט» / «שלחתי לך 300 בביט» — וגם באנגלית בלי נושא
«sent you 1200 this morning» / «sent the money this morning», ובדולר «I sent $1,200 yesterday» ⇒ UNKNOWN. «שילמתי» /
«העברתי» / «I sent 1200 yesterday» ⇒ PAID_CLAIM (תקין) — הפועל «שלחתי» לבדו לא מזוהה כתשלום.
בקרות: «העברתי לך 1200 ש"ח אתמול» / «I sent 1200 yesterday» ⇒ PAID_CLAIM; «שלחתי לך הודעה אתמול» לא PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

SENT = ["שלחתי לך 1200 אתמול", "שלחתי לך את הכסף אתמול", "שלחתי 1200 בביט", "sent you 1200 this morning"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIIIIIII: «שלחתי לך 1200 אתמול» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", SENT)
def test_sent_money_is_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["העברתי לך 1200 ש\"ח אתמול", "I sent 1200 yesterday"])
def test_control_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


def test_control_sent_message_not_paid():
    assert _d("שלחתי לך הודעה אתמול").intent is not Intent.PAID_CLAIM
