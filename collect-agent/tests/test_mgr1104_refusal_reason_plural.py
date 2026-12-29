"""מנהל 1104 · שארית 1103 (א)+(ב): סירוב מקוצר + נימוק («not paying because the work was bad») ורבים בעברית («לא נשלם»).

לפני התיקון: «❓ לא זיהיתי» — לא סומן אדום ולא עצר תזכורות, בזמן ש-«I'm not paying because the work was bad» /
«לא אשלם» כבר «🔴 חולק/ת על החוב». עכשיו: אותה החלטה כמו הצורה המלאה, ורק כשהיא יוצאת מחלוקת נקייה.
"""
from dataclasses import replace

import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx

EN = ["not paying because the work was bad", "Not paying because the work was bad.", "ain't paying cause it's wrong",
      "we're not paying because you never delivered", "not gonna pay bc the invoice is wrong",
      "not going to pay because the invoice is wrong", "im not paying cuz the work was bad",
      "not paying, because the work was bad"]
HE = ["לא נשלם", "לא נשלם!", "אנחנו לא נשלם", "לא נשלם לכם", "אנחנו לא נשלם את החוב", "שכחו מזה, לא נשלם",
      "עזבו, לא נשלם"]
UNCHANGED = [("not paying because I already paid", Intent.PAID_CLAIM),
             ("not paying because I have no money", Intent.CANT_PAY),
             ("not paying because I lost my job", Intent.CANT_PAY),
             ("not paying because stop texting me", Intent.OPT_OUT),
             ("not paying, the work was bad", Intent.UNKNOWN), ("not paying because?", Intent.UNKNOWN),
             ("not paying because", Intent.UNKNOWN), ("the work was bad", Intent.UNKNOWN),
             ("לא נשלם?", Intent.UNKNOWN), ("לא נשלם היום", Intent.UNKNOWN), ("לא נשלם עד מחר", Intent.PROMISE),
             ("לא נשלם כי אין לנו כסף", Intent.CANT_PAY), ("לא נשלם תודה", Intent.THANKS),
             ("שכחו מזה, לא נשלם?", Intent.UNKNOWN)]


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _d(text):
    return respond(text, _ctx())


@pytest.mark.parametrize("text", EN + HE)
def test_is_dispute_and_pauses(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and not d.secondary, (d.intent, d.secondary, d.tags)
    assert d.escalate is Escalation.URGENT and d.stop is Stop.PAUSE
    assert text in (d.owner_summary or "")


@pytest.mark.parametrize("text,std", [
    ("not paying because the work was bad", "I'm not paying because the work was bad"),
    ("לא נשלם", "לא אשלם"), ("אנחנו לא נשלם לכם", "לא אשלם לכם")])
def test_same_as_full_form(text, std):
    s, d = _d(std), _d(text)
    assert (d.intent, d.secondary, d.escalate, d.stop, d.tags, d.reply) == \
        (s.intent, s.secondary, s.escalate, s.stop, s.tags, s.reply)
    assert std not in (d.owner_summary or "").replace(text, "")


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_neighbours_unchanged(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("text", ["not paying because the work was bad", "לא נשלם"])
def test_opted_out_customer_unchanged(text):
    ctx = replace(_ctx(), state=State.OPTED_OUT)
    assert respond(text, ctx).intent is not Intent.DISPUTE
