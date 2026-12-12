"""מבקר סבב 537 (🔴, גבי מנוע): «ok thanks» + ציטוט התזכורת שלנו בלי «>» ⇒ הלקוח מוסר לצמיתות.

[מאומת] `app/channels.py` → `strip_reply` / `_strip_top` חותך את ציטוט ההודעה שלנו רק כשהכותרת מוכרת ל-`_QUOTE_HDR`
(«On … wrote:», «בתאריך … מאת», «-- Original Message», «From:», «מאת:») או כשהשורות מתחילות ב-«>».
לקוחות דואר רבים מצטטים **בלי «>»** ועם כותרת אחרת — והכותרת לא מוכרת ⇒ כל גוף התזכורת נשאר בטקסט שמסווג,
כולל «If you already paid, reply PAID. To stop reminders reply STOP.» ⇒ detect = [OPT_OUT, PAID_CLAIM]:
  - Gmail ברוסית: «9 нояб. 2026 г., в 10:00, Studio написал(а):» (קהל דובר רוסית בישראל);
  - Gmail בספרדית: «El lun, 9 nov 2026 a las 10:00, Studio (<x@…>) escribió:»;
  - Gmail/Apple בצרפתית: «Le lun. 9 nov. 2026 à 10:00, Studio <x@…> a écrit :»;
  - Apple Mail: «Begin forwarded message:»; מערכות פניות: «----- Reply above this line -----»;
  - «Studio Meir wrote on 09/11/2026 10:00:».
מקצה לקצה (email_webhook, הלקוח כתב רק «ok thanks»): opted_out=1 — הסרה לצמיתות בשקט, בלי כרטיס, על מילה שכתבנו
אנחנו. (גם טענת התשלום נקלטת מהציטוט.) מול «On … wrote:» באותו גוף ⇒ opted_out=0.
מצופה: כותרת ציטוט בשפות נפוצות / «Begin forwarded message» / «Reply above this line» ⇒ חיתוך; ובאופן כללי —
טקסט שזהה לתבנית שאנחנו שלחנו ללקוח הזה לא מסווג ככוונת הלקוח.
✓ נבדק בלי ממצא: Gmail ברוסית «пн, 9 нояб. 2026 г. в 10:00, Studio <x@…>:», גרמנית «… schrieb …:», Outlook
«________ / From: … / Sent:», Android «-------- Original message -------- / From:» ⇒ נחתך (תודה בלבד).
רכיב: app/channels.py → `_QUOTE_HDR` / `_strip_top` (strip_reply).
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, detect

BODY = ("Hi Dana, this is a reminder about invoice 1001. If you already paid, reply PAID. "
        "To stop reminders reply STOP.")
ON_WROTE = "On Mon, Nov 9, 2026 at 10:00 Studio <x@studio.example> wrote:"
HEADERS = ["9 нояб. 2026 г., в 10:00, Studio написал(а):",
           "El lun, 9 nov 2026 a las 10:00, Studio (<x@studio.example>) escribió:",
           "Le lun. 9 nov. 2026 à 10:00, Studio <x@studio.example> a écrit :",
           "Begin forwarded message:",
           "----- Reply above this line -----",
           "Studio Meir wrote on 09/11/2026 10:00:"]


def _mail(svc, hdr, tag):
    object.__setattr__(svc.s, "email_reply_to", "owner@studio.example")
    svc.sync()
    svc.plan()
    svc.email_webhook("c1@example.com", "ok thanks\n\n" + hdr + "\n" + BODY, f"mid-{tag}", subject="Re: reminder")
    return svc.db.one("SELECT opted_out FROM customers WHERE external_id='cl1'")["opted_out"]


def test_control_on_wrote_stripped():
    assert strip_reply("ok thanks\n\n" + ON_WROTE + "\n" + BODY) == "ok thanks"


def test_control_inbound_on_wrote_not_opted_out(svc):
    assert _mail(svc, ON_WROTE, "ctrl") == 0


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIII: כותרת ציטוט לא מוכרת בלי «>» ⇒ גוף התזכורת שלנו מסווג")
@pytest.mark.parametrize("hdr", HEADERS)
def test_quoted_reminder_not_classified(hdr):
    assert Intent.OPT_OUT not in detect(strip_reply("ok thanks\n\n" + hdr + "\n" + BODY))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIII: מקצה לקצה — opted_out=1 על «ok thanks»")
@pytest.mark.parametrize("i", [0, 2, 3])
def test_inbound_ok_thanks_not_opted_out(svc, i):
    assert _mail(svc, HEADERS[i], f"x{i}") == 0
