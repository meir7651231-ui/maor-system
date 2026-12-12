"""גבי backend · IIIIIIIIIII-כללי (מנהל 802, המשך למבקר 537/538): ציטוט של מייל **שלנו** לא מסווג ככוונת הלקוח —
בלי תלות בכותרת הציטוט.

לפני: ההגנה של 802 = רשימת כותרות. כותרת שלא ברשימה (538: Outlook מתורגם, ערבית, טורקית… ותמיד תהיה עוד אחת)
⇒ גוף התזכורת שלנו נשאר אחרי `strip_reply` ⇒ «To stop reminders reply STOP» / «אם כבר שילמתם» שלנו ⇒ הסרה / «שילמתי»
בשם הלקוחה שכתבה רק «ok thanks». אחרי: שורה (≥20 תווים) שהיא קטע ממייל שכבר יצא לכתובת — נמחקת.
"""
from __future__ import annotations

import json

import pytest

from app.conversation import Intent, detect

HDR = "~~ Studio <x@studio.example> zapisao je 9.11. u 10:00 ~~"   # כותרת שאינה ברשימה של 802


def _sent(svc, lang_en=False):
    object.__setattr__(svc.s, "email_reply_to", "owner@studio.example")
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    svc.dispatch()
    p = json.loads(svc.db.one("SELECT payload FROM reminders WHERE id=?", (rid,))["payload"])
    return next(m["body"] for m in p if m["channel"] == "email")


def _cust(svc):
    return svc.db.one("SELECT * FROM customers WHERE external_id='cl1'")


def _wrap(text, width=38):
    """כמו תוכנת מייל שעוטפת ציטוט מחדש: שבירת שורות בנקודות אחרות מהמקור."""
    out, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > width:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return "\n".join([*out, cur])


EN_BODY = ("Hi Dana, this is a reminder about invoice 1001. If you already paid, reply PAID. "
           "To stop reminders reply STOP.")


def _intents(svc):
    return {r["intent"] for r in svc.db.q("SELECT intent FROM messages WHERE direction='in' AND channel='email'")}


def test_hebrew_quote_without_known_header_does_not_drive_intent(svc):
    """היום (עברית): «אפשר לשלם בקישור» שלנו בציטוט ⇒ how_to_pay ⇒ טיוטת «איך משלמים» ללקוחה שכתבה «תודה רבה»."""
    body = _sent(svc)
    assert Intent.HOW_TO_PAY in detect(body)
    svc.email_webhook("c1@example.com", f"תודה רבה\n\n{HDR}\n{body}", "mid-1", subject="Re: תזכורת")
    assert "how_to_pay" not in _intents(svc)


def test_english_quote_ok_thanks_not_opted_out(svc):
    """הסט האנגלי (כשיופעל) — המקרה של 537/538: «reply PAID / reply STOP» שלנו ⇒ «שילמתי» + הסרה לצמיתות."""
    _sent(svc)
    rid = svc.db.one("SELECT id FROM reminders WHERE sent_at IS NOT NULL")["id"]
    p = json.loads(svc.db.one("SELECT payload FROM reminders WHERE id=?", (rid,))["payload"])
    for m in p:
        if m["channel"] == "email":
            m["body"] = EN_BODY
    svc.db.x("UPDATE reminders SET payload=? WHERE id=?", (json.dumps(p, ensure_ascii=False), rid))
    # מה שיצא בפועל (כפי שנרשם) — הסט האנגלי כשיופעל
    svc.db.x("UPDATE messages SET body=? WHERE direction='out' AND channel='email'", (EN_BODY,))
    assert {Intent.OPT_OUT, Intent.PAID_CLAIM} <= set(detect(EN_BODY))
    svc.email_webhook("c1@example.com", f"ok thanks\n\n{HDR}\n{_wrap(EN_BODY)}", "mid-en", subject="Re: reminder")
    assert _cust(svc)["opted_out"] == 0
    assert not {"opt_out", "paid_claim"} & _intents(svc)


def test_rewrapped_and_gt_quoted_lines_also_dropped(svc):
    body = _sent(svc)
    quoted = "\n".join("> " + ln for ln in _wrap(body).split("\n"))
    svc.email_webhook("c1@example.com", f"תודה\n\n{HDR}\n{quoted}", "mid-2", subject="")
    assert "how_to_pay" not in _intents(svc)


def test_customer_stop_above_quote_still_opts_out(svc):
    body = _sent(svc)
    svc.email_webhook("c1@example.com", f"STOP\n\n{HDR}\n{body}", "mid-3", subject="Re: תזכורת")
    assert _cust(svc)["opted_out"] == 1


def test_customer_paid_line_kept(svc):
    body = _sent(svc)
    svc.email_webhook("c1@example.com", f"שילמתי אתמול בהעברה בנקאית\n\n{HDR}\n{body}", "mid-4", subject="")
    c = _cust(svc)
    assert svc.db.q("SELECT 1 FROM messages WHERE direction='in' AND customer_id=? AND intent='paid_claim'",
                    (c["id"],))


def test_only_quote_does_not_drive_intent(svc):
    """גוף שכולו ציטוט שלנו (בלי כותרת) ⇒ לא «איך משלמים» / «שילמתי» / הסרה."""
    body = _sent(svc)
    svc.email_webhook("c1@example.com", body, "mid-5", subject="")
    assert not {"how_to_pay", "paid_claim", "opt_out"} & _intents(svc)
    assert _cust(svc)["opted_out"] == 0


def test_nothing_sent_yet_body_untouched(svc):
    """לא יצא מייל לכתובת ⇒ אין מה להשוות ⇒ ההתנהגות הקודמת (גם אם הטקסט דומה לתבנית)."""
    object.__setattr__(svc.s, "email_reply_to", "owner@studio.example")
    svc.sync()
    svc.email_webhook("c1@example.com", "please stop sending me reminders", "mid-6", subject="")
    assert _cust(svc)["opted_out"] == 1
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='email_own_quote_dropped'")


def test_other_address_quote_not_used(svc):
    """מייל שנשלח ללקוח אחר לא משמש מקור: שולח זר שמצטט את הטקסט שלנו + «please stop» ⇒ השורה שלו נשארת."""
    body = _sent(svc)
    out = svc.email_webhook("stranger@example.com", f"please stop sending me reminders\n\n{HDR}\n{body}", "mid-7",
                            subject="")
    assert out["ok"] and _cust(svc)["opted_out"] == 0


@pytest.mark.parametrize("line", ["STOP", "הסר"])
def test_short_customer_line_above_quote_kept(svc, line):
    body = _sent(svc)
    svc.email_webhook("c1@example.com", f"{line}\n\n{HDR}\n{body}", f"mid-s-{line}", subject="")
    assert _cust(svc)["opted_out"] == 1
