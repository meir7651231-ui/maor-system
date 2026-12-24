"""critic סבב 596 · SSSSSSSSSSSSS 🟡 (גבי מנוע) — תקיפת 7cde424b (QQQQQQQQQQQQQ): בקשה לשלוח קישור לצד שלישי עוקפת.

התיקון מזהה פנייה לצד שלישי רק כשהכוונה הראשית היא PROMISE/CALLBACK, ובאנגלית רק עם text/call/contact/...
(בלי send). לכן:
- «בעלי ישלם, שלחו לו קישור לתשלום למספר 0527654321» ⇒ how_to_pay נקי, escalate=none. מקצה לקצה (SMS, אומת):
  needs_owner=0, בלי השהיה, טיוטת קישור-תשלום **ללקוחה**, תקציר «שאל/ה איך משלמים — נשלח קישור תשלום» — המספר
  והמשלם האחר נבלעים.
- «my husband will pay, send him the link at 052-7654321» ⇒ promise בלי תאריך, escalate=none; מקצה לקצה:
  needs_owner=0, השהיה promise:until=11.11, תקציר «אמר/ה שישלם/תשלם» בלי המספר.
בקרה: «אבא שלי ישלם, תפנו אליו 052-7654321» ⇒ callback + third_party_redirect (התיקון עובד בניסוח המקורי).

נסגר (גבי backend 24.12, הוראת Grok): (א) זיהוי הצד השלישי רץ גם כשהכוונה הראשית היא קישור / העתק / לא-ברור — בתנאי
שפועל-השליחה מכוון לצד שלישי («שלחו לו», «תשלחו לבעלי», «send the invoice to my accountant»), לא ללקוח/ה עצמו/ה
(«שלחו לי קישור, בעלי ישלם» נשאר קישור נקי). (ב) באנגלית נוסף send — רק עם מושא של הודעה (link / invoice / …), כדי
ש«I'll send them the money tomorrow» יישאר הבטחה. (ג) בלי מספר («בעלי ישלם, שלחו לו את הקישור») ⇒ כרטיס, בלי פנייה.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


BYPASS = ["בעלי ישלם, שלחו לו קישור לתשלום למספר 0527654321",
          "my husband will pay, send him the link at 052-7654321"]


@pytest.mark.parametrize("t", BYPASS)
def test_send_link_to_third_party_is_redirect(t):
    d = _d(t)
    assert "third_party_redirect" in d.tags and d.escalate != Escalation.NONE, (d.intent, d.escalate, d.tags)


def test_inbound_send_link_reaches_owner_with_number(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", BYPASS[0])
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and "0527654321" in (out.get("owner_summary") or ""), (dict(row), out["intent"])


def test_control_original_phrasing_still_redirects():
    d = _d("אבא שלי ישלם, תפנו אליו 052-7654321")
    assert d.intent == Intent.CALLBACK and "third_party_redirect" in d.tags


MORE = ["אשתי תשלם, תשלחו לה את הקישור ל-052-7654321", "תשלחו לבעלי את הקישור לתשלום 0527654321",
        "שלחו את החשבונית לרואה החשבון שלי 052-7654321", "send the link to my husband at 052-7654321",
        "please send the invoice to my accountant at 0527654321",
        "my wife pays the bills, send her the invoice 0527654321"]


@pytest.mark.parametrize("t", MORE)
def test_more_send_to_third_party_variants(t):
    d = _d(t)
    assert "third_party_redirect" in d.tags and d.escalate != Escalation.NONE and not d.auto_send, (d.intent, d.tags)
    assert "0527654321" in d.owner_summary and d.promise_date is None
    assert "pay.example" not in (d.reply or "")   # שום קישור תשלום בטיוטה — לא ללקוח/ה ולא לצד השלישי


OWN = ["שלחו לי קישור, בעלי ישלם", "שלחו לי קישור לתשלום למספר 0527654321", "תשלחו לי את הקישור שוב",
       "send me the link, my husband will pay", "איך משלמים?"]


@pytest.mark.parametrize("t", OWN)
def test_link_to_the_customer_herself_stays_clean(t):
    d = _d(t)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE, (d.intent, d.escalate, d.tags)
    assert "third_party_redirect" not in d.tags and "third_party_link_request" not in d.tags


def test_send_money_is_a_promise_not_a_redirect():
    d = _d("I'll send them the money tomorrow")
    assert d.intent == Intent.PROMISE and d.escalate == Escalation.NONE and d.promise_date is not None


@pytest.mark.parametrize("t", ["בעלי ישלם, שלחו לו את הקישור", "my husband will pay, send him the link"])
def test_send_to_third_party_without_number_still_reaches_owner(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE and not d.auto_send, (d.intent, d.escalate, d.tags)
    assert {"third_party_link_request", "promise_with_third_party"} & set(d.tags), d.tags


def test_how_to_pay_send_to_third_without_number_keeps_draft_with_card():
    d = _d("איך משלמים? תשלחו לבעלי את הקישור")
    if d.intent == Intent.HOW_TO_PAY:
        assert "third_party_link_request" in d.tags and d.escalate != Escalation.NONE and not d.auto_send
        assert "צד שלישי" in d.owner_summary


def test_inbound_send_link_pauses_and_sends_no_link(svc):
    """מקצה לקצה: ההשהיה עד הכרעת בעל העסק, והטיוטה ללקוחה בלי קישור תשלום ובלי המספר של הצד השלישי."""
    svc.sync()
    out = svc.inbound("sms", "050-1234567", BYPASS[0])
    assert out["intent"] == "callback" and "third_party_redirect" in out["tags"] and out["stop"] == "pause"
    row = svc.db.one("SELECT body, to_addr FROM drafts WHERE intent='callback'")
    assert row is not None and "7654321" not in row["to_addr"]            # הטיוטה ללקוחה, לא לצד השלישי
    assert "0527654321" not in row["body"] and "pay.example" not in row["body"] and "/p/" not in row["body"]
