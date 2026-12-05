"""גבי מנוע · מבקר 412 HHHHHH/IIIIII/JJJJJJ — בקרות: ההגנה לא מוחקת יותר מדי ולא חוסמת את ה-LLM שלא לצורך."""
from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

import pytest

from app.conversation import Context, OpenInvoice, redact_for_llm


def _ctx(name="דנה כהן"):
    return Context(today=date(2026, 12, 5), business="סטודיו מאיר", customer_name=name,
                   invoices=(OpenInvoice("1001", 120000),))


@pytest.mark.parametrize("text,leak", [("כֹּהֵן כאן", "כהן"), ("I live at 7 Rothschild Blvd", "Rothschild"),
                                       ("Moved to 3 Ben Yehuda Street last week", "Yehuda")])
def test_niqqud_and_latin_addresses_redacted(text, leak):
    assert leak not in redact_for_llm(text, _ctx())


@pytest.mark.parametrize("text", ["I can't pay 2 payments this month", "paid 3 times already, stop",
                                  "I'll pay on the 15th", "will pay 500 next week"])
def test_english_payment_text_not_mangled_as_address(text):
    assert "[כתובת]" not in redact_for_llm(text, _ctx())


def test_common_word_name_still_redacted_without_definite_article():
    out = redact_for_llm("בן אמר שישלם, ובן יחזור אליכם", _ctx("אור בן"))
    assert "בן" not in out.replace("[שם]", "") and out.count("[שם]") == 2


def test_regular_name_after_he_still_redacted():
    assert "דנה" not in redact_for_llm("הדנה הזאת לא אני", _ctx())


class _Rec:
    def __init__(self):
        self.seen: list[str] = []

    def classify(self, text: str) -> str:
        self.seen.append(text)
        return "unknown"


def _llm_seen(svc, paused=None, disputed=False):
    rec = _Rec()
    svc.sync()
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbox.llm = rec
    if paused:
        svc.db.x("UPDATE customers SET paused_reason=? WHERE id=1", (paused,))
    if disputed:
        svc.db.x("UPDATE customers SET disputed=1 WHERE id=1")
    svc.inbound("sms", "050-1234567", "שלום, אני לא יודע מה לעשות עם זה")
    return rec.seen


def test_no_pause_still_uses_llm_control(svc, fake_gi):
    assert len(_llm_seen(svc)) == 1


@pytest.mark.parametrize("kw", [{"paused": "legal"}, {"paused": "dispute"}, {"disputed": True},
                                {"paused": "distress:until=2026-12-20"}])
def test_hard_pauses_not_sent_to_llm(svc, fake_gi, kw):
    assert _llm_seen(svc, **kw) == []
