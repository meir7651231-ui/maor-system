"""מנהל 874 (שארית 873, מבקר 657): פועל-עצירה + שם של הודעה כמושא ישיר ⇒ היה «לא ברור», והתזכורות נמשכו.

באג: «תפסיקו spam», «תפסיקו את ההודעות», «תפסיקו מיילים», «די עם ה-sms», «נמאס מה-spam שלכם» ⇒ UNKNOWN בלי עצירה
(נתפסו רק «תפסיקו לשלוח…», «תפסיקו (עם ה)ספאם», «תפסיקו כבר עם ההודעות»). בקשת הסרה שלא כובדה = חוק התקשורת §30א.
עכשיו: הסרה לצמיתות. «די» / «מספיק» ככמת («קיבלתי מספיק הודעות») ושלילה («אל תפסיקו את ההודעות») — לא הסרה.
"""
from __future__ import annotations

import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "תפסיקו spam", "תפסיקו את ה-spam", "תפסיקו עם ה-spam", "די spam", "די עם ה-spam", "מספיק spam",
    "תפסיקו sms", "תפסיקו את ה-SMS", "תפסיקו messages", "תפסיקו עם ה-messages", "תפסיקו עם ה-emails",
    "תפסיקו whatsapp", "תפסיקו הודעות", "תפסיקו את ההודעות", "תפסיקו את כל ההודעות האלה", "תפסיקו מיילים",
    "תפסיקו את המיילים", "הפסיקו את התזכורות", "תפסיק את המסרונים", "די כבר הודעות", "no more הודעות",
    "תפסיקו לספאם אותי", "נמאס מה-spam שלכם", "נמאס לי מההודעות",
])
def test_stop_plus_message_noun_is_opt_out(text):
    d = _d(text)
    assert d.intent.value == "opt_out"
    assert d.stop is Stop.PERMANENT
    assert d.auto_send is False


@pytest.mark.parametrize("text", [
    "אשלם מחר, תפסיקו את ההודעות", "שילמתי כבר, די עם ה-sms", "שילמתי כבר, די הודעות",
    "הסכום לא נכון ותפסיקו את ההודעות",
])
def test_mixed_message_still_stops_permanently(text):
    """בקשת ההסרה לצד כוונה אחרת — ההסרה גוברת על השהיה זמנית."""
    assert _d(text).stop is Stop.PERMANENT


@pytest.mark.parametrize("text", [
    "אל תפסיקו את ההודעות", "אל תפסיקו spam", "לא להפסיק את התזכורות",          # שלילה
    "קיבלתי מספיק הודעות, אשלם מחר", "לא קיבלתי מספיק הודעות", "אני מקבל די הודעות",   # כמת
    "יש לי מספיק מיילים מכם, שלחו חשבונית", "כדי הודעות",
    "תפסיקו את השירות", "תפסיקו את המנוי", "תפסיקו את החיוב",                   # מושא שאינו הודעה
    "ההודעות שלכם הגיעו ל-spam", "זה spam?", "די, שילמתי",
    "תפסיקו עם ההטרדות",                                                       # תלונת הטרדה = השהיה + כרטיס (807)
    "כבר שילמתי, תפסיקו את התזכורות על החשבונית הזאת",                         # היקף של חשבונית אחת (מבקר 143)
    "תפסיקו את ההודעות לגבי חשבונית 1234", "תפסיקו את התזכורות של החשבונית הישנה",
])
def test_controls_are_not_opt_out(text):
    d = _d(text)
    assert d.intent.value != "opt_out"
    assert d.stop is not Stop.PERMANENT


@pytest.mark.parametrize("text", ["אם אשלם מחר תפסיקו את ההודעות?", "תפסיקו את ההודעות אם אשלם מחר?"])
def test_conditional_question_stays_as_before(text):
    """«אם אשלם, תפסיקו?» = שאלה על תנאי (678), לא בקשת הסרה — גם בצורה החדשה."""
    d = _d(text)
    assert d.stop is not Stop.PERMANENT
    assert "stop_after_pay_q" in d.tags
