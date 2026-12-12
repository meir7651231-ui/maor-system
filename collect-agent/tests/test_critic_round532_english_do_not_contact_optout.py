"""מבקר סבב 532 (🟠, גבי מנוע): «Do not contact me / Do not text me» (במילים מלאות) לא מזוהה כבקשת הסרה.

[מאומת] הסט האנגלי (e4ca1eb2, 792) אומר ללקוח «Reply STOP to opt out», ומילות-המפתח של הספקים (STOP/STOPALL/CANCEL/
END/QUIT/UNSUBSCRIBE) מזוהות. אבל ניסוח מלא של אותה בקשה — «Do not contact me», «Do not text me», «do not email me»,
«Never contact me again», «Please do not contact me», «Do not send me messages», «I do not want to be contacted»
— ⇒ `detect` = [UNKNOWN]. הקיצור כן נתפס («don't contact me», «dont text me» — critic 94:
`\\bdo\\s*n'?t\\s+(?:text|message|email|contact|sms)\\s+me\\b`), כי `do\\s*n'?t` דורש n צמוד ל-do ⇒ «do not» (עם רווח
ו-o) לא תואם. לקוחה שכותבת במפורש שלא יפנו אליה נשארת בסבב התזכורות (§30א — סירוב חייב להיות מכובד בכל ניסוח
סביר, ובעברית המקבילה «אל תפנו אליי יותר» כן נתפסת, סבב 7).
מצופה: «do not / never + (contact|text|message|email|send … messages) + me» ⇒ OPT_OUT, כמו הקיצור; «do not
contact me before Sunday» (מועד, לא תמידי) — מחוץ להיקף הבדיקה.
✓ נבדק בלי ממצא: STOP בכל צורה (רווחים, רוחב-מלא, אימוג׳י, «STOP.Thanks»), STOPALL/CANCEL/END/QUIT, «Remove me»,
  «Take me off your list», «leave me alone», «no more texts», «stop contacting me», «don't contact me».
רכיב: app/conversation.py → PATTERNS[Intent.OPT_OUT] (החוק `\\bdo\\s*n'?t\\s+(?:text|…)\\s+me\\b` — רק הקיצור).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["don't contact me", "Dont text me", "stop contacting me", "STOP", "Remove me"])
def test_control_short_forms_are_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["Do not contact me", "do not contact me again", "Do not text me", "do not email me",
                                  "Never contact me again", "Please do not contact me", "Do not send me messages"])
def test_spelled_out_do_not_contact_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


def test_inbound_do_not_text_me_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Do not text me")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1


# ---- גבי backend (בתיאום עם המנוע), 12.12: נסגר ב-PATTERNS[Intent.OPT_OUT] — מקביל לחוק הקיצור של 94 ----

@pytest.mark.parametrize("text", ["I do not want to be contacted", "never text me again", "Never email me",
                                  "Do not send me any more texts", "PLEASE DO NOT CONTACT ME."])
def test_more_spelled_out_forms(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["Do not text me, call me", "Do not contact me before Sunday"])
def test_parity_with_short_form(text):
    """אותה קפדנות כמו הקיצור: «don't …» ו-«do not …» מסווגים אותו דבר."""
    short = text.replace("Do not", "Don't")
    assert set(detect(text)) == set(detect(short))


@pytest.mark.parametrize("text", ["do not send me the invoice again, I paid", "I do not have the money",
                                  "never mind", "I will never contact you", "do not contact my wife, contact me"])
def test_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)
