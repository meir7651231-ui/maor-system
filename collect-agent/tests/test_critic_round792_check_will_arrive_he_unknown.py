"""מבקר 792 · GGGGGGGGGGGGGGGGGGGGG 🟠: «הצ'ק יגיע בדואר מחר» ⇒ UNKNOWN — מועד-הגעה של תשלום אובד (אנגלית ⇒ PROMISE).

«the check will arrive tomorrow» ⇒ PROMISE 9.11, «the check should arrive Friday» ⇒ 13.11, «הכסף יגיע אליכם מחר» /
«ההעברה תיכנס מחר» ⇒ PROMISE 9.11 — אבל «הצ'ק יגיע בדואר מחר» / «הצ'ק יגיע אליכם ביום שישי» ⇒ «❓ לא זיהיתי», בלי
תאריך ובלי השהיה; וגם «you'll get the check Friday» / «the transfer will go through tomorrow» ⇒ UNKNOWN.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

ARRIVE = [("הצ'ק יגיע בדואר מחר", "2026-11-09"), ("הצ'ק יגיע אליכם ביום שישי", "2026-11-13"),
          ("you'll get the check Friday", "2026-11-13"), ("the transfer will go through tomorrow", "2026-11-09")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGGGGG: «הצ'ק יגיע בדואר מחר» ⇒ UNKNOWN")
@pytest.mark.parametrize(("text", "date"), ARRIVE)
def test_check_will_arrive_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "date"), [("the check will arrive tomorrow", "2026-11-09"),
                                            ("הכסף יגיע אליכם מחר", "2026-11-09"), ("ההעברה תיכנס מחר", "2026-11-09")])
def test_control_arrival_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date
