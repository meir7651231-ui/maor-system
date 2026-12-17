"""מבקר 650 (UUUUUUUUUUUUUUU 🟠): צ'ק דחוי לתאריך עתידי נקרא כתשלום שבוצע.
חוב 1,200 ₪, היום 8.11. «נתתי לכם צ'ק דחוי ל-1.12», «שלחתי צ'ק דחוי לתאריך 15.12», «נתתי צ'ק דחוי, הוא ייפרע
ב-1.12», «נתתי צ'ק לתאריך 20.12» ⇒ PAID_CLAIM נקי (בלי תגית, בלי תאריך): לבעל העסק «טוען/ת ששילם/ה 1,200 ₪.
התזכורות הושהו עד שתבדקו», והשהיה עד 15.11 — שבועיים לפני שהצ'ק בכלל ניתן להפקדה. בעל העסק בודק בבנק ב-15.11,
לא מוצא כלום, והתזכורות חוזרות ללקוח שכבר מסר צ'ק. המנוע עצמו קובע «צ'ק דחוי אינו כסף שהתקבל» (מנהל 846/634).
בקרות: «שילמתי 600 במזומן ו-600 בצ'ק דחוי» ⇒ partial 600 (846); «אשלם בצ'ק דחוי ל-1.12» ⇒ PROMISE עם תאריך;
«נתתי לכם צ'ק» (בלי תאריך עתידי) ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUU: צ'ק דחוי לתאריך עתידי ⇒ PAID_CLAIM נקי + השהיה עד 15.11")
@pytest.mark.parametrize("text", ["נתתי לכם צ'ק דחוי ל-1.12", "שלחתי צ'ק דחוי לתאריך 15.12",
                                  "נתתי צ'ק דחוי, הוא ייפרע ב-1.12", "נתתי צ'ק לתאריך 20.12"])
def test_postdated_check_not_plain_paid(text):
    d = _d(text)
    assert d.tags or d.promise_date is not None or d.intent != Intent.PAID_CLAIM, (d.intent, d.tags, d.pause_until)


def test_control_split_with_postdated():
    d = _d("שילמתי 600 במזומן ו-600 בצ'ק דחוי")
    assert d.paid_agorot == 60000 and "partial" in d.tags


def test_control_promise_by_postdated():
    d = _d("אשלם בצ'ק דחוי ל-1.12")
    assert d.intent == Intent.PROMISE and d.promise_date is not None


def test_control_plain_check_given():
    assert _d("נתתי לכם צ'ק").intent == Intent.PAID_CLAIM


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUU: מקצה לקצה — כרטיס «טוען/ת ששילם/ה» על צ'ק ל-1.12")
def test_end_to_end_postdated(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נתתי לכם צ'ק דחוי ל-1.12")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "טוען/ת ששילם/ה" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_plain_paid(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "טוען/ת ששילם/ה" in summary
