"""מנהל 1083 · מבקר 889: «קודם תתקשרו אליי ואז אשלם» נרשם כהבטחה בלי תאריך — הדרישה מהעסק נבלעה.

הסוכן שאל «עד מתי» במקום להעביר לבעל העסק את התנאי. עכשיו: הבטחה מותנית עם הדרישה בכרטיס; דרישה
להסרת קנס / ריבית ⇒ תנאי הנחה. הכלל רץ רק כשכל ההודעה היא הביטוי, בלי מועד, סכום או סימן שאלה.
"""
from dataclasses import replace as _r

import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx


def _d(text, **kw):
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    return respond(text, _r(ctx, **kw) if kw else ctx)


@pytest.mark.parametrize("text,demand", [
    ("קודם תתקשרו אליי ואז אשלם", "תתקשרו אליי"),
    ("קודם תסבירו לי על מה החיוב ואז אשלם", "תסבירו לי על מה החיוב"),
    ("קודם תחזירו לי את העודף ואז אשלם", "תחזירו לי את העודף"),
    ("קודם תתנצלו ואז אשלם", "תתנצלו"),
    ("קודם כל תחזרו אליי ורק אז נשלם", "תחזרו אליי"),
    ("first call me, then I will pay", "call me"),
    ("Hi, first please explain the charge and then we'll pay it.", "explain the charge"),
])
def test_demand_then_pay_is_conditional_promise(text, demand):
    d, ref = _d(text), _d("כשתשלחו חשבונית אשלם")
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.escalate)
    assert not d.auto_send and d.stop is Stop.PAUSE
    assert "עד איזה תאריך" not in (d.reply or "")
    summary = d.owner_summary or ""
    assert f"«{demand}»" in summary and text in summary
    assert "העודף" not in summary or "העודף" in text       # הנוסח הפנימי לא דולף לכרטיס


@pytest.mark.parametrize("text,canon", [
    ("first remove the late fee, then I will pay", "first waive the late fee, then I will pay"),
    ("first cancel the interest and then I'll pay", "first waive the late fee, then I will pay"),
    ("קודם תבטלו את הריבית ואז אשלם", "קודם תורידו את הקנס ואז אשלם"),
    ("קודם תסירו את הקנס ואז אשלם", "קודם תורידו את הקנס ואז אשלם"),
])
def test_fee_demand_is_conditional_discount(text, canon):
    d, ref = _d(text), _d(canon)
    assert d.intent is Intent.PROMISE and "conditional_discount" in d.tags, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.escalate)
    summary = d.owner_summary or ""
    assert text in summary and canon not in summary


@pytest.mark.parametrize("text,tag", [
    ("קודם תשלחו חשבונית ואז אשלם", "conditional_promise"),       # 1081 — ללא שינוי
    ("קודם תורידו את הקנס ואז אשלם", "conditional_discount"),
])
def test_existing_readings_unchanged(text, tag):
    assert tag in _d(text).tags


@pytest.mark.parametrize("text,intent", [
    ("קודם תתקשרו אליי ואז אשלם, שילמתי כבר", Intent.PAID_CLAIM),
    ("קודם תפסיקו להטריד אותי ואז אשלם", Intent.OPT_OUT),
    ("קודם תתקשרו אליי ואז אני לא אשלם", Intent.DISPUTE),
    ("קודם תשלחו קישור ואז אשלם", Intent.HOW_TO_PAY),
])
def test_other_readings_win(text, intent):
    d = _d(text)
    assert d.intent is intent and not any(t.startswith("conditional") for t in d.tags)


@pytest.mark.parametrize("text", [
    "קודם תתקשרו אליי ואז אשלם מחר",              # מועד מפורש ⇒ הבטחה עם מועד, כמו קודם
    "קודם תתקשרו אליי ואז אשלם חצי",              # סכום ⇒ הבטחה חלקית, כמו קודם
    "first call me, then I will pay?",             # שאלה
    "קודם אקבל משכורת ואז אשלם",                  # תלוי בלקוח, לא בעסק
    "first I get paid, then I will pay",
    "first my salary comes in, then I will pay",
    "קודם אשלם ואז תתקשרו",                        # הסדר הפוך — אין תנאי
])
def test_rule_does_not_apply(text):
    d = _d(text)
    assert not any(t.startswith("conditional") for t in d.tags) and d.escalate is not Escalation.URGENT


def test_opted_out_customer_untouched():
    d = _d("קודם תתקשרו אליי ואז אשלם", state=State.OPTED_OUT)
    assert not any(t.startswith("conditional") for t in d.tags)
