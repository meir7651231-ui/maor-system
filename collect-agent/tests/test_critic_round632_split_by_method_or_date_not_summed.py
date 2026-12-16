"""מבקר 632 (CCCCCCCCCCCCCCC 🟠, תקיפת מנהל 844/630): סיכום «X ... ו-Y ...» תוקן רק לימים/«אתמול-היום».
חוב 1,200 ₪. «600 ביום ראשון ו-600 ביום שני» / «600 אתמול ו-600 היום» ⇒ 1,200 (תקין, 844).
אבל חלוקה לפי אמצעי תשלום, שעה או תאריך נשארת partial 600 והלקוח מקבל «חלק מהסכום» על תשלום מלא:
«שילמתי 600 בביט ו-600 בהעברה», «שילמתי 600 במזומן ו-600 בצ'ק», «שילמתי 600 בבוקר ו-600 בערב»,
«שילמתי 600 ב-1.12 ו-600 ב-1.1», «שילמתי 600 לפני שבוע ו-600 היום».
בקרות: ימים / אתמול-היום ⇒ 120000; «600 ביום ראשון» (יחיד) ⇒ partial; «פעמיים 700» ⇒ overpaid_claim.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

SPLITS = [
    "שילמתי 600 בביט ו-600 בהעברה",
    "שילמתי 600 במזומן ו-600 בצ'ק",
    "שילמתי 600 בבוקר ו-600 בערב",
    "שילמתי 600 ב-1.12 ו-600 ב-1.1",
    "שילמתי 600 לפני שבוע ו-600 היום",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCC: חלוקה לפי אמצעי/שעה/תאריך ⇒ partial 600")
@pytest.mark.parametrize("text", SPLITS)
def test_split_summed(text):
    d = _d(text)
    assert d.paid_agorot == 120000 and "partial" not in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.parametrize("text", ["שילמתי 600 ביום ראשון ו-600 ביום שני", "שילמתי 600 אתמול ו-600 היום"])
def test_control_day_split_fixed(text):
    assert _d(text).paid_agorot == 120000


def test_control_single_partial():
    assert "partial" in _d("שילמתי 600 ביום ראשון").tags


def test_control_twice_over():
    assert "overpaid_claim" in _d("שילמתי פעמיים 700").tags


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCC: מקצה לקצה — הלקוח מקבל «חלק מהסכום»")
def test_end_to_end_method_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 בביט ו-600 בהעברה")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_day_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ביום ראשון ו-600 ביום שני")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
