"""הכרעת Grok 17.12 (שאלת 839 «נשאר פתוח» ג): **אין סובלנות אוטומטית לתשלום-יתר.** כל סכום גבוה מהחוב — גם
אגורה אחת (עיגול / עמלה) — מקבל `overpaid_claim`, הכרטיס מציג את הצ׳יפ «⚠️ סכום גבוה מהחוב», ו«שולם» נשאר
בחימוש דו-שלבי עם «סכום החשבונית בלבד». ננעל כדי שאף אחד לא יוסיף סף בשקט.
"""
from pathlib import Path

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

ROOT = Path(__file__).resolve().parents[1]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["שילמתי 1201", "שילמתי 1200.01", "שילמתי 1,200.50", "העברתי 1,205 ש\"ח"])
def test_any_amount_above_debt_is_flagged(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert "overpaid_claim" in d.tags


def test_exact_amount_not_flagged():
    assert "overpaid_claim" not in _d("שילמתי 1200").tags


def test_no_tolerance_constant_in_engine():
    """הגנת-מקור: ענף overpaid_claim משווה `paid > ctx.total_agorot` ישירות — בלי מרווח/אחוז."""
    src = (ROOT / "app" / "conversation.py").read_text(encoding="utf-8")
    assert "paid > ctx.total_agorot" in src
    assert not any(w in src for w in ("OVERPAY_TOLERANCE", "overpay_tolerance", "OVERPAID_TOLERANCE"))


def test_paid_button_stays_armed_with_invoice_only_wording():
    pc = (ROOT / "web" / "src" / "lib" / "paidClaim.ts").read_text(encoding="utf-8")
    assert "שולם — סכום החשבונית בלבד?" in pc
