"""מנהל 1067 · שלושה תיקונים.

(א) 🔴 «נוכל» = «נהיה מסוגלים», לא קללה: «לא נוכל לשלם השבוע» / «מתי נוכל לשלם?» / «נוכל להעביר מחר» נרשמו
    «השיב/ה בגסות» (ABUSIVE / תג abusive) — קיים מהגרסה הראשונה של המנוע. שם העצם נספר רק בהקשר חד.
(ב) שארית 1064 (ג): «לא אוכל לשלם היום, אולי מחר» נרשם «התחייב/ה לשלם עד 9.11» ⇒ עכשיו דחייה בלי התחייבות.
(ג) שארית 1060 (ב): «כנראה אשלם מחר» / «מקווה שאשלם מחר» / «probably I'll pay tomorrow» ⇒ hedged_promise.
היום בהקשר הבדיקה: 8.11.2026.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


CAN_NOT_CROOK = [
    "לא נוכל לשלם", "לא נוכל לשלם השבוע", "אנחנו לא נוכל לשלם החודש", "מתי נוכל לשלם", "נוכל להעביר מחר",
    "נוכל לשלם בתשלומים?", "לא נוכל להעביר את התשלום השבוע", "מקווה שנוכל לשלם מחר", "האם נוכל לדחות בשבוע",
    "אשלם כשתיכנס המשכורת, נוכל לסגור אז", "לא נוכל להעביר השבוע, אולי בשבוע הבא", "נוכל לשלם רק 300",
    "אתה נוכל להעביר לי את הפרטים?",
]


@pytest.mark.parametrize("text", CAN_NOT_CROOK)
def test_we_can_is_not_abuse(text):
    d = _d(text)
    assert d.intent is not Intent.ABUSIVE and "abusive" not in d.tags
    assert "בגסות" not in (d.owner_summary or "")


def test_we_can_readings_kept():
    assert _d("נוכל להעביר מחר").intent is Intent.PROMISE
    assert _d("נוכל לשלם בתשלומים?").intent is Intent.PLAN_REQUEST


CROOK = ["נוכל", "נוכל!", "אתה נוכל", "אתם נוכלים", "חתיכת נוכל", "איזה נוכל אתה", "אתה נוכל ורמאי", "נוכל אחד",
         "הנוכל הזה לא יקבל שקל"]


@pytest.mark.parametrize("text", CROOK)
def test_crook_noun_still_abuse(text):
    d = _d(text)
    assert d.intent is Intent.ABUSIVE and "abusive" in d.tags


CANT_TODAY_SOFT = ["לא אוכל לשלם היום, אולי מחר", "לא אוכל לשלם עכשיו, אולי מחר", "לא אוכל לשלם היום, מחר נדבר",
                   "אני לא אוכל לשלם היום, אולי מחר", "לא אוכל לשלם היום, אולי אשלם מחר"]


@pytest.mark.parametrize("text", CANT_TODAY_SOFT)
def test_cant_today_maybe_tomorrow_is_not_a_promise(text):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert d.intent is Intent.UNKNOWN and "deferral_no_commitment" in d.tags
    assert "התחייב/ה" not in head and head.startswith("⏳")
    assert d.promise_date is None and d.pause_until is None and d.stop is Stop.NONE
    assert d.reply is None and d.auto_send is False
    assert text in d.owner_summary and "לא אשלם" not in d.owner_summary   # הציטוט המקורי, לא הקריאה המקבילה


def test_cant_today_hedged_continuation():
    d = _d("לא אוכל לשלם היום, אשלם מחר אם אוכל")
    assert d.intent is Intent.UNKNOWN and "hedged_promise" in d.tags and d.pause_until is None
    assert "עד 9.11" in d.owner_summary and "לא אוכל לשלם היום" in d.owner_summary


@pytest.mark.parametrize("text", ["לא אוכל לשלם היום, מחר", "לא אוכל לשלם היום, אשלם מחר",
                                  "לא אוכל לשלם היום, מחר בטוח"])
def test_cant_today_firm_tomorrow_stays_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"


def test_cant_today_with_dispute_reason_stays_dispute():
    assert _d("לא אוכל לשלם היום כי החשבון שגוי, אולי מחר").intent is Intent.DISPUTE


SOFT_HEDGE = ["כנראה אשלם מחר", "אני כנראה אשלם מחר", "כנראה שאשלם מחר", "אשלם מחר כנראה", "כנראה אשלם 300 מחר",
              "מקווה שאשלם מחר", "נראה לי שאשלם מחר", "probably I'll pay tomorrow", "hopefully I'll pay tomorrow"]


@pytest.mark.parametrize("text", SOFT_HEDGE)
def test_probably_is_hedged_not_promise(text):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert d.intent is Intent.UNKNOWN and "hedged_promise" in d.tags
    assert "התחייב" not in head and "«כנראה»" in head and "עד 9.11" in head
    assert d.promise_date is None and d.pause_until is None and d.stop is Stop.NONE
    assert d.reply is None and d.auto_send is False and "partial_promise" not in d.tags


def test_maybe_wording_unchanged():
    assert "«אולי»" in _d("אולי אשלם מחר").owner_summary


@pytest.mark.parametrize("text", ["אשלם מחר", "אשלם מחר בטוח", "קרוב לוודאי שאשלם מחר", "אשלם מחר, כנראה בבוקר",
                                  "אשלם מחר בעזרת השם"])
def test_firm_untouched(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "hedged_promise" not in d.tags and d.promise_date is not None


def test_probably_not_stays_dispute():
    assert _d("כנראה לא אשלם מחר").intent is Intent.DISPUTE
