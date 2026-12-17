"""מבקר 652 (WWWWWWWWWWWWWWW 🟠, תקיפת מנהל 866 / postdated_check): צ'ק דחוי **שבוטל** משהה את השיחה עד מועד הצ'ק.
חוב 1,200 ₪, היום 8.11. «נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו», «נתתי צ'ק דחוי ל-1.12 וביטלתי אותו בבנק»,
«נתתי צ'ק ל-1.12 אבל עשיתי עליו ביטול» ⇒ תג postdated_check, השהיה עד 2.12, וכרטיס «📅 נמסר צ'ק דחוי למועד 1.12»
— בלי שום אזכור שהלקוח ביטל אותו. שלושה שבועות בלי תזכורות על כסף שלא יגיע. (וכן «נתתי לכם צ'ק דחוי לעוד חודש»
⇒ השהיה רק עד 15.11 — התאריך היחסי לא נקרא; לא ב-xfail.)
בקרות: «נתתי צ'ק דחוי ל-1.12» ⇒ postdated_check + השהיה עד 2.12 (866, תקין); «ביטלתי את הצ'ק» ⇒ בלי השהיה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


CANCELLED = ["נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו", "נתתי צ'ק דחוי ל-1.12 וביטלתי אותו בבנק",
             "נתתי צ'ק ל-1.12 אבל עשיתי עליו ביטול"]


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWW: צ'ק דחוי שבוטל ⇒ השהיה עד מועד הצ'ק")
@pytest.mark.parametrize("text", CANCELLED)
def test_cancelled_check_no_pause_to_check_date(text):
    d = _d(text)
    assert d.pause_until is None or str(d.pause_until) < "2026-12-01", (d.pause_until, d.tags)


def test_control_postdated_paused():
    d = _d("נתתי צ'ק דחוי ל-1.12")
    assert "postdated_check" in d.tags and str(d.pause_until) == "2026-12-02"


def test_control_cancel_alone():
    assert _d("ביטלתי את הצ'ק").pause_until is None


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWW: מקצה לקצה — כרטיס «נמסר צ'ק דחוי» בלי אזכור הביטול")
def test_end_to_end_cancelled(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "נמסר צ'ק דחוי" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_postdated(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נתתי צ'ק דחוי ל-1.12")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "נמסר צ'ק דחוי" in summary
