"""מנהל 1103 · מבקר 903 (pppppppppppppppppppppppp 🟠): סירוב חשוף מקוצר — «not paying» / «שכחו מזה, לא משלם».

לפני התיקון: «❓ לא זיהיתי» — סירוב מפורש לשלם לא סומן אדום ולא עצר את התזכורות, בזמן ש-«im not paying» / «I won't
pay» / «לא משלם» כבר «🔴 חולק/ת על החוב». עכשיו: אותה החלטה כמו הצורה המלאה. צר: כל ההודעה היא הסירוב, בלי שאלה
ובלי תוספת; בעברית רק עם פתיח «שכחו / עזבו (מזה)» כשהסירוב עצמו כבר נקרא מחלוקת.
"""
from dataclasses import replace

import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx

CRITIC = ["not paying", "not paying, ever", "not gonna pay", "שכחו מזה, לא משלם"]
EN = ["Not paying.", "Not paying!!", "not paying ever", "not paying, period", "not going to pay", "ain't paying",
      "aint gonna pay", "we're not paying", "not paying anything", "not paying a cent"]
HE = ["תשכחו מזה, לא משלם", "עזבו, לא משלם", "שכחו מזה לא משלמת", "שכחו מזה, אני לא משלם"]
UNCHANGED = [("not paying yet", Intent.UNKNOWN), ("not paying?", Intent.UNKNOWN), ("no payment", Intent.UNKNOWN),
             ("forget it", Intent.UNKNOWN), ("שכחו מזה", Intent.UNKNOWN), ("שכחו מזה, לא משלם?", Intent.UNKNOWN),
             ("שכחו מזה, לא משלם עד מחר", Intent.UNKNOWN), ("not paying because the work was bad", Intent.UNKNOWN),
             ("not paying today", Intent.PROMISE), ("not paying until friday", Intent.PROMISE),
             ("not paying until you call me", Intent.PROMISE), ("not paying till you send the link", Intent.HOW_TO_PAY),
             ("עזבו אותי, לא אשלם", Intent.OPT_OUT)]


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _d(text):
    return respond(text, _ctx())


@pytest.mark.parametrize("text", CRITIC + EN + HE)
def test_bare_refusal_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and not d.secondary, (d.intent, d.secondary, d.tags)
    assert d.escalate is Escalation.URGENT and d.stop is Stop.PAUSE
    assert text in (d.owner_summary or "")


@pytest.mark.parametrize("text,std", [("not paying", "im not paying"), ("not gonna pay", "I won't pay"),
                                      ("שכחו מזה, לא משלם", "לא משלם")])
def test_same_as_full_form(text, std):
    s, d = _d(std), _d(text)
    assert (d.intent, d.secondary, d.escalate, d.stop, d.tags, d.reply) == \
        (s.intent, s.secondary, s.escalate, s.stop, s.tags, s.reply)
    assert std not in (d.owner_summary or "").replace(text, "")


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_neighbours_unchanged(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("text", ["im not paying", "לא משלם וזהו", "I won't pay", "never paying"])
def test_controls_still_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", ["not paying", "שכחו מזה, לא משלם"])
def test_opted_out_customer_unchanged(text):
    ctx = replace(_ctx(), state=State.OPTED_OUT)
    assert respond(text, ctx).intent is not Intent.DISPUTE
