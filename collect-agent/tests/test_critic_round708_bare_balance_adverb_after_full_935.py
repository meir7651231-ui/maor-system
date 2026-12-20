"""מבקר 708 (AAAAAAAAAAAAAAAAAA 🟠, שארית 935): «שילמתי יתרה היום 300» ⇒ 1,200 מלא.
חוב 1,200 ₪. 935 קבע ש-«שילמתי היתרה היום 300» ו-«שילמתי היום יתרה 300» עמומים ⇒ partial + balance_ambiguous.
אבל השילוב — «יתרה» בלי ה׳ ותואר-זמן אחריה — נקרא כתשלום מלא ודאי: «שילמתי יתרה היום 300», «שילמתי יתרה אתמול 300»;
וכך גם באנגלית בלי מפריד: «I paid the remaining balance today 300», «I paid the balance today 300», «I paid balance
yesterday 300» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו», בעוד «I paid the balance today, 300» ⇒ חלקי 300.
(הגרסאות עם פסיק לפני הסכום — שארית 935 (א) שהמנהל הכריז — לא נכללו.)
בקרות: «שילמתי היתרה היום 300» / «שילמתי היום יתרה 300» ⇒ balance_ambiguous; «I paid the balance today, 300» ⇒ חלקי;
«שילמתי היום היתרה 1200» ⇒ מלא.
"""
import pytest

from app.conversation import BALANCE_AMBIGUOUS_TAG, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAA: «יתרה» בלי ה׳ + תואר אחרי / אנגלית בלי מפריד ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["שילמתי יתרה היום 300", "שילמתי יתרה אתמול 300",
                                  "I paid the remaining balance today 300", "I paid the balance today 300",
                                  "I paid balance yesterday 300"])
def test_not_silent_full(text):
    d = _d(text)
    assert BALANCE_AMBIGUOUS_TAG in d.tags or "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי היתרה היום 300", "שילמתי היום יתרה 300"])
def test_control_ambiguous(text):
    assert BALANCE_AMBIGUOUS_TAG in _d(text).tags


def test_control_en_comma_partial():
    assert "partial" in _d("I paid the balance today, 300").tags


def test_control_full_amount():
    d = _d("שילמתי היום היתרה 1200")
    assert "partial" not in d.tags and BALANCE_AMBIGUOUS_TAG not in d.tags


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAA: מקצה לקצה")
def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי יתרה היום 300")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert BALANCE_AMBIGUOUS_TAG in (out.get("tags") or []) or "1,200 ₪. התזכורות הושהו" not in pre
