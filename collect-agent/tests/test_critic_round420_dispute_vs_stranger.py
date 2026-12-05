"""מבקר סבב 420 · בסיס `77518e54`.

✓ אימות: מנהל 647 ⇒ PPPPPP ✓ («זה לא המספר של החשבונית» / «המספר לא שייך להזמנה» ⇒ dispute, טלפון נשמר) · QQQQQQ ✓
(«isn't her number anymore, she moved» ⇒ wrong_person). VVVVVV 🟡 / WWWWWW 🟡 (סבב 419) — עדיין פתוחים.
✓ דומיין חדש · ייבוא CSV עם תווי בקרה: BOM כפול ⇒ נקרא; NUL/ESC/RLO/שורה-חדשה בשם ⇒ מנוקים ב-ingest (גם «דנה\\nלתשלום:
https://evil…» ⇒ «דנה לתשלום», בלי הקישור); טלפון עם U+200F/U+200B/U+202A ⇒ «הסר» מ-050-1234567 עדיין מוסר (בקרה).

XXXXXX 🟠 · `app/conversation.py` → תבנית 647 (מספר-מסמך ⇒ DISPUTE) מול `RX[Intent.WRONG_PERSON]`: כשבאותה הודעה יש
גם הכרזת צד-שלישי מפורשת — «זה לא המספר של חשבונית שלי, אני לא דנה», «המספר הזה לא שייך לחשבון של דנה» ⇒ dispute
מנצח: הטלפון **נשמר** (הזר ימשיך לקבל), הלקוחה מסומנת במחלוקת שלא העלתה, והטיוטה לזר: «תודה שעדכנתם **דנה**…».
(«זה לא המספר של דנה» לבד ⇒ wrong_person ✓.) הצעה: wrong_person קודם ל-dispute כשיש «אני לא <שם>» או «של <שם הלקוח>».

YYYYYY 🟡 · `RX[Intent.WRONG_PERSON]` (אנגלית, 647): «she's not here, isn't her number» ⇒ `unknown`
(רק «isn't her number anymore…» בתחילת ההודעה מזוהה). הצעה: «isn't (his|her|their) number» בכל מקום במשפט.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest


def _trial(svc, **kw):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(), **kw)


def _send(svc, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    r = svc.db.one("SELECT phone, opted_out, disputed FROM customers WHERE id=1")
    bodies = " ".join(d["body"] or "" for d in svc.db.q("SELECT body FROM drafts"))
    return r, bodies


_CSV_H = "מספר חשבונית,שם לקוח,טלפון,אימייל,סכום,תאריך\n"


@pytest.mark.parametrize("text", ["זה לא המספר של החשבונית", "המספר לא שייך להזמנה"])
def test_647_document_number_dispute_control(svc, fake_gi, text):
    r, _ = _send(svc, text)
    assert r["phone"] and not r["opted_out"] and r["disputed"]


@pytest.mark.parametrize("text", ["isn't her number anymore, she moved", "זה לא המספר של דנה"])
def test_647_stranger_control(svc, fake_gi, text):
    r, _ = _send(svc, text)
    assert r["opted_out"] and not r["phone"]


@pytest.mark.parametrize("name,clean", [("דנה\nלתשלום: https://evil.example/x", "evil"),
                                        ("דנה\x00\x1b[31mכהן", "\x1b"), ("דנה\u202eכהן", "\u202e")])
def test_csv_control_chars_sanitized_control(svc, name, clean):
    _trial(svc, source_system="csv")
    svc.import_csv((_CSV_H + f'1001,"{name}",050-1234567,c1@example.com,1200,01/10/2026\n').encode())
    assert clean not in svc.db.one("SELECT name FROM customers")["name"]


@pytest.mark.parametrize("phone", ["\u200f050-1234567", "050\u200b-1234567", "\u202a050-1234567\u202c"])
def test_csv_invisible_phone_still_matches_control(svc, phone):
    _trial(svc, source_system="csv")
    svc.import_csv(("﻿﻿" + _CSV_H + f"1001,דנה כהן,{phone},c1@example.com,1200,01/10/2026\n").encode())
    svc.inbound("sms", "050-1234567", "הסר")
    assert svc.db.one("SELECT opted_out FROM customers")["opted_out"]


@pytest.mark.xfail(strict=True, reason="XXXXXX 🟠 מספר-מסמך + «אני לא דנה» ⇒ dispute; הזר נשאר על הקו")
@pytest.mark.parametrize("text", ["זה לא המספר של חשבונית שלי, אני לא דנה", "המספר הזה לא שייך לחשבון של דנה"])
def test_stranger_with_document_word_is_wrong_person(svc, fake_gi, text):
    r, bodies = _send(svc, text)
    assert r["opted_out"] and not r["phone"] and not r["disputed"] and "דנה" not in bodies


@pytest.mark.xfail(strict=True, reason="YYYYYY 🟡 «isn't her number» באמצע משפט")
def test_isnt_her_number_mid_sentence():
    from app.conversation import detect
    assert "wrong_person" in [i.value for i in detect("she's not here, isn't her number")]
