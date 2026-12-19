"""מנהל 899 (סוגר מבקר 678 · WWWWWWWWWWWWWWWW 🔴): הלקוח אומר בעצמו שנשארה יתרה, בלי לנקוב כמה שילם — «שילמתי אבל
נשאר עוד 300», «שילמתי, את היתרה אשלם בשבוע הבא», «I paid but I still owe 300», «I paid only part» — ונרשם לבעל
העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» (תשלום מלא).
התיקון: `remainder_declared_899` — פועל-שארית עם כמות / «לשלם»; שם-השארית + סמן עתיד באותה פסוקית; «paid part».
לא אות (ננעל כאן): שארית שלולה («לא נשאר כלום», «nothing left») ושם-השארית כמושא התשלום («שילמתי את היתרה»).
"""
import pytest

from app.conversation import Intent, remainder_declared_899, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


REMAINDER = [
    "שילמתי אבל נשאר עוד 300", "שילמתי, נשארו לי 300", "שילמתי אבל נותרו עוד 300 שקל", "שילמתי, נשאר לי לשלם עוד קצת",
    "שילמתי, נשארה יתרה", "שילמתי, את היתרה אשלם בשבוע הבא", "שילמתי אבל עוד לא את השאר", "שילמתי, את השאר אעביר מחר",
    "שילמתי אבל את שאר הסכום אשלם בחודש הבא",
    "I paid but there's still 300 left", "I paid but I still owe 300", "I paid but the rest is coming next week",
    "I paid, the balance will follow soon", "I paid but 300 is still outstanding", "I paid, there's 300 left to pay",
    "I paid only part", "I paid part", "I only paid a part",
]

FULL = [
    "שילמתי", "שילמתי הכל", "שילמתי את היתרה", "שילמתי את כל היתרה", "שילמתי את השאר אתמול",
    "שילמתי, לא נשאר כלום", "שילמתי הכל, לא נשאר חוב", "שילמתי הכל, נשאר 0", "שילמתי, נשאר רק לקבל קבלה",
    "I paid", "I paid 1200", "I paid the rest", "I paid the balance", "I paid, nothing left", "I paid my part",
]


@pytest.mark.parametrize("text", REMAINDER)
def test_declared_remainder_is_partial(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags, (text, d.intent, d.tags)
    assert "חלק מתוך 1,200 ₪" in _pre(d) and "ששילם/ה 1,200 ₪" not in _pre(d), _pre(d)
    assert remainder_declared_899(text.lower().replace("ם", "מ").replace("ן", "נ").replace("ך", "כ")) or "part" in text


@pytest.mark.parametrize("text", FULL)
def test_no_remainder_stays_full(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" not in d.tags, (text, d.intent, d.tags)
    assert "ששילם/ה 1,200 ₪" in _pre(d), _pre(d)


def test_explicit_amount_wins_over_remainder_signal():
    """סכום מפורש ⇒ ההשוואה לחוב מכריעה, האות החדש לא מתערב."""
    d = _d("שילמתי 600, נשאר 600")
    assert "partial" in d.tags and "חלק (600 ₪)" in _pre(d)
    d = _d("שילמתי 1200, את היתרה של החשבונית השנייה אשלם מחר")
    assert "partial" not in d.tags


def test_remainder_with_promise_keeps_date():
    """847: מועד היתרה נרשם גם כשהסכום ששולם לא נאמר."""
    assert "התחייב/ה לשלם את היתרה" in _pre(_d("שילמתי, את היתרה אשלם בשבוע הבא"))


@pytest.mark.parametrize("text", ["שילמתי אבל נשאר עוד 300", "I paid but I still owe 300"])
def test_end_to_end_owner_sees_partial(svc, text):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", text)
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and "ששילם/ה 1,200 ₪" not in pre, pre
