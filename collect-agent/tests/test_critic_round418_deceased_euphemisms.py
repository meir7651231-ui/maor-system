"""מבקר סבב 418 · בסיס `60250518`.

✓ אימות: מנהל 645 ⇒ RRRRRR ✓ («זה הטלפון של הסבתא, היא נפטרה» ⇒ deceased + ניחומים; «זה הטלפון של אבא, הוא נפטר לפני
שנה, אני הבן ואני אשלם» ⇒ deceased ✓). «זה הטלפון של אשתי, היא לא מכירה אתכם» ⇒ עדיין wrong_person ✓ (בקרה).
PPPPPP 🟠 / QQQQQQ 🟡 — עדיין פתוחים.
✓ דומיין חדש · תוקף קישורי /p/ אחרי שינוי מצב: wrong_person (כולל ניסוחי 641/642, «this isn't her number») ⇒ הקוד
מבוטל (404); פטירה דרך טלפון בעל-הקו ⇒ עמוד בלי סכום/קישור (`held`) — בקרה.

SSSSSS 🟠 · `app/conversation.py` → `RX[Intent.WRONG_PERSON]` (642/643) + זיהוי הפטירה של 645
(`app/service.py`/`inbox`):
645 מכיר רק «נפטר/ה». לשונות-אבל שכיחות ⇒ wrong_person («סליחה על ההטרדה!», טלפון נמחק, בלי deceased) או unknown:
«זה הטלפון של אבא ז״ל», «זה הטלפון של סבא, הוא כבר לא איתנו» ⇒ wrong_person; «זה הטלפון של המנוח»,
«this is my late father's phone» ⇒ unknown (אין השהיה כלל — התזכורות ממשיכות לטלפון של מת).
«my grandma passed, this is her phone» ⇒ `cant_pay` (לא deceased — לא ר-6). הצעה: ז״ל/ז"ל/זכרונו לברכה/המנוח/ה/
«כבר לא איתנו»/«הלך/ה לעולמו/ה»/late/passed (away) ⇒ deceased, קודם ל-wrong_person.

TTTTTT 🟡 · אותו מסלול: «זה הטלפון של אמא, היא במצוקה» ⇒ wrong_person (הסרה + «סליחה על ההטרדה») במקום השהיית
מצוקה ומייל דחוף; «…היא מאושפזת» ⇒ wrong_person (urgent, אבל הסרה ומחיקת טלפון במקום השהיה רגישה).

UUUUUU 🟡 · `app/service.py` (זיהוי הפטירה, `(הוא|היא|…)… נפטר/ה`): «זה הטלפון של אמא, היא נפטרה מהחוב הזה מזמן»
(= נפטרה מהחוב, כלומר סגרה אותו) ⇒ `deceased` + «מצטערים לשמוע» ללקוחה חיה. מנהל 259 החריג רק «נפטרתי מהחוב»
בגוף ראשון. הצעה: «נפטר/ה מ(ה)(חוב|תשלום|חשבון)» ⇒ לא פטירה (paid_claim).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _send(svc, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    r = svc.db.one("SELECT phone, opted_out, paused_reason FROM customers WHERE id=1")
    bodies = " ".join(d["body"] or "" for d in svc.db.q("SELECT body FROM drafts"))
    return r, bodies


def _code(svc):
    svc.sync()
    return svc._short_code(svc._invoice(svc.db.one("SELECT id FROM invoices WHERE customer_id=1")["id"]))


@pytest.mark.parametrize("text", ["זה הטלפון של הסבתא, היא נפטרה",
                                  "זה הטלפון של אבא, הוא נפטר לפני שנה, אני הבן ואני אשלם"])
def test_645_deceased_control(svc, fake_gi, text):
    r, bodies = _send(svc, text)
    assert r["paused_reason"] == "deceased" and "ההטרדה" not in bodies


def test_owner_phone_stranger_still_wrong_person_control(svc, fake_gi):
    r, _ = _send(svc, "זה הטלפון של אשתי, היא לא מכירה אתכם")
    assert r["opted_out"] and not r["phone"]


@pytest.mark.parametrize("text", ["זה לא המספר שלו", "this isn't her number", "זה הטלפון של אשתי, היא לא מכירה אתכם"])
def test_wrong_person_revokes_link_control(svc, text):
    code = _code(svc)
    svc.inbound("sms", "0501234567", text)
    with pytest.raises(KeyError):
        svc.landing(code)


def test_deceased_link_shows_no_amount_control(svc):
    code = _code(svc)
    svc.inbound("sms", "0501234567", "זה הטלפון של הסבתא, היא נפטרה")
    info = svc.landing(code)
    assert info["held"] and not info["amount"] and not info["pay_url"]


@pytest.mark.xfail(strict=True, reason="SSSSSS 🟠 לשונות-אבל ⇒ לא deceased")
@pytest.mark.parametrize("text", ["זה הטלפון של אבא ז״ל", "זה הטלפון של סבא, הוא כבר לא איתנו", "זה הטלפון של המנוח",
                                  "this is my late father's phone", "my grandma passed, this is her phone"])
def test_deceased_euphemism_holds(svc, fake_gi, text):
    r, bodies = _send(svc, text)
    assert r["paused_reason"] == "deceased" and "ההטרדה" not in bodies


@pytest.mark.xfail(strict=True, reason="TTTTTT 🟡 מצוקה/אשפוז דרך טלפון בעלת-הקו ⇒ wrong_person")
@pytest.mark.parametrize("text", ["זה הטלפון של אמא, היא במצוקה", "זה הטלפון של אמא, היא מאושפזת"])
def test_owner_phone_distress_pauses_not_removes(svc, fake_gi, text):
    r, bodies = _send(svc, text)
    assert r["paused_reason"] and r["phone"] and "ההטרדה" not in bodies


@pytest.mark.xfail(strict=True, reason="UUUUUU 🟡 «נפטרה מהחוב» ⇒ deceased")
def test_rid_of_debt_is_not_death(svc, fake_gi):
    r, bodies = _send(svc, "זה הטלפון של אמא, היא נפטרה מהחוב הזה מזמן")
    assert r["paused_reason"] != "deceased" and "מצטערים לשמוע" not in bodies
