"""מנהל 678 («הבא» 1 של 677): הפסקה שמותנית בתשלום של הלקוח עצמו אינה בקשת הסרה.
«אם אשלם מחר, תפסיקו?» / «כשאשלם, תפסיקו לשלוח» / «תפסיקו לשלוח אם אשלם מחר?» נתפסו בתבניות ההסרה הוותיקות ⇒
`opt_out` + promise ⇒ הלקוח הוסר לצמיתות (`opted_out=1`) אחרי ששאל «כשאשלם זה ייגמר?». עכשיו: קטע התנאי נמחק
לפני בדיקת ההסרה. צר בכוונה (הסרה-בחסר = סיכון חוק התקשורת §30א): רק תנאי חיובי על תשלום עצמי, רק באותה פסוקית,
ולא «גם אם» / «בין אם» / «או לא»; כל סימן הסרה מחוץ לקטע התנאי ⇒ ההסרה נשארת.
+ «אני במצוקה לכן הסר»: «לכן» הוא סוף פסוקית מצוקה ⇒ distress + opt_out (היה opt_out בלי כרטיס דחוף)."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import _strip_paycond_stop, detect, normalize


def _iv(t):
    return [i.value for i in detect(t)]


# היו opt_out (הסרה לצמיתות) לפני 678
CONDITIONAL_HE = [
    "אם אשלם מחר, תפסיקו", "אם אשלם מחר, תפסיקו?", "אם אשלם מחר תפסיקו לשלוח?", "אם אשלם, תפסיקו לשלוח הודעות?",
    "כשאשלם, תפסיקו", "אחרי שאשלם תפסיקו לשלוח?", "תפסיקו לשלוח אם אשלם מחר?",
    "ברגע שאשלם תפסיקו לשלוח?", "שלום, אם אשלם מחר תפסיקו לשלוח?",
    "אם אני אשלם היום אז תפסיקו לשלוח?", "לאחר שאשלם תפסיקו לשלוח הודעות?",
]
CONDITIONAL_EN = ["if i pay tomorrow will you stop?", "if i pay, stop", "stop if i pay?",
                  "once i pay will you stop texting me?", "when we pay, will you stop?"]

# ההסרה נשארת: התנאי אינו על ההפסקה / הפוך / שלילי / «גם אם» / יש סימן הסרה מחוץ לקטע התנאי
STILL_OPTOUT = [
    "אם אשלם מחר, תפסיקו? די, נמאס לי מכם", "אם אשלם מחר תפסיקו. הסר", "הסר אותי, ואם אשלם מחר זה לא משנה",
    "תסירו אותי גם אם אשלם", "תפסיקו לשלוח בין אם אשלם ובין אם לא", "הסירו אותי מהרשימה אם אשלם או לא",
    "אם תפסיקו לשלוח אשלם", "אשלם רק אם תפסיקו להטריד", "אם אשלם מחר זה יעזור? בכל מקרה תפסיקו לשלוח",
    "stop even if i pay", "אם אשלם מחר, תפסיקו?\nהסר", "אם אשלם תפסיקו? תסירו אותי מהרשימה",
    "אפילו אם אשלם תפסיקו לשלוח", "unsubscribe. if i pay will you stop?",
    # הסרה מפורשת / תמידיות בתוך קטע התנאי ⇒ בקשת הסרה אמיתית (מאוחד עם test_engine_677_pay_conditional_stop)
    "אם אשלם מחר תסירו אותי?", "אם אשלם, תסירו אותי מהרשימה", "ברגע שאשלם תפסיקו להטריד?",
    "אם אשלם, תפסיקו לשלוח לי לעולם", "if i pay, stop texting me forever", "if i pay, unsubscribe me",
    "אם אשלם תפסיקו לשלוח אף פעם",
    # ללא שינוי מ-677 ומלפני
    "תפסיקו לשלוח", "תפסיקו לשלוח?", "אשלם מחר, תפסיקו לשלוח", "אשלם מחר, הסר", "הסר", "i'll pay tomorrow, unsubscribe",
]


@pytest.mark.parametrize("text", CONDITIONAL_HE)
def test_stop_conditional_on_own_payment_is_not_optout(text):
    got = _iv(text)
    assert "opt_out" not in got and "promise" in got, (text, got)


@pytest.mark.parametrize("text", CONDITIONAL_EN)
def test_stop_conditional_on_own_payment_en(text):
    assert "opt_out" not in _iv(text), (text, _iv(text))


@pytest.mark.parametrize("text", STILL_OPTOUT)
def test_real_optout_survives(text):
    assert "opt_out" in _iv(text), (text, _iv(text))


@pytest.mark.parametrize("text", ["אשלם מחר, הסר", "תסירו אותי גם אם אשלם", "אם תפסיקו לשלוח אשלם",
                                  "אם לא אשלם תפסיקו?", "שלום", "אם אשלם מחר זה בסדר?"])
def test_strip_leaves_non_conditional_untouched(text):
    t = normalize(text)
    assert _strip_paycond_stop(t) == t


def test_protective_intent_next_to_conditional_stays():
    got = _iv("אם אשלם מחר, תפסיקו? אני במצוקה")
    assert got[0] == "distress" and "opt_out" not in got, got


@pytest.mark.parametrize("text,want", [("אני במצוקה לכן הסר", {"distress", "opt_out"}),
                                       ("אני במצוקה ולכן הסר", {"distress", "opt_out"}),
                                       ("אני במצוקה לכן אשלם מחר", {"distress", "promise"})])
def test_distress_clause_ends_at_lachen(text, want):
    got = _iv(text)
    assert got[0] == "distress" and want <= set(got), (text, got)


@pytest.mark.parametrize("text", ["מצוקה כלכלית לכן אשלם מחר", "הוא במצוקה לכן הסר"])
def test_lachen_does_not_widen_distress(text):
    assert "distress" not in _iv(text), (text, _iv(text))


@pytest.mark.parametrize("text", ["אם אשלם מחר, תפסיקו?", "כשאשלם, תפסיקו לשלוח", "תפסיקו לשלוח אם אשלם מחר?"])
def test_inbound_conditional_question_does_not_remove(svc, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", text)
    assert res["stop"] != "permanent" and "opt_out" not in [res["intent"], *res["secondary"]], res
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 0
    assert svc._customer_block(1) != "opted_out"


@pytest.mark.parametrize("text", ["אם אשלם מחר, תפסיקו? די, נמאס לי מכם", "תסירו אותי גם אם אשלם"])
def test_inbound_real_optout_next_to_condition_removes(svc, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", text)
    assert res["stop"] == "permanent", res
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 1


def test_inbound_distress_lachen_optout_is_urgent(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", "אני במצוקה לכן הסר")
    assert res["intent"] == "distress" and res["escalation"] == "urgent" and res["stop"] == "permanent", res
