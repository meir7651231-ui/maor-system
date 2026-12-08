"""מנהל 690 (מבקר 445 · DDDDDDDD 🟠 — רגרסיה של 689): «I don't owe this yet / now / until the 15th» ו«אני לא חייבת
את זה עכשיו, אשלם בסוף החודש» סווגו כמחלוקת (השהיה + כרטיס דחוף) — הלקוח אומר **מתי** ישלם, לא שאינו חייב.
הכלל של הטבלה העברית (`test_engine_dispute_timing_table`: «לא חייבת אותה» + תואר-זמן) הורחב לשתי צורות המושא
(«אותה» / «את זה / את הסכום (הזה)») ולאנגלית: עיתוי בלי סיבה ⇒ לא מחלוקת; עם סיבה או תנאי ⇒ מחלוקת.
"""
import pytest

from app.conversation import Intent, detect

EN_HEADS = ["I don't owe this", "i dont owe it", "We do not owe that", "I don't owe the full amount",
            "we don't owe this invoice", "I don't owe you this"]
EN_TIMING = ["yet", "now", "right now", "today", "at the moment", "for now", "until friday", "until the 15th",
             "till next month", "until next week", "before the 10th", "currently"]
EN_NOT_DISPUTE = ["", ", it's due next week", ", I'll pay on the 10th", ", my mistake, will pay tomorrow",
                  ", I get paid on friday", " because I have no money"]
EN_REASON = [", the amount is wrong", " because it's incorrect", ", it is not mine", ", I never ordered this",
             ", we didn't order that", ", you overcharged me", ", there is a mistake in the bill",
             ", I was charged twice"]

HE_HEADS = ["אני לא חייבת את זה", "אני לא חייב את הסכום", "אנחנו לא חייבים את הסכום הזה", "אני לא חייבת את הכסף הזה"]
HE_TIMING = ["עכשיו", "עדיין", "כרגע", "היום", "השבוע"]
HE_NOT_DISPUTE = ["", ", אשלם בסוף החודש", ", טעות שלי, אשלם מחר", " כי אין לי כסף", ", לא נכון לשלם לפני שמגיע המועד"]
HE_REASON = [" כי היא שגויה", ", זה בכלל לא שלי", " כי יש טעות בסכום", ", הסכום לא נכון", " כי לא הזמנתי את זה"]


@pytest.mark.parametrize("head", EN_HEADS)
@pytest.mark.parametrize("when", EN_TIMING)
@pytest.mark.parametrize("tail", EN_NOT_DISPUTE)
def test_en_timing_without_reason_is_not_dispute(head, when, tail):
    t = f"{head} {when}{tail}"
    assert Intent.DISPUTE not in detect(t), t


@pytest.mark.parametrize("head", EN_HEADS)
@pytest.mark.parametrize("when", EN_TIMING)
@pytest.mark.parametrize("tail", EN_REASON)
def test_en_timing_then_reason_is_dispute(head, when, tail):
    t = f"{head} {when}{tail}"
    assert Intent.DISPUTE in detect(t), t


@pytest.mark.parametrize("head", EN_HEADS)
def test_en_bare_head_is_dispute(head):
    """689 נשאר: בלי תואר-זמן — מחלוקת."""
    assert Intent.DISPUTE in detect(head), head
    assert Intent.DISPUTE in detect(head + "."), head


@pytest.mark.parametrize("text", [
    "I don't owe this until you fix the invoice",          # תנאי, לא מועד
    "I don't owe it until they send a corrected bill",
    "we don't owe this till you deliver the goods",
    "I don't owe this before you finish the job",
    "I don't owe this until it's fixed",
    "I don't owe this anymore, I paid",                    # «anymore» לא ברשימת העיתוי במכוון
    "I don't owe this, not now and not ever",              # פסיק — התואר לא צמוד למושא
    "we don't owe you anything",
    "I don't think I owe this",
])
def test_en_condition_and_controls_stay_dispute(text):
    assert Intent.DISPUTE in detect(text), text


@pytest.mark.parametrize("text", ["I don't owe this yet, I'll pay on the 10th",
                                  "I don't owe it until friday, will pay then",
                                  "אני לא חייבת את זה עכשיו, אשלם בסוף החודש", "אנחנו לא חייבים את זה כרגע, אשלם מחר"])
def test_timing_with_promise_is_promise_only(text):
    got = detect(text)
    assert Intent.DISPUTE not in got and Intent.PROMISE in got, (text, got)


@pytest.mark.parametrize("head", HE_HEADS)
@pytest.mark.parametrize("when", HE_TIMING)
@pytest.mark.parametrize("tail", HE_NOT_DISPUTE)
def test_he_et_ze_timing_without_reason_is_not_dispute(head, when, tail):
    t = f"{head} {when}{tail}"
    assert Intent.DISPUTE not in detect(t), t


@pytest.mark.parametrize("head", HE_HEADS)
@pytest.mark.parametrize("when", HE_TIMING)
@pytest.mark.parametrize("tail", HE_REASON)
def test_he_et_ze_timing_then_reason_is_dispute(head, when, tail):
    t = f"{head} {when}{tail}"
    assert Intent.DISPUTE in detect(t), t


@pytest.mark.parametrize("text", ["אני לא חייבת את זה", "אני לא חייב את הסכום הזה", "אני לא חייבת את זה.",
                                  "אני לא חייבת את זה עד שתתקנו", "אני לא חייבת 1200", "אני לא חייבת."])
def test_he_bare_and_condition_stay_dispute(text):
    assert Intent.DISPUTE in detect(text), text
