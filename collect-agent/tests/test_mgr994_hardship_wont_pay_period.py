"""מנהל 994 · מבקר 812 🟠 (משפחת 795): קושי + «לא אשלם» שמוגבל למועד / תקופה ⇒ קושי (CANT_PAY + הצעת פריסה),
לא «🔴 חולק/ת על החוב». סירוב בלי תקופה, «לעולם», טענה נוספת או קושי רגיש ⇒ נשארים כמו שהיו.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אין לי כסף, לא אשלם מחר", "אין לי כסף אז לא אשלם החודש", "אין לי כסף, לא אשלם השבוע", "אין לי כסף, לא אשלם היום",
    "אין לי כסף. לא אשלם מחר.", "אין לי כסף ולא אשלם מחר", "פיטרו אותי, לא אשלם השבוע",
    "I'm broke, I won't pay Friday", "I lost my job so I won't pay this month", "I'm broke and I won't pay Friday",
    "I'm broke, I'm not paying this month", "I lost my job, so I'm not paying this month",
    "לא אשלם מחר, אין לי כסף", "I won't pay Friday, I'm broke",
])
def test_hardship_with_period_refusal_is_cant_pay(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and not d.secondary, (d.intent, d.secondary)
    assert "hardship_wont_pay_period" in d.tags and "sensitive" not in d.tags
    assert d.stop is Stop.PAUSE and d.promise_date is None
    assert "חולק" not in (d.owner_summary or "") and "לא מחלוקת" in d.owner_summary
    assert text.strip()[:20] in d.owner_summary   # הציטוט לבעל העסק הוא ההודעה המלאה


def test_reply_same_as_plain_hardship():
    assert _d("אין לי כסף, לא אשלם מחר").reply == _d("אין לי כסף").reply
    assert _d("I'm broke, I won't pay Friday").reply == _d("I'm broke").reply


# נשאר מחלוקת: בלי תקופה, «לעולם / ever», תוספת אחרי התקופה, טענה נוספת, קושי רגיש, סירוב לבדו
@pytest.mark.parametrize("text", [
    "אין לי כסף, לא אשלם", "I'm broke, I won't pay", "אין לי כסף אז לא אשלם", "אין לי כסף, לא אשלם לעולם",
    "I'm broke, I won't pay ever", "I'm broke, I won't pay you", "I'm broke, I won't pay for sure",
    "I'm broke, I won't pay tomorrow or ever", "אין לי כסף, לא אשלם מחר וגם לא אחר כך",
    "אין לי כסף, לא אשלם מחר, החוב לא שלי", "לא אשלם מחר, החוב לא שלי", "she has cancer, I won't pay this month",
    "לא אשלם מחר", "I won't pay Friday", "לא אשלם החודש", "I won't pay this month", "לא אשלם בכלל", "I won't pay",
])
def test_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and "hardship_wont_pay_period" not in d.tags, (d.intent, d.tags)


# לא השתנה: קושי רגיל, קושי + הבטחה (990 / 992)
@pytest.mark.parametrize("text,intent", [
    ("אין לי כסף", Intent.CANT_PAY), ("אין לי כסף, לא אוכל לשלם מחר", Intent.CANT_PAY),
    ("I have no money, I won't be paying this week", Intent.CANT_PAY),
    ("I'm broke. I can't pay Friday", Intent.CANT_PAY),
    ("אין לי כסף, אשלם מחר", Intent.PROMISE), ("I'm broke but I'll pay Friday", Intent.PROMISE),
])
def test_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent and "hardship_wont_pay_period" not in d.tags
