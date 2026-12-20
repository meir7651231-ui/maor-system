"""מבקר 706 (YYYYYYYYYYYYYYYYY 🟠, שארית 932): ביטויי-זמן מעורפלים ⇒ «שילמתי את היתרה: 300» נרשם 1,200 מלא.
חוב 1,200 ₪. 932/933 קבעו ש-«I paid the remaining balance earlier / recently / this afternoon: 300», «שילמתי בבוקר /
לפני כמה ימים / כבר את היתרה, 300», «שילמתי בביט את היתרה, 300» ⇒ חלקי 300. אבל «I paid the remaining balance a while
ago: 300», «… in the morning: 300», «… the other day: 300», «שילמתי קודם את היתרה, 300», «שילמתי מזמן את היתרה, 300» ⇒
«ששילם/ה 1,200 ₪. התזכורות הושהו» — חוב של 900 ₪ נשכח.
בקרות: «I paid the remaining balance earlier: 300» / «שילמתי בבוקר את היתרה, 300» ⇒ חלקי;
«שילמתי בביט את כל היתרה, 300» / «שילמתי בביט את היתרה, 1200» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYY: ביטוי-זמן מעורפל ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["I paid the remaining balance a while ago: 300",
                                  "I paid the remaining balance in the morning: 300",
                                  "I paid the remaining balance the other day: 300", "שילמתי קודם את היתרה, 300",
                                  "שילמתי מזמן את היתרה, 300"])
def test_balance_with_vague_time_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["I paid the remaining balance earlier: 300", "שילמתי בבוקר את היתרה, 300",
                                  "שילמתי לפני כמה ימים את היתרה, 300"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי בביט את כל היתרה, 300", "שילמתי בביט את היתרה, 1200"])
def test_control_full(text):
    assert "partial" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYY: מקצה לקצה")
def test_end_to_end_kodem(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי קודם את היתרה, 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
