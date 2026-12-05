"""מבקר סבב 426 · בסיס `86eb9eb5`.

אימות: EEEEEEE / FFFFFFF / GGGGGGG / HHHHHHH / JJJJJJJ — עדיין פתוחים. IIIIIII ✓ (מנהל 655, `_self_id`).
✓ תקיפת 655 (צד שלישי אמיתי עדיין נתפס): «…לא שלי — אני לא דנה, אני השכנה», «כאן מדברת השכנה של דנה», «זאת לא דנה.
החשבונית של דנה, לא שלי» ⇒ wrong_person (בקרה).
✓ דומיין · שינוי טלפון במקור באמצע שיחה: דנה ביקשה «הסר» ⇒ המקור מעדכן לנייד חדש ⇒ ההסרה נשארת (שלה), אין תזכורת
(בקרה).

KKKKKKK 🟡 [בעלים: backend] · `app/service.py` → `sync` (עדכון `customers.phone` מהמקור) מול ההסרה של wrong_person:
**זר** כתב «זה לא המספר של דנה» ⇒ `opted_out=1` ללקוחה. אחר כך בעל העסק/דנה מעדכנים בחשבונית ירוקה נייד חדש ⇒
הסנכרון כותב את הנייד, אבל `opted_out` נשאר 1 ⇒ דנה לא תקבל תזכורת לעולם, והכרטיס היחיד לבעלים הוא «זה לא המספר
של דנה» — בלי «התקבל נייד חדש — לחדש?». סותר את הכרעת 5.12 («ההסרה שייכת לנמען»): הנמען שביקש הוא הזר, לא דנה.
הצעה: wrong_person ⇒ השהיית-בדיקה קשורה לכתובת הישנה; כתובת חדשה מהמקור ⇒ כרטיס לבעלים «נייד חדש — לחדש?».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from tests.test_critic_round422_sms_outage import _send


def _new_phone_then_plan(svc, fake_gi, clock, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    fake_gi.docs[0]["client"]["phone"] = "052-1111111"
    clock.now += timedelta(days=1)
    svc.sync()
    svc.plan()
    rem = svc.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=1")
    return svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1"), rem


@pytest.mark.parametrize("text", ["החשבונית של דנה, לא שלי — אני לא דנה, אני השכנה",
                                  "החשבונית של דנה, לא שלי. כאן מדברת השכנה של דנה",
                                  "זאת לא דנה. החשבונית של דנה, לא שלי"])
def test_655_real_third_party_still_caught_control(svc, fake_gi, text):
    r = _send(svc, text)
    assert r["opted_out"] and not r["phone"]


def test_customer_optout_survives_phone_change_control(svc, fake_gi, clock):
    r, rem = _new_phone_then_plan(svc, fake_gi, clock, "הסר")
    assert r["phone"] == "052-1111111" and r["opted_out"] and not rem


@pytest.mark.xfail(strict=True, reason="KKKKKKK — הסרה של זר חוסמת את הנייד החדש של הלקוחה לתמיד")
def test_stranger_optout_not_on_new_phone(svc, fake_gi, clock):
    r, rem = _new_phone_then_plan(svc, fake_gi, clock, "זה לא המספר של דנה")
    assert r["phone"] == "052-1111111"
    cards = svc.db.q("SELECT 1 FROM messages WHERE needs_owner=1 AND intent!='wrong_person'")
    assert rem or not r["opted_out"] or cards
