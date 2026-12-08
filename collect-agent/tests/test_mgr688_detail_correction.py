"""מנהל 688 (מבקר 443 · ZZZZZZZ 🟡 + חיזוק YYYYYYY): בקשה לתקן פרט אישי מסוים (כתובת / שם / טלפון / מייל).
(א) ZZZZZZZ — backend: הבקשה לא נרשמה במרשם (§14) ⇒ מועד 30 הימים לא רץ; עכשיו `dsr.detect` מזהה פרט מסוים, וכרטיס
«✏️ לתקן פרט אישי» של המנוע (תג `detail_correction`) תמיד מלווה בבקשה רשומה.
(ב) YYYYYYY תוקן במקביל ע"י גבי מנוע (`7a19e020`), אבל הווטו בדק רק «אין מילת חוב» ⇒ מחלוקת אמיתית לצד הבקשה
(«…אני לא חייבת כלום», «…לא הזמנתי», «…לא אשלם עד שתתקנו», «…i never ordered this») נפלה ל-unknown **בלי השהיה** ועם
כרטיס «זו לא מחלוקת על החוב». עכשיו: מסווגים שוב בלי פסוקית הפרט — נשארה מחלוקת ⇒ נשארת."""
from __future__ import annotations

import pytest

from app import dsr
from app.conversation import Intent, Stop, detect, respond
from evals.harness import build_ctx

ADDR = "הכתובת שלי אצלכם לא נכונה, תתקנו"

FIX_ONLY = [
    ADDR,
    "השם שלי מאוית לא נכון במערכת שלכם, תתקנו בבקשה",
    "השם שלי שגוי אצלכם, תתקנו",
    "הכתובת שלי אצלכם לא נכונה. תתקנו את זה בבקשה",
    "הכתובת שלי לא נכונה אצלכם, נא תעדכנו",
    "הטלפון אצלכם שגוי, תתקנו",
]


@pytest.mark.parametrize("text", FIX_ONLY)
def test_fix_only_is_not_dispute_and_is_registered(text):
    assert Intent.DISPUTE not in detect(text)
    assert dsr.detect(text) == ["correction"]
    d = respond(text, build_ctx({}))
    assert "detail_correction" in d.tags and d.stop == Stop.NONE


@pytest.mark.parametrize("text", [
    "המספר טלפון שלי אצלכם שגוי, תעדכנו", "תתקנו את המייל שלי במערכת", "תעדכנו את המייל שלי",
    "המספר שלי לא נכון", "הכתובת שלי השתנתה", "נא לעדכן את הכתובת אצלכם",
    "your records have my address wrong, please fix it", "please update my email address in your system",
    "my name is misspelled in your records", "you have my phone number wrong", "fix my address in your records",
])
def test_specific_detail_registered_as_correction(text):
    assert dsr.detect(text) == ["correction"]


@pytest.mark.parametrize("text", [
    "הכתובת שלי אצלכם לא נכונה וגם הסכום לא נכון, תתקנו",   # מחלוקת על הסכום לצד הבקשה
    "הכתובת שלי לא נכונה, אני לא חייבת כלום",
    "הכתובת שלי אצלכם לא נכונה, תתקנו ואז אשלם",            # תשלום מותנה בתיקון ⇒ הצד הבטוח
    "השם שלי שגוי אצלכם ולא הזמנתי את זה",
    "הכתובת שלי אצלכם לא נכונה ולא הזמנתי כלום",
    "הכתובת שלי לא נכונה, העבודה לא בוצעה",
    "הכתובת שלי אצלכם לא נכונה, לא אשלם עד שתתקנו",
    "my address is wrong and i never ordered this",
])
def test_real_dispute_next_to_the_request_stays_dispute(text):
    assert Intent.DISPUTE in detect(text)
    d = respond(text, build_ctx({}))
    assert d.stop != Stop.NONE and "detail_correction" not in d.tags
    assert "לא מחלוקת" not in (d.owner_summary or "")
    assert "correction" in dsr.detect(text)                  # ועדיין נרשמת בקשת התיקון


