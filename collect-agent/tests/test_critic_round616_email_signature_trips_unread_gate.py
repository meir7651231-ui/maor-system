"""מבקר 616 (MMMMMMMMMMMMMM, רגרסיה של שער 605 — 34ffb9b8 ואילך): `strip_reply` (channels) חותך רק חתימות עורך-דין
ומשפטי-סודיות מסוימים; חתימת-מכשיר אוטומטית («Sent from my iPhone», «נשלח מה-Galaxy שלי», «Get Outlook for Android»,
«Sent from Yahoo Mail for iPhone») והודעות-סודיות נפוצות («This e-mail message and any attachments are confidential…»,
«הודעת דוא"ל זו וכל קבציה המצורפים חסויים…», «The information in this email is confidential…») נשארות בגוף — ושער
«משפט שלא זוהה» רואה בהן משפט ⇒ כל «איך משלמים?» ממכשיר-נייד = כרטיס לבעל העסק; עם הודעת-סודיות — גם channel_pref
(«email» בהודעה) + Stop.PAUSE. מקצה לקצה דרך `_email_webhook`: needs_owner=1 (בלי החתימה — 0). ב-34ffb9b8^ כל
המקרים נקיים (אומת ב-worktree).
בקרות: בלי חתימה — נקי; חתימה רגילה מתחת ל-«--» נחתכת ונקייה.
"""
import pytest

from app.channels import strip_reply
from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx

SIGS = ["Sent from my iPhone", "נשלח מה-Galaxy שלי", "Get Outlook for Android", "Sent from Yahoo Mail for iPhone",
        "This e-mail message and any attachments are confidential and may be privileged. If you are not the intended "
        "recipient, please notify the sender immediately and delete this message.",
        "הודעת דוא\"ל זו וכל קבציה המצורפים חסויים. אם קיבלת הודעה זו בטעות, אנא הודע לשולח ומחק אותה.",
        "The information in this email is confidential and intended solely for the addressee."]


def _d(body):
    return respond(strip_reply(body), build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMM: חתימת-מכשיר/סודיות ⇒ כרטיס (ולפעמים השהיה)")
@pytest.mark.parametrize("sig", SIGS)
def test_signature_does_not_escalate_payment_question(sig):
    d = _d("איך משלמים?\n\n" + sig)
    assert d.escalate == Escalation.NONE and d.stop == Stop.NONE, (d.escalate, d.stop, d.tags)


@pytest.mark.parametrize("q", ["איך משלמים?", "how do I pay?"])
def test_control_no_signature_clean(q):
    assert _d(q).escalate == Escalation.NONE


def test_control_dash_signature_stripped_clean():
    assert _d("איך משלמים?\n\n--\nדנה כהן\nמנהלת חשבונות\n050-1234567").escalate == Escalation.NONE


def _email(svc, body):
    svc.sync()
    em = svc.db.one("SELECT email FROM customers LIMIT 1")["email"]
    svc._email_webhook(em, body, "mid-616@x", auth_results="spf=pass dkim=pass dmarc=pass")
    return svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"]


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMM: מקצה לקצה (webhook מייל) — needs_owner=1")
@pytest.mark.parametrize("sig", [SIGS[0], SIGS[4]])
def test_end_to_end_email_with_signature_no_card(svc, sig):
    assert _email(svc, "איך משלמים?\n\n" + sig) == 0


def test_control_end_to_end_email_without_signature_no_card(svc):
    assert _email(svc, "איך משלמים?") == 0
