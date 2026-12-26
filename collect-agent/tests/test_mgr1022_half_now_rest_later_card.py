"""מנהל 1022 (מבקר 836 · ZZZZZZZZZZZZZZZZZZZZZZ 🟡): «חצי עכשיו והשאר מאוחר» ⇒ כרטיס לבעל העסק, לא טיוטה בלי ה«עכשיו».

היה: PLAN_REQUEST עם טיוטה «600 ₪ ב-15.11, 600 ₪ ב-15.12» (או 3×400 באנגלית) ו«מאשר» ללקוח/ה — התשלום הראשון נדחה
בשבוע בלי שביקשו. עכשיו: PLAN_REQUEST בלי לוח, AWAITING_OWNER, כרטיס 🗓 עם «חצי (600 ₪) היום (8.11)». אין במערכת הסדר
שמתחיל היום, ולכן לא ממציאים לוח.
"""
import pytest

from app.conversation import HALF_NOW_LATER_TAG_1022, Intent, State, Stop, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


CARD = [
    "אשלם חצי עכשיו וחצי בחודש הבא",
    "אשלם חצי עכשיו וחצי אחרי המשכורת",
    "אשלם חצי עכשיו והשאר בעוד חודשיים",
    "חצי עכשיו וחצי אחר כך",
    "אשלם חצי היום ואת השאר בסוף החודש הבא",
    "I'll pay half now and the rest next month",
    "I'll pay half now and half next month",
    "half now and the other half later",
    "We can pay half today and the rest in two months",
]


@pytest.mark.parametrize("text", CARD)
def test_half_now_rest_later_is_owner_card(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and d.next_state == State.AWAITING_OWNER, (d.intent, d.owner_summary)
    assert d.plan == () and d.promise_date is None and d.stop is Stop.PAUSE
    assert {HALF_NOW_LATER_TAG_1022, "plan_start_requested"} <= set(d.tags)
    assert "חצי (600 ₪) היום (8.11)" in d.owner_summary and "לא נשלחה הצעה" in d.owner_summary
    assert text[:20] in d.owner_summary and "טיוטת הצעה" not in d.owner_summary
    assert "קיבלנו את הבקשה לפריסה" in d.reply and "מאשר" not in d.reply and "15.11" not in d.reply
    assert "לאשר את טיוטת ההצעה לפני שליחה" not in d.owner_actions
    assert any("לקבוע מועדים" in a for a in d.owner_actions)


def test_odd_total_half_without_amount():
    d = _d("אשלם חצי עכשיו וחצי בחודש הבא", total=120001)
    if HALF_NOW_LATER_TAG_1022 in d.tags:
        assert "חצי היום (8.11)" in d.owner_summary


UNCHANGED = [
    # «אפשר חצי עכשיו וחצי בחודש הבא?» הוצא: שארית 1022 (ד), גבי מנוע 26.12 — שאלה ⇒ אותו כרטיס 🗓 (אינו מאשר דבר);
    # שאלה עם מועד קרוב («…וחצי ביום שישי?») נשארת PLAN_REQUEST (הכרעת מוצר 1020 ג).
    # (נבדק ב-test_engine_843_s19_leftovers)
    ("אשלם חצי עכשיו וחצי אולי ביום שישי", Intent.PLAN_REQUEST),      # היסוס
    ("אני רוצה לפרוס לשני תשלומים", Intent.PLAN_REQUEST),             # בקשת פריסה רגילה
    ("אשלם חצי בחודש הבא וחצי אחר כך", None),                        # בלי «עכשיו»
    ("אשלם חצי עכשיו וחצי בחודש הבא, אבל החשבונית שגויה", None),       # המשך אחרי המסגרת
]


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_outside_frame_untouched(text, intent):
    d = _d(text)
    assert HALF_NOW_LATER_TAG_1022 not in d.tags
    if intent is not None:
        assert d.intent is intent and d.next_state == State.AWAITING_PLAN_REPLY and d.plan


def test_1020_promise_path_untouched():
    d = _d("אשלם חצי עכשיו וחצי ביום שישי")
    assert d.intent is Intent.PROMISE and "rest_promised" in d.tags and HALF_NOW_LATER_TAG_1022 not in d.tags


@pytest.mark.parametrize("text", ["אשלם 300 עכשיו ו-900 בחודש הבא", "נשלם חצי מיד וחצי בעוד חודש."])
def test_already_promise_today_stays_promise(text):
    # כבר נקרא כהבטחה להיום (8.11) עם יתרה «התבקשה עד…» — ה«עכשיו» לא אבד, לא נוגעים
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-08" and HALF_NOW_LATER_TAG_1022 not in d.tags
