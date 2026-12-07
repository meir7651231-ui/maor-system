"""מנהל 677 («הבא» 1 של 676 — חובה חוקית, חוק התקשורת §30א): בקשת הסרה כפסוקית שלמה בתוך הודעה מעורבת.
מילת ההסרה הערומה («הסר» / «הסירו» / «תפסיקו») זוהתה רק כהודעה שלמה או כשכל הפסוקיות מגינות (671) ⇒
«אשלם מחר, הסר» / «שילמתי, הסר» / «אין לי כסף אבל הסר» ⇒ promise / paid_claim / cant_pay בלבד, «הסר אבל אני במצוקה»
⇒ distress בלבד, «אני רק בן 14 אבל הסר» ⇒ minor בלבד: הלקוח לא הוסר (`opted_out=0`) והתזכורות חוזרות אחרי
ההבטחה / ה«חידוש». עכשיו: מילת הסרה שהיא **כל** הפסוקית ⇒ opt_out, והכוונה האחרת נשארת לצידה.
צר בכוונה: מושא («הסר את החיוב») · שלילה («אל תפסיקו») · שאלה («הסר?») · תנאי באותו משפט — לא הסרה מהכלל הזה."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import _optout_clause, detect, normalize


def _iv(t):
    return [i.value for i in detect(t)]


# (הודעה, הכוונה האחרת שחייבת להישאר) — כל אלה היו בלי opt_out לפני 677
MIXED = [
    ("אשלם מחר, הסר", "promise"), ("אשלם מחר אבל הסר", "promise"), ("הסר אבל אשלם מחר", "promise"),
    ("אשלם מחר ותפסיקו", "promise"), ("שילמתי, הסר", "paid_claim"), ("שילמתי אבל הסר", "paid_claim"),
    ("אין לי כסף, הסר", "cant_pay"), ("אין לי כסף אבל הסר", "cant_pay"),
    ("הסר אבל אני במצוקה", "distress"), ("אני במצוקה אבל הסר", "distress"), ("הסר אולם אני במצוקה", "distress"),
    ("הסר - אני במצוקה", "distress"), ("הסר (אני במצוקה)", "distress"), ("הסר: אני במצוקה", "distress"),
    ("הסר 😢 אני במצוקה", "distress"), ("אני במצוקה 😢 הסר", "distress"), ("אני במצוקה אז הסר", "distress"),
    ("אני רק בן 14 אבל הסר", "minor"), ("הסר אבל אני רק בן 14", "minor"),
    ("הסר אבל טעות במספר", "wrong_person"), ("זה לא אני אבל הסר", "wrong_person"),
    ("אמרתי כבר ששילמתי, הסירו בבקשה", "paid_claim"),
]

# «אני במצוקה לכן הסר» — הוכרע (גבי מנוע 7.12): «לכן» סוגר פסוקית ⇒ מצוקה + הסרה
# (test_engine_676_677_distress_clause_more.py).
ONLY_OPTOUT = ["תודה אבל הסר", "הסר אבל תודה", "אבל הסר"]

# לא הסרה מהכלל הזה (הכוונה שזוהתה קודם לא משתנה)
NOT_OPTOUT = [
    "אל תסירו אותי אבל אני במצוקה", "הסר את החיוב אבל אני במצוקה", "הסר את החיוב הכפול, אשלם מחר",
    "אני במצוקה אבל לא להסיר", "רציתי להסיר אבל אני במצוקה", "אני במצוקה אבל ממש לא רוצה שתסירו",
    "כשאשלם, הסירו", "אשלם מחר, אל תפסיקו", "בבקשה אל תפסיקו, אשלם מחר", "אשלם מחר, הסר?",
    "לא ביקשתי שתפסיקו, אשלם מחר", "הפסק חשמל אצלנו, אשלם מחר", "הסרתם את החיוב? אשלם מחר",
    "אני לא אומר הסר, אשלם מחר", "לא הסר, אשלם מחר", "תודה, הסרתם?", "שלום, אל תסירו אותי",
    "הסר את הקנס ואשלם", "אשלם מחר, הסר את הריבית", "המנוי הפסיק, אשלם מחר",
    "תפסיקו את המנוי, אשלם את החוב מחר", "הורדתי, הסירו את התוספת",
]

# תנאי באותו משפט: הכלל החדש לא מוסיף הסרה (מה שתבניות ותיקות מזהות — לא נבדק כאן)
CONDITIONAL = ["אם אשלם מחר, תפסיקו", "כשאשלם, הסירו", "ברגע שאשלם, הסר", "אחרי שאשלם, תפסיקו", "רק אם לא אשלם, הסר"]

UNCHANGED = ["הסר", "שלום, הסר", "תודה, הסר", "הסר, אני במצוקה", "אני במצוקה והסר", "שילמתי. הסר",
             "אשלם מחר אבל תסירו אותי", "already paid, stop"]


@pytest.mark.parametrize("text,other", MIXED)
def test_optout_clause_next_to_other_intent(text, other):
    got = _iv(text)
    assert "opt_out" in got and other in got, (text, got)


@pytest.mark.parametrize("text", ONLY_OPTOUT)
def test_optout_clause_with_filler(text):
    assert _iv(text)[0] == "opt_out", (text, _iv(text))


@pytest.mark.parametrize("text", NOT_OPTOUT)
def test_no_false_optout(text):
    assert "opt_out" not in _iv(text), (text, _iv(text))


@pytest.mark.parametrize("text", CONDITIONAL)
def test_conditional_sentence_not_added_by_clause_rule(text):
    assert not _optout_clause(normalize(text)), text


@pytest.mark.parametrize("text", UNCHANGED)
def test_previous_optout_unchanged(text):
    assert "opt_out" in _iv(text), (text, _iv(text))


@pytest.mark.parametrize("text,primary", [("אשלם מחר, הסר", "opt_out"), ("שילמתי אבל הסר", "opt_out"),
                                          ("אין לי כסף אבל הסר", "opt_out"), ("הסר אבל אני במצוקה", "distress"),
                                          ("אני רק בן 14 אבל הסר", "minor")])
def test_inbound_removes_permanently(svc, text, primary):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", text)
    assert res["intent"] == primary and res["stop"] == "permanent", res
    assert "opt_out" in [res["intent"], *res["secondary"]]
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 1
    assert svc._customer_block(1) == "opted_out"
    if primary in ("distress", "minor"):
        assert res["escalation"] == "urgent"      # הכרטיס הדחוף לא נבלע בהסרה
