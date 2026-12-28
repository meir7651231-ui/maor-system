"""מנהל 1088 (מבקר 893 · ffffffffffffffffffffffff 🔴): «אתם חייבים לי כסף» ⇒ מחלוקת, לא קושי + טיוטת פריסה.

היה: «אתם חייבים לי כסף» ⇒ CANT_PAY «סיפר/ה על קושי. טיוטת הצעה: 3 תשלומים…» — הסוכן הציע ללקוח לפרוס חוב שהלקוח טוען
שהעסק חייב לו; «אתם חייבים לי 300 שקל» / «החברה חייבת לי כסף» / «you owe me money» ⇒ «לא זיהיתי», בלי השהיה.
עכשיו: כמו «מגיע לי החזר» — מחלוקת, התזכורות מושהות, הבעלים מקבל כרטיס 🔴 עם ציטוט ההודעה.
"""
from dataclasses import replace as _r

import pytest

from app.conversation import Escalation, Intent, State, respond
from evals.harness import build_ctx


def _d(text, **kw):
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    return respond(text, _r(ctx, **kw) if kw else ctx)


CRITIC = ["אתם חייבים לי כסף", "אתם חייבים לי 300 שקל", "החברה חייבת לי כסף", "you owe me money"]
MORE = ["אתה חייב לי כסף", "אתם עדיין חייבים לי 1,200 ₪", "העסק חייב לנו כסף", "you owe me 300",
        "you still owe us money", "the company owes me $50", "היי, אתם חייבים לי כסף!", "אתם חייבים לי כסף?",
        "you guys owe me a lot of money", "אתם בכלל חייבים לי", "זה אתם שחייבים לי",
        "זה אתם שחייבים לי כסף", "אתם חייבים לי כסף, לא אני לכם", "actually you owe me", "actually, you owe me money"]


@pytest.mark.parametrize("text", CRITIC + MORE)
def test_you_owe_me_is_a_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert d.escalate is Escalation.URGENT and not d.plan
    assert "תשלומים" not in d.reply and "לפרוס" not in d.reply          # בלי הצעת פריסה
    assert "חולק/ת" in d.owner_summary and text[:40].replace('"', "'") in d.owner_summary.replace('"', "'")


@pytest.mark.parametrize("text", ["מגיע לי החזר", "when will you refund me?", "אתם חייבים לי החזר"])
def test_control_refund_is_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


# ── לא חל: מושא שאינו כסף, שלילה, הלקוח הוא החייב ──
@pytest.mark.parametrize("text", ["אתם חייבים לי תשובה", "אתם חייבים לי חשבונית", "אתם חייבים לי התנצלות",
                                  "you owe me an explanation", "אתם לא חייבים לי כלום", "אני חייב לכם כסף",
                                  "I owe you money", "you don't owe me money",
                                  "אני יודע שאתם חושבים שאני חייב לכם כסף",
                                  "הם חייבים לי כסף", "they owe me money",          # צד שלישי
                                  "חבר שלי חייב לי כסף ואז אשלם", "הם חייבים לי כסף בעבודה, אשלם כשיעבירו"])
def test_not_a_counter_claim(text):
    assert _d(text).intent is not Intent.DISPUTE


def test_opted_out_untouched():
    base = _d("שלום", state=State.OPTED_OUT)
    d = _d("אתם חייבים לי כסף", state=State.OPTED_OUT)
    assert d.intent is not Intent.DISPUTE or d.reply == base.reply
