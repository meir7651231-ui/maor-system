"""מנהל 478 (מבקר 297🟡+ℹ️, חיבורים): המסנן סופר אורך SMS ביחידות UTF-16 כמו הספק, וכרטיס שגיאת שליחה קריא."""
from __future__ import annotations

from app import compliance
from app.channels import _attempts_text
from app.integrations.base import SendResult
from app.integrations.notifier import DeliveryReport
from app.integrations.sms import MAX_SEGMENTS
from app.integrations.sms import sms_segments as provider_segments


def test_units_count_emoji_as_two():
    assert compliance.sms_units("א😊") == 3
    assert compliance.sms_units("שלום") == 4


def test_filter_agrees_with_provider_at_reply_cap():
    """כל טקסט שהמסנן מאשר בתקרת התשובה — הספק מקבל (≤ MAX_SEGMENTS)."""
    for emoji in range(0, 20):
        body = "😊" * emoji + "א" * (compliance.SMS_REPLY_MAX - 2 * emoji)
        assert compliance.sms_units(body) == compliance.SMS_REPLY_MAX
        assert "sms_too_long" not in compliance.violations(body, compliance.Rules(business=""))
        assert provider_segments(body)[1] <= MAX_SEGMENTS
        over = body + "😊"
        assert "sms_too_long" in compliance.violations(over, compliance.Rules(business=""))


def test_segments_match_provider_for_ucs2():
    for t in ["א" * 70, "א" * 69 + "😊", "א" * 134, "א" * 130 + "😊😊😊"]:
        assert compliance.sms_segments(t) == provider_segments(t)[1], t


def test_conversation_fits_sms_uses_units():
    from datetime import date

    from app.conversation import Context
    ctx = Context(today=date(2026, 11, 28), business="ס", customer_name="דנה")
    plain = "א" * (compliance.SMS_REPLY_MAX - 10)
    assert ctx.fits_sms(plain)
    assert not ctx.fits_sms("😊" * ((compliance.SMS_REPLY_MAX - 10) // 2 + 6))


def test_attempts_text_is_readable():
    rep = DeliveryReport(False, [SendResult(False, "019", "sms", True, error="הודעה ארוכה מדי: 5 חלקים (מקס׳ 4)"),
                                 SendResult(False, "inforu", "sms", True)])
    t = _attempts_text(rep)
    # הכרעת ראש צוות 8.12: תפקיד הספק, לא שמו (השם — ב-internal=True, ליומן השרת)
    assert "{'provider'" not in t and "ספק ה-SMS (SMS): הודעה ארוכה מדי" in t and "ערוץ הגיבוי (SMS): לא התקבל" in t
    assert "019" not in t and "inforu" not in t
    assert "019 (SMS): הודעה ארוכה מדי" in _attempts_text(rep, internal=True)
    assert _attempts_text(DeliveryReport(False, [])) == "לא הוגדר ספק לערוץ הזה"
