"""מנהל 1030 · מבקר 843 (GGGGGGGGGGGGGGGGGGGGGGG 🟠): שני תשלומים חלקיים שיחד אינם מכסים את היתרה.

היה: «אשלם 300 מחר ו-300 ביום שישי» ⇒ «היתרה 900 ₪ נשארת פתוחה» — ה-300 של יום שישי אבד; «אשלם רבע מחר ורבע ביום
שישי» ⇒ הבטחה בלי תגים כאילו הכול מחר; «אשלם 800 מחר ו-800 ביום שישי» ⇒ «היתרה 400 פתוחה» בלי אזהרה.
עכשיו: התשלום השני והמועד שלו בכרטיס + `second_partial_promised`; סכום כולל מעל היתרה ⇒ ⚠️ + `parts_over_balance`.
הסיווג, המועד הראשון, ההשהיה, promised_agorot והמענה ללקוח לא משתנים.
"""
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,first,second,rest", [
    ("אשלם 300 מחר ו-300 ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם 300 מחר ו 300 ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם 300 שקל מחר ועוד 300 שקל ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם 300 מחר ועוד 500 ביום שישי", "300 ₪", "500 ₪", "400 ₪"),
    ("I'll pay 300 tomorrow and 300 on Friday", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם רבע מחר ורבע ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם שליש מחר ושליש ביום שישי", "400 ₪", "400 ₪", "400 ₪"),
    ("אשלם 25% מחר ו-25% ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם 50% מחר ו-30% ביום שישי", "600 ₪", "360 ₪", "240 ₪"),
    ("אשלם חצי מחר ורבע ביום שישי", "600 ₪", "300 ₪", "300 ₪"),
    ("I'll pay a quarter tomorrow and a quarter on Friday", "300 ₪", "300 ₪", "600 ₪"),
])
def test_second_partial_in_card(text, first, second, rest):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == date(2026, 11, 9)
    assert {"partial_promise", "second_partial_promised"} <= set(d.tags)
    assert "rest_promised" not in d.tags and "parts_over_balance" not in d.tags
    assert f"התחייב/ה לשלם {first} (חלק מתוך 1,200 ₪; עוד {second} הובטחו עד יום שישי 13.11; " \
           f"היתרה {rest} נשארת פתוחה) עד יום שני 9.11" in d.owner_summary
    assert f"תשלום שני של {second} הובטח עד יום שישי 13.11 — לוודא שהתקבל" in d.owner_actions
    assert "לברר מתי תשולם היתרה" in d.owner_actions


def test_promised_agorot_stays_first_part():
    assert _d("אשלם 300 מחר ו-300 ביום שישי").promised_agorot == 30000
    assert _d("אשלם רבע מחר ורבע ביום שישי").promised_agorot == 30000


@pytest.mark.parametrize("text,total_txt", [
    ("אשלם 800 מחר ו-800 ביום שישי", "1,600 ₪"),
    ("אשלם 300 מחר ו-900.50 ביום שישי", "1,200.50 ₪"),
])
def test_two_parts_over_balance_warned(text, total_txt):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == date(2026, 11, 9)
    assert {"partial_promise", "second_partial_promised", "parts_over_balance"} <= set(d.tags)
    assert f"⚠️ שני הסכומים יחד ({total_txt}) גבוהים מיתרת החוב" in d.owner_summary
    assert "נשארת פתוחה" not in d.owner_summary
    assert "לברר מתי תשולם היתרה" not in d.owner_actions
    assert any("שני הסכומים יחד גבוהים מיתרת החוב" in a for a in d.owner_actions)


def test_reply_and_pause_same_as_single_partial():
    a, b = _d("אשלם 300 מחר ו-300 ביום שישי"), _d("אשלם 300 מחר")
    assert (a.reply, a.pause_until, a.stop, a.next_state, a.auto_send) == \
           (b.reply, b.pause_until, b.stop, b.next_state, b.auto_send)


# לא נוגעים: שאלה, היסוס, מטבע אחר, שלושה חלקים, מועד שני לא-מאוחר, מספר שאינו סכום
@pytest.mark.parametrize("text", [
    "אשלם 300 מחר ו-300 ביום שישי?",
    "אשלם 300 מחר ואולי 300 ביום שישי",
    "אשלם 300 מחר ו-300 דולר ביום שישי",
    "אשלם 300 מחר, 300 ביום שישי ו-300 ביום ראשון",
    "אשלם 300 ביום שישי ו-300 מחר",
    "אשלם 300 היום ו-300 מחר",
    "אשלם 300 מחר ו-20 דקות אחרי זה אתקשר ביום שישי",
    "אשלם 300 מחר",
    "אשלם רבע מחר",
])
def test_not_touched(text):
    d = _d(text)
    assert not {"second_partial_promised", "second_partial_over_limit", "parts_over_balance"} & set(d.tags)
    assert "הובטחו עד" not in d.owner_summary


# 1012 / 1027 — חלק שני שמשלים את כל היתרה ⇒ בדיוק כמו קודם
@pytest.mark.parametrize("text", [
    "אשלם 300 מחר והשאר ביום שישי",
    "אשלם 300 מחר ו-900 ביום שישי",
    "אשלם רבע מחר ושלושה רבעים ביום שישי",
    "אשלם חצי מחר וחצי ביום שישי",
    "אשלם 50% מחר ו-50% ביום שישי",
])
def test_whole_rest_unchanged(text):
    d = _d(text)
    assert "rest_promised" in d.tags and "second_partial_promised" not in d.tags
    assert "הובטחה עד יום שישי 13.11" in d.owner_summary
