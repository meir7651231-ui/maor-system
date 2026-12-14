"""מבקר סבב 587 · JJJJJJJJJJJJJ 🟡 «גבייה סוכן» — תקיפת c5ad4948 (577): מייל בעל העסק עדיין שורד wipe, דרך שדה ה-error.

התיקון מיסך את `to`/`from` ב-audit (`_audit_addr`), אבל `settings_changed_email_failed` רושם גם
`"error": str(e)[:300]` גולמי. שכבת המייל (`app/integrations/email.py → valid_email`, EMAIL_RE מחמיר: TLD אותיות
בלבד, בלי `'`) מחזירה «כתובת מייל לא תקינה: '<הכתובת>'» — עם הכתובת עצמה. שמירת ההגדרות מאמתת ב-`contact.valid_email`
המקל יותר ⇒ כתובת כמו `dana.o'brien.private@gmail.example` (גרש — כתובת אמיתית לגיטימית) או TLD לא-אותיות נשמרת,
וכל התראת «הגדרות רגישות שונו» אליה נכשלת ⇒ audit: `error: "...כתובת מייל לא תקינה: \"dana.o'brien.private@…\""`.
audit שורד את `wipe_all` ⇒ הכתובת הפרטית בקובץ אחרי «מחיקה מלאה» (אומת ב-iterdump). אותו `str(e)` גולמי גם ב-
`urgent_owner_email_failed` / `name_blocked_email_failed` / `sms_outage_email_failed`.
(תופעת-לוואי: בעל עסק עם גרש בכתובת לא מקבל אף התראת אבטחה במייל — שני מאמתים לא תואמים.)
ביקורת: כתובת רגילה ⇒ נשלח, אין דליפה; ה-`to` עצמו כבר מוסך.
רכיב: app/service.py → `_email_owner_settings_changed` (+ שאר `*_email_failed`): `error` עובר מיסוך כתובות
(`_audit_addr` על כל מופע מייל בטקסט) ; app/contact.py ↔ app/integrations/email.py — מאמת אחד.
"""
from __future__ import annotations

import pytest

from app.wipe import wipe_all

OWNER = "dana.o'brien.private@gmail.example"


def _change_then_wipe(svc, owner):
    svc.update_settings({"email_reply_to": owner}, actor="owner")
    svc.update_settings({"payment_link": "https://www.greeninvoice.co.il/pay/other"}, actor="user:7")
    wipe_all(svc.db.conn)
    return "\n".join(svc.db.conn.iterdump())


def test_control_plain_address_masked_and_sent(svc):
    dump = _change_then_wipe(svc, "dana.private@gmail.example")
    assert "dana.private" not in dump
    assert "settings_changed_email_sent" in dump


def _audit_text(svc):
    return "\n".join(r["detail"] or "" for r in svc.db.q("SELECT detail FROM audit"))


def test_control_to_field_masked(svc):
    _change_then_wipe(svc, OWNER)
    row = svc.db.one("SELECT detail FROM audit WHERE action='settings_changed_email_failed'")
    assert "o'brien" not in row["detail"].split('"error"')[0]


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJ: כתובת גולמית ב-error של *_email_failed שורדת wipe")
@pytest.mark.parametrize("owner", [OWNER, "dana.private@gmail.co1"])
def test_owner_email_gone_after_wipe_even_when_send_failed(svc, owner):
    _change_then_wipe(svc, owner)
    assert owner.split("@")[0] not in _audit_text(svc)
