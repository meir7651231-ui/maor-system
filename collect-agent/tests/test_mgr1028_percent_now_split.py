"""מנהל 1028 (שארית 1027 (ו) · תיעוד מבקר 841): אחוז היום + היתרה מחר.

הבאג: «אשלם 50 אחוז היום והשאר מחר» ⇒ PROMISE ל-9.11 בלי תגים — בעל העסק קרא «התחייב/ה לשלם עד 9.11» כאילו הכול מחר,
והתשלום של היום אבד (המחלץ בוחר את «מחר» כמועד הראשון; אותו שורש כמו 1020 א, שתוקן רק לסכום / «חצי»).
עכשיו: אותו כרטיס כמו «אשלם 600 היום והשאר מחר» — חלקי + מועד ליתרה, המועד הראשון = היום.
"""
from dataclasses import replace
from datetime import date, timedelta

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(t, total=120000, today=None):
    ctx = build_ctx({"total": total, "name": "דנה כהן"})
    return respond(t, replace(ctx, today=today) if today else ctx)


TODAY = build_ctx({"total": 120000}).today
TOMORROW = TODAY + timedelta(days=1)


def test_fixture_tomorrow_is_not_saturday():
    assert TODAY == date(2026, 11, 8) and TOMORROW.weekday() != 5


@pytest.mark.parametrize("text,first", [
    ("אשלם 50 אחוז היום והשאר מחר", 60000),
    ("אשלם 50% היום והשאר מחר", 60000),
    ("אשלם 50% עכשיו והשאר מחר", 60000),
    ("אשלם חמישים אחוז היום ואת היתרה מחר", 60000),
    ("אשלם 50% היום ו-50% מחר", 60000),
    ("אשלם 30% היום ו-70% מחר", 36000),
    ("I'll pay 50% today and the rest tomorrow", 60000),
    ("I'll pay 50% now and the rest tomorrow", 60000),
    ("I'll pay 25 percent right now and 75% tomorrow", 30000),
    ("I can pay 50% today and the remainder tomorrow", 60000),
])
def test_percent_today_rest_tomorrow_is_partial_with_rest_date(text, first):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.stop == Stop.PAUSE
    assert d.promise_date == TODAY, d.promise_date
    assert {"partial_promise", "rest_promised", "now_split_promise"} <= set(d.tags), d.tags
    assert d.promised_agorot == first
    s = d.owner_summary
    assert "חלק מתוך 1,200 ₪" in s and f"הובטחה עד יום שני {TOMORROW.day}.{TOMORROW.month}" in s, s
    assert "נשארת פתוחה" not in s
    assert text.rstrip('.')[:20] in s   # הציטוט המקורי, לא הצורה הקנונית
    assert any("לוודא שהתקבלה" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", [
    "אשלם 50% היום ו-30% מחר",          # לא משלים
    "אשלם 50% היום ו-60% מחר",          # מעל 100%
    "אשלם 100% היום והשאר מחר",         # אין יתרה
    "אשלם 50% היום והשאר מחר?",         # שאלה
    "אשלם 50% היום והשאר אולי מחר",     # היסוס
    "אשלם 50% הנחה היום והשאר מחר",     # אחוז של הנחה
    "אשלם 50% היום והשאר מחר אם יאשרו לי",   # תנאי — לא כל ההודעה במסגרת
    "I'll pay 50% today and 30% tomorrow",
    "I'll pay 50% off today and the rest tomorrow",
])
def test_not_touched(text):
    d = _d(text)
    assert not {"rest_promised", "now_split_promise"} & set(d.tags), d.tags


def test_tomorrow_saturday_not_touched():
    # יום שישי ⇒ מחר שבת ⇒ כמו 1020 א: לא מנרמלים
    d = _d("אשלם 50% היום והשאר מחר", today=date(2026, 11, 13))
    assert "now_split_promise" not in d.tags


@pytest.mark.parametrize("text,tags", [
    ("אשלם 600 היום והשאר מחר", {"now_split_promise", "partial_promise", "rest_promised"}),
    ("אשלם חצי היום והשאר מחר", {"now_split_promise", "partial_promise", "rest_promised"}),
    ("אשלם רבע היום והשאר מחר", {"now_split_promise", "partial_promise", "rest_promised", "fraction_promise"}),
    ("אשלם 50% עכשיו והשאר ביום שישי", {"partial_promise", "rest_promised"}),
    ("אשלם 50% מחר והשאר ביום שישי", {"partial_promise", "rest_promised"}),
    ("אשלם 50% מחר", {"partial_promise"}),
])
def test_locked_unchanged(text, tags):
    assert set(_d(text).tags) == tags


def test_comma_form_was_already_right_and_stays():
    d = _d("אשלם 25% היום, והשאר מחר.")
    assert d.promise_date == TODAY and d.promised_agorot == 30000 and "rest_promised" in d.tags


def test_reply_and_pause_unchanged_semantics():
    d = _d("אשלם 50 אחוז היום והשאר מחר")
    assert d.reply and "%" not in d.reply and "600" not in d.reply


def test_odd_agorot_half_not_guessed_like_1012():
    # חוב אי-זוגי באגורות + 50% ⇒ לא מנחשים חצי (נעילת 1012 / 1027); 30% + 70% כן מחושב (מעוגל למטה, 1026)
    assert not _d("אשלם 50% היום והשאר מחר", total=120001).tags
    d = _d("אשלם 30% היום ו-70% מחר", total=120001)
    assert d.promised_agorot == 36000 and "rest_promised" in d.tags
