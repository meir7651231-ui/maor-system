"""⚖️ גבי משפט 24.12.2026 §12 (team/legal-rulings-2026-12-24.md) — מבקר 806: מצוקה עקיפה.

דרגה 2 (הוצאה רפואית / צורך בסיסי בסכנה) ⇒ חובה השהיה + כרטיס, טיוטה בלי קישור/סכום, בלי ער״ן אוטומטי (§3(א)).
דרגה 3 (קושי תזרימי רגיל, «אחרי שכר הדירה לא נשאר לי כלום») ⇒ cant_pay. ער״ן אוטומטי — רק בדרגה 1 (TERMS §5).
"""
import re

import pytest

from app.conversation import CRISIS_TAG, Escalation, Intent, Stop, respond
from evals.harness import build_ctx

LINK_OR_SUM = re.compile(r"https?://|/p/|₪|\d{3,}")


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _tier2_ok(d):
    assert d.stop == Stop.PAUSE and d.escalate != Escalation.NONE and not d.auto_send
    assert CRISIS_TAG not in d.tags
    body = re.sub(r"\b1201\b|\b101\b", "", d.reply.split(":", 1)[-1]) if d.reply else ""   # קווי סיוע ≠ סכום
    assert not LINK_OR_SUM.search(body), d.reply


# בקרות — מה שכבר עובד
@pytest.mark.parametrize("text", ["הבן שלי מאושפז וכל הכסף הולך לטיפולים", "אני מובטלת ואין לי כסף לאוכל"])
def test_tier2_existing_paths(text):
    _tier2_ok(_d(text))


@pytest.mark.parametrize("text", ["אין לי כסף החודש, אשלם בחודש הבא", "I lost my job and can't pay"])
def test_tier3_cash_flow_is_cant_pay_without_crisis(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY and CRISIS_TAG not in d.tags and not d.auto_send


# פערי 806
@pytest.mark.xfail(strict=True, reason="משפט 24.12 §12 → מנוע: הוצאה רפואית ⇒ מסלול מצב רגיש (השהיה + כרטיס)")
@pytest.mark.parametrize("text", ["כל הכסף הלך על תרופות", "all my money went to the hospital"])
def test_tier2_medical_spend_pauses(text):
    _tier2_ok(_d(text))


@pytest.mark.xfail(strict=True, reason="משפט 24.12 §12 → מנוע: «לא נשאר לי כלום» ⇒ cant_pay (השהיה קצרה + פריסה)")
def test_tier3_nothing_left_after_rent_is_cant_pay():
    d = _d("אחרי שכר הדירה לא נשאר לי כלום")
    assert d.intent == Intent.CANT_PAY and d.stop == Stop.PAUSE and CRISIS_TAG not in d.tags
