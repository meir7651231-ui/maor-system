"""מבקר 631 (BBBBBBBBBBBBBBB 🟠, תקיפת מנהל 843/629): תיקון «ו-N אגורות» צר מדי.
חוב 1,200 ₪. «1200 ו-50 אגורות» ⇒ 1,200.50 + overpaid_claim (תקין, 843).
(א) שילוב עם חלוקה: «שילמתי 600 ו-50 אגורות ו-600» ⇒ partial 600.50 — ה-600 השני נעלם והלקוח מקבל
«חלק מהסכום» על תשלום של 1,200.50 (מול «600 ו-600» ⇒ 1,200 תקין).
(ב) אגורות ≥100 או עשרוני אחרי «ו-»: «1200 ו-150 אגורות» ⇒ 1,200 בלי תג (צפוי 1,201.50);
«1200 ו-0.50» ⇒ 1,200 בלי תג (צפוי 1,200.50).
בקרות: «1200 ו-50 אגורות» ⇒ 120050+תג; «1200 ו-99 אגורות» ⇒ 120099; «600 ו-600» ⇒ 120000 בלי תג.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBB: אגורות באמצע חלוקה ⇒ partial 600.50")
def test_agorot_inside_split():
    d = _d("שילמתי 600 ו-50 אגורות ו-600")
    assert d.paid_agorot == 120050 and "partial" not in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBB: «ו-150 אגורות» / «ו-0.50» נבלעים")
@pytest.mark.parametrize("text,agorot", [("שילמתי 1200 ו-150 אגורות", 120150), ("שילמתי 1200 ו-0.50", 120050)])
def test_agorot_variants(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot and "overpaid_claim" in d.tags, (d.paid_agorot, d.tags)


def test_control_agorot_fixed():
    d = _d("שילמתי 1200 ו-50 אגורות")
    assert d.paid_agorot == 120050 and "overpaid_claim" in d.tags


def test_control_99_agorot():
    assert _d("שילמתי 1200 ו-99 אגורות").paid_agorot == 120099


def test_control_plain_split():
    d = _d("שילמתי 600 ו-600")
    assert d.paid_agorot == 120000 and d.tags == ()


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBB: מקצה לקצה — הלקוח מקבל «חלק מהסכום»")
def test_end_to_end_agorot_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ו-50 אגורות ו-600")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_plain_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ו-600")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
