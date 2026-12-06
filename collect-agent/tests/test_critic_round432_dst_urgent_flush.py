"""מבקר סבב 432 · בסיס `8266b9e3`.

✓ אימות: GGGGGGG ✓ (מנהל 662 — הבטחה שורדת שחזור, לפי שעון השירות). OOOOOOO / PPPPPPP / QQQQQQQ — עדיין פתוחים.
✓ דומיין · אזור-זמן / שעון קיץ: חלון השליחה (`Policy.next_allowed`) ו«אשלם מחר» ליד חצות ובלילה של המעבר — עקביים
(בקרה בבדיקות קיימות; «מחר» = היום הבא + יום חסד).

RRRRRRR 🟠 [בעלים: backend] · `app/service.py` → `_flush_urgent_owner_email`: חותמות הזמן נשמרות כמחרוזת בשעון
ישראל **עם היסט** (`_iso` ⇒ `…+03:00` / `…+02:00`), וההשוואה נעשית על המחרוזת (`MAX(at)`, `last_thr <= last_sent`,
`created_at>?`). בלילה של המעבר לשעון חורף (25.10.2026, השעה 01:00–02:00 חוזרת) הסדר הלקסיקלי הפוך מהזמן האמיתי:
מייל דחוף ב-01:55+03:00, כרטיס דחוף שני 10 דקות אחר כך (01:05+02:00) נבלע ב-throttle ⇒ «01:05+02:00» <= «01:55+03:00»
⇒ «אין מה להשלים» ⇒ **מייל ההשלמה לא נשלח לעולם** (גם שעות אחר כך) — אותו באג של מבקר 102, דרך השעון. בלילה רגיל
— נשלח (בקרה). הצעה: לשמור/להשוות ב-UTC (או `ORDER BY id` ו-`_dt()` במקום השוואת מחרוזות).
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.policy import TZ
from tests.test_urgent_owner_email import _owner_mails


def _flush_scenario(svc, clock, start_utc):
    def at(minutes):
        clock.now = (start_utc + timedelta(minutes=minutes)).astimezone(TZ)
    svc.sync()
    at(0)
    svc.inbound("sms", "0501234567", "אני רוצה למות")             # מייל מיידי (force)
    at(10)
    svc.inbound("sms", "0527654321", "לא הזמנתי את זה, זו טעות")   # נבלע ב-throttle
    at(45)
    svc.dispatch()
    at(180)
    svc.dispatch()
    return len(_owner_mails(svc))


def test_flush_on_normal_night_control(svc, clock):
    assert _flush_scenario(svc, clock, datetime(2026, 11, 7, 22, 55, tzinfo=UTC)) == 2


@pytest.mark.xfail(strict=True, reason="RRRRRRR — השוואת מחרוזות זמן עם היסט בלילה של מעבר השעון")
def test_flush_on_dst_fallback_night(svc, clock):
    # 22:55Z = 01:55+03:00; עשר דקות אחר כך = 01:05+02:00 (השעה החוזרת)
    assert _flush_scenario(svc, clock, datetime(2026, 10, 24, 22, 55, tzinfo=UTC)) == 2
