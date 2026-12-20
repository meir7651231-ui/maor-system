"""מנהל 928 (מבקר 700 · SSSSSSSSSSSSSSSSS 🟠): היתרה כמושא התשלום + סכום נקוב ⇒ זה הסכום ששולם. חוב 1,200 ₪.
לפני התיקון: «העברתי היום את היתרה, 300 ש"ח» / «העברתי את יתרת החוב 300» / «I paid the remaining balance: 300» ⇒
«ששילם/ה 1,200 ₪. התזכורות הושהו» — הסכום שהלקוח כתב נעלם. אחרי: חלקי עם 300 ₪ ששולמו.
בלי «את» («שילמתי היום היתרה, 300») — דו-משמעי כמו 926 ⇒ balance_ambiguous, בלי ניחוש.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    'העברתי היום את היתרה, 300 ש"ח', "שילמתי אתמול את היתרה: 300", "שילמתי הבוקר את היתרה של 300",
    "העברתי את יתרת החוב 300", "שילמתי את יתרת החוב 300",
    "שילמתי את היתרה 300", "שילמתי היום את היתרה 300", "שילמתי את יתרת התשלום 300 ₪", 'שילמתי את היתרה 300 ש"ח אתמול',
    "I paid the remaining balance: 300", "I paid the remaining balance of 300", "I paid the outstanding amount, 300",
    "I paid today the remaining 300", "I paid yesterday the balance of 300",
    "I paid today the balance of 300", "I paid the remaining amount 300 today",
])
def test_balance_as_object_with_amount_is_the_paid_amount(text):
    d = _d(text)
    assert "partial" in d.tags and "balance_ambiguous" not in d.tags
    assert "חלק (300 ₪) מתוך 1,200 ₪" in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי היום היתרה, 300", "העברתי אתמול היתרה, 300 ₪", "שילמתי היום היתרה 300"])
def test_no_et_stays_ambiguous_not_guessed(text):
    d = _d(text)
    assert "balance_ambiguous" in d.tags
    assert "1,200 ₪. התזכורות הושהו" not in _pre(d) and "חלק (300 ₪)" not in _pre(d)
    assert "חלק מהסכום" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "שילמתי את היתרה", "I paid the remaining balance", 'שילמתי את כל היתרה, 300 ש"ח', "שילמתי היום את כל היתרה, 300",
    "שילמתי את היתרה 3 פעמים", "שילמתי את היתרה 15.12", "שילמתי את היתרה 1200", "שילמתי היום היתרה, תודה",
    "שילמתי היום היתרה, 1200",
])
def test_stays_full_claim(text):
    d = _d(text)
    assert "partial" not in d.tags and "1,200 ₪. התזכורות הושהו" in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי היום, היתרה 300", "I paid the remaining balance, 300 is still left",
                                  "I paid yesterday balance: 300", "I paid today the balance is 300"])
def test_stated_remainder_still_wins(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


def test_end_to_end_object_with_time_adverb(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", 'העברתי היום את היתרה, 300 ש"ח')
    assert "חלק (300 ₪)" in (out.get("owner_summary") or "").split("ההודעה:")[0]
