"""מנהל 914 (מבקר 690 · IIIIIIIIIIIIIIIII 🔴): «שילמתי, חסר עוד 50» — חוסר קטן מ-100 בלי מטבע נרשם כתשלום מלא.
עכשיו ההצהרה שחסר כסף נשארת ⇒ partial, בלי להציג את הסכום (בלי מטבע הוא דו-משמעי).
מספר חד-ספרתי (סביר יותר ספירה), ספירת חפצים / יחידות שאינן כסף, מחסור אישי, 0, שאלה / תנאי / שלילה —
נשארים מלא, כמו לפני 914.
"""
import pytest

from app.conversation import respond, stated_remainder_905
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, חסר עוד 50", "שילמתי, חסר עוד 10", "שילמתי, חסר עוד 99", "שילמתי, חסרים 50 בלבד", "שילמתי, חסר 50 עדיין",
    "שילמתי, חסר עוד 50 לשלם", "שילמתי, חסר עוד 50 מהחוב", "שילמתי, חסר עוד 50 ואשלם מחר", "שילמתי אבל חסרים עוד 20",
    "שילמתי, חסר 50 כי העמלה ירדה", "שילמתי, חסר 50 אגורות", "שילמתי, חסר עוד חמישים",
    "I paid, 50 still missing", "I paid, 50 more still missing", "I paid, still missing 50", "I paid, short by 50",
    "I paid, fifty still missing",
])
def test_small_shortfall_is_partial_without_amount(text):
    d = _d(text)
    assert "partial" in d.tags
    pre = _pre(d)
    assert "חלק מתוך 1,200 ₪" in pre and "התזכורות הושהו" not in pre
    # הסכום הדו-משמעי לא מוצג
    assert not any(x in pre for x in ("50 ₪", "20 ₪", "10 ₪", "99 ₪"))


@pytest.mark.parametrize("text", [
    "שילמתי, חסרות 2 קבלות", "שילמתי, חסרים 3 פריטים בהזמנה", "שילמתי, חסרים 2 מוצרים", "שילמתי, חסרים 2 תשלומים",
    "שילמתי, חסרים לי 2 ימים לסוף החודש", "שילמתי, חסר לי 50 לשכר דירה", "שילמתי, חסר עוד 0", "שילמתי, חסר עוד 50?",
    "שילמתי, לא חסר 50", "שילמתי, אם חסר 50 תגידו", "שילמתי, חסרה קבלה", "שילמתי ב-5 לחודש",
    "I paid, missing 2 receipts", "I paid, 2 invoices still missing", "I paid, 5 items still missing",
    "I paid 3 days ago, nothing missing",
    "שילמתי, חסר עוד 5", "שילמתי, חסר 1", "שילמתי, חסר עוד אחד", "I paid, two left",
])
def test_not_a_money_shortfall_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags
    assert "1,200 ₪. התזכורות הושהו" in _pre(d)


@pytest.mark.parametrize("text,amount", [("שילמתי, חסר עוד 300", "300 ₪"), ('שילמתי, חסר עוד 50 ש"ח', "50 ₪")])
def test_amount_still_shown_when_unambiguous(text, amount):
    d = _d(text)
    assert "partial" in d.tags and amount in _pre(d)


def test_default_threshold_unchanged():
    assert stated_remainder_905("שילמתי, חסר עוד 50") is None
    assert stated_remainder_905("שילמתי, חסר עוד 50", min_bare=10) == 5000
    assert stated_remainder_905("שילמתי, חסרות 12 קבלות", min_bare=10) is None
    assert stated_remainder_905("שילמתי, חסר עוד 100") == 10000


def test_end_to_end_small_shortfall(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסרים 50 בלבד")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and "התזכורות הושהו" not in pre
