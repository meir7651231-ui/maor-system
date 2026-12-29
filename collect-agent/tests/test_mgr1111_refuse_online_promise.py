"""מנהל 1111 (שארית 1109 ב · 1110 ד): דחיית-אונליין + הבטחה לשלם באמצעי אחר ⇒ הבטחה, לא מחלוקת — ובלי הקישור בטיוטה.

לפני: «I won't pay online, I'll pay cash tomorrow» / «לא אשלם באינטרנט, אשלם במזומן מחר» ⇒ «🔴 חולק/ת על החוב», דחוף,
«נחזור אליכם לברר את העניין»; «לא אשלם בקישור, אעביר ביום חמישי» / «I don't trust links, I'll pay cash on Monday» ⇒
הבטחה, אבל הטיוטה הסתיימה ב-«לתשלום: <קישור>» — מה שהלקוח/ה סירב/ה לו. אחרי: אותה הבטחה כמו השאר לבדו (אותו מועד,
אותה השהיה), טיוטה בלי קישור, `refused_online`, והכרטיס עולה לבעל העסק (לא דחוף) ומצטט את כל ההודעה.
"""
from dataclasses import replace

import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

PROMISE = [
    ("I won't pay online, I'll pay cash tomorrow", "I'll pay cash tomorrow"),
    ("לא אשלם באינטרנט, אשלם במזומן מחר", "אשלם במזומן מחר"),
    ("I won't pay online, I'll bring a check on Friday", "I'll bring a check on Friday"),
    ("I won't pay online, I'll pay tomorrow", "I'll pay tomorrow"),
    ("I won't pay online. I'll pay cash next week", "I'll pay cash next week"),
    ("not paying online, will pay cash friday", "will pay cash friday"),
    # נקראו הבטחה גם קודם — אבל עם הקישור בטיוטה
    ("לא אשלם בקישור, אעביר ביום חמישי", "אעביר ביום חמישי"),
    ("אני לא משלם בקישורים אבל אשלם מחר במזומן", "אשלם מחר במזומן"),
    ("I don't trust links, I'll pay cash on Monday", "I'll pay cash on Monday"),
    ("לא לוחץ על קישורים, אשלם ביום ראשון בהעברה", "אשלם ביום ראשון בהעברה"),
]
UNCHANGED = [
    ("I won't pay online, I'll pay tomorrow but the invoice is wrong", Intent.DISPUTE),
    ("I won't pay online, I'll pay half tomorrow", Intent.DISPUTE),
    ("I won't pay online, I'll pay 500 tomorrow", Intent.DISPUTE),
    ("I won't pay online, I'll pay when I can", Intent.DISPUTE),
    ("לא אשלם באינטרנט, אשלם במזומן", Intent.DISPUTE),              # בלי מועד — שארית פתוחה
    ("I won't pay, I'll pay cash tomorrow", Intent.DISPUTE),           # סירוב כללי, לא דחיית-אונליין
    ("I won't pay online, can I pay cash tomorrow?", Intent.DISPUTE),  # שאלה — שארית פתוחה
    ("I won't pay online, I'll pay cash tomorrow, stop texting me", Intent.OPT_OUT),
    ("I won't pay online", Intent.HOW_TO_PAY),
    ("I won't pay online, I already paid in cash", Intent.PAID_CLAIM),
    ("I'll pay cash tomorrow", Intent.PROMISE),
]


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _d(text, ctx=None):
    return respond(text, ctx or _ctx())


@pytest.mark.parametrize("text,rest", PROMISE)
def test_promise_of_the_rest_without_the_link(text, rest):
    ctx = _ctx()
    assert ctx.payment_link
    d, alone = _d(text, ctx), _d(rest, ctx)
    assert alone.intent is Intent.PROMISE and alone.promise_date is not None
    assert d.intent is Intent.PROMISE and not d.secondary, (d.intent, d.secondary)
    assert d.stop is Stop.PAUSE and not d.plan
    assert (d.promise_date, d.pause_until) == (alone.promise_date, alone.pause_until)
    assert d.escalate is Escalation.NORMAL and d.auto_send is False
    assert "refused_online" in d.tags and set(d.tags) - {"refused_online"} == set(alone.tags)
    assert ctx.payment_link not in (d.reply or "") and "לתשלום" not in (d.reply or "")
    assert ctx.payment_link in (alone.reply or "")                     # בקרה: ההבטחה לבדה עדיין מקבלת קישור
    assert "התחייב/ה לשלם" in d.owner_summary and "חולק/ת" not in d.owner_summary
    assert "לא ישלם/תשלם אונליין" in d.owner_summary and "הקישור לא נשלח" in d.owner_summary
    assert text[:40] in d.owner_summary                                # הכרטיס מצטט את כל ההודעה


def test_no_link_configured_summary_does_not_claim_a_link_was_withheld():
    d = _d("I won't pay online, I'll pay cash tomorrow", replace(_ctx(), payment_link=""))
    assert d.intent is Intent.PROMISE and "refused_online" in d.tags
    assert "הקישור לא נשלח" not in d.owner_summary and "בדרך אחרת" in d.owner_summary


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent
    if intent is Intent.PROMISE:
        assert "refused_online" not in d.tags and d.escalate is Escalation.NONE
