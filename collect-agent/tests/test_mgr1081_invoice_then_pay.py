"""מנהל 1081 · מבקר 887: «קודם תשלחו חשבונית ואז אשלם» נרשם כהבטחה בלי תאריך — החשבונית נבלעה.

הסוכן שאל «עד מתי» במקום להעביר לבעל העסק את התנאי. עכשיו נקרא כמו «כשתשלחו חשבונית אשלם»
(הבטחה מותנית). הכלל רץ רק כשכל ההודעה היא הביטוי, בלי מועד, סכום או סימן שאלה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

HE, EN = "כשתשלחו חשבונית אשלם", "when you send the invoice I will pay"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,canon", [
    ("קודם תשלחו חשבונית ואז אשלם", HE),
    ("תשלחו לי פירוט ואז אשלם", HE),
    ("אחרי שאקבל חשבונית אשלם", HE),
    ("רק אחרי שתשלחו לי את החשבונית אני אשלם", HE),
    ("שלום, תשלחו קודם את החשבונית ורק אז נשלם.", HE),
    ("send me the invoice and then I will pay", EN),
    ("first send the invoice, then I will pay", EN),
    ("Once I get the invoice I'll pay it", EN),
    ("hi, please email me the bill first and then we'll pay.", EN),
])
def test_invoice_then_pay_is_conditional_promise(text, canon):
    d, ref = _d(text), _d(canon)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.tags, d.secondary, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.tags, ref.secondary, ref.escalate)
    assert not d.auto_send and d.stop is Stop.PAUSE
    assert "עד איזה תאריך" not in (d.reply or "")
    summary = d.owner_summary or ""
    assert text in summary and canon not in summary and canon.lower() not in summary


@pytest.mark.parametrize("text,intent", [
    ("קודם תשלחו חשבונית ואז אשלם, שילמתי כבר", Intent.PAID_CLAIM),
    ("תשלחו חשבונית ואז אשלם, תפסיקו לשלוח הודעות", Intent.OPT_OUT),
    ("קודם תשלחו חשבונית ואז אני לא אשלם", Intent.DISPUTE),
])
def test_other_readings_win(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("text", [
    "תשלחו חשבונית ואז אשלם חצי",                      # סכום ⇒ הבטחה חלקית, כמו קודם
    "אחרי שאקבל משכורת אשלם",                          # לא מסמך
    "send me the invoice and then I will pay?",        # שאלה
])
def test_rule_does_not_apply(text):
    d = _d(text)
    assert "conditional_promise" not in d.tags and d.escalate is not Escalation.URGENT


def test_opted_out_customer_untouched():
    from dataclasses import replace as _r

    from app.conversation import State
    ctx = _r(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.OPTED_OUT)
    assert "conditional_promise" not in respond("קודם תשלחו חשבונית ואז אשלם", ctx).tags


@pytest.mark.parametrize("text", ["קודם תשלחו חשבונית ואז אשלם ביום שישי",
                                  "send me the invoice and then I will pay on Friday"])
def test_dated_is_conditional_since_1086(text):
    # מנהל 1086 (מבקר 892): עם מועד — התנאי (החשבונית) כבר לא נעלם; המועד בכרטיס, לא כהתחייבות שנרשמה.
    d = _d(text)
    assert "conditional_promise" in d.tags and d.promise_date is None and "עד 13/11/2026" in d.owner_summary
