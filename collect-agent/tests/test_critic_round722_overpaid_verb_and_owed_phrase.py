"""מבקר 722 (OOOOOOOOOOOOOOOOOO 🟠): שארית 714 (5ed53ad5) — «יותר ממה שהייתי חייב» ⇒ partial 300; «overpaid» ⇒ UNKNOWN.
5ed53ad5 תיקן «שילמתי 300 יותר מדי» / «I paid 300 extra» ⇒ overpaid_claim. שאריות (חוב 1,200 ₪):
(א) «שילמתי 300 יותר ממה שהייתי חייב», «שילמתי לכם 300 יותר ממה שהייתי חייב» ⇒ partial 300 — בעל העסק מקבל
«שילם/ה חלק (300 ₪)», ההפך מתשלום-יתר.
(ב) הפועל «overpaid»: «I overpaid by 300», «I overpaid you 300», «I overpaid» ⇒ UNKNOWN «הודעה שלא זיהיתי».
(ג) «I paid an extra 300 by mistake» ⇒ «שילם/ה 1,200 ₪» בלי overpaid_claim.
בקרות: «שילמתי 300 יותר ממה שצריך» / «העברתי 300 יותר ממה שביקשתם» / «I paid 300 more than I owed» /
«I paid 300 extra» ⇒ overpaid_claim; «שילמתי 300» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOO: שאריות 714")
@pytest.mark.parametrize("text", ["שילמתי 300 יותר ממה שהייתי חייב", "שילמתי לכם 300 יותר ממה שהייתי חייב",
                                  "I overpaid by 300", "I overpaid you 300", "I overpaid",
                                  "I paid an extra 300 by mistake"])
def test_overpaid_residuals(text):
    d = _d(text)
    assert "overpaid_claim" in d.tags and "partial" not in d.tags, (d.intent, d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי 300 יותר ממה שצריך", "העברתי 300 יותר ממה שביקשתם",
                                  "I paid 300 more than I owed", "I paid 300 extra"])
def test_control_overpaid(text):
    assert "overpaid_claim" in _d(text).tags


def test_control_plain_partial():
    d = _d("שילמתי 300")
    assert "partial" in d.tags and d.paid_agorot == 30000


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOO")
def test_end_to_end_owed_phrase(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 300 יותר ממה שהייתי חייב")
    assert "חלק (300" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_more_than_needed(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 300 יותר ממה שצריך")
    assert "חלק (300" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
