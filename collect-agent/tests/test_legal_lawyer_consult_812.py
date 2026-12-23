"""⚖️ גבי משפט 23.12.2026 §8 (team/legal-rulings-2026-12-23.md) — מנהל 812 (א): «התייעצתי עם עו״ד, מה הסכום?».

התייעצות ≠ ייצוג ⇒ מותר מענה עם הסכום, אבל רק כטיוטה לאישור (לעולם לא אוטומטי, גם ב-safe_auto).
ייצוג מפורש ⇒ השהיה + דחוף.
"""
from dataclasses import replace

import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx


def _ctxs():
    c = build_ctx({"total": 120000, "name": "דנה כהן"})
    return c, replace(c, policy=replace(c.policy, approval_mode="safe_auto"))


@pytest.mark.parametrize("text", ["התייעצתי עם עו״ד, מה הסכום?", "התייעצתי עם עו״ד, איך משלמים?",
                                  "I talked to a lawyer, how much is it?"])
def test_consult_reply_is_draft_only_even_in_safe_auto(text):
    for c in _ctxs():
        d = respond(text, c)
        assert not d.auto_send
        assert d.intent == Intent.LEGAL or d.escalate != Escalation.NONE


@pytest.mark.parametrize("text", ["אני מיוצגת ע״י עו״ד, מה הסכום?", "העו״ד שלי יפנה אליכם"])
def test_representation_pauses_urgent(text):
    for c in _ctxs():
        d = respond(text, c)
        assert d.intent == Intent.LEGAL and d.stop == Stop.PAUSE and d.escalate == Escalation.URGENT
        assert not d.auto_send
