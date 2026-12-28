"""מנהל 1085 · מבקר 891: «אם תתקשרו אליי אשלם» / «I will pay only if you call me» נרשמו כהבטחה בלי תאריך.

אותו תנאי-לעסק כמו ב-1083 («קודם תתקשרו אליי ואז אשלם»), בתבנית «אם / בתנאי ש / אחרי ש / כש» — הסוכן שאל «עד מתי»
והדרישה מהעסק לא הגיעה לבעלים. עכשיו: הבטחה מותנית עם התנאי בכרטיס; דרישת הנחה / הסרת קנס ⇒ תנאי הנחה.
הכלל רץ רק כשכל ההודעה היא הביטוי, בלי מועד, סכום או סימן שאלה.
"""
from dataclasses import replace as _r

import pytest

from app.conversation import Intent, State, Stop, respond
from evals.harness import build_ctx


def _d(text, **kw):
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    return respond(text, _r(ctx, **kw) if kw else ctx)


def _cond(d):
    return any(t.startswith("conditional") for t in d.tags)


@pytest.mark.parametrize("text,shown", [
    ("אם תתקשרו אליי אשלם", "אם תתקשרו אליי"),                       # ארבעת מקרי המבקר
    ("אשלם אחרי שתתקשרו אליי", "אחרי שתתקשרו אליי"),
    ("I will pay only if you call me", "only if you call me"),
    ("I will pay after you explain the charge", "after you explain the charge"),
    ("בתנאי שתתקשרו אליי אשלם", "בתנאי שתתקשרו אליי"),               # שאר רשימת ה-BACKLOG
    ("רק אחרי שתתקשרו אליי אשלם", "רק אחרי שתתקשרו אליי"),
    ("אשלם אחרי שתסבירו לי את החיוב", "אחרי שתסבירו לי את החיוב"),
    ("if you call me I will pay", "if you call me"),
    ("once you call me I will pay", "once you call me"),
    ("כשתתקשרו אליי אשלם", "כשתתקשרו אליי"),                          # שארית 1083 (ד)
    ("when you call me I will pay", "when you call me"),
    ("היי, אשלם רק אחרי שתתקשרו אליי.", "רק אחרי שתתקשרו אליי"),
    ("אם תתקשרו אליי, אז אשלם את החוב", "אם תתקשרו אליי"),
    ("when you call me, then I'll pay it", "when you call me"),
    ("I will pay when you get back to me", "when you get back to me"),
])
def test_if_demand_then_pay_is_conditional_promise(text, shown):
    d, ref = _d(text), _d("כשתשלחו חשבונית אשלם")
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.escalate)
    assert not d.auto_send and d.stop is Stop.PAUSE and d.promise_date is None
    assert "עד איזה תאריך" not in (d.reply or "")
    summary = d.owner_summary or ""
    assert f"«{shown}»" in summary and text in summary
    assert "העודף" not in summary                                     # הנוסח הפנימי לא דולף לכרטיס


@pytest.mark.parametrize("text", ["אם תתקשרו אליי אשלם", "I will pay only if you call me"])
def test_callback_secondary_kept(text):
    assert Intent.CALLBACK in _d(text).secondary


@pytest.mark.parametrize("text,canon", [
    ("I will pay if you remove the late fee", "first waive the late fee, then I will pay"),   # שארית 1083 (ד)
    ("אם תבטלו את הריבית אשלם", "קודם תורידו את הקנס ואז אשלם"),
    ("אשלם אם תתנו לי הנחה", "קודם תורידו את הקנס ואז אשלם"),
])
def test_fee_or_discount_demand_is_conditional_discount(text, canon):
    d, ref = _d(text), _d(canon)
    assert d.intent is Intent.PROMISE and "conditional_discount" in d.tags, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.escalate)
    summary = d.owner_summary or ""
    assert text in summary and canon not in summary


@pytest.mark.parametrize("text,tag", [
    ("קודם תתקשרו אליי ואז אשלם", "conditional_promise"),            # 1083 — ללא שינוי
    ("I will pay once you send the invoice", "conditional_promise"),
    ("אשלם אחרי שתשלחו חשבונית", "conditional_promise"),
    ("אשלם רק אם תורידו את הקנס", "conditional_discount"),
    ("אשלם בתנאי שתחזירו לי את העודף", "conditional_promise"),
])
def test_existing_readings_unchanged(text, tag):
    assert tag in _d(text).tags


@pytest.mark.parametrize("text,intent", [
    ("אם תתקשרו אליי אשלם, שילמתי כבר", Intent.PAID_CLAIM),
    ("אם תפסיקו להטריד אותי אשלם", Intent.OPT_OUT),
    ("I will pay if you stop texting me", Intent.OPT_OUT),
    ("אם תתקשרו אליי אני לא אשלם", Intent.DISPUTE),
    ("אשלם אחרי שתשלחו קישור", Intent.HOW_TO_PAY),
])
def test_other_readings_win(text, intent):
    d = _d(text)
    assert d.intent is intent and not _cond(d)


@pytest.mark.parametrize("text", [
    # «I will pay when you call me tomorrow» ⇒ test_mgr1090_time_inside_condition.py (מבקר 894: המועד בתנאי)
    "אם תתקשרו אליי אשלם חצי",                    # סכום — הכלל לא נוגע
    "if you call me will I pay?",                  # שאלה
    "אשלם אחרי שאקבל משכורת",                     # תלוי בלקוח, לא בעסק
    "I will pay after I get paid",
    "אם תרצו אשלם",                               # נימוס, לא תנאי
    "if you want I will pay",
    "if you don't mind I will pay",
    "אם לא תתקשרו אליי אשלם",                     # שלילה — לא דרישה
    "אם תתקשר אליי אשלם",                         # יחיד — לא נכלל (כמו 1083 ה)
])
def test_rule_does_not_fire(text):
    assert not _cond(_d(text))


def test_dated_promise_is_conditional_since_1086():
    # מנהל 1086 (מבקר 892): עם מועד — התנאי כבר לא נעלם; המועד בכרטיס («עד …»), לא כהתחייבות שנרשמה.
    d = _d("אם תתקשרו אליי אשלם מחר")
    assert d.intent is Intent.PROMISE and _cond(d) and d.promise_date is None and "עד " in d.owner_summary


def test_opted_out_customer_untouched():
    d = _d("אם תתקשרו אליי אשלם", state=State.OPTED_OUT)
    assert not _cond(d)
