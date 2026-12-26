"""⚖️ גבי משפט 26.12.2026 §18–§20 (team/legal-rulings-2026-12-26.md).

§18 «אולי שילמתי» ⇒ כרטיס בדיקה (עם «לא בטוח/ה»), לעולם לא Stop.NONE שקט / אוטומטי / «לא שילמת».
§19 «התייעצתי עם עו״ד, מה הסכום?» ⇒ אין חובת השהיה, אבל לעולם לא אוטומטי (גם safe_auto).
§20 מנהל 1018 ⇒ חלון-זמן = השהיה בלי תאריך-סיום, בלי מענה; «ובכלל» ⇒ הסרה (21.12).
"""

import re
from dataclasses import replace

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

BASE = build_ctx({"total": 120000, "name": "דנה כהן"})
SAFE = replace(BASE, policy=replace(BASE.policy, approval_mode="safe_auto"))


@pytest.mark.parametrize("ctx", [BASE, SAFE], ids=["all", "safe_auto"])
@pytest.mark.parametrize("text", ["אולי שילמתי", "maybe I already paid", "אולי כבר שילמתי, תבדקו"])
def test_s18_maybe_paid_card_never_silent(text, ctx):
    d = respond(text, ctx)
    assert d.stop != Stop.NONE and not d.auto_send
    assert "לא בטוח" in (d.owner_summary or ""), d.owner_summary
    assert not d.reply or not re.search(r"לא שילמת|haven'?t paid", d.reply), d.reply


LAWYER = ["התייעצתי עם עו״ד, מה הסכום?", "דיברתי עם עו״ד, מה הסכום?", "I spoke to a lawyer, what's the amount?"]


@pytest.mark.parametrize("text", LAWYER)
def test_s19_lawyer_consult_never_auto_even_safe_auto(text):
    assert not respond(text, SAFE).auto_send


WINDOW = [
    "לא רוצה לקבל הודעות בשבת",
    "לא רוצה לקבל הודעות בלילה",
    "תפסיקו לשלוח לי הודעות בשבת",
    "I don't want messages on Saturday",
    "don't text me at night",
]


@pytest.mark.parametrize("text", WINDOW)
def test_s20_time_window_pause_no_end_no_reply(text):
    d = respond(text, BASE)
    assert d.stop in (Stop.PAUSE, Stop.PERMANENT) and not d.auto_send
    if d.stop == Stop.PAUSE:
        assert d.pause_until is None and "time_window" in d.tags and not d.reply


GENERAL = [
    "לא רוצה לקבל הודעות בשבת ובכלל",
    "אני לא רוצה לקבל הודעות בכלל",
    "לא רוצה לקבל הודעות בשבת, תפסיקו לפנות אליי",
]


@pytest.mark.parametrize("text", GENERAL)
def test_s20_general_refusal_is_permanent(text):
    d = respond(text, BASE)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT
