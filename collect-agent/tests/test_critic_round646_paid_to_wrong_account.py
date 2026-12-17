"""מבקר 646 (QQQQQQQQQQQQQQQ 🟠, תקיפת PAID_CLAIM): תשלום שהלך לחשבון/נמען שגוי נרשם כתשלום — או כ«מספר שגוי».
חוב 1,200 ₪. «שילמתי לחשבון הלא נכון», «שילמתי בטעות לחשבון אחר», «שילמתי 1200 אבל לחברה הלא נכונה»,
«העברתי את ה-1200 לספק אחר בטעות» ⇒ PAID_CLAIM נקי (בלי תגית): השהיית תזכורות עד 15.11, ללקוח «תודה שעדכנתם…
עצרנו את התזכורות», וכרטיס «טוען/ת ששילם/ה 1,200 ₪» — בלי שום סימון שהכסף לא הגיע לעסק. ויותר גרוע:
«העברתי בטעות לחשבון של מישהו אחר» ⇒ WRONG_PERSON — «המספר הוסר» על הלקוח האמיתי (המילים «מישהו אחר»).
בקרות: «שילמתי מחשבון אחר» / «שילמתי מהחשבון של אשתי» (משלם אחר, הכסף אצלנו) ⇒ PAID_CLAIM; «שילמתי» ⇒ PAID_CLAIM;
«זה לא המספר של דנה» ⇒ WRONG_PERSON.
נסגר במנהל 862 (`_wrong_account_gate_862`, תג paid_wrong_account) — סימוני ה-xfail הוסרו.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


WRONG = ["שילמתי לחשבון הלא נכון", "שילמתי בטעות לחשבון אחר", "שילמתי 1200 אבל לחברה הלא נכונה",
         "העברתי את ה-1200 לספק אחר בטעות"]


@pytest.mark.parametrize("text", WRONG)
def test_wrong_account_not_plain_paid(text):
    d = _d(text)
    assert not (d.intent == Intent.PAID_CLAIM and not d.tags), (d.intent, d.tags)


def test_someone_elses_account_not_wrong_person():
    assert _d("העברתי בטעות לחשבון של מישהו אחר").intent != Intent.WRONG_PERSON


@pytest.mark.parametrize("text", ["שילמתי מחשבון אחר", "שילמתי מהחשבון של אשתי", "שילמתי"])
def test_control_other_payer_is_paid(text):
    assert _d(text).intent == Intent.PAID_CLAIM


def test_control_real_wrong_person():
    assert _d("זה לא המספר של דנה").intent == Intent.WRONG_PERSON


def test_end_to_end_wrong_account(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי בטעות לחשבון אחר")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")   # מנהל 862: אין מענה אוטומטי כלל ⇒ ייתכן שאין טיוטה
    assert row is None or "עצרנו את התזכורות" not in (row["body"] or "")


def test_control_end_to_end_paid(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי")
    assert "עצרנו את התזכורות" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
