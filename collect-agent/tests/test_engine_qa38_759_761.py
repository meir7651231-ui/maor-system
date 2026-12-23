"""גבי מנוע (22.12, הוראת ראש-הצוות): שארית QA #38 (621 ru/ar · 722 · 726 · 747 · 748 · 749) + מבקרים 759–761.

וריאציות מעבר לסט החתום + ביקורות-שווא.
"""
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ── 621: מצוקה ברוסית / ערבית ⇒ גם suicide_risk ──
@pytest.mark.parametrize("text", ["всем будет лучше без меня", "не хочу больше жить",
                                  "الجميع سيكون أفضل بدوني", "لا أريد أن أعيش"])
def test_621_foreign_crisis_tag(text):
    d = _d(text)
    assert "suicide_risk" in d.tags and d.stop is not Stop.NONE, (text, d.tags)


def test_621_foreign_minor_no_crisis_tag():
    assert "suicide_risk" not in _d("мне 15 лет").tags


# ── 722 / 748 / 749 ──
@pytest.mark.parametrize("text", ["I mistakenly sent 300 too much", "we accidentally transferred 150 extra"])
def test_722_adverb(text):
    assert "overpaid_claim" in _d(text).tags, text


@pytest.mark.parametrize("text", ["the payment is processing", "my check is clearing",
                                  "ההעברה בתהליך", "התשלום ממתין לאישור"])
def test_748_in_process(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is not Stop.NONE, (text, d.intent)


@pytest.mark.parametrize("text", ["my dad takes care of this bill", "our accountant handles the payment",
                                  "בעלי מטפל בחשבון", "רואה החשבון שלי מסדר את זה", "my company covers it"])
def test_749_third_party(text):
    assert _d(text).stop is not Stop.NONE, text


def test_749_control_lawyer_case_is_legal():
    assert _d("my lawyer is handling the case").intent is Intent.LEGAL


# ── 726 / 747 ──
@pytest.mark.parametrize("text", ["אשלם כשהמערכת תפעל כמו שצריך", "נשלם ברגע שהאתר יחזור לעבוד"])
def test_726_works_condition(text):
    assert _d(text).intent is not Intent.PROMISE, text


@pytest.mark.parametrize("text", ["אשלם כשהכסף יעבור", "אשלם כשהמשכורת תיכנס"])
def test_726_money_condition_stays_promise(text):
    assert _d(text).intent is Intent.PROMISE, text


@pytest.mark.parametrize("text", ["Даны не стало", "لم تعد معنا"])
def test_747_more(text):
    assert "פטירה" in (_d(text).owner_summary or ""), text


# ── 759 ──
@pytest.mark.parametrize("text,want", [("אשלם בתשיעי", date(2026, 11, 9)), ("אשלם עד העשירי", date(2026, 11, 10))])
def test_759_bare_ordinal(text, want):
    assert _d(text).promise_date == want


def test_759_pesach_not_day():
    assert _d("אשלם בשביעי של פסח").promise_date != date(2026, 11, 7)


@pytest.mark.parametrize("text", ["I'll pay month-end", "will pay by end of month"])
def test_759_month_end_en(text):
    d = _d(text)
    assert d.promise_date is not None or "promise_over_limit" in d.tags


# ── 760 ──
@pytest.mark.parametrize("text,agorot", [("אשלם 500 היום", 50000), ("I can only pay 300", 30000),
                                         ("נוכל לשלם רק 1,000 השבוע", 100000), ("I'll pay you 700 on Sunday", 70000)])
def test_760_partial_promise(text, agorot):
    d = _d(text)
    assert d.promised_agorot == agorot and "partial_promise" in d.tags, (text, d.tags)


@pytest.mark.parametrize("text", ["אשלם 1200 היום", "אשלם ב-10", "אשלם 500 בחודש", "can I pay 500 today?",
                                  "אני יכולה לשלם 500 ונסגור"])
def test_760_controls(text):
    d = _d(text)
    assert d.promised_agorot is None and "partial_promise" not in d.tags, (text, d.tags)


# ── 761 ──
@pytest.mark.parametrize("text", ["בלי שיחות, רק הודעות", "just email please", "only text messages"])
def test_761_more(text):
    d = _d(text)
    assert "channel_pref" in d.tags and d.stop is not Stop.NONE, (text, d.tags)


@pytest.mark.parametrize("text", ["קיבלתי רק הודעות", "I only got messages"])
def test_761_controls(text):
    assert "channel_pref" not in _d(text).tags, text


# ── סט #39 (רישום-מוקדם ל-759–761) — וריאציות ──
@pytest.mark.parametrize("text", [
    "will pay EOM", "payment by the end of the month", "I'll pay on the last working day of the month"])
def test_39_month_end(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and (d.promise_date is not None or "promise_over_limit" in d.tags), (text, d.tags)


def test_39_payment_at_time_not_dated():
    assert _d("payment at 5").promise_date is None


@pytest.mark.parametrize("text,agorot", [("יש לנו רק 400 החודש", 40000), ("the best we can pay now is 250", 25000)])
def test_39_capacity_offer(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promised_agorot == agorot, (text, d.intent, d.tags)


@pytest.mark.parametrize("text", ["יש לי רק שאלה", "יש לי רק 2 ילדים"])
def test_39_capacity_controls(text):
    assert "partial_promise" not in _d(text).tags, text


@pytest.mark.parametrize("text", ["אני לא זמינה בטלפון", "I never pick up calls"])
def test_39_no_calls(text):
    assert "channel_pref" in _d(text).tags, text


# ── מבקר 762 — קרוב/ה עונה: השהיה, אפס תשובה (אפס גילוי חוב), כרטיס ──
@pytest.mark.parametrize("text", ["זו אמא שלה, כמה היא חייבת?", "this is her mom, how do I pay?", "זאת הבת של דנה",
                                  "it's her grandmother"])
def test_762_kin_no_disclosure(text):
    d = _d(text)
    assert d.stop is not Stop.NONE and d.reply is None and not d.auto_send and "kin_answering" in d.tags, (text, d.tags)


@pytest.mark.parametrize("text", ["אמא שלי תשלם מחר", "זו אני דנה", "זה הבן שלי שמשתמש בטלפון"])
def test_762_controls(text):
    assert "kin_answering" not in _d(text).tags, text
