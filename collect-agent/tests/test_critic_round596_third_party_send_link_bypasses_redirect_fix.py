"""critic סבב 596 · SSSSSSSSSSSSS 🟡 (גבי מנוע) — תקיפת 7cde424b (QQQQQQQQQQQQQ): בקשה לשלוח קישור לצד שלישי עוקפת.

התיקון מזהה פנייה לצד שלישי רק כשהכוונה הראשית היא PROMISE/CALLBACK, ובאנגלית רק עם text/call/contact/...
(בלי send). לכן:
- «בעלי ישלם, שלחו לו קישור לתשלום למספר 0527654321» ⇒ how_to_pay נקי, escalate=none. מקצה לקצה (SMS, אומת):
  needs_owner=0, בלי השהיה, טיוטת קישור-תשלום **ללקוחה**, תקציר «שאל/ה איך משלמים — נשלח קישור תשלום» — המספר
  והמשלם האחר נבלעים.
- «my husband will pay, send him the link at 052-7654321» ⇒ promise בלי תאריך, escalate=none; מקצה לקצה:
  needs_owner=0, השהיה promise:until=11.11, תקציר «אמר/ה שישלם/תשלם» בלי המספר.
בקרה: «אבא שלי ישלם, תפנו אליו 052-7654321» ⇒ callback + third_party_redirect (התיקון עובד בניסוח המקורי).
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


BYPASS = ["בעלי ישלם, שלחו לו קישור לתשלום למספר 0527654321",
          "my husband will pay, send him the link at 052-7654321"]


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSS: «שלחו לו קישור» / «send him the link» עוקפים זיהוי צד שלישי")
@pytest.mark.parametrize("t", BYPASS)
def test_send_link_to_third_party_is_redirect(t):
    d = _d(t)
    assert "third_party_redirect" in d.tags and d.escalate != Escalation.NONE, (d.intent, d.escalate, d.tags)


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSS: מקצה לקצה — needs_owner=0, קישור ללקוחה, המספר נבלע")
def test_inbound_send_link_reaches_owner_with_number(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", BYPASS[0])
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and "0527654321" in (out.get("owner_summary") or ""), (dict(row), out["intent"])


def test_control_original_phrasing_still_redirects():
    d = _d("אבא שלי ישלם, תפנו אליו 052-7654321")
    assert d.intent == Intent.CALLBACK and "third_party_redirect" in d.tags
