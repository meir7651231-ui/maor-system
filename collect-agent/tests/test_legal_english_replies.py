"""גבי משפט · שומר להכרעת Grok 8.12 (§3ב) — מענה באנגלית רק מתבניות מאושרות; טקסט חופשי ⇒ כרטיס.

team/legal-rulings-2026-12-08.md §5. הסרה (§30א) לא מתעכבת בגלל שפה; תשובה אנגלית = שם העסק בראש, סכום מדויק,
בלי הפרות; עד שיש תבניות מתורגמות — אין שליחה אוטומטית בעברית למי שכתב באנגלית; המסנן חייב לכסות אנגלית.
"""
import re

import pytest

from app import compliance
from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

_HEB = re.compile(r"[֐-׿]")
BUSINESS = "Studio Meir"


def _ctx():
    return build_ctx({"approval_mode": "safe_auto", "business": BUSINESS})


def _english_reply(reply: str) -> bool:
    return bool(reply) and not _HEB.search(reply.replace(BUSINESS, ""))


EN_INPUTS = ["how can I pay?", "who is this?", "ok I will pay tomorrow", "i paid yesterday",
             "can I pay in installments?", "what is this about", "thanks", "send me the invoice please"]


@pytest.mark.parametrize("t", ["stop", "stop texting me", "please remove me from your list", "unsubscribe"])
def test_english_opt_out_executed_immediately(t):
    d = respond(t, _ctx())
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT


@pytest.mark.parametrize("t", ["what is this about", "send me the invoice please", "I need to talk to someone"])
def test_english_free_text_not_auto_sent(t):
    assert not respond(t, _ctx()).auto_send


@pytest.mark.parametrize("t", EN_INPUTS)
def test_any_english_reply_identifies_creditor_and_is_clean(t):
    d = respond(t, _ctx())
    if not _english_reply(d.reply or ""):
        return  # אין עדיין תבנית אנגלית לכוונה הזו — הבדיקה חלה ברגע שתהיה
    assert d.reply.startswith(BUSINESS)
    if d.intent == Intent.HOW_TO_PAY:          # גילוי נאות: הסכום המדויק (1,200 ₪ בהקשר)
        assert "1,200" in d.reply
    rules = compliance.Rules(business=BUSINESS, payment_link="https://pay.example/x")
    assert compliance.violations(d.reply, rules) == []


@pytest.mark.xfail(strict=True, reason="ממצא 2 (§5): היום safe_auto שולח לבד תשובה בעברית למי שכתב באנגלית")
@pytest.mark.parametrize("t", ["how can I pay?", "who is this?"])
def test_no_auto_hebrew_reply_to_english_writer(t):
    d = respond(t, _ctx())
    assert not (d.auto_send and d.reply and not _english_reply(d.reply))


@pytest.mark.xfail(strict=True, reason="ממצא 1 (§5): LEGAL_BLACKLIST עברי בלבד — חוסם לפני תבניות אנגלית")
@pytest.mark.parametrize("s", [
    f"{BUSINESS}: we will sue you and refer this to a collection agency",
    f"{BUSINESS}: final warning, pay now or we will contact your employer",
    f"{BUSINESS}: special offer, 50% discount if you pay today",
])
def test_filter_blocks_english_threats(s):
    assert compliance.violations(s, compliance.Rules(business=BUSINESS)) != []
