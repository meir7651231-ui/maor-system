"""מבקר סבב 548 (🔴, גבי מנוע): טיוטת הסדר מתעלמת ממועד ההתחלה שהלקוחה ביקשה ⇒ «החל מ-15.11» + «השיבו "מאשר"».

[מאומת] `app/conversation.py` → `respond` (בניית `start` לפני `propose_plan`): מועד-התחלה נלקח רק כש-`extract_date`
מחזיר תאריך עד `max_defer_days` (14) — אחרת `start=None` בשקט ⇒ ברירת המחדל (היום+7). (היום 8.11.2026, חוב 1,200 ₪):
«אפשר 4 תשלומים החל מה-20» / «… החל מה-25» ⇒ «החל מ-15.11» (בעברית יום-בחודש אחרי «החל מה-» לא נקרא כלל;
באנגלית «starting on the 20th» ⇒ 20.11 תקין) · «… החל מ-15.1» / «can i do 4 payments but start in february» /
«… להתחיל רק בעוד חודשיים» / «… החל מה-1 לחודש הבא» (נקרא 10.12) ⇒ «החל מ-15.11». הטיוטה נשלחת ללקוחה עם
«בכפוף לאישור סופי. מתאים? השיבו "מאשר"» — «מאשר» מתחייב לתשלום ראשון שבוע מהיום, הפוך ממה שביקשה; ולבעלים
«ביקש/ה פריסה ל-4 תשלומים» בלי זכר למועד שהתבקש.
מצופה: מועד-התחלה שהתבקש ⇒ בטיוטה; מעבר לגבול ⇒ כרטיס/שאלה («בדוק ואשר» כמו שינוי-מועד) — לא ברירת מחדל בשקט.
✓ נבדק בלי ממצא: «can i do 4 payments starting on the 20th» ⇒ «החל מ-20.11»; פיצול שארית אגורות («3 תשלומים» על
1,000 / 1,000.01 ⇒ 333.34/333.35 + 333.33); «אוכל 350/500/700 לחודש» ⇒ תשלום ≤ ההצעה. ℹ️ «אוכל 1,300 לחודש»
(מעל החוב) ⇒ «נחזור אליכם אישית» (מסלול קושי — לא נרשם).
רכיב: app/conversation.py → `respond` (חישוב `start` לטיוטת `propose_plan`) / `extract_date` («החל מה-20»).
"""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx

DEFAULT = "החל מ-15.11"


def _reply(text):
    return respond(text, build_ctx({})).reply or ""


def test_control_default_start():
    assert DEFAULT in _reply("אפשר 4 תשלומים?")


def test_control_english_day_start():
    assert "החל מ-20.11" in _reply("can i do 4 payments starting on the 20th")


@pytest.mark.parametrize("text", ["אפשר 4 תשלומים החל מה-20", "אפשר 4 תשלומים החל מה-25",
                                  "אפשר 4 תשלומים החל מ-15.1", "can i do 4 payments but start in february",
                                  "אפשר 4 תשלומים, להתחיל רק בעוד חודשיים", "אפשר 4 תשלומים החל מה-1 לחודש הבא"])
def test_requested_start_not_silently_default(text):
    assert DEFAULT not in _reply(text)


def test_hebrew_day_of_month_within_limit_in_draft():
    """גבי backend (14.12): «החל מה-20» (12 יום) ⇒ בטיוטה."""
    assert "החל מ-20.11" in _reply("אפשר 4 תשלומים החל מה-20")


@pytest.mark.parametrize("text", ["אפשר 4 תשלומים החל מה-25", "can i do 4 payments but start in february",
                                  "אפשר 4 תשלומים, להתחיל רק בעוד חודשיים"])
def test_beyond_limit_goes_to_owner(text):
    r = respond(text, build_ctx({}))
    assert "plan_start_requested" in r.tags and "מאשר" not in (r.reply or "") and text[:10] in r.owner_summary
