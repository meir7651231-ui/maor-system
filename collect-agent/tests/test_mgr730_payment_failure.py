"""מנהל 730 (מבקר 478 · NNNNNNNNN) — ניסיון תשלום שנכשל מזוהה כתקלת-תשלום.

לפני: «הכרטיס נדחה» / «ניסיתי לשלם וזה נכשל» ⇒ unknown (בלי מענה); «אתר התשלום לא עובד» ⇒ dispute («🔴 חולק/ת על החוב»);
«התשלום נכשל» ⇒ how_to_pay עם שליחה אוטומטית של אותו קישור, בלי שבעל העסק יודע.
אחרי: how_to_pay + תג payment_failed + כרטיס 💳 לבעל העסק; הטיוטה מחכה לאישור; התזכורות לא נעצרות.
"""

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import (
    PAYMENT_FAILED_TAG,
    Context,
    Escalation,
    Intent,
    OpenInvoice,
    OwnerPolicy,
    State,
    Stop,
    respond,
)


def _ctx(**kw) -> Context:
    base = Context(
        today=date(2026, 12, 9),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )
    return replace(base, **kw)


FAILED = [
    "הכרטיס נדחה",
    "הכרטיס שלי נדחה",
    "כרטיס האשראי סורב",
    "האשראי לא עובר",
    "הויזה לא עובר",
    "ניסיתי לשלם וזה נכשל",
    "ניסיתי לשלם ולא הצליח",
    "ניסיתי לשלם אבל זה לא עובד",
    "מנסה לשלם ולא מצליחה",
    "מופיעה שגיאה בתשלום",
    "יש לי שגיאה בדף התשלום",
    "קיבלתי הודעת שגיאה כשניסיתי לשלם",
    "אתר התשלום לא עובד",
    "דף התשלום לא נטען",
    "עמוד התשלום קורס",
    "לא מצליח לשלם בקישור",
    "אני מתקשה לשלם בקישור",
    "לא נותן לי לשלם",
    "לא מצליחה להכניס את פרטי הכרטיס",
    "my card was declined",
    "payment failed",
    "I tried to pay but got an error",
    "the payment page is not working",
    "I can't pay with the link",
]


@pytest.mark.parametrize("text", FAILED)
def test_failed_payment_is_a_card_for_the_owner(text):
    d = respond(text, _ctx())
    assert d.intent is Intent.HOW_TO_PAY
    assert PAYMENT_FAILED_TAG in d.tags
    assert d.escalate is Escalation.NORMAL
    assert d.auto_send is False            # קישור שכבר נכשל לא נשלח שוב לבד
    assert d.stop is Stop.NONE             # כרטיס שנדחה אינו סיבה לעצור גבייה
    assert d.owner_summary.startswith("💳")
    assert "לבדוק שקישור התשלום עובד" in d.owner_actions


@pytest.mark.parametrize("text", ["ניסיתי לשלם וזה נכשל", "אתר התשלום לא עובד", "הכרטיס נדחה"])
def test_hebrew_draft_carries_the_link(text):
    d = respond(text, _ctx())
    assert d.reply and "https://pay.example/x" in d.reply
    assert "טיוטת מענה מחכה לאישור" in d.owner_summary


def test_no_link_configured_still_a_payment_failure_card():
    d = respond("הכרטיס נדחה", _ctx(payment_link=None))
    assert d.intent is Intent.HOW_TO_PAY and PAYMENT_FAILED_TAG in d.tags
    assert d.reply is None or "https://" not in d.reply


@pytest.mark.parametrize("text", ["התשלום נכשל", "התשלום לא עבר", "הטרנזקציה נכשלה", "הלינק לא נפתח"])
def test_known_failure_phrasings_get_the_same_card(text):
    d = respond(text, _ctx())
    assert d.intent is Intent.HOW_TO_PAY
    assert PAYMENT_FAILED_TAG in d.tags and d.auto_send is False and d.escalate is not Escalation.NONE


@pytest.mark.parametrize("text", ["איך משלמים?", "אפשר קישור לתשלום?", "אפשר לשלם בביט?", "כמה אני חייבת?"])
def test_plain_how_to_pay_unchanged(text):
    d = respond(text, _ctx())
    assert d.intent is Intent.HOW_TO_PAY
    assert PAYMENT_FAILED_TAG not in d.tags and d.auto_send is True and d.escalate is Escalation.NONE


@pytest.mark.parametrize(
    "text, intent",
    [
        ("הכרטיס נדחה, אני לא משלמת על זה", Intent.DISPUTE),      # סירוב לשלם ⇒ נשאר מחלוקת
        ("אתר התשלום לא עובד וגם הסכום לא נכון", Intent.DISPUTE),   # טענה על הסכום ⇒ נשאר מחלוקת
        ("השירות לא עובד", Intent.DISPUTE),
        ("המזגן לא עובד ואני לא משלם", Intent.DISPUTE),
        ("שילמתי אבל הכרטיס נדחה", Intent.PAID_CLAIM),            # טענת תשלום נשמרת (חשש לחיוב כפול)
        ("אני מתקשה לשלם", Intent.CANT_PAY),                      # קושי כלכלי (729) ⇒ ללא שינוי
        ("קשה לי לשלם החודש", Intent.CANT_PAY),
    ],
)
def test_not_taken_over(text, intent):
    d = respond(text, _ctx())
    assert d.intent is intent
    assert PAYMENT_FAILED_TAG not in d.tags


@pytest.mark.parametrize(
    "text",
    [
        "נדחה את התשלום לשבוע הבא",      # «נדחה» = נדחה למועד אחר
        "הפגישה נדחתה",
        "לא מצליחה לשלם",                 # בלי «בקישור» — לא ברור אם כסף או תקלה
        "לא מצליח לשלם החודש",
        "אני מנסה לשלם אבל לא מצליחה לגמור את החודש",
        "הילד שבר את הכרטיס",
    ],
)
def test_no_false_positive(text):
    assert PAYMENT_FAILED_TAG not in respond(text, _ctx()).tags


def test_opted_out_contact_untouched():
    before = respond("הכרטיס נדחה", _ctx(state=State.OPTED_OUT))
    assert PAYMENT_FAILED_TAG not in before.tags


def _draft(svc, fake_gi, text):
    from tests.conftest import gi_doc
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_card_carries_payment_failed_tag_and_nothing_is_sent(svc, fake_gi):
    """מקצה לקצה: SMS «הכרטיס נדחה» ⇒ כרטיס עם התג 💳; שום תשובה לא יצאה לבד; הלקוחה לא הושהתה כמחלוקת."""
    r, d = _draft(svc, fake_gi, "הכרטיס נדחה")
    assert r["intent"] == "how_to_pay"
    assert "payment_failed" in r["tags"] and "payment_failed" in d["tags"]
    assert d["status"] == "pending_approval"      # מחכה לאישור — לא נשלח לבד
    assert any("קישור התשלום" in a for a in d["owner_actions"])

