"""מבקר 705 (XXXXXXXXXXXXXXXXX 🟠): «שילמתי את היתרה» + אמצעי-תשלום + סכום ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. 928/930/932 קבעו ש-«I paid the remaining balance: 300» ו-«… on Monday / last week: 300», «שילמתי לפני
שבוע את היתרה, 300» ⇒ חלקי 300. אבל ציון אמצעי-התשלום מחזיר את הקריאה המלאה: «I paid the remaining balance via Bit:
300», «… by transfer: 300», «… with my card: 300», «שילמתי בביט את היתרה, 300», «שילמתי בהעברה את היתרה, 300»,
«שילמתי את היתרה בביט, 300» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו» — חוב של 900 ₪ נשכח.
בקרות: «I paid the remaining balance: 300 via Bit» / «שילמתי לפני שבוע את היתרה, 300» ⇒ חלקי;
«שילמתי בביט, היתרה היא 300» ⇒ partial + «נשארו 300 ₪»; «I paid the whole balance last week: 300» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXX: אמצעי-תשלום ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["I paid the remaining balance via Bit: 300",
                                  "I paid the remaining balance by transfer: 300",
                                  "I paid the remaining balance with my card: 300", "שילמתי בביט את היתרה, 300",
                                  "שילמתי בהעברה את היתרה, 300", "שילמתי את היתרה בביט, 300"])
def test_balance_with_method_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["I paid the remaining balance: 300 via Bit", "שילמתי לפני שבוע את היתרה, 300",
                                  "שילמתי בביט, היתרה היא 300"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_whole_balance_full():
    assert "partial" not in _d("I paid the whole balance last week: 300").tags


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXX: מקצה לקצה")
def test_end_to_end_bit(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי בביט את היתרה, 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
