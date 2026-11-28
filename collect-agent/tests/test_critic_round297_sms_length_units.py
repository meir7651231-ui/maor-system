"""מבקר סבב 297 (🟡, גבי חיבורים): בדיקת אורך SMS במסנן סופרת **תווים**, הספק סופר **יחידות UTF-16** — תשובה עם אימוג'י
מאושרת ואז נדחית בשליחה, וכרטיס השגיאה לבעל העסק הוא dump גולמי.

✓ אימות 296 (מנהל 476): `backup.reencrypt_backups` — גיבוי שנוצר ב-k1 נפתח ב-k2 בלבד, ספירות זהות, 0600, אטומי.
✓ תבניות תזכורת: שם עסק 37–60 תווים + 5 חשבוניות + שם לקוח ארוך ⇒ 156–184 תווים (3 מקטעים UCS-2, מתחת ל-201), קישור
   /p/ וקישור/מילת הסרה תמיד בפנים; שם העסק מוגבל ל-40 ב-API.
[מאומת] `compliance.violations` חוסם `sms_too_long` לפי `len(text) > 268` (SMS_REPLY_MAX = «עד 4 מקטעים»), אבל
`integrations.sms.sms_segments` (הספק) סופר אימוג'י כ-2 יחידות. בעל העסק עורך תשובה עם 7 אימוג'י ⇒ 266 תווים = **5
מקטעים** ⇒ האישור עובר (draft_approved) ⇒ 019 דוחה ⇒ `rejected` / `system:send_error` ⇒ כרטיס «הטיוטה לא נשלחה: שליחה
נכשלה בכל הספקים: [{'provider': '019', 'channel': 'sms', 'ok': False, 'dry_run': True, …» — מבנה Python גולמי.
שני מימושי `sms_segments` (compliance: len בלבד; integrations: UTF-16) — מקור האמת לא אחד.
מצופה: המסנן סופר כמו הספק (UTF-16 + GSM-7) ⇒ חסימה **לפני** האישור עם הסבר; כרטיס שגיאה בעברית בלי dump.
רכיב: app/compliance.py → violations / sms_segments · app/integrations/sms.py → sms_segments · app/inbox.py → _try_send.
"""
from __future__ import annotations

import pytest

BASE = "תודה רבה דנה 🙏 קיבלנו את ההודעה 😊 נבדוק את ההעברה מול הבנק ונחזור אלייך בהקדם 👍 "
EMOJI_BODY = (BASE * 4)[:200]          # אחרי המסגרת: 266 תווים, 5 מקטעים


def _draft(svc):
    svc.sync()
    return svc.inbound("sms", "050-1234567", "שילמתי אתמול בהעברה")["draft_id"]


def test_plain_long_reply_blocked_by_filter_control(svc):
    did = _draft(svc)
    with pytest.raises(ValueError, match="sms_too_long"):
        svc.inbox.approve_draft(did, body="א" * 300)


@pytest.mark.xfail(strict=True, reason="מבקר 297🟡: תשובה עם אימוג'י (5 מקטעים) עוברת את המסנן ונדחית רק בשליחה")
def test_emoji_reply_over_segment_cap_blocked_before_approval(svc):
    did = _draft(svc)
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did, body=EMOJI_BODY)


@pytest.mark.xfail(strict=True, reason="מבקר 297ℹ️: כרטיס «הטיוטה לא נשלחה» מציג מבנה Python גולמי של הספקים")
def test_send_error_card_is_human_readable(svc):
    did = _draft(svc)
    try:
        svc.inbox.approve_draft(did, body=EMOJI_BODY)
    except ValueError:
        pytest.skip("נחסם לפני האישור — אין כרטיס שגיאה")
    card = svc.db.one("SELECT body FROM messages WHERE intent='send_error' ORDER BY id DESC")
    assert card and "{'provider'" not in card["body"], card["body"] if card else None
