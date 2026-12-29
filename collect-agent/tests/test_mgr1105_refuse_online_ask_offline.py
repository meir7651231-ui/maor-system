"""מנהל 1105 · מבקר 904 (qqqqqqqqqqqqqqqqqqqqqqqq): דחיית תשלום אונליין + שאלה על אמצעי אחר.

לפני התיקון: «not paying online, can I pay cash?» / «I don't trust links, can I pay by bank transfer?» ⇒ טיוטה עם הקישור
(בדיוק מה שהלקוח/ה סירב/ה לו), בלי `offline_method_question`; «I won't pay online, can I pay cash?» / «לא אשלם באינטרנט,
אפשר במזומן?» ⇒ «🔴 חולק/ת על החוב» + השהיה. עכשיו: «איך משלמים», בלי קישור בטיוטה, הכרטיס עולה לבעל העסק.
"""
from dataclasses import replace

import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx

LINK = "https://pay.example/x"
CASH = ["not paying online, can I pay cash?", "I won't pay online, can I pay cash?",
        "לא אשלם באינטרנט, אפשר במזומן?", "I don't trust links so can I pay by check?",
        "we're not paying by card. do you take cash?", "אנחנו לא משלמים באשראי, אפשר לשלם בצ'ק?"]
# מנהל 1106 (מבקר 905): העברה בנקאית היא אמצעי שהכרטיס נוקב בו — שלושת מקרי ההעברה עברו ל-TRANSFER
TRANSFER = ["I don't trust links, can I pay by bank transfer?", "not paying by card, can I do a bank transfer?",
            "לא משלם בכרטיס, אפשר בהעברה?"]
OTHER = ["אני לא לוחץ על קישורים, איך אפשר לשלם אחרת?", "I never click on links, how can I pay?"]
UNCHANGED = [("I won't pay online", Intent.DISPUTE), ("לא אשלם באינטרנט", Intent.DISPUTE),
             ("not paying online", Intent.UNKNOWN),
             ("I won't pay online, can I pay cash? the invoice is wrong", Intent.DISPUTE),
             ("I won't pay online. the invoice is wrong, can I pay cash?", Intent.DISPUTE),
             ("I won't pay, can I pay cash?", Intent.DISPUTE),
             ("לא אשלם באינטרנט כי החשבונית שגויה, אפשר במזומן?", Intent.DISPUTE),
             ("לא אשלם באינטרנט, למה אתם מציקים?", Intent.DISPUTE),
             ("not paying online, why do you keep texting me?", Intent.UNKNOWN),
             ("I don't pay online, is there another way?", Intent.UNKNOWN),
             ("I already paid online, can I pay cash?", Intent.PAID_CLAIM)]


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _d(text, ctx=None):
    return respond(text, ctx or _ctx())


@pytest.mark.parametrize("text", CASH + TRANSFER + OTHER)
def test_how_to_pay_without_link(text):
    assert _ctx().payment_link == LINK
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and not d.secondary, (d.intent, d.secondary, d.tags)
    assert d.stop is Stop.NONE and d.escalate is Escalation.NORMAL and not d.auto_send
    assert "offline_method_question" in d.tags and "refused_online" in d.tags and "unread_sentence" not in d.tags
    assert LINK not in (d.reply or "") and "קישור" not in (d.reply or "")
    assert "לא רוצה לשלם אונליין" in d.owner_summary and "הקישור לא נשלח" in d.owner_summary
    assert text in d.owner_summary and "חולק/ת" not in d.owner_summary
    assert not any(a.startswith("להגדיר קישור תשלום") for a in d.owner_actions)


@pytest.mark.parametrize("text,method", [(CASH[0], "מזומן"), (CASH[2], "מזומן"), (CASH[3], "צ׳ק"), (CASH[5], "צ׳ק")])
def test_card_names_the_method(text, method):
    d = _d(text)
    assert f"אם אפשר לשלם ב{method}" in d.owner_summary
    assert f"לענות ללקוח/ה אם אפשר לשלם ב{method}" in d.owner_actions


@pytest.mark.parametrize("text", TRANSFER)
def test_card_names_the_transfer_1106(text):
    d = _d(text)
    assert "אם אפשר לשלם בהעברה בנקאית " in d.owner_summary
    assert "לענות ללקוח/ה אם אפשר לשלם בהעברה בנקאית" in d.owner_actions


@pytest.mark.parametrize("text", OTHER)
def test_card_other_method(text):
    d = _d(text)
    assert "אם אפשר לשלם באמצעי אחר" in d.owner_summary
    assert d.owner_actions[0] == "לענות ללקוח/ה באיזה אמצעי אחר אפשר לשלם"


def test_no_link_configured_keeps_setup_action():
    d = _d(CASH[0], replace(_ctx(), payment_link=""))
    assert d.intent is Intent.HOW_TO_PAY and "refused_online" in d.tags
    assert "אין קישור תשלום מוגדר" in d.owner_summary and "הקישור לא נשלח" not in d.owner_summary
    assert any(a.startswith("להגדיר קישור תשלום") for a in d.owner_actions)


def test_opted_out_untouched():
    ctx = replace(_ctx(), state=State.OPTED_OUT)
    assert "refused_online" not in _d(CASH[1], ctx).tags


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_neighbours_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent and "refused_online" not in d.tags


@pytest.mark.parametrize("text", ["can I pay cash?", "אפשר במזומן?", "can I pay by bank transfer?"])
def test_plain_question_still_gets_link(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and LINK in d.reply and "refused_online" not in d.tags
