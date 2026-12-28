"""גבי מנוע · מבקר 824: «אשלח» + סכום / ביט ⇒ הבטחה עם מועד; מסמך / שלילה ⇒ לא."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "want"), [
    ("אשלח לך מחר 1200", "2026-11-09"), ("אשלח לך 1200 מחר", "2026-11-09"), ("מחר אשלח 1200", "2026-11-09"),
    ("אשלח 300 בביט מחר", "2026-11-09"), ("אשלח לך בביט ביום שישי", "2026-11-13"),
    ("אשלח לך את ה-1200 ביום שישי", "2026-11-13"), ("נשלח לכם 1200 ₪ ביום שישי", "2026-11-13")])
def test_will_send_amount_or_app_is_dated_promise(text, want):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == want, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["אשלח לך מחר את המסמך", "אשלח לך את החשבונית 1200 מחר", "אשלח לך את הצילום בביט",
                                  "לא אשלח לך 1200 מחר", "אני לא אשלח לך 1200"])
def test_document_or_negation_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE


def test_negation_parity_with_transfer():
    assert _d("לא אשלח לך 1200 מחר").intent is _d("לא אעביר לך 1200 מחר").intent
