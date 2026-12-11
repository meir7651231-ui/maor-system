"""מבקר סבב 511 · בסיס `2ed305c2`.

769 נסקר: כרטיסי «אין מועד» / «חשבונית ישנה» יורדים לבד (סגירה / מועד הושלם / תאריך תוקן), נפתחים מחדש רק אם
ירדו לבד; `issued=COALESCE(excluded.issued, …)` — המקורות מעבירים None (לא "") כשאין תאריך ⇒ תאריך ידוע לא נמחק.

OOOOOOOOOO 🟡 · `app/dsr.py` → `close_request` (+ `_owner_alert` / `sweep`): בעל העסק סוגר בקשת עיון/תיקון/מחיקה
(עם תיעוד, כנדרש) — וכרטיסי ההתראה של אותה בקשה (`dsr:{id}:open`, `dsr:{id}:soon`) נשארים ב«דורש טיפול שלך»:
«יש להשיב עד 8.12…» ו«נותרו 3 ימים להשיב לבקשת עיון במידע» — על בקשה שכבר נענתה ונסגרה. ככל שהזמן עובר הכרטיס
נראה דחוף יותר (מועד שעבר), ובעל העסק עלול לחשוב שהבקשה לא טופלה. אותו דפוס כמו 768/769 (כרטיס שהתנאי שלו כבר
לא מתקיים). הצעה: `close_request` (וגם הסגירה ב-purge, `by_purge`) ⇒ `needs_owner=0` לכרטיסי `dsr:{id}:*`.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from app import dsr


def _cards(svc, rid):
    return [r["needs_owner"] for r in svc.db.q(
        "SELECT needs_owner FROM messages WHERE intent='dsr' AND message_id LIKE ?", (f"dsr:{rid}:%",))]


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOO: סגירת בקשת dsr משאירה את כרטיסי ההתראה שלה פתוחים")
def test_closing_request_resolves_its_alert_cards(svc, fake_gi, clock):
    svc.sync()
    rid = dsr.open_request(svc, 1, "access", "sms")
    clock.now += timedelta(days=27)
    dsr.sweep(svc)
    assert _cards(svc, rid) == [1, 1]          # בקרה: «התקבלה» + «נותרו 3 ימים»
    dsr.close_request(svc, rid, "נשלח ייצוא מלא ללקוח במייל")
    assert _cards(svc, rid) == [0, 0]
