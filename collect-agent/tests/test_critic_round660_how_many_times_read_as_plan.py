"""מבקר 660 (EEEEEEEEEEEEEEEE 🟠): «כמה פעמים…» נקרא כבקשת פריסה («בכמה פעמים לשלם») בכל הקשר.
חוב 1,200 ₪. «כמה פעמים אני צריך לבקש קבלה?», «כמה פעמים אני צריך לבקש שתתקנו את החשבונית?», «כמה פעמים שלחתם לי
את זה?», «כמה פעמים כבר שילמתי לכם?» ⇒ PLAN_REQUEST, והלקוח המתוסכל מקבל אוטומטית «דנה, בשמחה. הצעה לפריסת 1,200 ₪
בלי תוספת: 3 תשלומים…» — בקשת קבלה / תיקון חשבונית / תלונה על הצפה / טענת תשלום נעלמות. (875 תיקן רק «כמה פעמים
לבקש שתפסיקו».)
בקרות: «בכמה פעמים אפשר לשלם?» / «כמה תשלומים?» / «כמה פעמים אפשר לחלק?» ⇒ PLAN_REQUEST (בקשה אמיתית).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEE: «כמה פעמים…» (לא על תשלום) ⇒ PLAN_REQUEST")
@pytest.mark.parametrize("text", ["כמה פעמים אני צריך לבקש קבלה?", "כמה פעמים אני צריך לבקש שתתקנו את החשבונית?",
                                  "כמה פעמים שלחתם לי את זה?", "כמה פעמים כבר שילמתי לכם?"])
def test_how_many_times_not_plan(text):
    assert _d(text).intent != Intent.PLAN_REQUEST


@pytest.mark.parametrize("text", ["בכמה פעמים אפשר לשלם?", "כמה תשלומים?", "כמה פעמים אפשר לחלק?"])
def test_control_real_plan(text):
    assert _d(text).intent == Intent.PLAN_REQUEST


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEE: מקצה לקצה — «הצעה לפריסת» על בקשת קבלה")
def test_end_to_end_receipt(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "כמה פעמים אני צריך לבקש קבלה?")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "הצעה לפריסת" not in (row["body"] or "")


def test_control_end_to_end_plan(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "בכמה פעמים אפשר לשלם?")
    assert "הצעה לפריסת" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
