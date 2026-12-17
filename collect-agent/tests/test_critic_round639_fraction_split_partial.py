"""מבקר 639 (JJJJJJJJJJJJJJJ 🟡, תקיפת מנהל 852/638): חלוקת אחוזים תוקנה, חלוקת שברים לא.
חוב 1,200 ₪. «50% בביט ו-50% במזומן» / «50% ועוד 50%» ⇒ percent_split מלא (תקין, 852).
אבל במילים/שברים: «שילמתי חצי וחצי», «שילמתי חצי בביט וחצי במזומן», «שילמתי שליש ושני שליש» ⇒ partial,
והלקוח מקבל «חלק מהסכום» על תשלום מלא. גם ערבוב «שילמתי 50% ו-600» (=1,200) ⇒ partial.
בקרות: «50% בביט ו-50% במזומן» בלי partial; «שילמתי חצי» ⇒ partial; «50% ו-30%» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJ: חלוקת שברים / ערבוב ⇒ partial")
@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי", "שילמתי חצי בביט וחצי במזומן", "שילמתי שליש ושני שליש", "שילמתי 50% ו-600",
])
def test_fraction_split_full(text):
    assert "partial" not in _d(text).tags


def test_control_percent_split():
    assert "partial" not in _d("שילמתי 50% בביט ו-50% במזומן").tags


def test_control_half():
    assert "partial" in _d("שילמתי חצי").tags


def test_control_partial_split():
    assert "partial" in _d("שילמתי 50% ו-30%").tags


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJ: מקצה לקצה — «חלק מהסכום»")
def test_end_to_end_half_half(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי בביט וחצי במזומן")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_percent_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 50% בביט ו-50% במזומן")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
