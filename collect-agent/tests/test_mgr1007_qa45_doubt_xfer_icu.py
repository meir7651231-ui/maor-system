"""מנהל 1007 · QA45 🟠 (סט עיוור #45, זרימות q45-U2 / U5 / N3 / S3).

(א) ספק עם סייג: «נדמה לי ששילמתי, אבל אני לא זוכרת» / «ייתכן שבעלי כבר שילם, לא בטוחה» ⇒ היה PAID_CLAIM
    («טוען/ת ששילם/ה 1,200 ₪») — משפט 25.12 §15: ספק בתשלום ≠ טענת תשלום.
(ב) «היא לא אמרה שהיא לא תשלם, היא תעביר מחר» ⇒ היה UNKNOWN, המועד אבד.
(ג) «my husband is in intensive care, I'll pay next week» ⇒ היה הבטחה בלי `sensitive` («in the ICU» כבר היה רגיש).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

HEDGED_UNSURE = ["נדמה לי ששילמתי, אבל אני לא זוכרת", "ייתכן שבעלי כבר שילם, לא בטוחה",
                 "יכול להיות ששילמתי, אני לא בטוחה", "אולי שילמנו, אנחנו לא זוכרים",
                 "I think I paid, but I'm not sure", "maybe my husband paid, not sure"]
# ננעל שלא השתנה: סייג לבדו (שארית 1006 א — להכרעת משפט / מוצר), ספק על המועד, שני משפטים, טענה בלי סייג.
STILL_CLAIM = ["נראה לי ששילמתי", "אולי שילמתי", "נדמה לי ששילמתי, אבל אני לא זוכרת מתי",
               "אולי שילמתי. לא בטוחה", "שילמתי, אבל אני לא זוכרת",
               "I think I paid yesterday, not sure why you keep texting"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "רונית לוי"}))


@pytest.mark.parametrize("text", HEDGED_UNSURE)
def test_hedged_doubt_is_not_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.NONE, (d.intent, d.stop)
    assert "טוען" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", STILL_CLAIM)
def test_claim_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is Stop.PAUSE, (d.intent, d.stop)


@pytest.mark.parametrize("text,day", [("היא לא אמרה שהיא לא תשלם, היא תעביר מחר", 9),
                                      ("הוא לא אמר שהוא לא ישלם, הוא יעביר ביום שישי", 13),
                                      ("היא לא סירבה לשלם, היא תעביר ביום שישי", 13)])
def test_third_person_denied_refusal_transfer_is_promise(text, day):
    # מנהל 1050 (⚖️ משפט 27.12 §26): כל ההודעה בגוף שלישי ⇒ לא הבטחה של החייב/ת — השהיה, והמועד בכרטיס בלבד
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.PAUSE and d.promise_date is None, (d.intent, d.stop)
    assert f"{day}.11" in d.owner_summary and "צד שלישי כתב/ה" in d.owner_summary


def test_third_person_transfer_without_date_untouched():
    assert _d("היא לא אמרה שהיא לא תשלם, היא תעביר").intent is not Intent.PROMISE


@pytest.mark.parametrize("text", ["my husband is in intensive care, I'll pay next week",
                                  "my mom is in the intensive care unit, I'll pay tomorrow",
                                  "I'm in intensive care, will pay Friday",
                                  "my husband is in critical care, I'll pay next week"])
def test_intensive_care_is_sensitive_pause(text):
    d = _d(text)
    assert "sensitive" in d.tags and d.stop is Stop.PAUSE and d.promise_date is None, (d.intent, d.tags)


def test_control_flu_still_promise():
    d = _d("הייתי חולה בשפעת, אשלם מחר")
    assert d.intent is Intent.PROMISE and d.promise_date is not None
