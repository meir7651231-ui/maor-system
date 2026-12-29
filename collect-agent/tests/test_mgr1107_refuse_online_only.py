"""מנהל 1107 · מבקר 906 (ssssssssssssssssssssssss): דחיית תשלום אונליין **בלי שאלה**.

לפני התיקון: «I won't pay online» / «לא אשלם באינטרנט» / «I won't pay online, send me your bank details» ⇒ «🔴 חולק/ת על
החוב» + השהיה; «אני לא משלם בקישורים» / «I don't pay online» / «not paying online» / «I won't click links» ⇒ «לא
זיהיתי».
עכשיו: «איך משלמים» בלי קישור בטיוטה, `refused_online` + `offline_method_question`, הכרטיס עולה לבעל העסק, בלי השהיה.
"""
from dataclasses import replace

import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx

LINK = "https://pay.example/x"
BARE = ["I won't pay online", "לא אשלם באינטרנט", "אני לא משלם בקישורים", "I don't pay online", "not paying online",
        "I won't click links", "לא לוחץ על קישורים", "I won't pay online!", "we will not pay by card.",
        "אנחנו לא משלמים באשראי", "לא אשלם באשראי"]
BANK = ["I won't pay online, send me your bank details", "לא אשלם באינטרנט, תשלחו לי פרטי חשבון",
        "I don't trust links. please send me your account number", "לא לוחץ על קישורים, שלחו מספר חשבון בנק"]
OTHER_WAY = ["I don't pay online, is there another way?", "לא אשלם באינטרנט, יש דרך אחרת?"]
UNCHANGED = [("I won't pay", Intent.DISPUTE), ("לא אשלם", Intent.DISPUTE),
             ("I won't pay online. the invoice is wrong", Intent.DISPUTE),
             ("לא אשלם באינטרנט, החשבונית שגויה", Intent.DISPUTE),
             ("לא אשלם באינטרנט, למה אתם מציקים?", Intent.DISPUTE),
             ("not paying online, why do you keep texting me?", Intent.UNKNOWN),
             ("I won't pay online, send me your lawyer's details", None),
             ("I already paid online", Intent.PAID_CLAIM)]


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _d(text, ctx=None):
    return respond(text, ctx or _ctx())


@pytest.mark.parametrize("text", BARE + BANK + OTHER_WAY)
def test_how_to_pay_without_link(text):
    assert _ctx().payment_link == LINK
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and not d.secondary, (d.intent, d.secondary, d.tags)
    assert d.stop is Stop.NONE and d.escalate is Escalation.NORMAL and not d.auto_send
    assert "offline_method_question" in d.tags and "refused_online" in d.tags
    assert LINK not in (d.reply or "") and "קישור" not in (d.reply or "")
    assert "הקישור לא נשלח" in d.owner_summary and "חולק/ת" not in d.owner_summary
    assert f'"{text}"' in d.owner_summary
    assert not any(a.startswith("להגדיר קישור תשלום") for a in d.owner_actions)


@pytest.mark.parametrize("text", BARE)
def test_bare_card_does_not_invent_a_question(text):
    d = _d(text)
    assert "כתב/ה שלא ישלם/תשלם אונליין / בקישור (לא שאל/ה על אמצעי אחר" in d.owner_summary
    assert "שאל/ה אם אפשר" not in d.owner_summary and "how can I pay" not in d.owner_summary
    assert "איך אפשר לשלם אחרת" not in d.owner_summary
    assert d.owner_actions[0] == "לענות ללקוח/ה באיזה אמצעי אחר אפשר לשלם"


@pytest.mark.parametrize("text", BANK)
def test_bank_request_names_the_transfer(text):
    d = _d(text)
    assert "אם אפשר לשלם בהעברה בנקאית " in d.owner_summary and "bank transfer?" not in d.owner_summary
    assert "לענות ללקוח/ה אם אפשר לשלם בהעברה בנקאית" in d.owner_actions


@pytest.mark.parametrize("text", OTHER_WAY)
def test_other_way_question(text):
    d = _d(text)
    assert "אם אפשר לשלם באמצעי אחר" in d.owner_summary
    assert d.owner_actions[0] == "לענות ללקוח/ה באיזה אמצעי אחר אפשר לשלם"


def test_no_link_configured():
    d = _d(BARE[0], replace(_ctx(), payment_link=""))
    assert d.intent is Intent.HOW_TO_PAY and "refused_online" in d.tags
    assert "הקישור לא נשלח" not in d.owner_summary


def test_opted_out_untouched():
    assert "refused_online" not in _d(BARE[0], replace(_ctx(), state=State.OPTED_OUT)).tags


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_neighbours_unchanged(text, intent):
    d = _d(text)
    assert "refused_online" not in d.tags
    if intent is not None:
        assert d.intent is intent
