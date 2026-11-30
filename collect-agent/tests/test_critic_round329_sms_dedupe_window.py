"""מבקר סבב 329 (גבי חיבורים): SMS נכנס זהה מאותו טלפון — נבלע כ«כפילות» במשך 90 יום.

נבדק [מאומת]:
  ✓ 517: «=?» בשם העסק נדחה בהגדרות (ℹ️ 328 נסגר).
  ✓ הודעות חריגות: ריקה / רווחים / U+200F / «?» ⇒ כרטיס «לא זיהיתי» (ℹ️ כרטיס נפרד לכל אחת); «👍»/«🙏🙏» ⇒ אישור קבלה בלי
    כרטיס; 2,000 תווים ⇒ נשמרת במלואה, הסיכום לבעלים מקוצר (633); מספר שאינו לקוח / בינלאומי ⇒ unknown_sender, ו«תפסיקו»
    ממנו ⇒ suppression `unknown_sender_opt_out`; webhook כפול (אותו raw מיד) ⇒ `duplicate` — נכון.
  🟠 EE · app/service.py → _sms_webhook_019 / _sms_webhook_inforu: מפתח הכפילות = `sha256(raw)`, ונשמר 90 יום
    (`webhook_dedupe` + שורת messages.message_id). ב-019 ה-push הנכנס הוא `type=incoming_sms&phone=…&message=…&dest=…` —
    **בלי מזהה הודעה ובלי זמן**. לכן הודעה שהלקוחה שולחת שוב באותו נוסח — «שילמתי» אחרי 10 ימים, «?» שוב, «מתי?» —
    נבלעת `{"duplicate": true}`: לא נרשמת, אין כרטיס, אין מענה, בעל העסק לא יודע שהיא כתבה. צפוי: חלון כפילות קצר (דקות)
    למשלוח חוזר של הספק, או מפתח שכולל זמן קבלה / מזהה ספק כשיש.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

RAW = b"type=incoming_sms&phone=0501234567&message=%D7%A9%D7%99%D7%9C%D7%9E%D7%AA%D7%99&dest=StudioMeir"


def _inbound_count(svc):
    return svc.db.one("SELECT count(*) n FROM messages WHERE direction='in'")["n"]


def test_immediate_provider_retry_is_deduped_control(svc):
    svc.sync()
    assert svc.sms_webhook_019(RAW)["kind"] == "incoming_sms"
    assert svc.sms_webhook_019(RAW).get("duplicate") is True
    assert _inbound_count(svc) == 1


@pytest.mark.xfail(strict=True, reason="סבב 329 EE: אותו נוסח SMS מאותו טלפון אחרי 10 ימים ⇒ נבלע כ«כפילות»")
def test_same_text_days_later_is_processed(svc, clock):
    svc.sync()
    svc.sms_webhook_019(RAW)
    clock.now += timedelta(days=10)
    r = svc.sms_webhook_019(RAW)
    assert not r.get("duplicate") and _inbound_count(svc) == 2
