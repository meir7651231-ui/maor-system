"""מבקר סבב 459 · SSSSSSSS ✓ (מנהל 705: מי שאיפס מהמסך נרשם כמחזיק הפרטים, users.creds_by, והקשר לא מתיישן) — עומד.
תחום חדש — ניסוחי חדלות פירעון שלא מזוהים:
TTTTTTTT — ר-6: חדלות פירעון ⇒ insolvency + דחוף + השהיה (בלי הצעת פריסה / קישור תשלום). אבל צורות נפוצות נופלות
ל-UNKNOWN / CANT_PAY בלי התגית ⇒ התזכורות ממשיכות או נשלחת הצעת פריסה לחייב בהליך / אחרי **הפטר** (החוב בוטל בצו):
«הוכרזתי פושט רגל» (בלי «צו פתיחת הליכים»), «פשטתי את הרגל» (עם «את»), «מונה לי נאמן», «יש לי צו הפטר»,
«קיבלתי הפטר מחובות», «החברה שלי בפירוק», «העסק שלי בכינוס נכסים» (רק «כונס נכסים» מזוהה; באנגלית liquidation כן).
בעלים: גבי מנוע · `app/conversation.py` → `_INSOLVENCY_TAG` (+ RX של CANT_PAY, מנהל 285).
בקרות: «אני בהליך פשיטת רגל» מתויג; «הלקוח שלי פשט רגל ולא שילם לי» (צד שלישי) לא.
"""
from datetime import date

import pytest

from app.conversation import Context, Escalation, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

MISSED = ["הוכרזתי פושט רגל", "פשטתי את הרגל", "מונה לי נאמן", "יש לי צו הפטר", "קיבלתי הפטר מחובות",
          "החברה שלי בפירוק", "העסק שלי בכינוס נכסים"]


@pytest.mark.xfail(strict=True, reason="TTTTTTTT: ניסוח חדלות פירעון לא מתויג insolvency")
@pytest.mark.parametrize("text", MISSED)
def test_insolvency_forms_tagged_urgent(text):
    d = respond(text, CTX)
    assert "insolvency" in d.tags and d.escalate is Escalation.URGENT


def test_control_known_form_tagged():
    d = respond("אני בהליך פשיטת רגל", CTX)
    assert "insolvency" in d.tags and d.escalate is Escalation.URGENT


def test_control_third_party_not_insolvency():
    assert "insolvency" not in respond("הלקוח שלי פשט רגל ולא שילם לי", CTX).tags
