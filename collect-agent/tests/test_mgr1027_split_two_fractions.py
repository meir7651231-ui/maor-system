"""מנהל 1027 · מבקר 840 (DDDDDDDDDDDDDDDDDDDDDDD) + שארית 1026 (ב): הבטחה מפוצלת כששני החלקים נכתבו כשבר / אחוז.

הבאג: «אשלם רבע מחר ושלושה רבעים ביום שישי» / «אשלם 50% מחר ו-50% ביום שישי» / «אשלם 50% מחר והשאר ביום שישי» ⇒
PROMISE בלי תגים — בעל העסק קרא «התחייב/ה לשלם עד 9.11» כאילו כל ה-1,200 ₪ מחר, ומועד החלק השני (13.11) אבד.
התיקון: החלק הראשון נקרא מהפסוקית הראשונה (מסגרת 1024 / 1026), והחלק השני נחשב «כל היתרה» רק כשהוא שבר / אחוז אחד
שמשלים בדיוק ל-1. לא משלים / היסוס / אחוז של הנחה ⇒ לא נוגעים (כמו קודם).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,first,rest", [
    ("אשלם רבע מחר ושלושה רבעים ביום שישי", 30000, "900 ₪"),
    ("אשלם שליש מחר ושני שלישים ביום שישי", 40000, "800 ₪"),
    ("אשלם שני שליש מחר ושליש ביום שישי", 80000, "400 ₪"),
    ("I'll pay a third tomorrow and two thirds on Friday", 40000, "800 ₪"),
    ("I'll pay a quarter tomorrow and three quarters on Friday", 30000, "900 ₪"),
    ("אשלם 50% מחר ו-50% ביום שישי", 60000, "600 ₪"),
    ("אשלם 25% מחר ו-75% ביום שישי", 30000, "900 ₪"),
    ("אשלם 50% מחר והשאר ביום שישי", 60000, "600 ₪"),
    ("אשלם 25% מחר ואת היתרה ביום שישי", 30000, "900 ₪"),
    ("I'll pay 30% tomorrow and 70% on Friday", 36000, "840 ₪"),
    ("I'll pay 50% tomorrow and the rest on Friday", 60000, "600 ₪"),
    ("אשלם חצי מחר ו-50% ביום שישי", 60000, "600 ₪"),
    ("אשלם 50% מחר וחצי ביום שישי", 60000, "600 ₪"),
    ("אשלם רבע מחר ו-75% ביום שישי", 30000, "900 ₪"),
])
def test_split_in_fractions_or_percent_keeps_both_parts(text, first, rest):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert {"partial_promise", "rest_promised"} <= set(d.tags), d.tags
    assert d.promised_agorot == first
    assert f"היתרה {rest} הובטחה עד יום שישי 13.11" in d.owner_summary, d.owner_summary
    assert "נשארת פתוחה" not in d.owner_summary
    assert "9.11" in d.owner_summary          # המועד הראשון וההשהיה לא משתנים
    assert any("לוודא שהתקבלה" in a for a in d.owner_actions)
    assert "לברר מתי תשולם היתרה" not in d.owner_actions


def test_rounding_first_part_down_rest_gets_the_agora():
    d = _d("אשלם שליש מחר ושני שלישים ביום שישי", total=100000)
    assert d.promised_agorot == 33333
    assert "היתרה 666.67 ₪ הובטחה" in d.owner_summary, d.owner_summary


@pytest.mark.parametrize("text", [
    "אשלם רבע מחר ורבע ביום שישי",                    # לא משלים — שארית 1024 (א)
    "אשלם 50% מחר ו-30% ביום שישי",
    "אשלם שליש מחר ושלושה רבעים ביום שישי",           # יותר מהחוב
    "אשלם רבע מחר ושלושה רבעים אולי ביום שישי",       # היסוס בחלק השני
    "אולי אשלם רבע מחר ושלושה רבעים ביום שישי",       # היסוס בחלק הראשון
    "אשלם 50% מחר ו-50% הנחה ביום שישי",              # אחוז של הנחה
    "אשלם רבע מחר ושלושה רבעים בעוד רבע שעה",         # שני שברים בפסוקית השנייה
    "אשלם רבע מחר ושלושה רבעים ביום שישי?",           # שאלה
    "אשלם רבע ביום שישי ושלושה רבעים מחר",            # המועד השני לא מאוחר מהראשון
])
def test_not_touched(text):
    d = _d(text)
    assert "rest_promised" not in d.tags and "rest_promise_over_limit" not in d.tags, (d.tags, d.owner_summary)


@pytest.mark.parametrize("text,tags", [
    ("אשלם רבע מחר והשאר ביום שישי", {"partial_promise", "rest_promised"}),     # 1024
    ("אשלם חצי מחר וחצי ביום שישי", {"partial_promise", "rest_promised"}),      # 1012
    ("אשלם 300 מחר ו-900 ביום שישי", {"partial_promise", "rest_promised"}),     # 1012
    ("אשלם 50% מחר", {"partial_promise"}),                                       # 1026
    ("אשלם רבע מחר", {"partial_promise"}),                                       # 1024
])
def test_existing_behaviour_locked(text, tags):
    d = _d(text)
    assert {t for t in d.tags if t in {"partial_promise", "rest_promised"}} == tags, d.tags


def test_second_part_beyond_defer_limit_is_not_auto_approved():
    d = _d("אשלם רבע מחר ושלושה רבעים ב-1.3.2027")
    if "rest_promised" in d.tags or "rest_promise_over_limit" in d.tags:
        assert "rest_promise_over_limit" in d.tags and "לא אישרתי" in d.owner_summary, d.owner_summary
