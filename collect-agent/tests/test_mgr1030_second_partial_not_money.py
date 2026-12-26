"""מנהל 1030 · על גבי גבי מנוע (מבקר 843, `_second_partial_843`): מספר בפסוקית השנייה שאינו כסף לא נקרא כתשלום שני.

היה (מיד אחרי 843): «אשלם 300 מחר ו-20 דקות אחרי זה אתקשר ביום שישי» ⇒ «ועוד 20 ₪ עד יום שישי 13.11; היתרה 880 ₪
נשארת פתוחה» + `second_partial_promised` — בעל העסק קורא התחייבות שלא ניתנה. משך / שעה / כמות ⇒ הכרטיס נשאר כמו
לפני 843 («היתרה 900 ₪ נשארת פתוחה»). תשלום שני אמיתי ⇒ בדיוק כמו ב-843.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם 300 מחר ו-20 דקות אחרי זה אתקשר ביום שישי",
    "אשלם 300 מחר ואתקשר ב-5 ביום שישי",
    "אשלם 300 מחר ואתקשר בשעה 5 ביום שישי",
    "אשלם 300 מחר ואשלח 2 חשבוניות ביום שישי",
    "I'll pay 300 tomorrow and call you at 5 on Friday",
    "I'll pay 300 tomorrow and call for 20 minutes on Friday",
])
def test_non_money_number_is_not_second_payment(text):
    d = _d(text)
    assert "second_partial_promised" not in d.tags, (d.tags, d.owner_summary)
    assert "ועוד" not in d.owner_summary.split("ההודעה:")[0]
    if d.intent is Intent.PROMISE and "partial_promise" in d.tags:
        assert "היתרה 900 ₪ נשארת פתוחה" in d.owner_summary


@pytest.mark.parametrize(("text", "second"), [
    ("אשלם 300 מחר ו-300 ביום שישי", "300 ₪"),
    ("אשלם 300 מחר ועוד 500 ביום שישי", "500 ₪"),
    ("אשלם 300 שקל מחר ועוד 300 שקל ביום שישי", "300 ₪"),
    ("I'll pay 300 tomorrow and 300 on Friday", "300 ₪"),
    ("I'll pay 300 tomorrow and another 200 on Friday", "200 ₪"),
])
def test_real_second_payment_unchanged(text, second):
    d = _d(text)
    assert d.intent is Intent.PROMISE and {"partial_promise", "second_partial_promised"} <= set(d.tags)
    assert f"ועוד {second} עד יום שישי 13.11" in d.owner_summary