@pytest.mark.parametrize("text", [
    "הסכום לא נכון", "החשבונית שלי אצלכם לא נכונה", "תתקנו", "תתקנו את הסכום",
])
def test_control_disputes_untouched(text):
    assert Intent.DISPUTE in detect(text)
    assert dsr.detect(text) == []


@pytest.mark.parametrize("text", [
    "הכתובת בחשבונית לא נכונה", "השם שלי בחשבונית שגוי", "השם שלי שגוי בחשבונית", "תשנו את השם שלי בחשבונית",
    # ↑ פרט **בחשבונית** = תיקון חשבונית (invoice_fix), לא בקשת תיקון מאגר
    "המספר לא נכון", "זה לא המספר שלי",                     # מספר שגוי — מסלול אחר
    "המספר שלי 0501234567", "השם שלי דנה", "i will update my address", "please update my invoice",
    "אין צורך לתקן את הכתובת שלי", "לא צריך לעדכן את המייל שלי אצלכם",   # שלילה
])
def test_control_not_registered(text):
    assert dsr.detect(text) == []


def test_wrong_number_routes_unchanged():
    assert detect("המספר לא נכון") == [Intent.WRONG_PERSON]
    assert detect("זה לא המספר שלי") == [Intent.WRONG_PERSON]


def test_inbound_no_dispute_but_dsr_and_actionable_card(svc):
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", ADDR)
    c = svc.db.one("SELECT disputed, paused_reason FROM customers WHERE id=1")
    assert c["disputed"] == 0 and (c["paused_reason"] or "") != "dispute"
    rows = svc.db.q("SELECT kind, status FROM dsr WHERE customer_id=1")
    assert [(r["kind"], r["status"]) for r in rows] == [("correction", "open")]
    assert res["intent"] != "dispute" and "dispute" not in res["secondary"] and res["escalate"]
    assert "חולק" not in res["owner_summary"] and "לתקן פרט אישי" in res["owner_summary"]
    assert "detail_correction" in res["tags"] and res["stop"] == "none"   # הכרעת Grok: בלי לעצור את הגבייה
    assert res["auto_reply"] is None                          # שום תשובה אוטומטית ללקוח על בקשת תיקון
    alert = svc.db.one("SELECT body FROM messages WHERE intent='dsr' AND direction='system'")
    assert "בקשת תיקון מידע" in alert["body"]


@pytest.mark.parametrize("text", ["הפרטים שלי אצלכם לא מעודכנים", "המיקוד שלי לא נכון", "my details are wrong"])
def test_engine_card_always_comes_with_a_registered_request(svc, text):
    """הכרטיס מבטיח «§14, עד 30 יום» ⇒ חייבת להיות שורה במרשם, גם לניסוח שרק המנוע תופס (חגורה ב-inbox)."""
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", text)
    assert "detail_correction" in res["tags"]
    assert [r["kind"] for r in svc.db.q("SELECT kind FROM dsr WHERE customer_id=1 AND status='open'")] == ["correction"]


def test_request_inside_thanks_or_promise_is_still_registered(svc):
    """«…, תתקנו בבקשה תודה» ⇒ thanks / «…, אשלם מחר» ⇒ promise: אין כרטיס ✏️, אבל ההתראה מהמרשם מגיעה."""
    svc.sync()
    svc.plan()
    svc.inbound("sms", "972501234567", "הכתובת שלי לא נכונה, אשלם מחר")
    assert svc.db.one("SELECT kind FROM dsr WHERE customer_id=1")["kind"] == "correction"


def test_negated_request_gets_no_action(svc):
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", "אין צורך לתקן את הכתובת שלי")
    assert "detail_correction" not in res["tags"]
    assert svc.db.q("SELECT 1 FROM dsr") == []


def test_inbound_amount_dispute_still_disputes(svc):
    svc.sync()
    svc.plan()
    svc.inbound("sms", "972501234567", "הכתובת שלי אצלכם לא נכונה וגם הסכום לא נכון, תתקנו")
    assert svc.db.one("SELECT disputed FROM customers WHERE id=1")["disputed"] == 1
