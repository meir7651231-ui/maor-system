"""גבי מנוע (מבקר 538 · JJJJJJJJJJJ 🔴): Outlook מתורגם וכותרות Gmail בשפות נוספות ⇒ חיתוך הציטוט.

הבאג: «ok thanks» + ציטוט התזכורת שלנו («… reply STOP») תחת כותרת שלא הכרנו ⇒ הסרה לצמיתות בשקט.
כאן — בדיקה לכל שפה: Outlook (שורת «מאת» + מייל / «מאת» + «נשלח» בשורה הבאה / מפריד «הודעה מקורית»),
Gmail (פועל «כתב» בכל שפה), ושורות של הלקוח עצמו שחייבות להישאר.
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, detect

BODY = ("Hi Dana, this is a reminder about invoice 1001. If you already paid, reply PAID. "
        "To stop reminders reply STOP.")

OUTLOOK = {
    "ru": ["От: Studio <x@studio.example>", "От: Studio\nОтправлено: 9 ноября 2026 г. 10:00",
           "-----Исходное сообщение-----"],
    "fr": ["De : Studio <x@studio.example>", "De : Studio\nEnvoyé : lundi 9 novembre 2026 10:00",
           "-----Message d'origine-----"],
    "de": ["Von: Studio <x@studio.example>", "Von: Studio\nGesendet: Montag, 9. November 2026 10:00",
           "-----Ursprüngliche Nachricht-----"],
    "es": ["De: Studio <x@studio.example>", "-----Mensaje original-----"],
    "it": ["Da: Studio <x@studio.example>", "-----Messaggio originale-----"],
    "uk": ["Від: Studio <x@studio.example>", "-----Оригінальне повідомлення-----"],
    "ar": ["من: Studio <x@studio.example>"],
    "tr": ["Kimden: Studio <x@studio.example>"],
    "zh": ["发件人: Studio <x@studio.example>"],
    "cs": ["Od: Studio <x@studio.example>", "-----Původní zpráva-----"],
}
GMAIL = {
    "uk": ["пн, 9 лист. 2026 р. о 10:00 Studio <x@studio.example> пише:",
           "9 лист. 2026 р. о 10:00 Studio написав(ла):"],
    "ar": ["في الاثنين، 9 نوفمبر 2026 في 10:00 ص Studio <x@studio.example> كتب:",
           chr(0x200F) + "في 9 نوفمبر 2026 Studio <x@studio.example> كتبت:"],
    "tr": ["9 Kas 2026 Pzt, 10:00 tarihinde Studio <x@studio.example> şunu yazdı:"],
    "zh": ["Studio <x@studio.example> 于2026年11月9日周一 10:00写道：",
           "2026年11月9日 週一 上午10:00 Studio <x@studio.example> 寫道："],
    "cs": ["Dne po 9. 11. 2026 10:00 uživatel Studio <x@studio.example> napsal:",
           "po 9. 11. 2026 v 10:00 odesílatel Studio <x@studio.example> napsal(a):"],
}
CASES = [(f"outlook-{k}", h) for k, hs in OUTLOOK.items() for h in hs] + \
        [(f"gmail-{k}", h) for k, hs in GMAIL.items() for h in hs]


@pytest.mark.parametrize(("lang", "hdr"), CASES, ids=[f"{c[0]}-{i}" for i, c in enumerate(CASES)])
def test_localized_header_cut(lang, hdr):
    got = strip_reply("ok thanks\n\n" + hdr + "\n" + BODY)
    assert got == "ok thanks", lang
    assert Intent.OPT_OUT not in detect(got)


@pytest.mark.parametrize("hdr", ["От: Studio <x@studio.example>",
                                 "Dne po 9. 11. 2026 10:00 Studio <x@s.example> napsal:"])
def test_customer_stop_above_localized_header_honoured(hdr):
    got = strip_reply("STOP\n\n" + hdr + "\n" + BODY)
    assert got == "STOP" and Intent.OPT_OUT in detect(got)


# שורות של הלקוח עצמו — מילת «מאת/כתב» בלי מייל/תאריך/שורת «נשלח» אחריה ⇒ לא כותרת, ההסרה שאחריהן נשמרת
KEEP = ["De: nada, gracias\nstop", "Von: mir aus, stop", "Od: zítra platím\nstop",
        "Мій бухгалтер пише:\nstop", "المحاسب كتب:\nstop", "Muhasebecim şunu yazdı:\nstop",
        "我的会计写道：\nstop", "Můj účetní napsal:\nstop"]


@pytest.mark.parametrize("text", KEEP)
def test_customer_lines_kept(text):
    got = strip_reply(text)
    assert got == text
    assert Intent.OPT_OUT in detect(got)
