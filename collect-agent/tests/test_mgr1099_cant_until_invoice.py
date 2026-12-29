"""מנהל 1099 (מבקר 900 · mmmmmmmmmmmmmmmmmmmmmmmm 🟠): «I can't pay until you send me the invoice» ⇒ בקשת העתק.

«לא אוכל לשלם עד שתשלחו חשבונית» כבר בקשת העתק ו-«לא אוכל לשלם עד שתתקשרו אליי» כבר בקשת שיחה. אותו תנאי בניסוח
«לא יכול / can't» יצא קושי + טיוטת 3 תשלומים — לקוח שמחכה לחשבונית קיבל הצעת פריסה. עכשיו אותה קריאה.
4 המקרים ו-2 הבקרות של המבקר כאן.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

COPY_HE, CALL_HE = "לא אוכל לשלם עד שתשלחו חשבונית", "לא אוכל לשלם עד שתתקשרו אליי"
COPY_EN, CALL_EN = "please send me the invoice", "please call me"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,ref,intent", [
    ("I can't pay until you send me the invoice", COPY_EN, Intent.COPY_REQUEST),   # מבקר 900
    ("I can't pay until you call me", CALL_EN, Intent.CALLBACK),                   # מבקר 900
    ("I can't pay without an invoice", COPY_EN, Intent.COPY_REQUEST),              # מבקר 900
    ("לא יכול לשלם עד שאקבל חשבונית", COPY_HE, Intent.COPY_REQUEST),               # מבקר 900
    ("I can't pay until I get the invoice", COPY_EN, Intent.COPY_REQUEST),
    ("I can't pay until you send me the receipt", COPY_EN, Intent.COPY_REQUEST),
    ("we cannot pay until we receive the invoice", COPY_EN, Intent.COPY_REQUEST),
    ("Hi, I can't pay until you send me an invoice please", COPY_EN, Intent.COPY_REQUEST),
    ("לא יכול לשלם עד שתשלחו חשבונית", COPY_HE, Intent.COPY_REQUEST),
    ("לא יכולה לשלם עד שתשלחו לי את החשבונית", COPY_HE, Intent.COPY_REQUEST),
    ("לא יכול לשלם בלי חשבונית", COPY_HE, Intent.COPY_REQUEST),
    ("לא אוכל לשלם בלי חשבונית", COPY_HE, Intent.COPY_REQUEST),
    ("לא אוכל לשלם עד שאקבל חשבונית", COPY_HE, Intent.COPY_REQUEST),
    ("לא יכול לשלם עד שתתקשרו אליי", CALL_HE, Intent.CALLBACK),
])
def test_cant_until_invoice_is_request(text, ref, intent):
    d, r = _d(text), _d(ref)
    assert d.intent is intent and not d.secondary and not d.plan, (d.intent, d.tags)
    assert d.escalate is not Escalation.URGENT and d.stop is Stop.NONE
    assert (d.reply, d.stop, d.pause_until, d.escalate) == (r.reply, r.stop, r.pause_until, r.escalate)
    assert text[:40] in d.owner_summary and "טיוטת הצעה" not in d.owner_summary
    assert ref not in d.owner_summary                      # הניסוח הפנימי לא דולף לכרטיס


@pytest.mark.parametrize("text", ["לא אוכל לשלם עד שתשלחו חשבונית", "I won't pay until you send the invoice"])
def test_critic_controls(text):
    assert _d(text).intent is not Intent.CANT_PAY


# לא חל: קושי אמיתי, תנאי אחר, שאלה, הודעה עם תוספת — הקריאה הקיימת נשארת
@pytest.mark.parametrize("text,intent", [
    ("לא יכול לשלם", Intent.CANT_PAY),
    ("I can't pay", Intent.CANT_PAY),
    ("לא יכול לשלם עד שאקבל משכורת", Intent.CANT_PAY),
    ("I can't pay until I get paid", Intent.CANT_PAY),
    ("לא יכול לשלם עד שתשלחו חשבונית?", Intent.CANT_PAY),
    ("לא יכול לשלם עד שתשלחו חשבונית, אין לי כסף", Intent.CANT_PAY),
    ("I can't pay until you send me the invoice, I lost my job", Intent.CANT_PAY),
    ("לא יכול לשלם עד שתשלחו חשבונית מתוקנת", Intent.CANT_PAY),
    ("I cannot pay until you send me the link", Intent.HOW_TO_PAY),
    ("I can't pay until you fix the mistake", Intent.DISPUTE),
])
def test_not_applied(text, intent):
    assert _d(text).intent is intent


def test_opted_out_unchanged():
    from dataclasses import replace

    from app.conversation import State
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.OPTED_OUT)
    assert respond("לא יכול לשלם עד שאקבל חשבונית", ctx).intent is not Intent.COPY_REQUEST
