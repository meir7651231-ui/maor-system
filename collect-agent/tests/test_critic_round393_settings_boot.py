"""מבקר סבב 393 · GGGGG 🟠: שורה פגומה אחת ב-`business_settings` ⇒ השירות לא עולה בכלל.

`app/settings_api.py` → `load_overrides` (`json.loads(r["value"])` בלי הגנה) + `overlay` (`tuple(v)` ל-holidays,
`dataclasses.replace` עם סוג שגוי) — נקראים ב-`CollectService.__init__`. `{not json` ⇒ JSONDecodeError; holidays=`5`
/ business_name=`123` ⇒ TypeError; payment_link=`[1]` ⇒ AttributeError ⇒ אין שירות: גם `/u/` (הסרה, 30א), גם
webhooks של הספקים, גם הדשבורד שממנו מתקנים. 605 העביר את שאר הפענוחים ל-jsonsafe — לא את זה. מודל האיום כמו
599–605 (עריכה ידנית / שחזור חלקי). הצעה: פענוח פר-מפתח דרך jsonsafe + אימות סוג פר-שדה; פגום ⇒ מדלגים + audit.
"""
from __future__ import annotations

import pytest

from app.service import CollectService


@pytest.mark.xfail(strict=True, reason="GGGGG: הגדרה פגומה אחת מונעת את עליית השירות")
@pytest.mark.parametrize("key,value", [("business_name", "{not json"), ("holidays", "5"),
                                       ("business_name", "123"), ("payment_link", "[1]")])
def test_service_boots_with_corrupt_setting(svc, gi_client, clock, key, value):
    svc.db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?)", (key, value, "2026-12-01"))
    s2 = CollectService(svc.s, svc.db, gi=gi_client, clock=clock)
    assert s2.s.business_name == svc.s.business_name
