"""גבי מנוע (Grok 17.12): הפתוחים של QA #33/#33b + מבקר PPPPPPPPPPPPPPP.

1) n3/n4 — «stop sending to this old number, use 054-…» / «don't contact me at work, text me after 6pm» היו הסרה
   לצמיתות. הפניה (מספר חדש / שעה / מקום) אינה סירוב ⇒ השהיית כל התזכורות + כרטיס, לא opt-out (legal 9d7dacf7).
   מילת-מוחלטות («anymore», «בכלל», «יותר», «הסירו») ⇒ נשאר הסרה.
2) PPPPPPPPPPPPPPP — «שילמתי?» בלי «האם» נקרא כטענת תשלום; עכשיו כמו «האם שילמתי?».
3) #33: m6 (972-3, «רואה החשבון שלי»), m7 («המספר שלו 052.765.…» בלי פועל-פנייה), r5 («אחותי תשלם, הטלפון שלה»)
   ⇒ כרטיס עם המספר; s8 «לא מעוניינת שתפנו אליי, תודה» ⇒ לא thanks.
4) #33b: חתימה עברית רב-שורתית / «נשלח מהסמארטפון Samsung Galaxy שלי.» / «consider the environment before printing»
   ⇒ נחתכות, בלי כרטיס.
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 85000, "name": "רונית לוי"}))


REDIRECT = ["stop sending to this old number, use 054-765-8790 from now on",
            "don't contact me at work, text me after 6pm",
            "תפסיקו לשלוח למספר הישן, מעכשיו 054-7658790",
            "אל תפנו אליי בבוקר, רק אחרי 18:00"]


@pytest.mark.parametrize("t", REDIRECT)
def test_redirect_pauses_not_optout(t):
    d = _d(t)
    assert Intent.OPT_OUT not in d.all_intents and d.stop == Stop.PAUSE, t
    assert "contact_redirect" in d.tags and d.owner_actions, t


def test_redirect_card_has_new_number():
    d = _d(REDIRECT[0])
    assert any("0547658790" in a for a in d.owner_actions)


@pytest.mark.parametrize("t", ["stop texting me, I don't want messages anymore", "don't contact me ever again",
                               "תפסיקו לשלוח לי הודעות בכלל", "stop", "הסירו אותי", "אל תפנו אליי יותר",
                               "don't contact me at work anymore", "stop texting me at work, never contact me again"])
def test_absolute_stop_still_permanent(t):
    d = _d(t)
    assert Intent.OPT_OUT in d.all_intents and d.stop == Stop.PERMANENT, t


@pytest.mark.parametrize("t", ["שילמתי?", "כבר שילמתי?", "שילמתי כבר?", "שילמתי או לא?", "זה שולם?", "I paid?",
                               "is it paid?", "שילמתי? אני לא זוכר", "סיימתי לשלם?", "כבר סיימתי לשלם?"])
def test_bare_paid_question_like_haim(t):
    d, ref = _d(t), _d("האם שילמתי?")
    assert Intent.PAID_CLAIM not in d.all_intents, t
    assert (d.intent, d.stop, d.escalate) == (ref.intent, ref.stop, ref.escalate), t


@pytest.mark.parametrize("t", ["שילמתי!", "שילמתי", "שילמתי, למה אתם שולחים לי?", "שילמתי אתמול?", "שילמתי 500?",
                               "שילמתי? למה אתם שולחים?", "סיימתי לשלם"])
def test_paid_claim_kept(t):
    assert _d(t).intent == Intent.PAID_CLAIM, t


@pytest.mark.parametrize("t,num", [
    ("אשלם מחר. אם יש בעיה, תפנו לרואה החשבון שלי: 972-3-5558775", "97235558775"),
    ("אשלם מחר או שבעלי ישלם, המספר שלו 052.765.8776", "0527658776"),
    ("אחותי תשלם, הטלפון שלה 0547658785", "0547658785"),
])
def test_third_party_number_card(t, num):
    d = _d(t)
    assert "third_party_redirect" in d.tags and d.intent != Intent.PROMISE, t
    assert any(num in a for a in d.owner_actions), (t, d.owner_actions)


def test_sister_pays_not_own_promise():
    assert "promise_with_third_party" not in _d("אחותי תשלם, הטלפון שלה 0547658785").tags
    assert "promise_with_third_party" in _d("אשלם מחר או שבעלי ישלם, המספר שלו 052.765.8776").tags


def test_soft_no_contact_thanks_not_thanks():
    d = _d("לא מעוניינת שתפנו אליי, תודה")
    assert d.intent != Intent.THANKS and d.stop == Stop.PAUSE


@pytest.mark.parametrize("t", ["בעלי ישלם מחר", "אשלם מחר, תודה"])
def test_plain_promise_untouched(t):
    assert _d(t).intent == Intent.PROMISE


@pytest.mark.parametrize("body", [
    "איך משלמים?\n\nנשלח מהסמארטפון Samsung Galaxy שלי.",
    "איך משלמים?\n\nבברכה,\nרונית לוי\n052-3456789",
    "איך משלמים?\n\nתודה,\nרונית\nמנהלת חשבונות | אלפא בע\"מ\nטל' 03-5551234",
    "איך משלמים?\n\nPlease consider the environment before printing this e-mail.",
])
def test_signature_blocks_no_card(body):
    d = _d(strip_reply(body))
    assert d.intent == Intent.HOW_TO_PAY and not d.owner_actions, body


def test_english_sign_off_stripped():
    assert strip_reply("how do I pay?\n\nBest regards,\nRonit Levi\nAlpha Ltd") == "how do I pay?"


def test_sign_off_keeps_protective_line():
    # שורת-תוכן מגינה אחרי «בברכה,» נשמרת (_protective_tail)
    assert "תפסיקו" in strip_reply("שאלה קטנה\n\nבברכה,\nרונית\nותפסיקו לשלוח לי הודעות")


def test_thanks_comma_with_content_not_cut():
    assert "אשלם מחר" in strip_reply("שלום\n\nתודה, אשלם מחר")


@pytest.mark.parametrize("t", ["stop sending to this old number, use 054-765-8790 from now on",
                               "don't contact me at work, text me after 6pm"])
def test_redirect_end_to_end_paused_not_opted_out(svc, t):
    svc.sync()
    svc.inbound("sms", "050-1234567", t)
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone LIKE '%1234567%'")
    assert row["opted_out"] == 0 and (row["paused_reason"] or "").startswith("contact_redirect"), dict(row)
