"""מנהל 889 (מבקר 670 OOOOOOOOOOOOOOOO 🟠, שארית 887): כסף שיגיע רק בחודש הבא + יום בחודש בספרות.
היום 8.11.2026. לפני התיקון: «בחודש הבא יהיה לי כסף, אשלם ב-10» ⇒ 10.11, «החודש אין לי כסף, אשלם ב-20» ⇒ 20.11 —
מועד שלפני שיש ללקוח כסף, והתזכורת הבאה יוצאת מוקדם מדי. עכשיו היום נרשם בחודש הבא (ומעל `max_defer_days` ⇒
עד התקרה 22.11, והמועד המבוקש עולה לבעל העסק — q21-19, לא שונה).
"""
from datetime import date

import pytest

from app.conversation import _FINALS, _money_window_887, _numeric_day_in_money_month_889, respond
from evals.harness import build_ctx

TODAY = date(2026, 11, 8)


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,shown", [
    ("בחודש הבא יהיה לי כסף, אשלם ב-10", "10.12"),
    ("בחודש הבא יהיה לי כסף, אשלם ב-10 לחודש", "10.12"),
    ("רק בחודש הבא יהיה לי כסף, אשלם ב10", "10.12"),
    ("בחודש הבא יהיה לי כסף, אשלם ב-5", "5.12"),
    ("בחודש הבא אקבל משכורת, אשלם ב-20", "20.12"),
    ("בחודש הבא אקבל משכורת, אשלם ב-1", "1.12"),
    ("החודש אין לי כסף, אשלם ב-20", "20.12"),
    ("החודש אין לי כסף, אשלם ב-9", "9.12"),
    ("החודש אין לי כסף, אשלם ב-31", "31.12"),   # «31» בנובמבר קוצץ ל-30.11 ⇒ 31.12
    ("I'll have money next month, I'll pay on the 10th", "10.12"),
    ("next month I'll get my salary, I'll pay by the 5th", "5.12"),
    ("i get paid next month, will pay on the 15th", "15.12"),
    ("no money this month, I'll pay on the 12th", "12.12"),
])
def test_numeric_day_moves_to_next_month(text, shown):
    d = _d(text)
    assert d.intent.value == "promise", d
    assert d.promise_date == date(2026, 11, 22), d.promise_date   # התקרה (max_defer_days)
    assert shown in (d.reply or ""), d.reply
    assert shown.replace(".12", ".11") + "," not in (d.reply or "")


@pytest.mark.parametrize("text,expected", [
    ("אשלם ב-10", date(2026, 11, 10)),
    ("אשלם ב-20", date(2026, 11, 20)),
    ("יש לי כסף החודש, אשלם ב-20", date(2026, 11, 20)),                 # חיובי — אין חלון
    ("גם בחודש הבא לא יהיה לי כסף, אשלם ב-10", date(2026, 11, 10)),     # שלילה
    ("בחודש הבא יהיה לי כסף, אשלם ב-10.11", date(2026, 11, 10)),        # תאריך מלא
    ("בחודש הבא יהיה לי כסף, אשלם ב-10/11", date(2026, 11, 10)),
    ("בחודש הבא יהיה לי כסף, אשלם ב-10 בנובמבר", date(2026, 11, 10)),   # חודש בשם
    ("בחודש הבא יהיה לי כסף, אשלם ב-10 לנובמבר", date(2026, 11, 10)),
    ("החודש אין לי כסף, אשלם ב-20 בנובמבר", date(2026, 11, 20)),
    ("I'll have money next month, I'll pay on the 10th of november", date(2026, 11, 10)),
    ("החודש אין לי כסף, אשלם ב-10 לחודש הזה", date(2026, 11, 10)),      # «החודש הזה» מפורש
    ("החודש אין לי כסף, אשלם מחר", date(2026, 11, 9)),                  # לא יום בחודש
    ("בחודש הבא יהיה לי כסף, אשלם תוך 10 ימים", date(2026, 11, 18)),    # משך, לא יום בחודש
    ("בחודש הבא יהיה לי כסף, אשלם בעוד 10 ימים", date(2026, 11, 18)),
])
def test_unchanged(text, expected):
    assert _d(text).promise_date == expected


@pytest.mark.parametrize("text,intent", [
    ("החודש אין לי כסף", "cant_pay"),
    ("בחודש הבא יהיה לי כסף, אשלם ב-3 תשלומים", "plan_request"),
    ("החודש אין לי כסף, אשלם ב-2 תשלומים", "plan_request"),
    ("בחודש הבא יהיה לי כסף, שילמתי ב-10", "paid_claim"),
])
def test_other_intents_unchanged(text, intent):
    d = _d(text)
    assert d.intent.value == intent and d.promise_date is None


def test_weekday_with_new_month_phrasings():
    # אותו חלון 'month' של 887, בניסוחים החדשים: יום בשבוע ⇒ המופע הראשון בחודש הבא
    for text in ("החודש אין לי כסף, אשלם ביום שלישי", "בחודש הבא אקבל משכורת, אשלם ביום שלישי"):
        assert "1.12" in (_d(text).reply or ""), text
    assert "10.11" in (_d("אשלם ביום שלישי").reply or "")


@pytest.mark.parametrize("text,window", [
    ("החודש אין לי כסף, אשלם ב-20", "month"), ("אין לי כסף החודש", "month"),
    ("בחודש הבא אקבל משכורת", "month"), ("בחודש הבא ייכנס לי כסף", "month"),
    ("i get paid next month", "month"), ("no money this month", "month"),
    ("החודש יש לי כסף", None), ("החודש אין לי זמן", None), ("אין לי כסף", None),
    ("החודש אין לי כסף אבל אשלם ב-20", None),   # «אבל» — חלופה / הסתייגות
])
def test_money_window(text, window):
    assert _money_window_887(text.translate(_FINALS)) == window


def test_numeric_day_helper_edges():
    f = _numeric_day_in_money_month_889
    t = "החודש אין לי כסף, אשלם ב-31".translate(_FINALS)
    assert f(t, date(2026, 1, 8), date(2026, 1, 31)) == date(2026, 2, 28)       # קיצוץ לסוף פברואר
    assert f(t, date(2026, 12, 8), date(2026, 12, 31)) == date(2027, 1, 31)     # מעבר שנה
    t10 = "בחודש הבא יהיה לי כסף, אשלם ב-10".translate(_FINALS)
    assert f(t10, TODAY, date(2026, 12, 10)) is None                            # כבר בחודש הבא
    assert f(t10, TODAY, date(2026, 11, 11)) is None                            # המועד אינו היום שנאמר
    assert f("אשלם ב-10".translate(_FINALS), TODAY, date(2026, 11, 10)) is None  # אין חלון
    assert f("בחודש הבא יהיה לי כסף, אשלם 500 ב-10".translate(_FINALS), TODAY, date(2026, 11, 10)) is None  # שני מספרים


def test_end_to_end(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "החודש אין לי כסף, אשלם ב-20")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "20.12" in body and "20.11" not in body
