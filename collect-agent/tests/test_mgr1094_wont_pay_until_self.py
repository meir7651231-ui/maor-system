"""מנהל 1094 (מבקר 896 · iiiiiiiiiiiiiiiiiiiiiiii 🔴): «לא אשלם עד סוף החודש / עד שאקבל משכורת» ⇒ דחייה, לא מחלוקת.

«אשלם רק אחרי שאקבל משכורת» כבר הבטחה בלי תאריך. אותו דבר בניסוח שלילי — «לא אשלם עד שאקבל משכורת» / «לא אשלם עד
ה-10 לחודש» / «I won't pay until I get paid» — יצא «🔴 חולק/ת על החוב» + דחוף: לקוח שמודה בחוב ומבקש לדחות סומן כחולק.
עכשיו: אותה קריאה כמו «אשלם רק אחרי <…>», עם הערה בכרטיס שהניסוח היה שלילי. 4 המקרים ו-2 הבקרות של המבקר כאן.
"""
import pytest

from app.conversation import WONT_PAY_UNTIL_SELF_NOTE_1094, Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    # מבקר 896
    "לא אשלם עד שאקבל משכורת", "לא אשלם עד ה-10 לחודש", "לא אשלם עד סוף החודש", "I won't pay until I get paid",
    # מרשימת ה-BACKLOG
    "לא אשלם לפני המשכורת", "לא אשלם עד שהבעל יחזור", "לא אשלם עד שאמכור את הרכב",
    "I won't pay until my salary comes in",
    # וריאציות
    "לא אשלם עד מחר", "לא אשלם עד ה-15", "לא אשלם לפני ה-10 לחודש", "לא אשלם עד יום ראשון",
    "לא אשלם עד שתיכנס המשכורת", "היי, לא אשלם עד סוף החודש.", "we will not pay before the 10th",
    "I won't pay until friday", "I will not pay until payday",
])
def test_wont_pay_until_own_date_is_deferral(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" not in d.tags, (d.intent, d.tags)
    assert d.escalate is not Escalation.URGENT and not d.secondary
    assert d.pause_until is not None and d.promise_date is None   # מושהה, בלי מועד מחייב
    assert "חולק/ת" not in d.owner_summary
    assert WONT_PAY_UNTIL_SELF_NOTE_1094 in d.owner_summary and text[:40] in d.owner_summary
    assert "אשלם רק אחרי" not in d.owner_summary and "i will pay after" not in d.owner_summary.lower()


@pytest.mark.parametrize("neg,pos", [
    ("לא אשלם עד שאקבל משכורת", "אשלם רק אחרי שאקבל משכורת"),
    ("לא אשלם עד יום ראשון", "אשלם רק אחרי יום ראשון"),
    ("I won't pay until I get paid", "I will pay after I get paid"),
])
def test_same_reading_as_positive_form(neg, pos):
    a, b = _d(neg), _d(pos)
    assert (a.intent, a.promise_date, a.pause_until, a.reply, a.escalate) == \
        (b.intent, b.promise_date, b.pause_until, b.reply, b.escalate)


def test_critic_control_positive_form_has_no_note():
    d = _d("אשלם רק אחרי שאקבל משכורת")
    assert d.intent is Intent.PROMISE and WONT_PAY_UNTIL_SELF_NOTE_1094 not in d.owner_summary


# לא חל: תנאי שתלוי בעסק / הוכחה, «לעולם לא», אירוע שאינו ברשימה, שאלה, «שקל», סירוב נקי
@pytest.mark.parametrize("text", [
    "לא אשלם עד שתוכיחו שאני חייב", "I won't pay until hell freezes over", "לא אשלם עד שאקבל הסבר",
    "לא אשלם עד סוף החודש?", "לא אשלם שקל עד סוף החודש", "לא אשלם עד שאמות", "לא אשלם", "אני לא משלם",
    "לא אשלם עד שתחזירו לי את הכסף", "לא אשלם עד סוף החודש כי העבודה לא בוצעה",
    # הקריאה החיובית נותנת תאריך סופי ⇒ לא ממציאים התחייבות מניסוח שלילי (שארית 1094)
    "לא אשלם עד סוף השבוע", "לא אשלם עד שבוע הבא", "I won't pay until the end of the month",
])
def test_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and WONT_PAY_UNTIL_SELF_NOTE_1094 not in d.owner_summary


def test_invoice_condition_stays_conditional():
    d = _d("לא אשלם עד שאקבל חשבונית")                      # 1093
    assert "conditional_promise" in d.tags and WONT_PAY_UNTIL_SELF_NOTE_1094 not in d.owner_summary


def test_opted_out_customer_unchanged():
    from dataclasses import replace

    from app.conversation import State
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.OPTED_OUT)
    d = respond("לא אשלם עד סוף החודש", ctx)
    assert WONT_PAY_UNTIL_SELF_NOTE_1094 not in (d.owner_summary or "")
