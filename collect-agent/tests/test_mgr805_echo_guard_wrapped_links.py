"""מנהל 805 (מבקר 539 · KKKKKKKKKKK 🔴): ציטוט של התזכורת שלנו שבו הקישור עטוף — «<https://…>», «(https://…)»,
«[https://…]» — לא זוהה כציטוט, כי המשפט כבר לא היה זהה תו בתו למה ששלחנו ⇒ שורות הקישור נשארו בטקסט המסווג ⇒
«תודה רבה» נרשם כהבטחת תשלום והתזכורות הושהו. התיקון ב-`channels._echo_norm`: בהשוואה כל קישור הוא אותו מציין.
אותו שורש: קישור ההסרה נשמר אצלנו מושחר, ואצל הלקוח מופיע הטוקן האמיתי ⇒ השורה לא תאמה גם בלי עטיפה.
"""
from __future__ import annotations

import json
import re

import pytest

from app.channels import drop_echoed

HDR = "~~ Studio <x@studio.example> zapisao je 9.11. u 10:00 ~~"   # כותרת ציטוט שאינה ברשימה
OURS = ("שלום דנה כהן,\n\nזו תזכורת ידידותית שחשבונית 1001 על סך 1,200 ₪ טרם סומנה כשולמה.\n"
        "אפשר לשלם בקישור: https://pay.example/studio?invoice=1001\n\n"
        "להסרה מתזכורות: https://gabi.example/u/[redacted]")
PAY, UNSUB = "אפשר לשלם בקישור:", "להסרה מתזכורות:"


def _wrap(body: str, left: str, right: str) -> str:
    return re.sub(r"(https?://\S+)", lambda m: f"{left}{m.group(1)}{right}", body)


@pytest.mark.parametrize(("left", "right"), [("<", ">"), ("(", ")"), ("[", "]"), ("«", "»"), ('"', '"'), ("<<", ">>")])
def test_unit_wrapped_link_lines_are_dropped(left, right):
    out = drop_echoed(f"תודה רבה\n\n{_wrap(OURS, left, right)}", [OURS])
    assert PAY not in out and UNSUB not in out and "תזכורת ידידותית" not in out
    assert out.startswith("תודה רבה")


def test_unit_real_unsub_token_matches_redacted_copy():
    quoted = OURS.replace("[redacted]", "Zx9-qT4_realtoken")
    out = drop_echoed(f"תודה רבה\n\n{quoted}", [OURS])
    assert UNSUB not in out and PAY not in out


def test_unit_link_on_next_line_after_rewrap():
    quoted = OURS.replace("בקישור: https://", "בקישור:\n<https://").replace("=1001", "=1001>")
    out = drop_echoed(f"תודה רבה\n\n{quoted}", [OURS])
    assert PAY not in out


def test_unit_mailto_wrapper():
    ours2 = "לשאלות אפשר לכתוב אל mailto:office@studio.example בכל שעה."
    assert drop_echoed("ok\n\nלשאלות אפשר לכתוב אל <mailto:office@studio.example> בכל שעה.", [ours2]) == "ok"


@pytest.mark.parametrize("mine", [
    "שילמתי אתמול, הנה האסמכתא מהבנק: https://bank.example/receipt/77",
    "הקישור <https://pay.example/studio?invoice=1001> לא עובד לי בכלל",
    "אפשר לשלם בקישור אחר? https://pay.example/studio?invoice=1001 לא נפתח",
    "STOP",
    "הסר",
    "https://pay.example/studio?invoice=1001",
    "<https://gabi.example/u/abc>",
])
def test_unit_customer_own_text_with_link_is_kept(mine):
    assert drop_echoed(mine, [OURS]) == mine
    both = f"{mine}\n\n{_wrap(OURS, '<', '>')}"
    assert drop_echoed(both, [OURS]).startswith(mine)


def test_unit_short_sentence_that_is_mostly_link_is_not_a_source():
    # «<url> ok bye» אחרי נרמול קצר מ-20 תווים ⇒ לא נכנס למאגר המשפטים שלנו ⇒ לא בולע טקסט של הלקוח
    assert drop_echoed("https://other.example/zzz ok bye", ["https://very-long.example/path/abcdefghijk ok bye"]) \
        == "https://other.example/zzz ok bye"


def test_unit_no_link_bodies_unchanged_behaviour():
    ours = "To stop reminders reply STOP to this message."
    assert drop_echoed(f"ok thanks\n\n{ours}", [ours]) == "ok thanks"
    assert drop_echoed("please do not stop the reminders ever", [ours]) == "please do not stop the reminders ever"


# ---- מקצה לקצה: התזכורת העברית האמיתית יוצאת, הלקוחה עונה מעל ציטוט עם קישור עטוף ----

def _sent(svc):
    object.__setattr__(svc.s, "email_reply_to", "owner@studio.example")
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    svc.dispatch()
    p = json.loads(svc.db.one("SELECT payload FROM reminders WHERE id=?", (rid,))["payload"])
    return next(m["body"] for m in p if m["channel"] == "email")


def _reply(svc, text, quoted, tag):
    svc.email_webhook("c1@example.com", f"{text}\n\n{HDR}\n{quoted}", f"mid805-{tag}", subject="Re: תזכורת")
    c = svc.db.one("SELECT paused_reason, opted_out FROM customers WHERE external_id='cl1'")
    ints = {r["intent"] for r in svc.db.q("SELECT intent FROM messages WHERE direction='in' AND channel='email'")}
    return c, ints


@pytest.mark.parametrize(("left", "right"), [("<", ">"), ("(", ")"), ("[", "]")])
def test_e2e_thanks_above_wrapped_quote_is_only_thanks(svc, left, right):
    c, ints = _reply(svc, "תודה רבה", _wrap(_sent(svc), left, right), "w")
    assert c["paused_reason"] is None and not c["opted_out"] and ints == {"thanks"}


def test_e2e_thanks_above_quote_with_real_unsub_token(svc):
    quoted = _sent(svc).replace("[redacted]", "Zx9-qT4_realtoken")
    c, ints = _reply(svc, "תודה רבה", _wrap(quoted, "<", ">"), "tok")
    assert c["paused_reason"] is None and not c["opted_out"] and ints == {"thanks"}


def test_e2e_remove_request_above_wrapped_quote_still_removes(svc):
    c, _ints = _reply(svc, "הסר", _wrap(_sent(svc), "<", ">"), "rm")
    assert c["opted_out"] == 1


def test_e2e_paid_claim_above_wrapped_quote_still_classified(svc):
    _c, ints = _reply(svc, "שילמתי אתמול בהעברה בנקאית", _wrap(_sent(svc), "<", ">"), "paid")
    assert "thanks" not in ints and ints, ints
