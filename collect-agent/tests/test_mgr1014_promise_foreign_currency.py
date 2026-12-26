"""מנהל 1014 (מבקר 829 · RRRRRRRRRRRRRRRRRRRRRR): הבטחה במטבע שאינו מטבע החוב ⇒ 💱 + promise_foreign_currency.

היה: «אשלם 300 דולר מחר» על חוב של 1,200 ₪ ⇒ «התחייב/ה לשלם עד 9.11» — כאילו כל החוב, בלי מילה על המטבע.
עכשיו: הכרטיס נוקב «$300 — במטבע שאינו מטבע החוב … לא בוצעה המרה», תג, ופעולה לברר. לא ממירים:
promised_agorot נשאר None, אין partial_promise. הסיווג, המועד וההשהיה לא משתנים.
"""
import pytest

from app.conversation import Intent, respond
from app.inbox import _CARD_TAGS
from evals.harness import build_ctx

TAG = "promise_foreign_currency"


def _d(text, total=120000, **kw):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text,shown", [
    ("אשלם 300 דולר מחר", "$300"),
    ("אשלם 300$ מחר", "$300"),
    ("אשלם מחר 300 דולר", "$300"),
    ("אשלם לך מחר 50 דולר", "$50"),
    ("אעביר 100 דולר מחר", "$100"),
    ("אשלם 300 יורו מחר", "€300"),
    ("אשלם 1200 דולר מחר", "$1,200"),
    ("אשלם 1,200 דולר מחר", "$1,200"),
    ("I'll pay $300 tomorrow", "$300"),
    ("I'll pay 300 dollars tomorrow", "$300"),
    ("I will pay 300 usd on friday", "$300"),
    ("I'll send €250 tomorrow", "€250"),
])
def test_flagged(text, shown):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert TAG in d.tags and "partial_promise" not in d.tags
    assert d.promised_agorot is None          # לא ממירים
    assert d.owner_summary.startswith("💱 ") and shown in d.owner_summary
    assert "לא בוצעה המרה" in d.owner_summary and "1,200 ₪" in d.owner_summary
    assert any("מטבע החוב" in a for a in d.owner_actions)
    assert "לברר מתי תשולם היתרה" not in d.owner_actions


def test_date_and_pause_unchanged():
    a, b = _d("אשלם 300 דולר מחר"), _d("אשלם מחר")
    assert (a.promise_date, a.pause_until, a.stop, a.reply) == (b.promise_date, b.pause_until, b.stop, b.reply)


@pytest.mark.parametrize("text", [
    "אשלם 300 מחר",                      # מטבע החוב (משתמע) ⇒ partial רגיל
    "אשלם 300 שקל מחר",
    "אשלם מחר",
    "אשלם מחר, הדולר עלה",               # «דולר» בלי סכום
    # «אשלם 300 דולר ו-500 שקל מחר» (שארית 1014 (א)) נסגר במנהל 1016 ⇒ מסומן; ננעל ב-test_mgr1016_promise_words_mixed
    "אשלם 300 דולר בחודש",               # פריסה חודשית
    "לא אשלם 300 דולר",                  # מחלוקת
    "שילמתי 300 דולר",                   # טענת תשלום — התג של 540
    "אשלם 50% מחר",
])
def test_not_flagged(text):
    d = _d(text)
    assert TAG not in d.tags


def test_shekel_partial_still_partial():
    d = _d("אשלם 300 שקל מחר")
    assert "partial_promise" in d.tags and d.promised_agorot == 30000


def test_card_tag_in_allowlist():
    # גבי עיצוב 26.12 (שארית 1014 (ב)): הצ׳יפ «💱 הבטחה במטבע זר» בכרטיס (cardTags.ts) — היה רק ה-💱 בשורת הסיכום
    assert TAG in _CARD_TAGS
