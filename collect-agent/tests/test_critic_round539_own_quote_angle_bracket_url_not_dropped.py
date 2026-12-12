"""מבקר סבב 539 (🔴, גבייה סוכן, תוקף 0aeaaed4 / IIIIIIIIIII-כללי): ציטוט שלנו שבו הקישור עטוף ב-«<…>» לא נמחק ⇒
«תודה רבה» ⇒ הבטחת תשלום נרשמת והתזכורות מושהות.

[מאומת] ההגנה הכללית `app/service.py` → `_drop_our_quoted_lines` / `_quote_norm` מוחקת רצף שורות שהחיבור המנורמל שלו
הוא תת-מחרוזת של מייל שכבר שלחנו. הנרמול מחליף `https?://\\S+` ב-«<url>» — אבל תוכנות דואר שמצטטות כטקסט פשוט
(Apple Mail, Outlook, Thunderbird, המרת HTML⇒טקסט) כותבות קישור כ-«<https://…>»: `\\S+` בולע גם את «>» הסוגר,
וה-«<» הפותח נשאר ⇒ «בקישור: <<url>» ≠ «בקישור: <url>» ⇒ השורה של הקישור שוברת את הרצף ⇒ שורות התבנית סביבה
(«שלום דנה כהן,», «בברכה, סטודיו מאיר», «אפשר לשלם בקישור: …», «להסרה מתזכורות: …») נשארות בגוף המסווג, יחד עם
שורת כותרת הציטוט («… 9.11. u 10:00 …»).
מקצה לקצה (התזכורת העברית האמיתית יוצאת ⇒ הלקוחה עונה «תודה רבה» + כותרת שאינה ברשימה + הציטוט עם «<url>»):
paused_reason='promise:until=…' + טיוטת promise — הבטחה שהלקוחה לא נתנה, והתזכורות נעצרות בשקט. בלי «<…>» ⇒ thanks.
מצופה: הנרמול מסיר «<…>» / «(…)» / «[…]» סביב קישור (וגם «mailto:»), כך ש-«<https://x>» = «https://x» = «<url>».
✓ נבדק בלי ממצא (0aeaaed4): ציטוט עם RLM / RLE…PDF בכל שורה, NBSP במקום רווחים, «—»⇒«-», «> » בכל שורה, קישור
שהוחלף ב-«[link]», HTML עם blockquote ⇒ thanks בלבד.
רכיב: app/service.py → `_quote_norm` (נרמול קישורים) / `_drop_our_quoted_lines`.
"""
from __future__ import annotations

import json
import re

import pytest

HDR = "~~ Studio <x@studio.example> zapisao je 9.11. u 10:00 ~~"   # כותרת שאינה ברשימה של 802


def _sent(svc):
    object.__setattr__(svc.s, "email_reply_to", "owner@studio.example")
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    svc.dispatch()
    p = json.loads(svc.db.one("SELECT payload FROM reminders WHERE id=?", (rid,))["payload"])
    return next(m["body"] for m in p if m["channel"] == "email")


def _reply(svc, quoted, tag):
    svc.email_webhook("c1@example.com", f"תודה רבה\n\n{HDR}\n{quoted}", f"mid-{tag}", subject="Re: תזכורת")
    c = svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl1'")
    ints = {r["intent"] for r in svc.db.q("SELECT intent FROM messages WHERE direction='in' AND channel='email'")}
    return c["paused_reason"], ints


def _angle(body):
    return re.sub(r"(https?://\S+)", r"<\1>", body)


def test_control_plain_quote_only_thanks(svc):
    paused, ints = _reply(svc, _sent(svc), "plain")
    assert paused is None and ints == {"thanks"}


def test_control_link_replaced_quote_only_thanks(svc):
    paused, ints = _reply(svc, re.sub(r"https?://\S+", "[link]", _sent(svc)), "link")
    assert paused is None and ints == {"thanks"}


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKK: «<https://…>» בציטוט ⇒ הנרמול לא תואם ⇒ התבנית נשארת ⇒ הבטחה")
def test_angle_bracket_link_quote_not_promise(svc):
    paused, ints = _reply(svc, _angle(_sent(svc)), "angle")
    assert paused is None, paused


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKK: «<https://…>» בציטוט ⇒ כוונה מהציטוט ולא thanks")
def test_angle_bracket_link_quote_only_thanks(svc):
    _paused, ints = _reply(svc, _angle(_sent(svc)), "angle2")
    assert ints == {"thanks"}, ints
