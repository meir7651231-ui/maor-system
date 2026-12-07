"""מנהל 676 («הבא» 2 של 675 · מבקר על 8de2d50a): גבולות פסוקית שחסרו ל«אני במצוקה» בהודעה מעורבת.
הכלל של 8de2d50a/673 זיהה תחילת/סוף פסוקית רק ליד `, . ; ! ?` ושורה חדשה ⇒ «אני במצוקה: אשלם בשבוע הבא» /
«אשלם מחר 😢 אני במצוקה» / «אשלם בשבוע הבא אבל אני במצוקה» / «אשלם מחר (אני במצוקה)» ⇒ promise בלבד — בלי השהיה,
בלי כרטיס דחוף, והתזכורות ממשיכות למי שכתב/ה שהוא/היא במצוקה (ר-6). עכשיו גם: נקודתיים · סוגריים · אימוג׳י ·
מקף מוקף רווח · מילת ניגוד מרשימה סגורה (אבל/אך/אולם · «ואני» · אחרי פיסוק גם כי/אז/פשוט/רק ש).
צר בכוונה: «כי/ש/אם» באמצע משפט אינם תחילת פסוקית; «?» אינו סוף פסוקית; «מצוקה כלכלית» נשאר cant_pay."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _iv(t):
    return [i.value for i in detect(t)]


MIXED_PROMISE = [
    "אני במצוקה: אשלם בשבוע הבא", "אני במצוקה 😢 אשלם מחר", "אשלם מחר 😢 אני במצוקה",
    "אשלם מחר 🙏 אני ממש במצוקה", "אני במצוקה אבל אשלם בשבוע הבא", "אשלם בשבוע הבא אבל אני במצוקה",
    "אשלם מחר, אבל אני במצוקה", "אשלם מחר - אני במצוקה", "אשלם מחר (אני במצוקה)",
    "אני במצוקה אז אשלם רק בשבוע הבא", "אשלם מחר, רק שאני במצוקה", "אני במצוקה אך אשלם מחר",
    "אשלם אולם אני במצוקה", "אשלם מחר ואני במצוקה", "אשלם מחר. ואני במצוקה",
    "אנחנו במצוקה קשה אבל נשלם בשבוע הבא", "אשלם ביום ראשון - אני נמצאת במצוקה",
    "אני במצוקה (נפשית) ואשלם מחר",
]


@pytest.mark.parametrize("text", MIXED_PROMISE)
def test_distress_primary_promise_secondary(text):
    got = _iv(text)
    assert got[0] == "distress", got          # מצוקה ראשית ⇒ השהיה + דחוף
    assert "promise" in got, got              # ההבטחה לא נמחקת — בעל העסק מחליט


@pytest.mark.parametrize("text,other", [
    ("איך משלמים: אני במצוקה", "how_to_pay"),
    ("שילמתי כבר אבל אני במצוקה", "paid_claim"),
    ("אני במצוקה אבל שילמתי", "paid_claim"),
    ("זו טעות אבל אני במצוקה", "dispute"),
    ("אמא שלי חולה ואני במצוקה", "cant_pay"),
])
def test_distress_next_to_other_intents(text, other):
    got = _iv(text)
    assert "distress" in got and other in got, got


@pytest.mark.parametrize("text", ["רוצה לשלם אבל אני במצוקה", "אבל אני במצוקה", "הסר אבל אני במצוקה"])
def test_distress_instead_of_unknown(text):
    assert "distress" in _iv(text)


@pytest.mark.parametrize("text", [
    "אבל אני לא במצוקה", "אני לא במצוקה אבל קשה לי", "אשלם מחר ואני לא במצוקה",     # שלילה
    "מי אמר אני במצוקה אבל", "אני במצוקה? אבל ממש לא",                                # לא הצהרה / המצוקה כשאלה
    "אתם חושבים שאני משקרת ואני במצוקה?", "אבל למה אני במצוקה לדעתכם",
    "אמרו לי שאני במצוקה אבל אשלם", "אין מצב שאני במצוקה אבל אשלם",                   # «ש» אינו תחילת פסוקית
    "הוא שאל אם אני במצוקה אבל לא", "אם אני במצוקה אפשר לדחות?", "לא אמרתי שאני במצוקה אבל קשה",
    "לא אני במצוקה, אבל אחי",
    # «אשלם מחר כי אני במצוקה» — הוכרע (גבי מנוע 7.12): «כי» באמצע משפט פותח פסוקית ⇒ מצוקה.
    # עבר ל-test_engine_676_677_distress_clause_more.py (בקרה חדשה שם: «לא כי אני במצוקה»).
    "אני במצוקה כלכלית אבל אשלם", "אשלם מחר 😂 אני במצוקה כלכלית", "אשלם מחר: אני במצוקה כלכלית",   # ⇒ cant_pay
    "אני במצוקה כי אין לי כסף", "אני במצוקה ולא יכולה לשלם",                           # נשארים cant_pay
])
def test_no_false_distress(text):
    assert "distress" not in _iv(text)


@pytest.mark.parametrize("text", [
    "אני במצוקה, אשלם בשבוע הבא", "אני במצוקה. אשלם בשבוע הבא", "אשלם מחר, אני במצוקה",
    "מה הסכום? אני במצוקה", "אני במצוקה... אשלם מחר", "אני במצוקה - אשלם מחר", "אני במצוקה 😢", "שלום: אני במצוקה",
])
def test_previous_separators_unchanged(text):
    assert _iv(text)[0] == "distress"


@pytest.mark.parametrize("text", ["אני במצוקה: אשלם בשבוע הבא", "אשלם מחר 😢 אני במצוקה",
                                  "אשלם בשבוע הבא אבל אני במצוקה"])
def test_inbound_pauses_and_escalates(svc, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", text)
    assert res["intent"] == "distress" and res["escalation"] == "urgent"
    c = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert (c["paused_reason"] or "").startswith("distress")
