"""מבקר סבב 434 · בסיס `91ecf550`.

✓ אימות: RRRRRRR / SSSSSSS — עדיין פתוחים (סעיפי «גבייה סוכן» / «גבי מנוע» ב-BACKLOG).
✓ דומיין · ממשק/עיצוב: שלושת כרטיסי «דורש טיפול» החדשים (🧩 plan_corrupt · 🛟 restored_hold_review · send_error עם
מזהה ארוך בלי רווחים) בדשבורד `/app/` — 390px ו-1280px, `colorScheme` בהיר וכהה: אפס הפרות ניגודיות AA
(`e2e/contrast-lib.mjs`), אפס גלילה רוחבית, שלושת הכרטיסים מוצגים. `/app/` מוצג בהיר גם במצב כהה (לפי העיצוב;
המצב הכהה קיים ב-`/ui` ובעמודי הלקוח). סבב נקי — לא נפתח ממצא.

בקרות לתיקון העתידי של SSSSSSS (שלא יהפוך קושי בתשלום למחלוקת): «אני לא חייבת אותה עכשיו כי אין לי כסף» ⇒
`cant_pay`, לא `dispute`.
"""
from __future__ import annotations

import pytest

from app.conversation import detect


@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו כי אין לי כסף",
                                  "אני לא חייבת אותה עכשיו, אין לי כסף החודש"])
def test_hardship_with_timing_is_cant_pay_not_dispute_control(text):
    got = [i.value for i in detect(text)]
    assert "cant_pay" in got and "dispute" not in got
