"""מבקר סבב 547 (🔴, גבי מנוע): הצעת פריסה מצד הלקוח — טווח ⇒ הגבול העליון; «לחודשיים» ⇒ חודשי.

[מאומת] `app/conversation.py` → `extract_monthly_amount` (וממנה הצעת הפריסה ב-`respond`): בטווח שהלקוחה נותנת נבחר
המספר **השני** — «אוכל 300-400 לחודש» / «300 או 400 לחודש» / «בין 300 ל-400 לחודש» / «300 to 400 per month» /
«i can do 300 or 400 a month» ⇒ 400 ⇒ הטיוטה «3 תשלומים חודשיים של 400 ₪» (חוב 1,200 ₪) — מעל מה שהלקוחה הבטיחה
שתוכל, ובחתימה «בכפוף לאישור… השיבו "מאשר"» (הסדר שנבנה לכשל). מנגד «אוכל 200 עד 300» ⇒ 300 (שוב העליון).
ו-«אוכל 300 לחודשיים» / «אוכל 300 כל חודשיים» (= 150 לחודש) ⇒ «4 תשלומים חודשיים של 300 ₪» — כפול מהקצב שהוצע.
מצופה: טווח ⇒ הגבול התחתון (מה שהלקוחה בטוחה בו) או שאלה; «לחודשיים / כל חודשיים» ⇒ לא 300 לחודש (150 / שאלה).
✓ נבדק בלי ממצא: «אוכל 300 לחודש» / «300 a month, maybe 400» ⇒ 4×300; «4 תשלומים של 300», «ב-12 תשלומים»,
«בשלושה תשלומים», «in twelve installments» ⇒ מספר תשלומים. ℹ️ «אוכל 300 כל שבועיים» / «100 a week» /
«300 every two months» ⇒ אין טיוטה (לא טעות בטוחה — לא נרשם).
רכיב: app/conversation.py → `extract_monthly_amount` (בחירת המספר בטווח, «לחודשיים»).
"""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx

UPPER = "3 תשלומים חודשיים של 400 ₪"


def _reply(text):
    return respond(text, build_ctx({})).reply or ""


@pytest.mark.parametrize("text", ["אוכל 300 לחודש", "300 a month, maybe 400"])
def test_control_single_amount(text):
    assert "4 תשלומים חודשיים של 300 ₪" in _reply(text)


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWW: range ⇒ upper bound in the plan draft (547)")
@pytest.mark.parametrize("text", ["אוכל 300-400 לחודש", "300 או 400 לחודש", "בין 300 ל-400 לחודש",
                                  "300 to 400 per month", "i can do 300 or 400 a month"])
def test_range_not_upper_bound(text):
    assert UPPER not in _reply(text)


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWW: «לחודשיים» read as monthly (547)")
@pytest.mark.parametrize("text", ["אוכל 300 לחודשיים", "אוכל 300 כל חודשיים"])
def test_bimonthly_not_monthly(text):
    assert "4 תשלומים חודשיים של 300 ₪" not in _reply(text)
