"""מבקר 903 · pppppppppppppppppppppppp 🟠: סירוב חשוף «not paying» / «not gonna pay» / «שכחו מזה, לא משלם» ⇒ UNKNOWN.

«im not paying» / «I won't pay» / «never paying» / «forget it, not paying» / «לא משלם» / «לא משלם וזהו» ⇒ DISPUTE
(תקין — סירוב מועבר לבעלים כ-🔴). אבל אותו סירוב בניסוח מקוצר: «not paying» / «not paying, ever» / «not gonna pay»
/ «שכחו מזה, לא משלם» ⇒ UNKNOWN «❓ לא זיהיתי» — סירוב מפורש לשלם לא מסומן אדום ולא עוצר את התזכורות.
בקרות: «im not paying» / «לא משלם וזהו» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["not paying", "not paying, ever", "not gonna pay", "שכחו מזה, לא משלם"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="pppppppppppppppppppppppp: «not paying» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_bare_refusal(text):
    d = _d(text)
    assert d.intent == Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["im not paying", "לא משלם וזהו"])
def test_control(text):
    assert _d(text).intent == Intent.DISPUTE
