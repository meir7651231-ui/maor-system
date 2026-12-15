"""מנהל 817 · סגירת מבקר 606 (CCCCCCCCCCCCCC): «עדיף שלא תפנו אליי» מזוהה בהרכבה מבנית —
[רצון מסויג] + [שלילה / הפסקה] + [פנייה אליי / קבלת הודעות] — ולא רק ברשימת ניסוחים.
הבאג: ניסוח טבעי מחוץ לרשימה ⇒ כרטיס בלי השהיה ⇒ התזכורות ממשיכות אחרי שהלקוחה ביקשה שלא יפנו אליה.
בקרות שליליות: העדפת אופן תשלום, פנייה לצד שלישי, «לא קיבלתי הודעות», ו«rather not come in, text me» לא נבלעים.
"""
import pytest

from app.conversation import Stop, _soft_no_contact, respond
from evals.harness import build_ctx

VARIANTS = [
    "I'd really prefer you didn't text me", "I would rather you stopped calling me",
    "I'd like you to stop emailing me", "I wish you wouldn't message me",
    "I'd appreciate not being contacted", "it would be great if you didn't call me",
    "I'd rather not get these reminders", "I'm no longer interested in receiving your texts",
    "not interested in these messages", "I'd prefer not to hear from you",
    "לא מתאים לי שתתקשרו אליי", "לא נוח לי שתכתבו לי", "אני לא רוצה יותר לקבל הודעות",
    "לא מעוניין בתזכורות", "לא בא לי לשמוע מכם", "ממש לא בא לי שתשלחו לי",
]

NOT_NO_CONTACT = [
    "I'd rather pay by card", "I'd rather not come in, can you text me the link?",
    "I didn't get these messages", "I'd like you to call me tomorrow", "I'm not interested in paying",
    "I'd prefer to get reminders by email", "לא רוצה שתתקשרו לבעלי", "לא קיבלתי הודעות",
    "לא בא לי לשלם עכשיו", "אני רוצה שתתקשרו אליי", "לא מתאים לי לשלם השבוע",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", VARIANTS)
def test_structural_variants_pause(text):
    d = _d(text)
    if d.stop == Stop.PERMANENT:      # ניסוח שהמנוע כבר קורא כהסרה מפורשת — חמור יותר מהשהיה, תקין
        return
    assert d.stop == Stop.PAUSE and d.pause_until is None and "soft_no_contact" in d.tags, (d.intent, d.stop, d.tags)


@pytest.mark.parametrize("text", NOT_NO_CONTACT)
def test_negative_controls(text):
    assert not _soft_no_contact(text.lower())
    assert "soft_no_contact" not in _d(text).tags
