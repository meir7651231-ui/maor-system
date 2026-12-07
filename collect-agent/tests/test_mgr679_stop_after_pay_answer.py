"""מנהל 679 («הבא» 2 של 678): עונים על השאלה «אם אשלם, תפסיקו?».
אחרי 678 הלקוח כבר לא מוסר לצמיתות, אבל אף אחד לא ענה לו: בעברית הטיוטה הייתה «רשמנו שהתשלום צפוי…» בלי מילה
על השאלה, ובאנגלית ⇒ `unknown` בלי טיוטה בכלל. עכשיו התשובה («כן — אחרי שהתשלום מתקבל, התזכורות נפסקות») בתוך
הטיוטה. צר בכוונה: רק כשהכוונה העיקרית הבטחה / לא-זוהה; הסרה, מצוקה, קטין, מחלוקת, משפט וטעות במספר — הנוסח
שלהם לא משתנה. לא נשלח אוטומטית (לא ב-SAFE_AUTO) — רק באישור בעל העסק."""
from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

import pytest

from app.conversation import (
    SAFE_AUTO,
    STOP_AFTER_PAY_ANSWER,
    Context,
    Intent,
    OpenInvoice,
    OwnerPolicy,
    asks_stop_after_pay,
    check_reply,
    normalize,
    respond,
)

LINK = "https://pay.example/abc123"


def _ctx(**kw):
    base = dict(today=date(2026, 12, 7), business="סטודיו דנה", customer_name="יוסי כהן",
                invoices=(OpenInvoice("1042", 120000),), payment_link=LINK, channel="sms", footer_len=16)
    base.update(kw)
    return Context(**base)


ASK_HE = ["אם אשלם מחר, תפסיקו?", "אם אשלם מחר, תפסיקו", "אם אשלם, תפסיקו לשלוח הודעות?", "כשאשלם, תפסיקו",
          "אחרי שאשלם תפסיקו לשלוח?", "תפסיקו לשלוח אם אשלם מחר?", "ברגע שאשלם תפסיקו לשלוח?"]
ASK_EN = ["if i pay tomorrow will you stop?", "once i pay will you stop texting me?", "when we pay, will you stop?"]
NOT_ASK = ["אשלם מחר", "אם אשלם מחר זה בסדר?", "תסירו אותי גם אם אשלם", "אם אשלם, תסירו אותי מהרשימה",
           "אם אשלם, תפסיקו לשלוח לי לעולם", "stop even if i pay", "if i pay, unsubscribe me", "אם תפסיקו לשלוח אשלם"]


@pytest.mark.parametrize("text", ASK_HE + ASK_EN)
def test_detector_true(text):
    assert asks_stop_after_pay(normalize(text))


@pytest.mark.parametrize("text", NOT_ASK)
def test_detector_false(text):
    assert not asks_stop_after_pay(normalize(text))


@pytest.mark.parametrize("channel", ["sms", "email"])
@pytest.mark.parametrize("text", ASK_HE)
def test_promise_reply_answers_the_question(text, channel):
    ctx = _ctx(channel=channel)
    d = respond(text, ctx)
    assert d.intent == Intent.PROMISE and d.stop.value == "pause", d
    assert d.reply and STOP_AFTER_PAY_ANSWER in d.reply, d.reply
    assert d.reply.count(STOP_AFTER_PAY_ANSWER) == 1
    assert "stop_after_pay_q" in d.tags and "התשובה (כן) בטיוטה" in d.owner_summary
    assert not d.auto_send and not d.guardrail_issues
    assert check_reply(d.reply, ctx, d.intent) == []
    assert ctx.fits_sms(d.reply.split(": ", 1)[1]) if channel == "sms" else True


def test_promise_with_date_keeps_the_original_reply_around_the_answer():
    d = respond("אם אשלם מחר, תפסיקו?", _ctx())
    assert d.reply == ("סטודיו דנה: תודה יוסי! " + STOP_AFTER_PAY_ANSWER +
                       " רשמנו שהתשלום צפוי עד יום שלישי 8.12, ולא נשלח תזכורות עד אז. לתשלום: " + LINK)
    assert d.promise_date == date(2026, 12, 8) and d.pause_until == date(2026, 12, 9)


