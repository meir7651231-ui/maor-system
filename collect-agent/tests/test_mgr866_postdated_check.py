"""מנהל 866 (מבקר 650 UUUUUUUUUUUUUUU 🟠): צ'ק דחוי לתאריך עתידי נקרא כתשלום שבוצע — כרטיס «טוען/ת ששילם/ה 1,200 ₪»
וטיוטת «תודה שעדכנתם! … נבדוק את התשלום» על צ'ק שעוד אי אפשר להפקיד. עכשיו: תג postdated_check + כרטיס 📅, בלי מענה
אוטומטי; הכוונה נשארת PAID_CLAIM (אותה השהיה), וכשהמועד ידוע ההשהיה של השיחה לא נגמרת לפניו. היום בבדיקות: 8.11.2026.
"""
from datetime import date

import pytest

from app.conversation import POSTDATED_CHECK_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,due", [
    ("נתתי לכם צ'ק דחוי ל-1.12", date(2026, 12, 1)),
    ("שלחתי צ'ק דחוי לתאריך 15.12", date(2026, 12, 15)),
    ("נתתי צ'ק דחוי, הוא ייפרע ב-1.12", date(2026, 12, 1)),
    ("נתתי צ'ק לתאריך 20.12", date(2026, 12, 20)),
    ("נתתי צ'ק על 1200 לתאריך 20.12", date(2026, 12, 20)),
    ("שילמתי בשיק מעותד ל-30.11", date(2026, 11, 30)),
    ("העברתי לכם ל-1.12 בצ'ק", date(2026, 12, 1)),
])
def test_postdated_with_date(text, due):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and POSTDATED_CHECK_TAG in d.tags
    assert d.reply is None and d.auto_send is False          # לא «תודה, נבדוק את התשלום» על צ'ק שלא נפרע
    assert d.stop is Stop.PAUSE and d.pause_until > due      # ההשהיה לא נגמרת לפני מועד הצ'ק
    head = d.owner_summary.split("ההודעה:")[0]
    assert "📅" in head and "טוען/ת ששילם/ה" not in head and f"{due.day}.{due.month}" in head
    assert any("רק אחרי שהצ'ק נפרע" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", ["נתתי לכם צ'ק דחוי", "שילמתי בצ'ק דחוי", "נתתי לכם צ'קים דחויים"])
def test_postdated_without_date(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and POSTDATED_CHECK_TAG in d.tags and d.reply is None
    assert d.pause_until == date(2026, 11, 15)               # בלי מועד — ההשהיה כמו בכל «שילמתי»
    assert "בלי מועד" in d.owner_summary


@pytest.mark.parametrize("text", [
    "נתתי לכם צ'ק", "שילמתי בצ'ק", "שילמתי בצ'ק ב-1.11", "נתתי צ'ק ב-1.11",   # בלי «דחוי» ובלי מועד פירעון
    "נתתי צ'ק דחוי ל-1.11",                 # המועד כבר עבר
    "הפקדתם את הצ'ק הדחוי שלי",             # כבר הופקד
    # «נתתי צ'ק דחוי ל-1.12 והוא חזר» — עבר במנהל 867 (שארית 866 א) לתשלום שלא עבר (test_mgr867_voided_…)
    "נתתי צ'ק ל-3 תשלומים", "נתתי צ'ק לדני", "שילמתי ל-1.12", "שילמתי",
])
def test_unchanged_plain_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and POSTDATED_CHECK_TAG not in d.tags
    assert "טוען/ת ששילם/ה" in d.owner_summary


def test_other_routes_unchanged():
    assert _d("אשלם בצ'ק דחוי ל-1.12").intent is Intent.PROMISE
    split = _d("שילמתי 600 במזומן ו-600 בצ'ק דחוי")
    assert split.paid_agorot == 60000 and "partial" in split.tags and POSTDATED_CHECK_TAG not in split.tags
    out = _d("שילמתי בצ'ק דחוי, תפסיקו לשלוח הודעות")
    assert out.intent is Intent.OPT_OUT and out.stop is Stop.PERMANENT and POSTDATED_CHECK_TAG not in out.tags


def test_end_to_end_card_and_pause(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נתתי לכם צ'ק דחוי ל-1.12")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "צ'ק דחוי" in summary.split("ההודעה:")[0]
    cust = svc.db.one("SELECT paused_reason FROM customers WHERE paused_reason IS NOT NULL AND paused_reason<>''")
    assert cust["paused_reason"] == "paid_claim"             # אותה השהיה כמו «שילמתי» — רק בעל העסק משחרר
