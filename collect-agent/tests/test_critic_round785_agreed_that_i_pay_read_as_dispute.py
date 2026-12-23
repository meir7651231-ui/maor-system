"""מבקר 785 · ZZZZZZZZZZZZZZZZZZZZ 🟠: «סיכמנו שאשלם ביום שישי» ⇒ 🔴 DISPUTE — הסכמה להסדר נקראת כמחלוקת.

הדפוס «(?:סיכמנו|סגרנו|הסכמנו|דיברנו) (?:על|ש|אחרת)» ב-DISPUTE (conversation.py ~1584) תופס כל «סיכמנו ש…»,
גם כשאחריו הבטחה: «סגרנו שאשלם ביום שישי», «סיכמנו שאשלם ביום שישי», «סגרנו שאשלם מחר», «סיכמנו שאעביר מחר»,
«סגרנו שאני משלמת בשישי» ⇒ «🔴 חולק/ת על החוב», בלי promise_date. ההבטחה אובדת והבעלים מקבל/ת התרעת-מחלוקת שקרית.
באנגלית («we agreed I'd pay Friday») ובעברית עם פסיק («כמו שסגרנו, אשלם ביום שישי») ⇒ PROMISE 13.11 — תקין.
מחלוקת אמיתית («לא סגרנו על הסכום הזה», «סגרנו על 800 לא 1200») ⇒ DISPUTE — בקרה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

AGREED = [("סגרנו שאשלם ביום שישי", "2026-11-13"), ("סיכמנו שאשלם ביום שישי", "2026-11-13"),
          ("סגרנו שאשלם מחר", "2026-11-09"), ("סיכמנו שאעביר מחר", "2026-11-09")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZZZ: «סיכמנו שאשלם ביום שישי» ⇒ DISPUTE")
@pytest.mark.parametrize(("text", "date"), AGREED)
def test_agreed_that_i_pay_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["we agreed I'd pay Friday", "כמו שסגרנו, אשלם ביום שישי"])
def test_control_agreed_promise(text):
    assert _d(text).intent is Intent.PROMISE


@pytest.mark.parametrize("text", ["לא סגרנו על הסכום הזה", "סגרנו על 800 לא 1200"])
def test_control_real_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
