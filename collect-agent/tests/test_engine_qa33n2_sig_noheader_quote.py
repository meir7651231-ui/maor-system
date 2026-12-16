"""גבי מנוע (Grok 16.12): שלושה ממצאים.

1) QA 33 · n2: «תפסיקו לשלוח לי את הסכום הלא נכון» — פועל-עצירה שמושאו הסכום/החשבונית **השגויים** ⇒ היה opt_out
   לצמיתות. עכשיו מחלוקת-סכום (השהיה + כרטיס), לא הסרה. «תפסיקו לשלוח לי הודעות» נשאר הסרה.
2) מבקר 616 · MMMMMMMMMMMMMM: «Sent from my iPhone» / הודעות-סודיות בתחתית המייל נקראו כחלק מהתשובה ⇒ כרטיס לבעלים
   בשאלת תשלום פשוטה. עכשיו נחתכות לפני הסיווג (strip_reply).
3) QA 32 · q32-a-noheader-okthanks: «ok thanks» + ציטוט התזכורת **בלי כותרת** (כולל «Reply STOP to opt out») ⇒
   היה opt_out. עכשיו פסקה מאוחרת עם קישור + פוטר-הסרה = ציטוט שלנו ⇒ נחתכת.
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 85000, "name": "רונית לוי"}))


# ─── 1) n2 ───
@pytest.mark.parametrize("t", [
    "תפסיקו לשלוח לי את הסכום הלא נכון",
    "תפסיקו לשלוח לי את החשבונית השגויה",
    "stop sending me the wrong amount",
    "Stop sending us the incorrect invoice",
])
def test_n2_wrong_object_is_dispute_not_optout(t):
    d = _d(t)
    assert d.intent != Intent.OPT_OUT and Intent.OPT_OUT not in d.all_intents, t
    assert d.stop != Stop.PERMANENT, t
    assert Intent.DISPUTE in d.all_intents, t


@pytest.mark.parametrize("t", [
    "תפסיקו לשלוח לי הודעות", "תפסיקו לשלוח לי", "stop sending me messages",
    "תפסיקו לשלוח לי את הסכום הלא נכון ותפסיקו לשלוח לי הודעות בכלל",
])
def test_n2_real_stop_still_optout(t):
    d = _d(t)
    assert Intent.OPT_OUT in d.all_intents and d.stop == Stop.PERMANENT, t


# ─── 2) חתימות/סודיות ───
SIGS = [
    "Sent from my iPhone", "Sent from my Galaxy", "Get Outlook for Android", "נשלח מה-iPhone שלי",
    "This e-mail message and any attachments are confidential and may be privileged.",
    "The information in this email is confidential and intended solely for the addressee.",
    'הודעת דוא"ל זו וכל קבציה המצורפים חסויים.',
]


@pytest.mark.parametrize("sig", SIGS)
def test_signature_lines_stripped(sig):
    assert strip_reply(f"איך משלמים?\n\n{sig}") == "איך משלמים?"


@pytest.mark.parametrize("sig", SIGS)
def test_signature_does_not_open_owner_card(sig):
    d = _d(strip_reply(f"איך משלמים?\n\n{sig}"))
    assert d.intent == Intent.HOW_TO_PAY and not d.owner_actions, sig


def test_content_after_sent_from_kept():
    # «Sent from abroad: how can I pay?» = תוכן, לא חתימת-מכשיר
    assert "how can I pay" in strip_reply("hi\n\nSent from abroad: how can I pay?")


# ─── 3) ציטוט בלי כותרת ───
QUOTE = ("Avi Plumbing: Hi Ronit, friendly reminder - invoice 4417 for 850 ILS is still open. "
         "Pay online: https://pay.example/r7 Reply STOP to opt out.")


@pytest.mark.parametrize("top", ["ok thanks", "אוקיי תודה", "תודה, אשלם מחר"])
def test_noheader_quote_cut(top):
    assert strip_reply(f"{top}\n\n{QUOTE}") == top
    d = _d(strip_reply(f"{top}\n\n{QUOTE}"))
    assert Intent.OPT_OUT not in d.all_intents and d.stop != Stop.PERMANENT


def test_customer_own_stop_paragraph_kept():
    # פסקה בלי קישור — «STOP» שהלקוח כתב בעצמו נשאר ומסווג
    body = "שילמתי אתמול\n\nReply STOP to opt out - כן, STOP"
    assert "STOP" in strip_reply(body)
    hb = "להסרה השיבו הסר\n\nhttps://pay.example/r7"   # פסקה ראשונה לעולם לא נחתכת
    assert "הסר" in strip_reply(hb)
