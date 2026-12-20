"""מבקר 702 (UUUUUUUUUUUUUUUUU 🟠, שארית 928): תואר-זמן / paid off באנגלית ⇒ 1,200 מלא.
חוב 1,200 ₪. 928 קבע ש-«I paid the remaining balance: 300» ⇒ חלקי 300, ובעברית גם עם תואר-זמן («שילמתי אתמול את
היתרה, 300» ⇒ חלקי 300). אבל באנגלית תואר-זמן או הפועל «paid off» מחזירים את הקריאה המלאה: «I paid the remaining
balance today: 300», «I paid the remaining balance yesterday: 300», «I paid the balance today, 300», «I paid off the
balance: 300», «I paid off the remaining balance: 300» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו» — בעל העסק משהה תזכורות
על חוב של 900 ₪ שלא שולם.
בקרות: «I paid the remaining balance: 300» / «שילמתי אתמול את היתרה, 300» ⇒ חלקי;
מלא: «I paid off the whole balance: 300».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUU: תואר-זמן / paid off באנגלית ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["I paid the remaining balance today: 300",
                                  "I paid the remaining balance yesterday: 300",
                                  "I paid the balance today, 300", "I paid off the balance: 300",
                                  "I paid off the remaining balance: 300"])
def test_en_balance_with_adverb_or_paid_off_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["I paid the remaining balance: 300", "שילמתי אתמול את היתרה, 300",
                                  "I paid the remaining balance, 300 total"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_whole_balance_full():
    assert "partial" not in _d("I paid off the whole balance: 300").tags


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUU: מקצה לקצה")
def test_end_to_end_paid_off(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid off the balance: 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
