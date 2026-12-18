"""מבקר 657 (BBBBBBBBBBBBBBBB 🟠): «<ספרה> מאות» נקרא כיחידות — 100 פעמים פחות.
חוב 1,200 ₪. «העברתי 6 מאות» ⇒ partial 6 ₪, «שילמתי 3 מאות» ⇒ 3 ₪, «שילמתי 12 מאות» ⇒ 12 ₪ (במקום 600 / 300 /
1,200). הלקוח מקבל «רשמנו שהעברתם חלק מהסכום (6 ₪)», ובעל העסק רואה כרטיס חלקי על 6 ₪ — לקוח ששילם 1,200 במלואם
מקבל «חלק (12 ₪)». במילים זה כבר נכון («שילמתי שש מאות» ⇒ 600 ₪).
בקרות: «שילמתי שש מאות» ⇒ 60000 אג׳; «שילמתי 600» ⇒ 60000 אג׳.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBB: «<ספרה> מאות» ⇒ יחידות")
@pytest.mark.parametrize("text,agorot", [("העברתי 6 מאות", 60000), ("שילמתי 3 מאות", 30000),
                                         ("שילמתי 12 מאות", 120000)])
def test_digit_hundreds(text, agorot):
    assert _d(text).paid_agorot in (agorot, None), _d(text).paid_agorot


@pytest.mark.parametrize("text", ["שילמתי שש מאות", "שילמתי 600"])
def test_control_six_hundred(text):
    assert _d(text).paid_agorot == 60000


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBB: מקצה לקצה — «חלק מהסכום (6 ₪)»")
def test_end_to_end_six_hundreds(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "העברתי 6 מאות")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "(6 ₪)" not in body


def test_control_end_to_end_words(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי שש מאות")
    assert "(600 ₪)" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
