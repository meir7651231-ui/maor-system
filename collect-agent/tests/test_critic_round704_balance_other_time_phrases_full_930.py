"""מבקר 704 (WWWWWWWWWWWWWWWWW 🟠, שארית 930): ביטויי-זמן מחוץ לרשימה ⇒ «שילמתי את היתרה: 300» נרשם 1,200 מלא.
חוב 1,200 ₪. 930 קבע ש-«I paid the remaining balance today / yesterday / last night / tonight: 300» ו-«I paid off the
balance just now, 300» ⇒ חלקי 300. אבל ביטויי-זמן אחרים מחזירים את הקריאה המלאה: «I paid the remaining balance on
Monday: 300», «… an hour ago: 300», «… last week: 300», «I paid off the balance 2 days ago: 300», «I paid the balance
this week, 300», «שילמתי לפני יומיים את היתרה, 300» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו» — חוב של 900 ₪ נשכח.
בקרות: «… last night / tonight: 300», «שילמתי ביום ראשון את היתרה, 300» ⇒ חלקי;
מלא: «I paid off the whole balance: 300».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWW: ביטוי-זמן מחוץ לרשימה ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["I paid the remaining balance on Monday: 300",
                                  "I paid the remaining balance an hour ago: 300",
                                  "I paid the remaining balance last week: 300",
                                  "I paid off the balance 2 days ago: 300", "I paid the balance this week, 300",
                                  "שילמתי לפני יומיים את היתרה, 300"])
def test_balance_with_other_time_phrase_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["I paid the remaining balance last night: 300",
                                  "I paid the remaining balance tonight: 300", "שילמתי ביום ראשון את היתרה, 300"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_whole_balance_full():
    assert "partial" not in _d("I paid off the whole balance: 300").tags


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWW: מקצה לקצה")
def test_end_to_end_on_monday(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid the remaining balance on Monday: 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
