"""QA סט #31 (12.12.2026) — אימות מחדש מול ראש collect-agent (15.12, הוראת Grok): כל זרימות (א) — ציטוט התזכורת שלנו
תחת כותרת Outlook/Gmail לא-אנגלית ⇒ «ok thanks» **לא** מוסר לצמיתות בגלל «Reply STOP» שבתזכורת שלנו (🔴), ו«תודה,
אשלם מחר» מעל תזכורת עברית מצוטטת **לא** נקרא כטענת תשלום בגלל «שטרם שולמה» (🟠). תוקן במנהל/מבקר 538 (כותרות
`От:`/`De :`/`Von:`/«… пише:»/«… şunu yazdı:»/«…写道：»…). כאן ratchet: הזרימות מהסט החתום, במסלול האמיתי
(`email_in` ⇒ `_email_webhook` ⇒ `strip_reply` ⇒ מנוע), נשארות ירוקות.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from evals.csv_flows import run_flow

_SET = Path(__file__).resolve().parent.parent / "evals/heldout/external-2026-12-12-qa31-csvflows.jsonl"
_FLOWS = [json.loads(x) for x in _SET.read_text(encoding="utf-8").splitlines() if x.strip()]
_QUOTES = [f for f in _FLOWS if f["id"].startswith("q31-a-")]


def test_set_has_all_quote_flows():
    assert len(_QUOTES) == 17   # 8 «ok thanks» · 4 «אשלם מחר» · 2 «>» · 3 בקרות


@pytest.mark.parametrize("flow", _QUOTES, ids=[f["id"] for f in _QUOTES])
def test_quoted_reminder_does_not_drive_intent(flow):
    fails, notes = run_flow(flow)
    assert not fails, (fails, notes)
