"""מבקר 684 (CCCCCCCCCCCCCCCCC 🔴): יתרה/חוב של צד שלישי אחרי טענת תשלום ⇒ נקרא כיתרה לעסק (רגרסיה של 906).
מנהל 906 (`_rem_exist_parts_906`) הפך «יש עוד יתרה» / «there's still a balance» ליתרה מוצהרת. אבל כל «יתרה»/«חוב»
נתפס, גם כשהוא שייך למקום אחר: «שילמתי, יש לי עוד יתרה בכרטיס», «שילמתי, יש עוד יתרה בחשבון הבנק», «שילמתי, יש עוד
חוב לביטוח לאומי», «שילמתי, יש לי עוד חוב למכולת», «I paid, there's still a balance in my account», «I paid, there's
still a balance on the gift card» ⇒ partial: בעל העסק «שילם/ה חלק מתוך 1,200 ₪. לבדוק ולעדכן יתרה». לפני 906
(worktree a21d991e) ⇒ 1,200 מלא. דומה ל-683 (מחסור אישי, 905) אבל מנגנון אחר.
בקרות: «שילמתי, יש עוד יתרה» / «I paid, there's still a balance» ⇒ partial (906); «שילמתי, אין עוד יתרה» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCC — יתרה של צד שלישי נקראת כיתרת החוב")
@pytest.mark.parametrize("text", ["שילמתי, יש לי עוד יתרה בכרטיס", "שילמתי, יש עוד יתרה בחשבון הבנק",
                                  "שילמתי, יש עוד חוב לביטוח לאומי", "שילמתי, יש לי עוד חוב למכולת",
                                  "I paid, there's still a balance in my account",
                                  "I paid, there's still a balance on the gift card"])
def test_third_party_balance_not_remainder(text):
    d = _d(text)
    assert "partial" not in d.tags and "חלק מתוך" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, יש עוד יתרה", "I paid, there's still a balance"])
def test_control_906_partial(text):
    assert "partial" in _d(text).tags


def test_control_no_balance():
    assert "partial" not in _d("שילמתי, אין עוד יתרה").tags


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCC — מקצה לקצה")
def test_end_to_end_bank_balance(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, יש עוד יתרה בחשבון הבנק")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_906(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, יש עוד יתרה")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
