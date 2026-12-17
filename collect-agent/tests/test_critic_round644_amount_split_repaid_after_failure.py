"""מבקר 644 (OOOOOOOOOOOOOOO 🟡, תקיפת מנהל 857/642 ו-848): «חזר אבל העברתי שוב» תוקן רק לשברים.
חוב 1,200 ₪. «שילמתי חצי וחצי חזר אבל העברתי שוב» ⇒ fraction_split מלא (תקין, 857); «שילמתי 1200 בצ'ק שחזר אבל
העברתי שוב» ⇒ מלא (תקין). אבל בחלוקת סכומים: «שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב», «…בכרטיס שנדחה אבל
שילמתי שוב», «…שחזר, אחר כך העברתי שוב», «שילמתי 600 ו-600 שחזר אבל העברתי שוב» ⇒ partial 600, והלקוח מקבל
«חלק מהסכום (600 ₪)» על תשלום מלא.
בקרות: «חצי וחצי חזר אבל העברתי שוב» בלי partial; «600 בביט ו-600 בצ'ק שחזר» ⇒ paid_part_failed;
«1200 בצ'ק שחזר אבל העברתי שוב» ⇒ 120000.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOO: חלוקת סכומים ששולמה מחדש ⇒ partial 600")
@pytest.mark.parametrize("text", [
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב",
    "שילמתי 600 בביט ו-600 בכרטיס שנדחה אבל שילמתי שוב",
    "שילמתי 600 בביט ו-600 בצ'ק שחזר, אחר כך העברתי שוב",
    "שילמתי 600 ו-600 שחזר אבל העברתי שוב",
])
def test_repaid_split_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.paid_agorot, d.tags)


def test_control_fraction_repaid():
    assert "partial" not in _d("שילמתי חצי וחצי חזר אבל העברתי שוב").tags


def test_control_failed_part():
    assert "paid_part_failed" in _d("שילמתי 600 בביט ו-600 בצ'ק שחזר").tags


def test_control_single_repaid():
    assert _d("שילמתי 1200 בצ'ק שחזר אבל העברתי שוב").paid_agorot == 120000


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOO: מקצה לקצה — «חלק מהסכום (600 ₪)»")
def test_end_to_end_repaid(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_fraction_repaid(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי וחצי חזר אבל העברתי שוב")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
