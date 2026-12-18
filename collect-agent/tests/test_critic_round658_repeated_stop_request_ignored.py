"""מבקר 658 (CCCCCCCCCCCCCCCC 🔴): בקשת הפסקה חוזרת (בזמן עבר / בתסכול) לא נקלטת — ואחת מקבלת הצעת פריסה.
חוב 1,200 ₪. «כבר ביקשתי שתפסיקו», «אמרתי לכם להפסיק», «ביקשתי שתפסיקו», «מאות פעמים ביקשתי שתפסיקו» ⇒ UNKNOWN,
Stop.NONE — התזכורות ממשיכות ללקוח שאומר שכבר ביקש פעם אחת לפחות. «כמה פעמים אני צריך לבקש שתפסיקו?» ⇒ PLAN_REQUEST
(Stop.PAUSE) והלקוח מקבל «דנה, בשמחה. הצעה לפריסת 1,200 ₪… 3 תשלומים» — מענה אוטומטי שמתעלם מבקשת הסרה מפורשת.
מנגד «ביקשתי שתפסיקו לשלוח לי» / «ביקשתי להסיר אותי» / «תפסיקו» ⇒ OPT_OUT (תקין).
בקרות: שלושת הניסוחים האלה ⇒ OPT_OUT; «כמה תשלומים אפשר?» ⇒ PLAN_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCC: בקשת הפסקה חוזרת ⇒ לא OPT_OUT")
@pytest.mark.parametrize("text", ["כבר ביקשתי שתפסיקו", "אמרתי לכם להפסיק", "ביקשתי שתפסיקו",
                                  "מאות פעמים ביקשתי שתפסיקו", "כמה פעמים אני צריך לבקש שתפסיקו?"])
def test_repeated_stop_is_opt_out(text):
    assert _d(text).intent == Intent.OPT_OUT


@pytest.mark.parametrize("text", ["ביקשתי שתפסיקו לשלוח לי", "ביקשתי להסיר אותי", "תפסיקו"])
def test_control_opt_out(text):
    assert _d(text).intent == Intent.OPT_OUT


def test_control_plan_request():
    assert _d("כמה תשלומים אפשר?").intent == Intent.PLAN_REQUEST


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCC: מקצה לקצה — הצעת פריסה על «כמה פעמים לבקש שתפסיקו?»")
def test_end_to_end_frustrated_stop(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "כמה פעמים אני צריך לבקש שתפסיקו?")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "הצעה לפריסת" not in (row["body"] or "")


def test_control_end_to_end_plan(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "כמה תשלומים אפשר?")
    assert "הצעה לפריסת" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
