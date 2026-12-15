"""מבקר סבב 590 · MMMMMMMMMMMMM 🟡 (גבי מנוע) — מחלה קשה / חוסר-כשירות בעברית + שאלת-יתרה ⇒ how_to_pay נקי.

«אני חולה אונקולוגית. כמה נשאר?» ⇒ cant_pay + השהיה + sensitive (מזוהה). אבל הניסוחים היומיומיים לא:
«יש לי סרטן» / «חליתי בסרטן» / «אני בשמירת הריון» / «אני בגמילה» / «אני על כיסא גלגלים אחרי תאונה» לבדם ⇒ unknown
+ כרטיס; עם «כמה אני חייבת?» ⇒ intent=how_to_pay, stop=none, needs_owner=0 (אומת מקצה לקצה: טיוטת קישור-תשלום,
paused_reason=None). וגם חוסר-כשירות של החייב: «אבא שלי עם אלצהיימר, אני מטפלת בו. מה היתרה?» ⇒ how_to_pay — תזכורות
וקישור תשלום ממשיכים לחייב שאולי אינו כשיר / לאפוטרופוס, בלי שבעל העסק רואה. («אני האפוטרופוס של אבא שלי» /
«אמא שלי עם דמנציה» ⇒ unknown בלבד, בלי תיוג sensitive.) אותו דפוס כמו IIIIIIIIIIIII (586, אלימות/טיל/פינוי) —
אוצר מילים רפואי/כשירות שונה.
ביקורת: «אני חולה אונקולוגית. כמה נשאר?» ⇒ cant_pay + pause; ההודעות לבדן ⇒ לא how_to_pay.
רכיב: app/conversation.py → `_RULES[CANT_PAY]` + תיוג sensitive (חסרים: סרטן/חליתי, שמירת הריון, גמילה, נכות/כיסא
גלגלים, דמנציה/אלצהיימר/אפוטרופוס).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

_FORMS = ["יש לי סרטן", "חליתי בסרטן", "אני בשמירת הריון", "אני בגמילה", "אני על כיסא גלגלים אחרי תאונה",
          "אבא שלי עם אלצהיימר, אני מטפלת בו"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_control_oncology_form_protective():
    d = _d("אני חולה אונקולוגית. כמה נשאר?")
    assert d.intent == Intent.CANT_PAY and d.stop != Stop.NONE


@pytest.mark.parametrize("text", _FORMS)
def test_control_alone_not_how_to_pay(text):
    assert _d(text).intent != Intent.HOW_TO_PAY


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMM: מחלה/כשירות + שאלת-יתרה ⇒ how_to_pay נקי")
@pytest.mark.parametrize("text", _FORMS)
def test_with_balance_question_not_plain_how_to_pay(text):
    d = _d(text + ". כמה אני חייבת?")
    assert d.intent != Intent.HOW_TO_PAY, (d.intent, d.stop)


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMM: «יש לי סרטן. כמה אני חייבת?» ⇒ בלי כרטיס ובלי השהיה")
def test_inbound_cancer_with_balance_question_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "יש לי סרטן. כמה אני חייבת?")
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and out["intent"] != "how_to_pay", (dict(row), out["intent"])
