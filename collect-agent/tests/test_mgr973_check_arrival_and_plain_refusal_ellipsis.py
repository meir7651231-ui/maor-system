"""מנהל 973 · מבקר 792 (🟠) + שארית 972 (ב), (ג).

באגים שתוקנו:
  (1) מבקר 792 — «הצ'ק יגיע בדואר מחר», «you'll get the check Friday», «the transfer will go through tomorrow» ⇒ היו
      «הודעה שלא זיהיתי»: המועד אבד והתזכורות המשיכו, בעוד «הכסף יגיע אליכם מחר» כבר נקרא כהבטחה.
  (2) ספק כשהנושא הוא הכסף — «I'm not sure the check will arrive tomorrow» ⇒ היה הבטחה ל-9.11 + השהיה.
  (3) שארית 972 (ג) — «לא אשלם היום, מחר בטוח» ⇒ היה מחלוקת + עצירת תזכורות.
  (4) שארית 972 (ב) — «לא בטוח שאשלם מחר, אולי ביום שישי» ⇒ היה הבטחה ל-13.11.
  (5) «השיק יגיע אליכם ב-15.11» — יום דו-ספרתי לא נתפס בתבנית המועד של 965.
היום בהקשר הבדיקה: 8.11.2026 (ראשון).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "date"), [
    ("הצ'ק יגיע בדואר מחר", "2026-11-09"), ("הצ'ק יגיע מחר", "2026-11-09"), ("הצק יגיע בדואר מחר", "2026-11-09"),
    ("הצ'ק יגיע אליכם ביום שישי", "2026-11-13"), ("השיק יגיע אליכם ב-15.11", "2026-11-15"),
    ("ההמחאה תגיע בדואר רשום עד יום חמישי", "2026-11-12"),
    ("you'll get the check Friday", "2026-11-13"), ("you'll get the check tomorrow", "2026-11-09"),
    ("you will receive my cheque by Friday", "2026-11-13"),
    ("the transfer will go through tomorrow", "2026-11-09"), ("the payment should go through tomorrow", "2026-11-09"),
    ("the check should clear on Friday", "2026-11-13"), ("the money will land tomorrow", "2026-11-09"),
])
def test_arrival_with_date_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "הצ'ק לא יגיע מחר", "הצ'ק יגיע מחר?", "מתי הצ'ק יגיע?", "הצ'ק יגיע בדואר", "הצ'ק שלכם יגיע מחר",
    "the check won't arrive tomorrow", "will the transfer go through tomorrow?",
    "the transfer will not go through tomorrow",
    "the transfer didn't go through", "you'll get the check when I get paid", "you'll get the check Friday?",
    "the check bounced", "הצ'ק שנתתי חזר",
])
def test_arrival_negated_question_or_undated_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE


@pytest.mark.parametrize("text", [
    "I'm not sure the transfer will go through tomorrow", "I'm not sure the check will arrive tomorrow",
    "I doubt the transfer will go through tomorrow", "I don't think the check will arrive tomorrow",
    "לא נראה לי שהצ'ק יגיע מחר", "לא בטוח שהכסף יגיע מחר", "לא בטוחה שההעברה תיכנס מחר",
])
def test_doubt_about_money_arrival_not_promise(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "date"), [
    ("אני בטוח שהכסף יגיע מחר", "2026-11-09"), ("I'm sure the check will arrive tomorrow", "2026-11-09"),
    ("לא בטוח שהכסף יגיע מחר, אשלם ביום שישי", "2026-11-13"),
    ("not sure the transfer will go through tomorrow, I'll pay Friday", "2026-11-13"),
])
def test_doubt_about_money_controls(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "date"), [
    ("לא אשלם היום, מחר בטוח", "2026-11-09"), ("לא אשלם היום אבל מחר בטוח", "2026-11-09"),
    ("לא אשלם היום, ביום שישי", "2026-11-13"), ("לא אשלם היום. ב-15.11", "2026-11-15"),
    ("I won't pay today, tomorrow for sure", "2026-11-09"), ("I won't pay today but tomorrow", "2026-11-09"),
    ("we will not pay today, Friday for sure", "2026-11-13"),
])
def test_plain_refusal_for_a_date_then_bare_date_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)
    assert text[:12] in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "לא אשלם היום", "לא אשלם היום, מחר גם לא", "לא אשלם לכם, מחר בטוח",
    "לא אשלם היום, תתקשרו מחר", "לא אשלם מחר, מחר", "לא אשלם היום, מחר?", "לא אשלם, מחר", "לא אשלם היום ולא מחר",
    "לא אשלם אף פעם, מחר בטוח", "לא אשלם היום, היום", "I won't pay today, not tomorrow either",
    "I won't pay, tomorrow",
])
def test_plain_refusal_stays_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", ["לא אשלם היום, אולי מחר", "I won't pay today, maybe tomorrow"])
def test_hedged_deferral_is_neither_promise_nor_dispute_985(text):
    # מנהל 985 (מבקר 795): היו כאן «נשאר מחלוקת» — דחייה בלי התחייבות אינה מחלוקת; עדיין לא הבטחה ואין מועד.
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.promise_date is None and "deferral_no_commitment" in d.tags


def test_plain_refusal_then_threat_stays_legal():
    assert _d("לא אשלם היום, מחר תקבלו תביעה").intent is Intent.LEGAL


@pytest.mark.parametrize("text", [
    "לא בטוח שאשלם מחר, אולי ביום שישי", "I'm not sure I'll pay tomorrow, maybe Friday",
    "לא אמרתי שאני אשלם מחר, אולי ביום שישי",
])
def test_hedged_continuation_after_doubt_not_promise(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.promise_date is None, (d.intent, d.promise_date)


def test_hedged_continuation_after_refusal_stays_dispute():
    assert _d("אין סיכוי שאשלם מחר, אולי בשבוע הבא").intent is Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="שארית 973 (ב): «אני לא משלם היום, רק מחר» ⇒ «לא זיהיתי»")
def test_residue_present_tense_refusal_then_bare_date():
    assert _d("אני לא משלם היום, רק מחר").intent is Intent.PROMISE


@pytest.mark.xfail(strict=True, reason="שארית 973 (ג): תנאי «if the transfer will go through…» ⇒ הבטחה")
def test_residue_conditional_arrival():
    assert _d("if the transfer will go through tomorrow I'll let you know").intent is not Intent.PROMISE
