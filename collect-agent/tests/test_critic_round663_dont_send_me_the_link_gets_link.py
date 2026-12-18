"""מבקר 663 (HHHHHHHHHHHHHHHH 🟠): «don't send me the link again» ⇒ שולחים את הקישור.
מנהל 880 נעל את «don't send the link again» / «please don't resend the link» (⇒ לא שולחים קישור, כרטיס לבעל העסק),
אבל ברגע שיש «me» אחרי הפועל: «don't send me the link again», «do not send me the link again», «don't send me the
payment link» ⇒ HOW_TO_PAY ותשובה «אפשר לשלם (1,200 ₪) בקישור המאובטח: https://…» — הלקוח ביקש במפורש לא לשלוח
את הקישור וקיבל אותו. (קדם ל-880 באותו מסלול, אבל 880 הכריז על שלילה מכוסה.)
בקרות: «send me the link again» / «I lost the link» ⇒ קישור; «don't send the link again» ⇒ בלי קישור.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHH: «don't send me the link» ⇒ נשלח קישור")
@pytest.mark.parametrize("text", ["don't send me the link again", "do not send me the link again",
                                  "don't send me the payment link"])
def test_negated_send_me_link_does_not_get_link(text):
    d = _d(text)
    assert d.intent.value != "how_to_pay", d.intent
    assert "https://" not in (d.reply or "")


@pytest.mark.parametrize("text", ["send me the link again", "I lost the link"])
def test_control_link_request(text):
    assert "https://" in (_d(text).reply or "")


def test_control_negated_without_me():
    d = _d("don't send the link again")
    assert d.intent.value != "how_to_pay"
    assert "https://" not in (d.reply or "")


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHH: טיוטה עם קישור ללקוח שביקש לא לשלוח")
def test_end_to_end_dont_send_me_the_link(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "don't send me the link again")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "https://" not in row["body"]


def test_control_end_to_end_send_me_the_link(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "send me the link again")
    assert "https://" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
