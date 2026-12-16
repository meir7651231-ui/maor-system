"""מנהל 835 — מבקר 623 (TTTTTTTTTTTTTT 🟠): בקשת הסרה בשגיאת הקלדה, כשהיא כל ההודעה, מכובדת.

לפני התיקון: «STOPP» / «הסרר» ⇒ UNKNOWN, בלי עצירה — כרטיס לבעל העסק, והתזכורות ממשיכות לצאת למי שביקש
להפסיק (חוק התקשורת §30א). עכשיו ההודעה נקראת כמילה התקנית ⇒ אותו מסלול כמו «STOP» / «הסר».
האוצר סגור ומעוגן לכל ההודעה; הבקרות נועלות מה **לא** נתפס.
"""
import pytest

from app.conversation import Intent, Stop, _bare_optout_typo_835, detect, respond
from evals.harness import build_ctx

TYPOS = ["STOPP", "stoppp", "sstop", "Sttop", "SOTP", "stpo", "ST0P", "5TOP", "5t0p", "un-subscribe", "un subscribe",
         "Un-Subscribe me", "הסרר", "היסר", "הסרו", "הסרהה", "היסרו", "הסירוו",
         "STOPP!", "  stopp  ", "Stopp please", "ST0P now", "הסרר בבקשה", "הסרו תודה", "«הסרר»"]
NOT_OPTOUT = ["stopp worrying", "stopp it's paid", "הסרו את הקנס", "הסרר את החוב", "stoop", "step", "stp", "shop",
              "stopping", "הסרט", "הסרתי", "הסר ר", "st op", "stop0", "הסרות"]
UNCHANGED = ["stop", "STOP", "Stop please", "הסר", "הסרה", "הסרה תודה", "הסירו", "stop me", "stop worrying",
             "אני רוצה לשלם", "", "x" * 60]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", TYPOS)
def test_bare_typo_is_permanent_optout(text):
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT, (text, d.intent, d.stop)
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", TYPOS)
def test_typo_decision_equals_canonical(text):
    """ההכרעה זהה לזו של המילה התקנית — לא מסלול חדש."""
    canon = _bare_optout_typo_835(text)
    assert canon in ("stop", "הסר")
    assert _d(text) == _d(canon)


@pytest.mark.parametrize("text", NOT_OPTOUT)
def test_control_not_caught(text):
    assert _bare_optout_typo_835(text) == text
    assert _d(text).intent != Intent.OPT_OUT and _d(text).stop != Stop.PERMANENT


@pytest.mark.parametrize("text", UNCHANGED)
def test_control_canonical_and_other_text_untouched(text):
    """מילה תקנית והודעות אחרות לא עוברות המרה — ההתנהגות שלהן לא השתנתה."""
    assert _bare_optout_typo_835(text) is text


def test_none_text_safe():
    assert _bare_optout_typo_835(None) is None


@pytest.mark.parametrize("text", ["STOPP", "הסרר", "ST0P", "un-subscribe", "הסרו בבקשה"])
def test_end_to_end_known_customer_opted_out_and_no_more_reminders(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    c = svc.db.one("SELECT id, opted_out FROM customers LIMIT 1")
    assert c["opted_out"] == 1
    for rid in svc.plan():   # אף תזכורת חדשה ללקוח שהוסר לא ניתנת לשליחה
        r = svc.db.one("SELECT r.block_reason, i.customer_id FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                       "WHERE r.id=?", (rid,))
        assert r["customer_id"] != c["id"] or r["block_reason"]


@pytest.mark.parametrize("text", ["STOPP", "הסרר"])
def test_end_to_end_unknown_sender_goes_to_suppression_list(svc, text):
    """שולח שאינו ב-DB מגיע ל-`detect` ישירות (לא דרך `respond`) ⇒ גם שם שגיאת ההקלדה מכובדת."""
    svc.sync()
    before = svc.db.one("SELECT COUNT(*) n FROM suppressions")["n"]
    svc.inbound("sms", "052-7654321", text)
    assert svc.db.one("SELECT COUNT(*) n FROM suppressions")["n"] > before


def test_control_unknown_sender_other_word_not_suppressed(svc):
    svc.sync()
    before = svc.db.one("SELECT COUNT(*) n FROM suppressions")["n"]
    svc.inbound("sms", "052-7654321", "stoop")
    assert svc.db.one("SELECT COUNT(*) n FROM suppressions")["n"] == before
