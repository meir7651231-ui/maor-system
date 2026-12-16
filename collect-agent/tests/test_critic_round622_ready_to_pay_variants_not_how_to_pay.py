"""מבקר 622 (SSSSSSSSSSSSSS 🟠): לקוח שמודיע שהוא רוצה/מוכן לשלם עכשיו לא מקבל קישור. מספיקה מילה אחת נוספת:
«אני רוצה לשלם» = HOW_TO_PAY (טיוטת קישור), אבל «אני רוצה לשלם עכשיו», «אני רוצה לשלם בכרטיס», «אני מוכנה לשלם»,
«בא לי לשלם», «אני רוצה לסגור את החוב», «I'm ready to pay», «I want to settle the debt» ⇒ UNKNOWN + NORMAL.
מקצה לקצה: needs_owner=1, טיוטה ריקה בסטטוס needs_owner — אין קישור עד שהבעלים פנוי; הלקוח הכי חם נתקע בתור.
באנגלית «I want to pay now» / «I want to pay by card» = HOW_TO_PAY — כלומר זה פער עקביות, לא הכרעה.
בקרות: «אני רוצה לשלם», «I want to pay now», «I want to pay by card», «איך משלמים?» = HOW_TO_PAY עם טיוטת קישור.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

READY = ["אני רוצה לשלם עכשיו", "אני רוצה לשלם בכרטיס", "אני מוכנה לשלם", "בא לי לשלם", "אני רוצה לסגור את החוב",
         "I'm ready to pay", "I want to settle the debt"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSS: רצון/מוכנות לשלם ⇒ UNKNOWN, בלי קישור")
@pytest.mark.parametrize("text", READY)
def test_ready_to_pay_is_how_to_pay(text):
    assert _d(text).intent == Intent.HOW_TO_PAY


@pytest.mark.parametrize("text", ["אני רוצה לשלם", "I want to pay now", "I want to pay by card", "איך משלמים?"])
def test_control_plain_wish_is_how_to_pay(text):
    assert _d(text).intent == Intent.HOW_TO_PAY


def _draft(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    return svc.db.one("SELECT status, body FROM drafts LIMIT 1")


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSS: מקצה לקצה — טיוטה ריקה needs_owner במקום קישור")
@pytest.mark.parametrize("text", ["אני רוצה לשלם עכשיו", "I'm ready to pay"])
def test_end_to_end_link_draft(svc, text):
    assert _draft(svc, text)["status"] == "pending_approval"


def test_control_end_to_end_plain_wish_link_draft(svc):
    d = _draft(svc, "אני רוצה לשלם")
    assert d["status"] == "pending_approval" and "קישור" in d["body"]
