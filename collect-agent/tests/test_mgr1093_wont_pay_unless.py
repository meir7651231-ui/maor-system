"""מנהל 1093 (שארית 1092 א + ב): «אם לא תתקשרו אליי לא אשלם» / «לא אשלם בלי חשבונית» ⇒ תנאי, לא «חולק/ת על החוב».

1092 סגר את «לא אשלם עד ש<דרישה>». נשארו שתי צורות של אותו תנאי שיצאו DISPUTE 🔴 + השהיה (או «לא זיהיתי»):
שלילה כפולה («אם לא … לא אשלם», «I won't pay if you don't …») ובלי פועל-דרישה («לא אשלם בלי / לפני שאקבל חשבונית»,
«I won't pay without an invoice»). עכשיו: אותה קריאה כמו «אם <דרישה> אשלם» (1085).
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,sec", [
    # (א) שלילה כפולה
    ("אם לא תתקשרו אליי לא אשלם", Intent.CALLBACK), ("אם לא תתקשרו אליי, לא אשלם", Intent.CALLBACK),
    ("אם לא תשלחו חשבונית לא אשלם", Intent.COPY_REQUEST),
    ("לא אשלם אם לא תשלחו חשבונית", Intent.COPY_REQUEST),
    ("אם לא תתקשרו אליי מחר לא אשלם", Intent.CALLBACK),
    ("if you don't send the invoice I won't pay", Intent.COPY_REQUEST),
    ("if you don't call me I will not pay", Intent.CALLBACK),
    ("I won't pay if you don't send the invoice", Intent.COPY_REQUEST),
    # (ב) בלי פועל-דרישה / «לפני ש»
    ("לא אשלם בלי חשבונית", Intent.COPY_REQUEST), ("אני לא משלם בלי חשבונית", Intent.COPY_REQUEST),
    ("לא נשלם בלי חשבונית מס", Intent.COPY_REQUEST), ("לא אשלם לפני שאקבל חשבונית", Intent.COPY_REQUEST),
    ("לא אשלם עד שאקבל את החשבונית", Intent.COPY_REQUEST), ("לא אשלם לפני שתשלחו חשבונית", Intent.COPY_REQUEST),
    ("I won't pay without an invoice", Intent.COPY_REQUEST),
    ("I'm not paying without an invoice", Intent.COPY_REQUEST),
    ("I won't pay until I get an invoice", Intent.COPY_REQUEST),
    ("I won't pay before I get the invoice", Intent.COPY_REQUEST),
    ("I won't pay before you send the invoice", Intent.COPY_REQUEST),
    ("we will not pay until we receive the invoice", Intent.COPY_REQUEST),
])
def test_wont_pay_unless_is_conditional_promise(text, sec):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert sec in d.secondary and d.promise_date is None and d.escalate is not Escalation.URGENT
    assert not d.plan and "חולק/ת" not in d.owner_summary and text[:40] in d.owner_summary
    # הניסוח הפנימי לא דולף לכרטיס
    assert "i will pay»" not in d.owner_summary.lower() and "אם תשלחו חשבונית אשלם" not in d.owner_summary


@pytest.mark.parametrize("text", ["אם לא תשלחו לי קישור לא אשלם", "if you don't send me the link I won't pay"])
def test_wont_pay_unless_link_is_link_request(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and d.escalate is not Escalation.URGENT


# לא חל: הדרישה אינה בקשה מוכרת (החזר / תיקון / הנחה / קנס / קבלה / חשבונית מתוקנת), שאלה, «שקל», שתי בקשות
@pytest.mark.parametrize("text", [
    "אם לא תחזירו לי את הכסף לא אשלם", "אם לא תתקנו את העבודה לא אשלם", "אם לא תורידו את הקנס לא אשלם",
    "אם לא תפסיקו להתקשר אליי לא אשלם", "if you don't fix it I won't pay", "לא אשלם בלי הנחה", "לא אשלם בלי קבלה",
    "לא אשלם בלי חשבונית מתוקנת", "לא אשלם בלי חשבונית?", "אם לא תשלחו חשבונית לא אשלם שקל",
    "לא אשלם בלי חשבונית ואל תתקשרו אליי", "לא אשלם", "אני לא משלם",
])
def test_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and "conditional_promise" not in d.tags


# בקרות: הקריאות הקיימות לא זזו
@pytest.mark.parametrize("text", [
    "אם תשלחו חשבונית אשלם", "לא אשלם עד שתשלחו חשבונית", "I won't pay unless you send the invoice",
    "if you send the invoice I will pay",
])
def test_controls_still_conditional(text):
    assert "conditional_promise" in _d(text).tags


def test_opted_out_customer_untouched():
    from dataclasses import replace

    from app.conversation import State
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.OPTED_OUT)
    assert "conditional_promise" not in respond("לא אשלם בלי חשבונית", ctx).tags


# קריאה שכבר יצאה בקשת העתק (נעול ב-877: החשבונית נשלחת שוב) לא נדרסת
@pytest.mark.parametrize("text", ["אם לא תשלחו לי חשבונית אני לא משלם", "אם לא תשלחו לי חשבונית אז אני לא משלם"])
def test_existing_copy_request_reading_kept(text):
    d = _d(text)
    assert d.intent is Intent.COPY_REQUEST and "נשלח לכם שוב" in (d.reply or "")
