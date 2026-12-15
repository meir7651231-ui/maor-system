"""גבי מנוע (Grok 15.12): שני ממצאי זיהוי-כוונה.

1) מבקר 605 · BBBBBBBBBBBBBB: העדפת ערוץ בניסוח טבעי («מייל עדיף לי», «WhatsApp is easier for me») + «איך משלמים?» ⇒
   היה how_to_pay נקי וקישור תשלום ב-SMS. עכשיו מבני: משפט שמזכיר ערוץ אחר ולבדו אינו בקשה מוכרת = העדפת ערוץ ⇒
   השהיה + כרטיס עם הערוץ המבוקש, **בלי** טיוטת קישור בערוץ הנוכחי. דיווח על עבר («שלחתי/שלחתם מייל») / תקלה / הערוץ
   הנוכחי עצמו ⇒ לא העדפה.
2) QA סט 32 · c-mixed: «אשלם מחר, אחרת תתקשרו לבעלי …» — ההבטחה של הלקוח/ה מסומנת בכרטיס לצד המספר; בלי מספר ⇒
   הבטחה נשארת אבל עם כרטיס (לא הבטחה נקייה).
"""
from __future__ import annotations

import pytest

from app.channels import sent_mark, sent_since
from app.conversation import Escalation, Intent, Stop, channel_pref_605, normalize, respond
from evals.harness import build_ctx

Q = " איך משלמים?"


def _d(t, **kw):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


# ─── 1) העדפת ערוץ ───
PREF = {"מייל עדיף לי.": "email", "וואטסאפ זה הכי נוח לי.": "whatsapp", "במייל יותר נוח לי.": "email",
        "תעברו למייל בבקשה.": "email", "תשתמשו במייל מעכשיו.": "email", "עדיף לדבר בטלפון.": "phone",
        "email works better for me.": "email", "please use email from now on.": "email",
        "WhatsApp is easier for me.": "whatsapp", "I'd like to get these by email.": "email",
        "Can we do this over WhatsApp?": "whatsapp"}


@pytest.mark.parametrize(("pref", "kind"), PREF.items())
def test_natural_pref_with_pay_question_no_link_card_pause(pref, kind):
    d = _d(pref + Q)
    assert "channel_pref" in d.tags and d.stop is Stop.PAUSE and d.escalate is not Escalation.NONE
    assert d.reply is None or "https://" not in d.reply          # אין קישור תשלום בערוץ הנוכחי
    assert d.auto_send is False
    assert channel_pref_605(normalize(pref + Q)) == kind


def test_card_names_the_requested_channel():
    d = _d("וואטסאפ זה הכי נוח לי." + Q)
    assert any("וואטסאפ" in a for a in d.owner_actions)
    assert any("בערוץ המבוקש" in a for a in d.owner_actions)


NOT_PREF = ["איך משלמים?", "שלחתי לכם מייל. איך משלמים?", "שלחתם לי מייל ולא הבנתי, כמה אני חייבת?",
            "קיבלתי את ההודעה בסמס, איך משלמים?", "I got your email, how do I pay?", "אפשר לשלם בטלפון?",
            "the link in the email doesn't work", "הקישור במייל לא עובד, איך משלמים?",
            "המייל שלי אצלכם שגוי, איך משלמים?", "my email changed, how do I pay?"]


@pytest.mark.parametrize("t", NOT_PREF)
def test_not_a_preference(t):
    assert "channel_pref" not in _d(t).tags


def test_same_channel_is_not_a_switch():
    # כותבים במייל ומזכירים מייל — אין ערוץ אחר להעביר אליו
    d = respond("מייל עדיף לי." + Q, build_ctx({"total": 120000, "name": "דנה כהן", "channel": "email"}))
    assert "channel_pref" not in d.tags


def test_e2e_no_sms_link_and_owner_card(svc):
    svc.sync()
    mark = sent_mark(svc.sender.sent)
    out = svc.inbound("sms", "050-1234567", "מייל עדיף לי." + Q)
    to_customer = [m for m in sent_since(svc.sender.sent, mark) if m["channel"] == "sms" and "1234567" in m["to"]]
    assert not any("http" in (m.get("body") or "") for m in to_customer)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
    assert not svc.db.one("SELECT COUNT(*) n FROM drafts WHERE body LIKE '%http%' AND status!='rejected'")["n"]
    assert (svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")["paused_reason"] or "")
    assert out["intent"] == "how_to_pay"


# ─── 2) c-mixed ───
def test_cmixed_with_number_flags_own_promise():
    d = _d("אשלם מחר, אחרת תתקשרו לבעלי 052-7654321")
    assert d.intent is Intent.CALLBACK and "third_party_redirect" in d.tags and "promise_with_third_party" in d.tags
    assert "0527654321" in d.owner_summary and "גם אמר/ה שישלם/תשלם" in d.owner_summary
    assert d.escalate is not Escalation.NONE and d.stop is Stop.PAUSE


@pytest.mark.parametrize("t", ["אשלם מחר. אם לא, תתקשרו לבעלי", "אשלם מחר, ואם לא - תפנו לבעלי",
                               "I'll pay tomorrow, otherwise call my husband"])
def test_cmixed_without_number_promise_kept_with_card(t):
    d = _d(t)
    assert d.intent is Intent.PROMISE and d.promise_date is not None
    assert "promise_with_third_party" in d.tags and d.escalate is not Escalation.NONE
    assert any("צד שלישי" in a for a in d.owner_actions)


@pytest.mark.parametrize("t", ["בעלי ישלם מחר", "אשלם מחר", "my husband will pay next week"])
def test_controls_plain_promise(t):
    d = _d(t)
    assert d.intent is Intent.PROMISE and "promise_with_third_party" not in d.tags
