"""מנהל 707 · מבקר 459 🔴 TTTTTTTT — ניסוחי חדלות פירעון / הפטר / פירוק בגוף ראשון ⇒ insolvency + דחוף + השהיה,
בלי קישור תשלום ובלי הצעת פריסה. צד שלישי שלא שילם («הלקוח שלי בפירוק ולא שילם לי») ודומי-צליל («להפטר מהחוב»,
«ההפטרה», «פירוק נישואין») — לא מתויגים.
"""
from datetime import date

import pytest

from app.conversation import Context, Escalation, Intent, OwnerPolicy, Stop, respond

LINK = "https://pay.example/x"
CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link=LINK, policy=OwnerPolicy(approval_mode="safe_auto"))

TAGGED = [
    "הוכרזתי פושט רגל", "הוכרזתי כפושטת רגל", "הוכרזנו פושטי רגל", "פשטתי את הרגל", "פשטנו את הרגל",
    "הוכרזתי חדל פירעון", "הוכרזתי חדלת פירעון", "אני חדל פירעון", "אנחנו כבר חדלי פירעון",
    "מונה לי נאמן", "מינו לי נאמן", "מונה לנו כונס", "מינו לנו מפרק", "מונה לי מנהל מיוחד",
    "יש לי צו הפטר", "קיבלתי הפטר מחובות", "קיבלתי צו הפטר", "ניתן לי הפטר לפני שנה, החוב נמחק",
    "אנחנו אחרי הפטר", "אני כבר לאחר צו הפטר",
    "החברה שלי בפירוק", "העסק שלי בכינוס נכסים", "העסק שלנו בהליכי פירוק", "החברה שלנו נמצאת בפירוק",
    "אני בכינוס נכסים", "העמותה שלנו בהקפאת הליכים", "שלום, רציתי לעדכן שהחברה שלי בפירוק",
    "רק שתדעו שהוכרזתי פושט רגל", "וקיבלתי הפטר",
]

NOT_TAGGED = [
    "הלקוח שלי פשט רגל ולא שילם לי", "החברה שלי בפירוק ולא שילמה לי", "הלקוח שלי בפירוק ולא שילם לי",
    "רוצה להפטר מהחוב, אשלם היום", "קראתי את ההפטרה בשבת", "אני בפירוק נישואין", "אנחנו בפירוק שיתוף בדירה",
    "אשלם מחר", "שמונה לי תור לרופא", "שיש לי הפתעה, שילמתי",
    "הנאמן שלי בבנק אמר שההעברה יצאה", "אני נאמן למילה שלי, אשלם ביום ראשון",
]


@pytest.mark.parametrize("text", TAGGED)
def test_tagged_urgent_paused_no_link_no_plan(text):
    d = respond(text, CTX)
    assert "insolvency" in d.tags and "sensitive" in d.tags
    assert d.escalate is Escalation.URGENT and d.stop is Stop.PAUSE
    assert Intent.CANT_PAY in (d.intent, *getattr(d, "secondary", ()))
    reply = d.reply or ""
    assert LINK not in reply and "פריסה" not in reply and "תשלומים" not in reply


@pytest.mark.parametrize("text", NOT_TAGGED)
def test_not_tagged(text):
    assert "insolvency" not in respond(text, CTX).tags


def test_old_forms_unchanged():
    for text in ("פשטתי רגל", "אני בהליך פשיטת רגל", "הכריזו עליי כפושט רגל", "יש לי כונס נכסים"):
        d = respond(text, CTX)
        assert "insolvency" in d.tags and d.escalate is Escalation.URGENT
