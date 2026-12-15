"""QA סט #32 (15.12.2026) · QQQQQQQQQQQQQ — לקוח/ה שמבקש/ת לפנות לצד שלישי שישלם (SMS): 4/8 נכשלו מול 6a586035
(«אבא שלי ישלם, תפנו אליו …», «תפנו לרואה החשבון שלי 03-…, הוא יעביר», «my dad will pay, call him at …»,
«אשלם מחר, ואם לא - תפנו לבעלי …» ⇒ promise נקי, בלי כרטיס, השהיית-הבטחה, המספר נבלע). התיקון (מבקר 594 +
QA 32): פועל-פנייה + צד שלישי (גם עם תחילית ל/ב/ש/ה — «לבעלי») + מספר ⇒ כרטיס לבעל העסק עם המספר, בלי השהיית-הבטחה.
בקרות «בעלי ישלם מחר» / «my husband will pay next week» ⇒ נשארות promise. ratchet: כל זרימות (ג) מהסט החתום.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.conversation import Intent, respond
from evals.csv_flows import run_flow
from evals.harness import build_ctx

_SET = Path(__file__).resolve().parent.parent / "evals/heldout/external-2026-12-15-qa32-csvflows.jsonl"
_FLOWS = [json.loads(x) for x in _SET.read_text(encoding="utf-8").splitlines() if x.strip()]
_REDIRECT = [f for f in _FLOWS if f["id"].startswith("q32-c-")]


def test_set_has_all_redirect_flows():
    assert len(_REDIRECT) == 11   # 8 קריטיים · מייל · 2 בקרות


@pytest.mark.parametrize("flow", _REDIRECT, ids=[f["id"] for f in _REDIRECT])
def test_third_party_redirect_reaches_owner_with_number(flow):
    fails, notes = run_flow(flow)
    assert not fails, (fails, notes)


@pytest.mark.parametrize("text,number", [
    ("אשלם מחר, ואם לא - תפנו לבעלי 052-7654321", "0527654321"),
    ("תפנו לרואה החשבון שלי 03-5551234, הוא יעביר", "035551234"),
    ("my dad will pay, call him at 054-111-2233", "0541112233"),
])
def test_summary_keeps_the_number_and_no_promise_date(text, number):
    d = respond(text, build_ctx({"total": 120000, "name": "רונית לוי"}))
    assert d.intent != Intent.PROMISE and d.promise_date is None and d.pause_until is None
    assert number in d.owner_summary.replace("-", "").replace(" ", "")
