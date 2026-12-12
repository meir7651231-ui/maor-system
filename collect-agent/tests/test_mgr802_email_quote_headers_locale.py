"""מנהל 802 (מבקר 537 · IIIIIIIIIII 🔴): כותרות ציטוט בשפות נוספות / העברה / «Reply above this line» ⇒ חיתוך.

הבאג: ציטוט בלי «>» עם כותרת לא מוכרת ⇒ «reply STOP» מהתזכורת שלנו סווג ככוונת הלקוח ⇒ «ok thanks» ⇒ הסרה בשקט.
כאן: מה שמעבר לרשימת המבקר — כותרת שבורה לשתי שורות, שפות נוספות, ושורות של הלקוח עצמו שחייבות להישאר.
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, detect

BODY = ("Hi Dana, this is a reminder about invoice 1001. If you already paid, reply PAID. "
        "To stop reminders reply STOP.")

CUT = ["El lun, 9 nov 2026 a las 10:00, Studio (<x@studio.example>)\nescribió:",
       "Il giorno lun 9 nov 2026 alle ore 10:00 Studio <x@studio.example> ha\nscritto:",
       "Il giorno lun 9 nov 2026 alle ore 10:00 Studio <x@studio.example> ha scritto:",
       "Em seg., 9 de nov. de 2026 às 10:00, Studio <x@studio.example> escreveu:",
       "Op ma 9 nov 2026 om 10:00 schreef Studio <x@studio.example>:",
       "9 нояб. 2026 г., в 10:00, Studio написала:",
       "W dniu 9.11.2026 o 10:00, Studio napisał(a):",
       "---------- Forwarded message ---------",
       "##- Please type your reply above this line -##",
       chr(0x200F) + "Begin forwarded message:"]


@pytest.mark.parametrize("hdr", CUT)
def test_header_cut_and_reminder_not_classified(hdr):
    got = strip_reply("ok thanks\n\n" + hdr + "\n" + BODY)
    assert got == "ok thanks"
    assert Intent.OPT_OUT not in detect(got)


# שורות של הלקוח עצמו — בלי תאריך/מייל, או «I wrote on …» — לא כותרת ציטוט: ההסרה/המחלוקת שאחריהן נשמרת
KEEP = ["My accountant wrote:\nplease stop",
        "Mi contador escribió:\nno debo nada",
        "Mon avocat a écrit :\nstop",
        "On 5 I paid 300\nplease remove me",
        "I wrote on the form that I paid",
        "5 הוא כתב:\nהסר"]


@pytest.mark.parametrize("text", KEEP)
def test_customer_lines_kept(text):
    assert strip_reply(text) == text


def test_customer_wrote_on_date_keeps_opt_out():
    got = strip_reply("I wrote on 5/11 that I paid:\nstop")
    assert Intent.OPT_OUT in detect(got)
    assert "I wrote on 5/11" in got


def test_opt_out_above_foreign_header_still_honoured():
    got = strip_reply("STOP\n\nLe lun. 9 nov. 2026 à 10:00, Studio <x@studio.example> a écrit :\n" + BODY)
    assert got == "STOP" and Intent.OPT_OUT in detect(got)
