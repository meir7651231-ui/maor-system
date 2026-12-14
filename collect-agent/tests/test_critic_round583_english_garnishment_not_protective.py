"""מבקר סבב 583 · FFFFFFFFFFFFF 🟡 (גבי מנוע) — עיקול באנגלית לא מזוהה: «garnished» + שאלת-יתרה ⇒ תשובת תשלום.

בעברית `_RULES[CANT_PAY]` (conversation.py ~1322: «מעוקל», «עיקול», «תיק איחוד», «הוצאה לפועל נגדי») ⇒ cant_pay +
insolvency/sensitive ⇒ השהיה + דחוף: «החשבון שלי מעוקל. כמה אני חייבת?» ⇒ cant_pay/pause/urgent. המקבילה האנגלית
לא קיימת (נבדק: «garnish» מופיע רק במסנן הניסוח **היוצא**, test_mgr695/test_engine_en_compliance_filter):
«my bank account is garnished» / «my wages are being garnished» / «I'm in a debt consolidation order» ⇒ unknown, ועם
שאלת-יתרה («…, how much do I owe?») ⇒ HOW_TO_PAY נקי: stop=none, escalation=none ⇒ אין כרטיס
(needs_owner=0, אומת ב-SMS מקצה לקצה), אין השהיה, ותזכורות
ממשיכות לאדם שהחשבון שלו מעוקל — אותה סיטואציה שבעברית מוגדרת רגישה-דחופה (מנהל 243/459).
ביקורת: העברית ⇒ cant_pay + pause; «my account is frozen by the execution office» ⇒ cant_pay (כבר מזוהה).
רכיב: app/conversation.py → `_RULES[CANT_PAY]` / תיוג insolvency — חסרים garnish(ed)/garnishment/wage garnishment/
consolidation order/lien (המקבילות של עיקול/תיק איחוד).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["החשבון שלי מעוקל. כמה אני חייבת?", "יש לי תיק איחוד בהוצאה לפועל. כמה אני חייב?",
                                  "my account is frozen by the execution office"])
def test_control_known_forms_protective(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY and d.stop != Stop.NONE


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFF: garnish/consolidation באנגלית ⇒ HOW_TO_PAY בלי השהיה")
@pytest.mark.parametrize("text", ["my bank account is garnished. how much do I owe?",
                                  "my salary is garnished, what's my balance?",
                                  "I'm in a debt consolidation order, how much do I owe?"])
def test_english_garnishment_with_balance_question_protective(text):
    d = _d(text)
    assert d.intent != Intent.HOW_TO_PAY and d.stop != Stop.NONE, (d.intent, d.stop)
