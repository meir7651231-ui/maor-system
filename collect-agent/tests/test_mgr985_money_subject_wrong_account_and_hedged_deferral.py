"""מנהל 985 · מבקר 804 🔴 + מבקר 795 🟠.

804: «הכסף הלך לחשבון של מישהו אחר» ⇒ היה WRONG_PERSON + הסרה לצמיתות (של מי שאומר/ת ששילם/ה); «התשלום הלך לחשבון
שגוי» ⇒ היה DISPUTE; «ההעברה הלכה לחשבון הלא נכון» / «the payment went (in)to the wrong account» ⇒ היו UNKNOWN
(התזכורות ממשיכות). עכשיו: PAID_CLAIM + paid_wrong_account — השהיה + כרטיס, בלי הסרה ובלי מענה אוטומטי.

795: «לא אשלם היום, אולי מחר» / «…, מחר נדבר» ⇒ היו «🔴 חולק/ת על החוב» + עצירת תזכורות. עכשיו: כרטיס «דחייה בלי
התחייבות» (deferral_no_commitment), בלי מענה אוטומטי, בלי עצירה ובלי הבטחה.
"""
import pytest

from app.conversation import DEFERRAL_NO_COMMITMENT_TAG, PAID_WRONG_ACCOUNT_TAG, Escalation, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ---------- 804 ----------
MISSENT = [
    "הכסף הלך לחשבון של מישהו אחר", "התשלום הלך לחשבון שגוי", "ההעברה הלכה לחשבון הלא נכון",
    "הכסף עבר לחשבון הלא נכון", "הצ'ק נשלח לכתובת הלא נכונה", "ההעברה כבר הלכה לחשבון הלא נכון",
    "העברתי לחשבון של מישהו אחר", "שילמתי לחשבון של מישהו אחר",
    "the payment went to the wrong account", "the transfer went to the wrong account",
    "the money went into the wrong account", "I paid into the wrong account",
]


@pytest.mark.parametrize("text", MISSENT)
def test_missent_is_paid_claim_card_without_removal(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (d.intent, d.stop)
    assert PAID_WRONG_ACCOUNT_TAG in d.tags
    assert d.stop is not Stop.PERMANENT
    assert d.pause_until is not None
    assert d.reply is None and d.auto_send is False
    assert d.escalate is not Escalation.NONE
    assert "לחשבון / לנמען שגוי" in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "הכסף לא הלך לחשבון הלא נכון", "האם הכסף הלך לחשבון הלא נכון?", "הכסף הלך לחשבון הלא נכון?",
    "אם הכסף הלך לחשבון הלא נכון מה עושים", "הכסף שלכם הלך לחשבון הלא נכון", "הכסף הלך לחשבון אחר",
    "הכסף הלך לחשבון של אשתי", "ההודעה הלכה למישהו אחר", "ההודעה הגיעה לאדם הלא נכון",
    "החשבונית הלכה לכתובת הלא נכונה", "the invoice went to the wrong account",
    "the payment didn't go to the wrong account", "did the payment go to the wrong account?",
    "the payment went to someone else's account", "the money went to another account",
])
def test_not_a_missent_payment_statement_unchanged(text):
    d = _d(text)
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags
    assert d.intent is Intent.UNKNOWN, (d.intent, d.stop)


def test_identity_denial_still_wins_984():
    d = _d("הכסף הלך לחשבון של מישהו אחר, אני לא דנה")
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT


def test_other_clause_still_decides():
    assert _d("הכסף הלך לחשבון הלא נכון, אעביר שוב מחר").intent is Intent.PROMISE
    d = _d("התשלום הלך לחשבון שגוי והסכום שגוי")
    assert d.intent is Intent.DISPUTE and PAID_WRONG_ACCOUNT_TAG not in d.tags


def test_plain_other_account_arrival_not_tagged():
    d = _d("ההעברה נכנסה לחשבון אחר")   # בלי «בטעות» / «של מישהו אחר» — ייתכן חשבון אחר של העסק
    assert d.intent is Intent.PAID_CLAIM and PAID_WRONG_ACCOUNT_TAG not in d.tags


# ---------- 795 ----------
DEFER = [
    "לא אשלם היום, אולי מחר", "לא אשלם היום, מחר אולי", "לא אשלם היום, אולי אשלם מחר", "היום לא אשלם, אולי מחר",
    "לא אשלם היום, מחר נדבר", "לא אשלם היום, נדבר מחר", "לא אשלם היום, נראה מחר", "לא אשלם השבוע, אולי בשבוע הבא",
    "I won't pay today, maybe tomorrow", "I won't pay today, we'll talk tomorrow",
    "I won't pay today, let's talk next week", "I won't pay today, we'll see",
]


@pytest.mark.parametrize("text", DEFER)
def test_hedged_deferral_is_a_plain_card(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN, (d.intent, d.stop)
    assert DEFERRAL_NO_COMMITMENT_TAG in d.tags
    assert d.stop is Stop.NONE and d.pause_until is None and d.promise_date is None
    assert d.reply is None and d.auto_send is False
    assert d.escalate is Escalation.NORMAL
    assert "לא מחלוקת" in (d.owner_summary or "") and "חולק/ת" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "לא אשלם בכלל", "I won't pay", "לא אשלם היום וגם לא מחר", "לא אשלם היום, וגם לא מחר",
    "לא אשלם היום, אולי אף פעם", "I won't pay today, maybe never", "לא אשלם לכם, אולי מחר",
    "לא אשלם היום, אולי מחר?", "לא אשלם היום, נדבר על הסכום",
   # «…, אשלם מחר אם יהיה לי» / «…tomorrow if I can» הוצאו במנהל 1064 (מבקר 873) ⇒ hedged_promise
    "לא אשלם היום, אולי תבדקו את החשבונית",
])
def test_refusal_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and DEFERRAL_NO_COMMITMENT_TAG not in d.tags


@pytest.mark.parametrize("text,intent", [
    ("לא אשלם היום, אשלם מחר", Intent.PROMISE), ("לא אשלם היום, מחר בטוח", Intent.PROMISE),
    ("I can't pay today, maybe tomorrow", Intent.CANT_PAY), ("לא יכול לשלם היום, אולי מחר", Intent.CANT_PAY),
    ("לא אשלם היום, נדבר עם עורך הדין שלי", Intent.LEGAL),
])
def test_neighbours_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent and DEFERRAL_NO_COMMITMENT_TAG not in d.tags
