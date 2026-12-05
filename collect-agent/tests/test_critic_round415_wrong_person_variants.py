"""מבקר סבב 415 · בסיס `7e837350`.

✓ אימות: מנהל 639 ⇒ MMMMMM («שלום, הסר» / «תודה, הסר» / «הסר הסר» ⇒ הסרה) ✓ · NNNNNN (מעצים/סיומת/אנגלית במצוקה) ✓.
✓ תקיפת 639 — אין זיהוי-יתר: «הסר את החיוב הכפול» (⇒ מחלוקת), «בבקשה הסר את החיוב», «היי, הסר את הקנס»,
«תודה, הסרתם?», «שלום, אל תסירו אותי», «I'm not depressed», «לא במצוקה, רק שאלה», «אני ממש לא בדיכאון» — לא
הסרה ולא מצוקה. LEGAL/DISPUTE/WRONG_PERSON עם פתיח וסיומת («שלום, עורך הדין שלי…», «דחוף: מספר שגוי!!») ✓.
✓ דומיין חדש · שני לקוחות באותו טלפון (בשמות שונים): «הסר» ⇒ שניהם מוסרים; מצוקה/קטין/«זה לא המספר של יוסי»
⇒ שניהם מושהים (`shared_contact_urgent`) + מייל דחוף אחד; «שילמתי» ⇒ `shared_contact_paid_claim` לשניהם — שמרני.

OOOOOO 🟠 · `app/conversation.py` → `RX[Intent.WRONG_PERSON]`: מזוהה רק כשהשם המלא/«המספר של X»/«טעות במספר».
ניסוחים נפוצים של צד שלישי ⇒ `unknown`: «זה לא המספר שלו», «זה לא הטלפון שלה»,
«אתם פונים לאדם הלא נכון», «המספר הזה לא שייך לדנה», «this isn't her number». בלי השהיה — הצד השלישי ממשיך
לקבל תזכורות חוב עם שם החייבת והסכום (חשיפת מידע לצד שלישי). («אין פה דנה» / «אני לא דנה» ⇒ מזוהים
בשירות דרך שם הלקוח ✓ — בקרה.) הצעה: «לא (ה)מספר/(ה)טלפון ש(לו|לה)»,
«אין (פה|כאן) <שם>», «אני לא <שם הלקוח>», «(ה)אדם הלא נכון», «isn't (his|her|their) number».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


@pytest.mark.parametrize("text", ["הסר את החיוב הכפול", "בבקשה הסר את החיוב", "היי, הסר את הקנס", "תודה, הסרתם?",
                                  "שלום, אל תסירו אותי", "אל תסירו"])
def test_optout_fix_no_overreach_control(text):
    assert "opt_out" not in _intents(text)


@pytest.mark.parametrize("text", ["I'm not depressed", "לא במצוקה, רק שאלה", "אני לא במצוקה, רק שאלה",
                                  "אני ממש לא בדיכאון", "שלום, אני ממש לא במצוקה"])
def test_distress_fix_no_overreach_control(text):
    assert "distress" not in _intents(text)


@pytest.mark.parametrize("text,intent", [("שלום, עורך הדין שלי יפנה אליכם", "legal"),
                                         ("שלום, אני לא חייבת כלום, יש טעות בבקשה", "dispute"),
                                         ("דחוף: מספר שגוי!!", "wrong_person"),
                                         ("שלום, טעות במספר בבקשה", "wrong_person")])
def test_other_intents_with_lead_and_tail_control(text, intent):
    assert intent in _intents(text)


@pytest.mark.parametrize("text", ["הסר", "אני במצוקה", "אני בן 15", "זה לא המספר של יוסי"])
def test_shared_phone_holds_both_control(svc, fake_gi, text):
    from tests.conftest import gi_doc
    fake_gi.docs[:] = [gi_doc(1), gi_doc(2, name="יוסי לוי")]
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    rows = svc.db.q("SELECT opted_out, paused_reason FROM customers ORDER BY id")
    assert len(rows) == 2 and all(r["opted_out"] or r["paused_reason"] for r in rows)


@pytest.mark.xfail(strict=True, reason="OOOOOO 🟠 ניסוחי צד-שלישי ⇒ unknown")
@pytest.mark.parametrize("text", ["זה לא המספר שלו", "זה לא הטלפון שלה",
                                  "אתם פונים לאדם הלא נכון", "המספר הזה לא שייך לדנה", "this isn't her number"])
def test_wrong_person_variants_detected(text):
    assert "wrong_person" in _intents(text)


@pytest.mark.xfail(strict=True, reason="OOOOOO 🟠 «זה לא המספר שלו» ⇒ אין השהיה, התזכורות ממשיכות לצד שלישי")
def test_wrong_person_variant_pauses(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", "זה לא המספר שלו")
    r = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    assert r["opted_out"] or r["paused_reason"]


@pytest.mark.parametrize("text", ["אני לא דנה", "אין פה דנה"])
def test_wrong_person_by_customer_name_control(svc, fake_gi, text):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"]
