"""מנהל 1092 (מבקר 895 · hhhhhhhhhhhhhhhhhhhhhhhh 🟠): «לא אשלם עד שתשלחו חשבונית» ⇒ תנאי, לא «חולק/ת על החוב».

«אם תשלחו חשבונית אשלם» / «קודם תשלחו חשבונית ואז אשלם» כבר הבטחה מותנית (1081 / 1083 / 1085). אותו תנאי בשלילה —
«לא אשלם עד שתתקשרו אליי» / «I won't pay until you send the invoice» — יצא DISPUTE 🔴 + השהיה. הלקוח לא חולק על החוב;
הוא מתנה את התשלום בפעולה של העסק. עכשיו: אותה קריאה כמו «אם <דרישה> אשלם». 4 המקרים ו-2 הבקרות של המבקר כאן.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,sec", [
    ("לא אשלם עד שתתקשרו אליי", Intent.CALLBACK), ("לא אשלם עד שתשלחו חשבונית", Intent.COPY_REQUEST),
    ("I won't pay until you send the invoice", Intent.COPY_REQUEST),
    ("I will not pay until you call me", Intent.CALLBACK),
    ("אני לא משלם עד שתשלחו חשבונית", Intent.COPY_REQUEST),
    ("I'm not paying until you send the invoice", Intent.COPY_REQUEST),
    ("לא אשלם עד שתתקשרו אליי מחר", Intent.CALLBACK),
])
def test_wont_pay_until_is_conditional_promise(text, sec):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert sec in d.secondary and d.promise_date is None and d.escalate is not Escalation.URGENT
    assert "חולק/ת" not in d.owner_summary and text[:40] in d.owner_summary
    assert "i will pay»" not in d.owner_summary   # הניסוח הפנימי («if you … i will pay») לא דולף לכרטיס


def test_wont_pay_until_link_is_link_request():
    d = _d("לא אשלם עד שתשלחו לי קישור")
    assert d.intent is Intent.HOW_TO_PAY and d.escalate is not Escalation.URGENT


@pytest.mark.parametrize("text", ["קודם תשלחו חשבונית ואז אשלם", "אם תתקשרו אליי אשלם"])
def test_critic_controls(text):
    d = _d(text)
    assert "conditional_promise" in d.tags


# לא חל: הדרישה אינה בקשה מוכרת (החזר / תיקון = מחלוקת אמיתית), שאלה, שלילה כפולה, «שקל»
# («עד מחר» / «עד שאקבל משכורת» עברו ל-1094 (מבקר 896): דחייה למועד של הלקוח ⇒ הבטחה בלי תאריך)
@pytest.mark.parametrize("text", [
    "לא אשלם עד שתחזירו לי את הכסף", "לא אשלם עד שתתקנו את העבודה",
    "I won't pay until you fix it", "לא אשלם עד שתשלחו חשבונית?", "לא אשלם עד שלא תשלחו חשבונית",
    "לא אשלם שקל עד שתתקשרו אליי", "לא אשלם עד שתפסיקו להתקשר אליי", "אני לא משלם",
])
def test_stays_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_stop_calling_stays_opt_out():
    assert _d("I won't pay until you stop calling me").intent is Intent.OPT_OUT
