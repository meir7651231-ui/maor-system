"""מנהל 935 (מבקר 707 · ZZZZZZZZZZZZZZZZZ 🟠): העמימות «היתרה 300» לא תלויה בסדר-מילים או ביידוע.
חוב 1,200 ₪. מאז 926 «שילמתי היום היתרה 300» ⇒ partial + balance_ambiguous (בלי ניחוש). אבל «שילמתי היתרה היום 300»
(תואר-הזמן אחרי היתרה) ו«שילמתי היום יתרה 300» / «העברתי אתמול יתרה של 300» (בלי ה׳) נרשמו «שילם/ה 1,200 ₪.
התזכורות הושהו» — בלי תג ובלי צ׳יפ ❔. עכשיו: אותו דין כמו 926. מה שחד-משמעי / שלילה / סכום ≥ החוב — לא משתנה.
"""
import pytest

from app.conversation import BALANCE_AMBIGUOUS_TAG, ambiguous_balance_926, respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי היתרה היום 300", "שילמתי היתרה אתמול 300", "העברתי היתרה הבוקר 300 ₪", "שילמתי היתרה כבר אתמול 300",
    "שילמנו יתרת החוב אתמול 300", "שילמתי היתרה היום של 300",
    "שילמתי היום יתרה 300", "העברתי אתמול יתרה 300", "שילמתי אתמול יתרה של 300", "שילמתי היום יתרה של 300",
    "שילמתי כבר היום יתרה 300 שקל",
])
def test_reordered_or_indefinite_balance_is_flagged_not_guessed(text):
    d = _d(text)
    pre = _pre(d)
    assert BALANCE_AMBIGUOUS_TAG in d.tags and "partial" in d.tags, (d.tags, pre)
    assert FULL not in pre and "נשארו 300" not in pre and "שולמו כ-" not in pre
    assert "לא ברור אם זו היתרה ששולמה" in pre and "300 ₪" in pre
    assert "300" not in d.reply and "חלק מהסכום" not in d.reply


@pytest.mark.parametrize("text", [
    "שילמתי היתרה 300",                       # בלי תואר-זמן — לא הורחב (שארית 924)
    "שילמתי היתרה היום 1200", "שילמתי היום יתרה 1500", "שילמתי היתרה היום 0",   # לא קטן מהחוב / 0
    "שילמתי היום יתרה של 300 בבנק", "שילמתי היתרה היום 300?",
    "שילמתי את כל היתרה, 300",
    "שילמתי היתרה היום, 300", "שילמתי היום יתרה, 300",     # פסיק לפני הסכום — לא הורחב (שארית 935 (א))
])
def test_unambiguous_forms_are_untouched(text):
    d = _d(text)
    assert BALANCE_AMBIGUOUS_TAG not in d.tags and "partial" not in d.tags, (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי היום את היתרה 300", "שילמתי את היתרה היום, 300"])
def test_explicit_object_marker_stays_partial_amount(text):
    d = _d(text)                              # 928 / 932: «את היתרה» + סכום ⇒ חלקי 300, לא עמום
    assert BALANCE_AMBIGUOUS_TAG not in d.tags and "partial" in d.tags and "(300 ₪)" in _pre(d)


@pytest.mark.parametrize("text", ["לא שילמתי היתרה היום 300", "אם שילמתי היום יתרה 300"])
def test_negation_and_condition(text):
    d = _d(text)
    assert BALANCE_AMBIGUOUS_TAG not in d.tags and "partial" not in d.tags and FULL not in _pre(d)


def test_copula_is_still_a_stated_remainder():
    d = _d("שילמתי היום, יתרה של 300")
    assert BALANCE_AMBIGUOUS_TAG not in d.tags and "נשארו 300 ₪ לתשלום" in _pre(d)


def test_helper_amount_and_none():
    assert ambiguous_balance_926("שילמתי היתרה היומ 300") == 30000
    assert ambiguous_balance_926("שילמתי היומ יתרה של 300") == 30000
    assert ambiguous_balance_926("שילמתי היתרה 300") is None
    assert ambiguous_balance_926("קיבלתי היומ יתרה 300") is None


def test_end_to_end_card_has_the_tag(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי היתרה היום 300")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert BALANCE_AMBIGUOUS_TAG in (out.get("tags") or []) and FULL not in pre
