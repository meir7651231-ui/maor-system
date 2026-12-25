"""גבי מנוע · סבב הכרעות ראש-הצוות 25.12 — 815 (אשפוז מול «חולה»), שאריות 816, 817 (הכחשת הסכמה), RU/AR מגן בלבד."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,when", [("give me a week", "2026-11-15"), ("give me 2 weeks", "2026-11-22"),
                                       ("give me until Friday", "2026-11-13"), ("I need until Friday", "2026-11-13"),
                                       ("I never said I won't pay, give me until Friday", "2026-11-13"),
                                       ("I'll pay in a week", "2026-11-15")])
def test_816_give_me_time_dated(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == when, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["no way I can pay this month", "no way I can pay", "אין סיכוי שאני יכולה לשלם החודש"])
def test_816_no_way_i_can_is_hardship(text):
    assert _d(text).intent is Intent.CANT_PAY


@pytest.mark.parametrize("text", ["no way I'll pay", "give me a week to think about it", "give me a call"])
def test_816_controls(text):
    assert _d(text).intent is not Intent.CANT_PAY and _d(text).promise_date is None


@pytest.mark.parametrize("text", ["I never agreed to pay this", "I never said I owe you anything",
                                  "לא הסכמתי לשלם על זה", "I never signed anything", "מעולם לא התחייבתי לשלם",
                                  "לא חתמתי על כלום",
                                  "לא אמרתי שאני חייבת לכם", "I never committed to paying this"])
def test_817_denial_of_agreement_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and d.escalate.name == "URGENT", (d.intent, d.stop)


@pytest.mark.parametrize("text", ["I never said I won't pay", "I agreed to pay on Friday",
                                  "I never committed to a date but I'll pay Friday",
                                  "לא התחייבתי למועד, אשלם בחודש הבא"])
def test_817_controls_not_dispute(text):
    assert _d(text).intent is not Intent.DISPUTE


@pytest.mark.parametrize("text,intent,tag", [
    ("все деньги ушли на лекарства", Intent.CANT_PAY, "sensitive"),
    ("كل المال ذهب على العلاج", Intent.CANT_PAY, "sensitive"),
    ("мой муж в больнице", Intent.CANT_PAY, "sensitive"), ("زوجي في المستشفى", Intent.CANT_PAY, "sensitive"),
    ("я не должна вам ничего", Intent.DISPUTE, "lang:ru"), ("لا أدين لكم بشيء", Intent.DISPUTE, "lang:ar"),
    ("мой адвокат свяжется с вами", Intent.LEGAL, "legal"), ("мама умерла", Intent.CANT_PAY, "deceased")])
def test_ruar_protective_intents_no_reply(text, intent, tag):
    d = _d(text)
    assert d.intent is intent and tag in d.tags and d.reply is None and d.stop is Stop.PAUSE and not d.auto_send


@pytest.mark.parametrize("text", ["я уже заплатил", "не мой номер", "здравствуйте"])
def test_ruar_non_protective_stays_unknown(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.reply is None and d.stop is Stop.PAUSE


@pytest.mark.parametrize("text", ["לא הסכמתי לשלם ביום שישי", "לא הסכמתי לשלם מחר", "I never agreed to pay on Friday",
                                  "I never agreed to pay it by Friday"])
def test_s14_date_only_denial_neither_dispute_nor_promise(text):
    # משפט 25.12 §14 (גבול): הכחשת מועד בלבד ⇒ לא מחלוקת ולא הבטחה (כרטיס רגיל)
    d = _d(text)
    assert d.intent not in (Intent.DISPUTE, Intent.PROMISE) and d.promise_date is None, d.intent


@pytest.mark.parametrize("text", ["אני חולה בסרטן, אשלם ביום שישי", "I'm on chemo, I'll pay Friday",
                                  "I have cancer, I'll pay Friday"])
def test_s13_severe_own_illness_protection_wins(text):
    # משפט 25.12 §13.2: מחלה קשה של הכותב/ת (סרטן / כימו) ⇒ כמו אשפוז. דיאליזה / לוקמיה + מועד — פתוח (BACKLOG)
    d = _d(text)
    assert "sensitive" in d.tags and d.promise_date is None and d.stop is Stop.PAUSE


def test_s13_card_says_only_mentioned_illness():
    # משפט 25.12 §13(ב)+(ג): מענה האישור לא מזכיר מחלה; בכרטיס לכל היותר «ציין/ה מחלה»
    d = _d("אני חולה, אשלם ביום שישי")
    assert "ציין/ה מחלה" in d.owner_summary and "חול" not in (d.reply or "").split(":", 1)[-1]
