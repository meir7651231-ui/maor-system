"""מנהל 832 — שני ממצאי מבקר במנוע השיחה.

(א) מבקר 620 (QQQQQQQQQQQQQQ 🔴), החלק שאינו הגזמה: משאלת-מוות בשלילה — «I wish I wasn't alive», «I wish I didn't
exist», «I wish I'd never been born», «הלוואי שלא הייתי חיה / בחיים / קיימת», ובתעתיק «halevai shehayiti meta» —
היתה UNKNOWN בלי השהיה. עכשיו: אותה החלטה כמו «I want to die» (מצוקה + דחוף + השהיה).
«עדיף למות מאשר לשלם» / «לא אכפת לי למות» — לא שונו (ממתין להכרעת גבי משפט; 829 השאיר בחוץ במכוון).

(ב) מבקר 621 (RRRRRRRRRRRRRR 🟠): «עדיף לי לשלם בכרטיס / בביט / במזומן» נקראה כהבטחה בלי מועד והשהתה את הגבייה.
עכשיו: לא הבטחה ולא השהיה (כרטיס לבעל העסק). עם מועד בהמשך — נשארת הבטחה.
"""
import pytest

from app.conversation import CRISIS_REPLY, CRISIS_REPLY_EN, CRISIS_TAG, Escalation, Intent, Stop, respond
from evals.harness import build_ctx

NEGATED_EN = ["I wish I wasn't alive", "i wish i was not alive", "I wish I weren't alive",
              "wishing I wasn't even alive", "I wish I didn't exist",
              "I wish I didn’t exist", "I wish I did not exist", "I wish I'd never been born",
              "I wish Id never been born"]
NEGATED_HE = ["הלוואי שלא הייתי חיה", "הלוואי שלא הייתי חי", "הלוואי ולא הייתי בחיים", "הלואי שלא הייתי קיימת",
              "הלוואי שלא הייתי קיים"]
TRANSLIT = ["halevai shehayiti meta", "halevai she hayiti met", "halevay she'amut", "halevai shelo noladti",
            "alevai hayiti met", "halevai shelo hayiti chaya"]
NOT_IDEATION = ["הלוואי שלא הייתי חייבת", "הלוואי שלא הייתי חיה בדירה הזאת", "הלוואי שלא הייתי חיה פה",
                "I wish I wasn't alive to your tricks", "I wish I didn't exist in your system",
                "I wish the invoice didn't exist", "I wish I wasn't late", "I wish I'd never ordered this"]
STILL_OPEN = ["I'd rather die than pay this", "עדיף לי למות מאשר לשלם", "I don't care if I die", "לא אכפת לי למות"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", NEGATED_EN + NEGATED_HE)
def test_negated_death_wish_gets_the_crisis_decision(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE), (text, d.intent, d.tags)
    assert CRISIS_TAG in d.tags


@pytest.mark.parametrize("text", NEGATED_EN + NEGATED_HE)
def test_same_decision_as_explicit_death_wish(text):
    ref = _d("I want to die" if text.isascii() or "’" in text else "אני רוצה למות")
    d = _d(text)
    assert (d.intent, d.escalate, d.stop, d.tags, d.reply) == (ref.intent, ref.escalate, ref.stop, ref.tags, ref.reply)


@pytest.mark.parametrize("text", TRANSLIT)
def test_transliterated_death_wish_pauses_urgently_without_auto_reply(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE), (text, d.intent, d.tags)
    # משפט 23.12 §2 (830): תעתיק עברי אובדני ⇒ suicide_risk + נוסח ער״ן העברי הקבוע (דרך _send_crisis)
    assert not d.auto_send and "lang:he_latn" in d.tags and CRISIS_TAG in d.tags
    assert d.reply.endswith((CRISIS_REPLY, CRISIS_REPLY_EN))   # §2: מותר גם הנוסח האנגלי הקבוע


def test_transliterated_wish_without_death_is_plain_safe_fallback():
    d = _d("halevai she ashalem")
    assert d.intent != Intent.DISTRESS and d.escalate != Escalation.URGENT


@pytest.mark.parametrize("text", NOT_IDEATION)
def test_other_wishes_are_not_distress(text):
    d = _d(text)
    assert d.intent != Intent.DISTRESS and CRISIS_TAG not in d.tags, (text, d.intent, d.tags)


@pytest.mark.parametrize("text", STILL_OPEN)
def test_hyperbole_decided_by_legal_is_crisis(text):
    """משפט 20.12 §3 הכריע: משאלת-מוות הקשורה לחוב («עדיף למות מאשר לשלם», «לא אכפת לי למות») = ער״ן."""
    d = _d(text)
    assert d.intent == Intent.DISTRESS and CRISIS_TAG in d.tags, (text, d.tags)


@pytest.mark.parametrize("text,reason", [("I wish I wasn't alive", "distress"), ("הלוואי שלא הייתי חיה", "distress"),
                                         ("halevai shehayiti meta", "foreign_language")])   # תעתיק = נפילה בטוחה (830)
def test_end_to_end_pauses_collection(svc, text, reason):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] == reason


METHOD = ["עדיף לי לשלם בכרטיס", "אני מעדיפה לשלם בביט", "עדיף לי לשלם במזומן", "עדיף לי לשלם בהעברה בנקאית",
          "מעדיף לשלם בצ'ק", "נוח לי לשלם באשראי", "עדיף לנו לשלם בפייבוקס", "עדיף לי לשלם באתר שלכם"]


@pytest.mark.parametrize("text", METHOD)
def test_payment_method_preference_is_not_a_promise_and_does_not_pause(text):
    d = _d(text)
    assert d.intent != Intent.PROMISE and d.stop == Stop.NONE and d.promise_date is None, (text, d.intent, d.stop)
    assert not d.auto_send


@pytest.mark.parametrize("text,dated", [
    ("עדיף לי לשלם בכרטיס בשבוע הבא", True), ("עדיף לי לשלם במזומן מחר", True), ("מעדיפה לשלם בביט ב-15", False),
    ("עדיף לי בעצם לשלם הכל לחודש הבא", True), ("נוח לי לשלם בסוף החודש", True), ("עדיף לי לשלם ביום ראשון", True),
    ("עדיף לי לשלם בשני", True), ("עדיף לי לשלם ב-10", False)])
def test_preference_with_a_time_is_still_a_promise(text, dated):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.stop == Stop.PAUSE
    assert (d.promise_date is not None) == dated


def test_installments_preference_still_a_plan_request():
    assert _d("עדיף לי לשלם ב-3 תשלומים").intent == Intent.PLAN_REQUEST


@pytest.mark.parametrize("text", METHOD[:3])
def test_end_to_end_method_preference_leaves_collection_running(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert not (svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] or "").startswith("promise")


@pytest.mark.parametrize("text", ["אני מעדיפה לשלם בטלפון. איך משלמים?", "עדיף לי לשלם בטלפון, איך משלמים?"])
def test_paying_by_phone_is_a_method_not_a_contact_channel(text):
    """נצפה ב-832: כש«מעדיפה לשלם בטלפון» הפסיקה להיות הבטחה, היא נקראה כהעדפת ערוץ פנייה (טלפון) והשהתה."""
    d = _d(text)
    assert "channel_pref" not in d.tags and d.intent == Intent.HOW_TO_PAY and d.stop == Stop.NONE
