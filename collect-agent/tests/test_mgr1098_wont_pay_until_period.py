"""מנהל 1098 · מבקר 899 (llllllllllllllllllllllll 🔴): «לא אשלם עד השבוע הבא» יצא «🔴 חולק/ת על החוב».

הלקוח דוחה את התשלום, לא חולק על החוב. הקריאה החיובית («אשלם רק אחרי השבוע הבא») נותנת תאריך סופי, ולכן כלל 1094
ויתר והשאיר מחלוקת דחופה. עכשיו: אותה תוצאה כמו «לא אשלם עד סוף החודש» — הבטחה **בלי** מועד מחייב, השהיה קצרה,
גבי שואל «עד איזה תאריך», והערת השלילה בכרטיס. התאריך של הקריאה החיובית לא נרשם («לא אשלם עד X» אינו «אשלם עד X»).
"""
from dataclasses import replace

import pytest

from app.conversation import WONT_PAY_UNTIL_SELF_NOTE_1094, Escalation, Intent, State, respond
from evals.harness import build_ctx


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _d(text):
    return respond(text, _ctx())


CASES = [
    "לא אשלם עד השבוע הבא", "לא אשלם עד החודש הבא", "לא אשלם עד שבוע הבא", "לא אשלם עד סוף השבוע",
    "לא אשלם עד תחילת החודש הבא", "I won't pay until next week", "I won't pay until next month",
    "I won't pay until the end of the month", "I will not pay before next week",
    # מ«לא זיהיתי» (1096): אותו כלל
    "אני לא משלם עד סוף השבוע", "אנחנו לא נשלם עד השבוע הבא", "I'm not paying until the end of the month",
]


@pytest.mark.parametrize("text", CASES)
def test_deferral_without_binding_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is None, (d.intent, d.promise_date)
    assert d.escalate is not Escalation.URGENT and d.pause_until is not None and not d.secondary and not d.plan
    assert "promise_over_limit" not in d.tags
    assert WONT_PAY_UNTIL_SELF_NOTE_1094 in d.owner_summary and text in d.owner_summary
    assert "אשלם רק אחרי" not in d.owner_summary            # הקריאה הקנונית לא דולפת לכרטיס
    assert "עד איזה תאריך" in d.reply


def test_same_reading_as_end_of_month():
    a, b = _d("לא אשלם עד השבוע הבא"), _d("לא אשלם עד סוף החודש")
    def key(d):
        return (d.intent, d.promise_date, d.pause_until, d.reply, d.tags)
    assert key(a) == key(b)


# הקריאה החיובית לא השתנתה — עדיין הבטחה עם תאריך
@pytest.mark.parametrize(("text", "date"), [
    ("אשלם רק אחרי השבוע הבא", "2026-11-19"), ("אשלם אחרי סוף השבוע", "2026-11-15")])
def test_positive_reading_keeps_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date
    assert WONT_PAY_UNTIL_SELF_NOTE_1094 not in d.owner_summary


# לא חל: נימוק, שאלה, «שקל», סירוב נקי, תנאי שתלוי בעסק
@pytest.mark.parametrize("text", [
    "לא אשלם עד השבוע הבא כי העבודה לא בוצעה", "לא אשלם עד השבוע הבא?", "לא אשלם שקל עד השבוע הבא", "לא אשלם",
    "לא אשלם עד שתוכיחו שאני חייב", "I won't pay until hell freezes over",
    "I won't pay until next week, this is not my debt",
])
def test_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and WONT_PAY_UNTIL_SELF_NOTE_1094 not in d.owner_summary


def test_opted_out_customer_unchanged():
    ctx = replace(_ctx(), state=State.OPTED_OUT)
    d = respond("לא אשלם עד השבוע הבא", ctx)
    assert d.intent is not Intent.PROMISE and WONT_PAY_UNTIL_SELF_NOTE_1094 not in (d.owner_summary or "")
