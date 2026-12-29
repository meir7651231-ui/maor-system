"""מנהל 1113 (שארית 1112 א): הסרה + טענת תשלום ⇒ ההסרה נשארת, והכרטיס אומר לבעל העסק לבדוק את התשלום.

לפני: «I already paid 500. stop texting me» / «כבר שילמתי. תפסיקו לשלוח לי הודעות» ⇒ «הוסר/ה לצמיתות» בלי מילה על התשלום
שנטען, בלי פעולת בדיקה — ואחרי הסרה גבי כבר לא מזכיר. ועוד: «לא אשלם את השאר. תפסיקו…» ⇒ «כתב/ה שמתכוון/ת לשלם»
(הפועל נספר בלי השלילה). אחרי: אותה החלטה (הסרה לצמיתות, אותה תשובה, אותם תגים) + שורה בכרטיס + «לבדוק בבנק/בסליקה».
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

CHECK = "לבדוק בבנק/בסליקה ולסמן בחשבונית ירוקה"
# (הודעה, חלקי?, הסכום שמופיע בכרטיס)
NOTED = [
    ("I won't pay the rest, I already paid 500. stop texting me", True, "(500 ₪)"),
    ("I already paid 500, I won't pay the rest. stop texting me", True, "(500 ₪)"),
    ("כבר שילמתי 500, לא אשלם את השאר. תפסיקו לשלוח לי הודעות", True, "(500 ₪)"),
    ("תפסיקו לשלוח לי הודעות. כבר שילמתי 500, לא אשלם את השאר", True, "(500 ₪)"),
    ("stop texting me. I already paid 500, I won't pay the rest", True, "(500 ₪)"),
    ("I already paid 500. stop texting me", True, "(500 ₪)"),
    ("שילמתי 500, את השאר אשלם מחר. תפסיקו לשלוח לי הודעות", True, "(500 ₪)"),
    ("הסר. שילמתי חצי", True, None),
    ("כבר שילמתי. תפסיקו לשלוח לי הודעות", False, None),
    ("I already paid. stop texting me", False, None),
    ("I already paid so stop texting me", False, None),          # אין משפט נפרד ⇒ נוסח כללי
]
NO_NOTE = [
    "stop texting me",
    "הסר",
    "I won't pay. stop texting me",
    "לא אשלם את השאר. תפסיקו לשלוח לי הודעות",
    "אשלם מחר. תפסיקו לשלוח לי הודעות",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,partial,amount", NOTED)
def test_opt_out_stays_and_card_says_to_check_the_payment(text, partial, amount):
    d, bare = _d(text), _d("הסר")
    assert d.intent is Intent.OPT_OUT and Intent.PAID_CLAIM in d.secondary
    assert d.stop is Stop.PERMANENT and d.reply == bare.reply and d.auto_send == bare.auto_send
    assert d.paid_agorot is None and "partial" not in d.tags       # ההחלטה עצמה לא משתנה
    head, _, quoted = d.owner_summary.partition(' ההודעה: "')
    assert "הוסר/ה לצמיתות" in head and "ההסרה בתוקף" in head
    assert ("ששילם/ה חלק" in head) is partial and "ששילם/ה" in head
    assert (amount in head) if amount else ("₪" not in head)
    assert head.count("ששילם/ה") == 1 and quoted.startswith(text[:20])
    assert d.owner_actions.count(CHECK) == 1


@pytest.mark.parametrize("text", NO_NOTE)
def test_opt_out_without_a_paid_claim_is_untouched(text):
    d = _d(text)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT
    assert "ששילם/ה" not in d.owner_summary and CHECK not in d.owner_actions


@pytest.mark.parametrize("text", ["לא אשלם את השאר. תפסיקו לשלוח לי הודעות", "לא אשלם. הסר",
                                  "אני לא משלם על זה, תפסיקו לשלוח לי הודעות"])
def test_negated_pay_verb_is_not_an_intention_to_pay(text):
    d = _d(text)
    assert d.intent is Intent.OPT_OUT
    assert "מתכוון/ת לשלם" not in d.owner_summary
    assert not any("לחכות לתשלום" in a for a in d.owner_actions)


def test_real_intention_to_pay_still_noted():
    d = _d("אשלם מחר. תפסיקו לשלוח לי הודעות")
    assert "כתב/ה שמתכוון/ת לשלם" in d.owner_summary


def test_dispute_with_partial_is_still_1112():
    d = _d("כבר שילמתי 500, לא אשלם את השאר")
    assert d.intent is Intent.DISPUTE and "partial" in d.tags and d.paid_agorot == 50000
