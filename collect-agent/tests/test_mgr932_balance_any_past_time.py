"""מנהל 932 (מבקר 704 · WWWWWWWWWWWWWWWWW 🟠, שארית 930): «שילמתי את היתרה» + ביטוי-זמן כלשהו + סכום ⇒ חלקי בסכום הנקוב.
הבאג: רשימת תוארי-הזמן של 930 הייתה סגורה (today / yesterday / tonight…), ולכן «I paid the remaining balance on Monday:
300», «… an hour ago: 300», «שילמתי לפני יומיים את היתרה, 300», «שילמתי את היתרה אתמול, 300» נרשמו 1,200 מלא והתזכורות
הושהו — חוב של 900 ₪ נשכח. עכשיו כלל: כל ביטוי-זמן בעבר, לפני המושא או אחריו, בשתי השפות. חוב 1,200 ₪.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "I paid the remaining balance on Monday: 300",
    "I paid the remaining balance Friday: 300",
    "I paid the remaining balance an hour ago: 300",
    "I paid the remaining balance a few days ago: 300",
    "I paid the remaining balance last week: 300",
    "I paid the remaining balance last Tuesday: 300",
    "I paid the remaining balance on 15.12: 300",
    "I paid the remaining balance on the 15th: 300",
    "I paid the remaining balance on Dec 15: 300",
    "I paid the balance at 5pm: 300",
    "I paid off the balance 2 days ago: 300",
    "I paid the balance this week, 300",
    "I paid last week the remaining 300",
    "I paid the remaining balance last night: 300",
    "שילמתי לפני יומיים את היתרה, 300",
    "שילמתי לפני שבוע את היתרה, 300",
    "שילמתי בשבוע שעבר את היתרה, 300",
    "שילמתי ביום ראשון את היתרה, 300",
    "העברתי לפני 3 ימים את יתרת החוב 300",
    "שילמתי את היתרה לפני יומיים, 300",
    "שילמתי את היתרה אתמול, 300",
    "שילמתי את היתרה ביום ראשון, 300",
    "שילמתי את היתרה ב-15.12, 300",
])
def test_balance_with_any_past_time_is_partial_300(text):
    d = _d(text)
    assert "partial" in d.tags
    assert "חלק (300 ₪) מתוך 1,200 ₪" in _pre(d)
    assert "התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", [
    "I paid the balance on the invoice: 300",     # «on» שאינו זמן — לא נוגעים
    "I paid the balance on my card: 300",
    "I paid off the whole balance: 300",          # «כל היתרה» — מלא (928 (ד), הכרעת מוצר)
    "I paid the whole balance on Monday: 300",
    "שילמתי אתמול את כל היתרה, 300",
    "I paid the balance on Monday",               # בלי סכום — מלא
    "שילמתי את היתרה לפני יומיים",
])
def test_unchanged_full(text):
    d = _d(text)
    assert "partial" not in d.tags
    assert "1,200 ₪. התזכורות הושהו" in _pre(d)


@pytest.mark.parametrize("text", ["I will pay the balance on Monday: 300", "אשלם את היתרה ביום ראשון, 300"])
def test_future_stays_promise(text):
    d = _d(text)
    assert "partial" not in d.tags
    assert "התחייב/ה לשלם" in _pre(d)


def test_924_yesterday_balance_without_object_stays_balance_left():
    d = _d("paid yesterday balance: 300")
    assert "partial" in d.tags and "נשארו 300 ₪" in _pre(d)


def test_end_to_end_hebrew_days_ago(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי לפני יומיים את היתרה, 300")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק (300 ₪)" in pre and "התזכורות הושהו" not in pre
