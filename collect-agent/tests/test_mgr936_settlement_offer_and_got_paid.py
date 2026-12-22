"""מנהל 936 · סגירת מבקר 757 (הצעת-פשרה בלי «תוותרו») ומבקר 758 («got paid» = משכורת, לא טענת תשלום).

757: סכום נמוך מהיתרה + ניסוח סגירה ⇒ `conditional_discount` + השהיה + כרטיס «מציע/ה לסגור… בסכום נמוך מהיתרה»;
     סכום שווה / גבוה מהיתרה, או בלי ניסוח סגירה, או לצד בקשת הסרה ⇒ ללא שינוי.
758: «got paid» בלי נושא / עם תואר ⇒ לא PAID_CLAIM; נושא שאינו הלקוח («you / it / the invoice got paid») ⇒
     נשאר PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אשלם 1000 ונסגור", "בואו נסגור על 1,000 ₪", "let's settle for 1000",
                                  "would you accept 1000?", "תסכימו ל-1000?", "1000 וזהו",
                                  "I could only pay 900, total", "אני יכול לשלם רק 800 וזהו"])
def test_settlement_offer_is_owner_decision(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.stop is Stop.PAUSE and "conditional_discount" in d.tags
    assert d.promise_date is None
    assert "בסכום נמוך מהיתרה" in d.owner_summary and "1,200" in d.owner_summary
    assert "העברנו את הבקשה לבעל העסק" in d.reply


@pytest.mark.parametrize("text", ["אשלם 1200 ונסגור", "אשלם 1500 ונסגור", "would you accept 1200?", "אשלם 1000",
                                  "אשלם מחר ונסגור", "would you accept a check?"])
def test_not_a_settlement(text):
    assert "conditional_discount" not in _d(text).tags


def test_full_amount_with_close_stays_plain_promise():
    assert _d("אשלם 1200 ונסגור").intent is Intent.PROMISE


def test_opt_out_wins_over_settlement():
    d = _d("תפסיקו לשלוח לי הודעות, אשלם 1000 ונסגור")
    assert "conditional_discount" not in d.tags and d.intent is Intent.OPT_OUT


@pytest.mark.parametrize("text", ["just got paid", "Just got paid!", "I just got paid", "we finally got paid",
                                  "sorry, got paid late this month", "ok just got paid, will send"])
def test_got_paid_is_salary(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["you got paid", "you already got paid", "the invoice got paid",
                                  "it got paid last week", "already got paid", "invoice 12 got paid",
                                  "got paid, I paid it", "finally got paid. paid you just now"])
def test_real_paid_claims_kept(text):
    assert _d(text).intent is Intent.PAID_CLAIM