def test_plain_promise_is_untouched():
    d = respond("אשלם מחר", _ctx())
    assert STOP_AFTER_PAY_ANSWER not in d.reply and "stop_after_pay_q" not in d.tags
    assert d.reply == ("סטודיו דנה: תודה יוסי! רשמנו שהתשלום צפוי עד יום שלישי 8.12, ולא נשלח תזכורות עד אז. "
                       f"לתשלום: {LINK}")


@pytest.mark.parametrize("text", ASK_EN)
def test_unknown_gets_a_draft_instead_of_nothing(text):
    d = respond(text, _ctx())
    if d.intent != Intent.UNKNOWN:   # אם יום אחד תהיה הבטחה באנגלית — התשובה עדיין חייבת להיות בטיוטה
        assert d.reply and STOP_AFTER_PAY_ANSWER in d.reply
        return
    assert d.reply == f"סטודיו דנה: יוסי, {STOP_AFTER_PAY_ANSWER} לתשלום: {LINK}"
    assert d.owner_actions[0] == "בדוק ואשר את התשובה" and "לקרוא ולהשיב אישית" not in d.owner_actions
    assert d.next_state.value == "awaiting_owner" and not d.auto_send
    assert "שאל/ה אם התזכורות ייפסקו אחרי תשלום" in d.owner_summary


def test_never_auto_sent_even_in_safe_auto():
    assert Intent.PROMISE not in SAFE_AUTO and Intent.UNKNOWN not in SAFE_AUTO
    ctx = _ctx(policy=replace(OwnerPolicy(), approval_mode="safe_auto"))
    for text in ("אם אשלם מחר, תפסיקו?", "if i pay tomorrow will you stop?"):
        assert not respond(text, ctx).auto_send


@pytest.mark.parametrize("text,primary", [
    ("אם אשלם מחר, תפסיקו? די, נמאס לי מכם", "opt_out"),
    ("תסירו אותי גם אם אשלם", "opt_out"),
    ("אם אשלם תפסיקו? אני במצוקה", "distress"),
    ("אם אשלם מחר תפסיקו? זה לא החוב שלי", "dispute"),
])
def test_sensitive_or_optout_reply_is_not_changed(text, primary):
    d = respond(text, _ctx())
    assert d.intent.value == primary, d
    assert STOP_AFTER_PAY_ANSWER not in (d.reply or "") and "stop_after_pay_q" not in d.tags


def test_already_opted_out_gets_no_reply():
    from app.conversation import State
    d = respond("אם אשלם מחר, תפסיקו?", _ctx(state=State.OPTED_OUT))
    assert d.reply is None and d.stop.value == "permanent"


def test_long_business_name_drops_link_or_keeps_original_but_fits_sms():
    ctx = _ctx(business="המרכז הארצי לטיפולי פיזיותרפיה ושיקום בע״מ", customer_name="אלכסנדרה")
    d = respond("אם אשלם מחר, תפסיקו?", ctx)
    assert d.reply and not d.guardrail_issues
    assert ctx.fits_sms(d.reply.split(": ", 1)[1])
    assert ("stop_after_pay_q" in d.tags) == (STOP_AFTER_PAY_ANSWER in d.reply)


def test_over_limit_promise_still_asks_owner_and_answers():
    d = respond("אם אשלם בעוד חודשיים תפסיקו?", _ctx())
    assert "promise_over_limit" in d.tags and STOP_AFTER_PAY_ANSWER in d.reply
    assert any(a.startswith("בדוק ואשר: לאשר את") for a in d.owner_actions)


@pytest.mark.parametrize("text", ["אם אשלם מחר, תפסיקו?", "כשאשלם, תפסיקו לשלוח"])
def test_inbound_draft_contains_answer_and_customer_stays(svc, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", text)
    assert res["intent"] == "promise" and res["stop"] != "permanent", res
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 0
    assert "stop_after_pay_q" in res["tags"], res
    drafts = [r["body"] for r in svc.db.q("SELECT body FROM drafts ORDER BY id DESC LIMIT 3")]
    assert any(STOP_AFTER_PAY_ANSWER in b for b in drafts), drafts
