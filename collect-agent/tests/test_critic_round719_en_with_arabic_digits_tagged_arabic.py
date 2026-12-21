"""מבקר 719 (LLLLLLLLLLLLLLLLLL 🟠): הודעה אנגלית עם ספרות ערביות-הודיות ⇒ «השיב/ה בערבית», והטענה אובדת.
«שילמתי ٣٠٠» (עברית) ⇒ partial 300 תקין. אבל באנגלית: «I paid ٣٠٠», «I paid ۳۰۰» (פרסיות), «paid ١٢٠٠»,
«I paid ٣٠٠ shekels», «I'll pay ٣٠٠ tomorrow» ⇒ UNKNOWN + foreign_language + lang:ar — בעל העסק מקבל
«🌐 דנה כהן השיב/ה בערבית: … האוטומציה נעצרה; נדרש מענה אישי», בלי זיהוי תשלום/הבטחה ובלי סכום.
בקרות: «שילמתי ٣٠٠» ⇒ partial 30000; «אשלם ٣٠٠ מחר» ⇒ PROMISE; «I paid ３００» (רוחב-מלא) ⇒ partial 30000;
«دفعت ٣٠٠» (ערבית אמיתית) ⇒ foreign_language.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLL: אנגלית + ספרות ערביות ⇒ «בערבית»")
@pytest.mark.parametrize("text", ["I paid ٣٠٠", "I paid ۳۰۰", "paid ١٢٠٠", "I paid ٣٠٠ shekels",
                                  "I'll pay ٣٠٠ tomorrow"])
def test_english_arabic_digits_not_arabic(text):
    d = _d(text)
    assert "foreign_language" not in d.tags and "בערבית" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLL")
def test_english_arabic_digits_amount():
    assert _d("I paid ٣٠٠").paid_agorot == 30000


@pytest.mark.parametrize("text,amt", [("שילמתי ٣٠٠", 30000), ("I paid ３００", 30000), ("I paid 300", 30000)])
def test_control_amounts(text, amt):
    assert _d(text).paid_agorot == amt


def test_control_real_arabic():
    assert "foreign_language" in _d("دفعت ٣٠٠").tags


def test_control_hebrew_promise_arabic_digits():
    assert _d("אשלם ٣٠٠ מחר").intent.name == "PROMISE"


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLLLLL")
def test_end_to_end_en_arabic_digits(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid ٣٠٠")
    assert "בערבית" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_hebrew_arabic_digits(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי ٣٠٠")
    assert "חלק (300" in (out.get("owner_summary") or "").split("ההודעה:")[0]
