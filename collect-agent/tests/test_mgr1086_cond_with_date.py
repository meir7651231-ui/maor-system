"""מנהל 1086 (מבקר 892 · eeeeeeeeeeeeeeeeeeeeeeee 🟠): תנאי-לעסק + מועד ⇒ הבטחה מותנית, לא «התחייב/ה לשלם עד …».

היה: «אם תתקשרו אליי אשלם מחר» / «קודם תשלחו חשבונית ואז אשלם מחר» / «I will pay tomorrow if you call me» ⇒ PROMISE עם
promise_date, התזכורות הושהו והלקוח קיבל «רשמנו שהתשלום צפוי עד …» — התנאי נעלם, והבעלים ראה התחייבות מלאה שלא ניתנה.
עכשיו: כמו «אשלם מחר בתנאי שתשלחו חשבונית» — conditional_promise, בלי promise_date, המועד בכרטיס, ההכרעה אצל הבעלים.
"""
import pytest

from app.conversation import Escalation, Intent, State, respond
from evals.harness import build_ctx


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


def _cond(d):
    return any(t.startswith("conditional") for t in d.tags)


CRITIC = ["אם תתקשרו אליי אשלם מחר", "קודם תתקשרו אליי ואז אשלם מחר", "קודם תשלחו חשבונית ואז אשלם מחר",
          "I will pay tomorrow if you call me"]
MORE = ["אשלם מחר אם תתקשרו אליי", "if you call me I will pay tomorrow", "first call me, then I will pay tomorrow",
        "אשלם עד יום חמישי אם תתקשרו אליי", "אשלם מחר בבוקר אם תתקשרו אליי", "I will pay on Friday once you call me",
        "אשלם ביום ראשון רק אחרי שתסבירו לי את החיוב", "once you explain the charge I'll pay by Friday",
        "אם תתקשרו אליי אשלם בשבוע הבא"]


@pytest.mark.parametrize("text", CRITIC + MORE)
def test_condition_with_date_is_conditional(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags)
    assert d.promise_date is None and d.pause_until is None      # לא נרשמה התחייבות ולא הושהו תזכורות עד מועד
    assert d.escalate is not Escalation.NONE                      # מגיע לבעל העסק
    assert "התחייב" not in d.owner_summary and "רק בתנאי" in d.owner_summary
    assert "רשמנו שהתשלום צפוי" not in d.reply and "בעל העסק" in d.reply
    assert text[:50] in d.owner_summary                           # הכרטיס מצטט את ההודעה המקורית


@pytest.mark.parametrize("text,date_txt,cond", [
    ("אם תתקשרו אליי אשלם מחר", "עד 09/11/2026", "«אם תתקשרו אליי»"),
    ("I will pay tomorrow if you call me", "עד 09/11/2026", "«if you call me»"),
    ("אשלם עד יום חמישי אם תתקשרו אליי", "עד 12/11/2026", "«אם תתקשרו אליי»"),
    ("I will pay on Friday once you call me", "עד 13/11/2026", "«once you call me»"),
])
def test_card_shows_date_and_condition(text, date_txt, cond):
    s = _d(text).owner_summary
    assert date_txt in s and cond in s


@pytest.mark.parametrize("text", ["אם תתקשרו אליי אשלם מחר", "I will pay tomorrow if you call me"])
def test_callback_secondary_kept(text):
    assert Intent.CALLBACK in _d(text).secondary


@pytest.mark.parametrize("text", ["I will pay tomorrow if you remove the late fee", "אשלם מחר אם תתנו לי הנחה",
                                  "אם תבטלו את הריבית אשלם מחר"])
def test_discount_demand_with_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_discount" in d.tags and d.promise_date is None
    assert text in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם מחר בתנאי שתשלחו חשבונית", "I will pay tomorrow once you send the invoice",
                                  "כשתשלחו חשבונית אשלם מחר", "אם תתקשרו אליי אשלם", "I will pay if you call me"])
def test_existing_conditionals_unchanged(text):
    assert _cond(_d(text))


@pytest.mark.parametrize("text", [
    "אשלם מחר",                                   # בלי תנאי
    "אשלם מחר אחרי שאקבל משכורת",                 # תלוי בלקוח, לא בעסק
    "I will pay tomorrow after I get paid",
    "אם תרצו אשלם מחר",                           # נימוס
    "I will pay tomorrow if you want",
    "אם לא תתקשרו אליי אשלם מחר",                 # שלילה — לא דרישה
    "אשלם מחר כשתשלחו לי קישור",                  # בקשת קישור — נענית אוטומטית
    "I will pay tomorrow when you send me the link",
    "אשלם מחר אם תשלחו לי את הקישור",             # ננעל גם ב-976
    "אשלם מחר כשתשלחו את הפרטים",
    "אם תתקשרו אליי אשלם מחר חצי",                # סכום — לא נוגעים (שארית)
    "אשלם 500 מחר אם תתקשרו אליי",
    "אם תתקשרו אליי אשלם מחר?",                   # שאלה
])
def test_plain_dated_promise_untouched(text):
    d = _d(text)
    assert not _cond(d)
    if "?" not in text:
        assert d.intent is Intent.PROMISE and d.promise_date is not None


@pytest.mark.parametrize("text,intent", [
    ("אשלם מחר אם תפסיקו להטריד אותי", Intent.OPT_OUT),
    ("I will pay tomorrow if you stop texting me", Intent.OPT_OUT),
    ("אם תתקשרו אליי אני לא אשלם מחר", Intent.DISPUTE),
    ("אם תתקשרו אליי אשלם מחר, שילמתי כבר", Intent.PAID_CLAIM),
])
def test_other_readings_win(text, intent):
    d = _d(text)
    assert d.intent is intent and not _cond(d)


def test_opted_out_customer_untouched():
    assert not _cond(_d("אם תתקשרו אליי אשלם מחר", state=State.OPTED_OUT.value))


def test_no_recursion_on_long_tail():
    # היה RecursionError בפיתוח: «אשלם <4 מילים>» שחזר לאותה הודעה. נעול.
    d = _d("I will pay tomorrow if you remove")
    assert d.intent is not None
