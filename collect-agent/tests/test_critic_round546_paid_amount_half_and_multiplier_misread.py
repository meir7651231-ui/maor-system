"""מבקר סבב 546 (🔴, גבי מנוע): סכום ששולם נקרא שגוי בביטחון — «אלף וחצי» ⇒ 1,000; מכפילים נבלעים.

[מאומת] `app/conversation.py` → `extract_paid_amount` / `_k_scaled` (וזנב «וחצי» של 530) דרך `respond` (paid_agorot):
«שילמתי אלף וחצי» ⇒ 1,000 ₪ (הזנב «וחצי» מטופל רק אחרי ספרה + «אלף» — «3 אלף וחצי» ⇒ 3,500 — לא אחרי המילה «אלף»);
«paid 3 x 500» ⇒ 3 ₪ · «שילמתי 2 פעמים 300» ⇒ 2 ₪ (המספר הראשון נלקח; «x»/«פעמים» לא מדלגים) ·
«שילמתי 500 פעמיים» / «paid 500 twice» ⇒ 500 ₪ (המכפיל נבלע) · «שילמתי 500 אתמול ו-300 היום» ⇒ 500 ₪ (המחובר
השני אחרי מילת-זמן נבלע; «שילמתי 1,500 ועוד 1,500» ⇒ 3,000 תקין).
ההשלכה ב-respond (חוב 1,200 ₪): «שילמתי אלף וחצי» ⇒ ללקוחה «רשמנו שהעברתם חלק מהסכום (1,000 ₪)… נחזור אליכם
לגבי היתרה» ולבעלים «טוען/ת ששילם/ה חלק (1,000 ₪) מתוך 1,200 ₪» — מי ששילמה הכול (ויותר) מקבלת הודעת יתרה,
ו-«paid 3 x 500» ⇒ «(3 ₪)». «שילמתי 1,500» ⇒ «שילם/ה 1,200 ₪» + השהיה (תקין).
מצופה: «אלף וחצי» ⇒ 1,500; מכפיל («x N», «פעמיים», «twice», «N פעמים M») ⇒ מכפלה או «אין סכום» (None) — לא המספר
הראשון/השני לבדו; מחובר אחרי מילת-זמן ⇒ סכום או None.
✓ נבדק בלי ממצא: «שילמתי 2 אלף», «1.5 אלף», «1,5 אלף», «2.5 אלף», «שני אלף», «שלושת אלפים», «אלף ומאתיים»,
«אלף שלוש מאות וחמישים», «fifteen hundred», «one thousand five hundred», «1.2k» ⇒ תקינים. ℹ️ «paid 1,500 minus 200 fee»
⇒ 1,500; «שילמתי חצי» / «paid one and a half thousand» / «שילמתי ב-15 לחודש 400» ⇒ None — לא נרשם.
רכיב: app/conversation.py → `extract_paid_amount` / `_k_scaled` / `_paid_addends`.
"""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _r(text):
    return respond(text, build_ctx({}))


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי אלף וחמש מאות", 150000), ("שילמתי 3 אלף וחצי", 350000), ("שילמתי 1,500 ועוד 1,500", 300000),
    ("paid 500", 50000),
])
def test_control_amounts(text, agorot):
    assert _r(text).paid_agorot == agorot


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי אלף וחצי", 150000), ("paid 3 x 500", 150000), ("שילמתי 2 פעמים 300", 60000),
    ("שילמתי 500 פעמיים", 100000), ("paid 500 twice", 100000), ("שילמתי 500 אתמול ו-300 היום", 80000),
])
def test_paid_amount_not_misread(text, agorot):
    got = _r(text).paid_agorot
    assert got in (agorot, None), (text, got)


def test_control_full_payment_reply():
    r = _r("שילמתי 1,500")
    assert "חלק מהסכום" not in r.reply


def test_thousand_and_half_not_partial_reply():
    r = _r("שילמתי אלף וחצי")
    assert "(1,000 ₪)" not in r.reply and "(1,000 ₪)" not in r.owner_summary, r.reply


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי אלף וחצי", 150000), ("paid 3 x 500", 150000), ("שילמתי 2 פעמים 300", 60000),
    ("שילמתי 500 פעמיים", 100000), ("paid 500 twice", 100000), ("שילמתי 500 אתמול ו-300 היום", 80000),
    ("שילמתי 2000 וחצי", 250000),
])
def test_paid_amount_exact(text, agorot):
    """גבי backend (14.12): הערך המדויק (לא רק «לא שגוי»)."""
    assert _r(text).paid_agorot == agorot


# מנהל 958: «שילמתי 2 תשלומים של 300» הוצא מהבקרה — מבקר 778 + QA40 (23.12) קבעו שזו מכפלה (600), לא «אין סכום»
# (שהוצג לבעל העסק כתשלום מלא). הנעילה החדשה: tests/test_mgr958_n_payments_of_x.py. הבקרה נשארת לספירה בלי סכום.
@pytest.mark.parametrize(("text", "agorot"), [("שילמתי 2 תשלומים", None), ("paid 300", 30000)])
def test_control_no_false_multiplier(text, agorot):
    got = _r(text).paid_agorot
    assert got != 60000 or agorot == 60000
