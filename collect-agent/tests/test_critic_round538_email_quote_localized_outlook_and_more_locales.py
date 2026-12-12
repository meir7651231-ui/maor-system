"""מבקר סבב 538 (🔴, גבי מנוע, תוקף 802): Outlook מתורגם («От:» / «De :» / «Von:» / «-----Исходное сообщение-----»)
וכותרות Gmail באוקראינית/ערבית/טורקית/סינית/צ'כית ⇒ ציטוט התזכורת שלנו נשאר ⇒ «ok thanks» ⇒ הסרה לצמיתות.

[מאומת] 802 סגר את IIIIIIIIIII עם `_QUOTE_HDR_LOCALE` (написал(а)/пишет/escribió/a écrit/ha scritto/escreveu/
schreef/schrieb/napisał/skrev/kirjoitti + «Begin forwarded message» + «Forwarded message» + «Reply above this line»).
עדיין לא נחתך (detect על strip_reply ⇒ [OPT_OUT, PAID_CLAIM] מ-«If you already paid, reply PAID. To stop reminders
reply STOP.» שלנו):
  - Outlook בשפה אחרת — הנפוץ ביותר בעסקים: «От: Studio <x@…>» (רוסית), «De : Studio <x@…>» (צרפתית),
    «De: …» (ספרדית/פורטוגזית), «Von: …» (גרמנית), «Da: …» (איטלקית); מפרידים «-----Исходное сообщение-----»,
    «-----Message d'origine-----», «-----Mensaje original-----», «-----Ursprüngliche Nachricht-----»
    (רק «From:» / «מאת:» / «Original Message» / «הודעה מקורית» מוכרים);
  - Gmail באוקראינית «… <x@…> пише:» (רק «пишет» הרוסי ברשימה), בערבית «… كتب:», בטורקית «… şunu yazdı:»,
    בסינית «… 写道：», בצ'כית «… napsal:».
מקצה לקצה (email_webhook, הלקוח כתב רק «ok thanks»): «От:» ו-«… كتب:» ⇒ opted_out=1 בשקט. קהלי דוברי רוסית
וערבית בישראל — המקרה השכיח, לא קצה.
מצופה: שדות כותרת מתורגמים («От|De|Von|Da|Van|Od|Från» + מייל) ומפרידי «הודעה מקורית» מתורגמים ⇒ חיתוך; פעלי
«כתב» נוספים (пише/كتب/yazdı/写道/napsal). ובאופן כללי — טקסט זהה לתבנית שנשלחה ללקוח לא מסווג ככוונתו.
✓ נבדק בלי ממצא (802): פורטוגזית «escreveu:», איטלקית «ha scritto:», עברית Apple «כתב/ה:», «---------- Forwarded
message ---------», «9.11.2026 10:00, Studio пишет:», יפנית «2026年11月9日(月) 10:00 Studio <x@…>:»; שורות לקוח
(«My husband wrote on 9/11: please stop», «Stop. Begin forwarded message: no») ⇒ ההסרה נשמרת.
רכיב: app/channels.py → `_QUOTE_HDR` / `_QUOTE_HDR_LOCALE` / `_QUOTE_VERB` (strip_reply).
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, detect

BODY = ("Hi Dana, this is a reminder about invoice 1001. If you already paid, reply PAID. "
        "To stop reminders reply STOP.")
HEADERS = ["От: Studio <x@studio.example>",
           "De : Studio <x@studio.example>",
           "Von: Studio <x@studio.example>",
           "-------- Исходное сообщение --------",
           "-----Message d'origine-----",
           "-----Mensaje original-----",
           "пн, 9 лист. 2026 р. о 10:00 Studio <x@studio.example> пише:",
           "في الاثنين، 9 نوفمبر 2026 في 10:00 ص Studio <x@studio.example> كتب:",
           "9 Kas 2026 Pzt, 10:00 tarihinde Studio <x@studio.example> şunu yazdı:",
           "Studio <x@studio.example> 于2026年11月9日周一 10:00写道：",
           "Dne po 9. 11. 2026 10:00 uživatel Studio <x@studio.example> napsal:"]


def _mail(svc, hdr, tag):
    object.__setattr__(svc.s, "email_reply_to", "owner@studio.example")
    svc.sync()
    svc.plan()
    svc.email_webhook("c1@example.com", "ok thanks\n\n" + hdr + "\n" + BODY, f"mid-{tag}", subject="Re: reminder")
    return svc.db.one("SELECT opted_out FROM customers WHERE external_id='cl1'")["opted_out"]


@pytest.mark.parametrize("hdr", ["From: Studio <x@studio.example>",
                                 "Em seg., 9 de nov. de 2026 às 10:00, Studio <x@studio.example> escreveu:"])
def test_control_known_headers_stripped(hdr):
    assert strip_reply("ok thanks\n\n" + hdr + "\n" + BODY) == "ok thanks"


def test_control_inbound_from_header_not_opted_out(svc):
    assert _mail(svc, "From: Studio <x@studio.example>", "ctrl") == 0


@pytest.mark.parametrize("text", ["STOP\nMy husband wrote on 9/11: please stop", "Stop. Begin forwarded message: no"])
def test_control_customer_stop_kept(text):
    assert Intent.OPT_OUT in detect(strip_reply(text))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJ: Outlook מתורגם / כותרות Gmail נוספות ⇒ ציטוט התזכורת מסווג")
@pytest.mark.parametrize("hdr", HEADERS)
def test_localized_quote_not_classified(hdr):
    assert Intent.OPT_OUT not in detect(strip_reply("ok thanks\n\n" + hdr + "\n" + BODY))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJ: מקצה לקצה — opted_out=1 על «ok thanks»")
@pytest.mark.parametrize("i", [0, 7])
def test_inbound_localized_ok_thanks_not_opted_out(svc, i):
    assert _mail(svc, HEADERS[i], f"x{i}") == 0
