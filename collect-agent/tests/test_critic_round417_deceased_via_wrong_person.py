"""מבקר סבב 417 · בסיס `b3dc45f2`.

אימות: PPPPPP 🟠 / QQQQQQ 🟡 (סבב 416) — עדיין פתוחים (4 xfail). PPPPPP מתרחב: «המספר לא שייך להזמנה» ⇒
wrong_person (xfail נוסף כאן).
✓ תקיפת 642/643: «זה הטלפון של אשתי, אני אשלם» ⇒ promise (לא wrong_person) ✓; «זה הטלפון של אשתי, תעבירו לי את
הקישור» ⇒ how_to_pay ✓; «זה הטלפון של הבן שלי, הוא בן 12» ⇒ minor ✓; «זה הטלפון של המשרד, תתקשרו לנייד» ⇒ callback ✓.
✓ דומיין חדש · מייל נכנס: `_email_webhook` מפרק «Dana <c1@…>» דרך `parse_address`; `strip_reply` חותך ציטוט
Gmail/Outlook/iPhone/Android בעברית ובאנגלית, «-----Original Message-----», «הודעה מקורית», קו-תחתונים —
«להסרה השיבו הסר» שבציטוט לא נקלט כהסרה (בקרה).

RRRRRR 🟠 · `app/conversation.py` → `RX[Intent.WRONG_PERSON]` (תוספות 642/643) מול זיהוי פטירה ב-`app/service.py`
(`_handle`, `(הוא|היא|…)… נפטר/ה`): «זה הטלפון של הסבתא, היא נפטרה» ⇒ wrong_person מנצח: `phone=NULL`,
`opted_out=1`, **בלי** `paused_reason='deceased'` (ר-6 — עזבון, בעלים בלבד), והטיוטה למשפחה האבלה: «סליחה על
ההטרדה! נעדכן את הפרטים…» במקום ניחומים. השוו: «היי, הוא נפטר» ⇒ `deceased` + «מצטערים לשמוע». הצעה: פטירה
קודמת ל-wrong_person (כמו קטין — «הוא בן 12» כבר מנצח).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import strip_reply
from app.conversation import detect


def _intents(t):
    return [i.value for i in detect(t)]


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


@pytest.mark.parametrize("text,intent", [("זה הטלפון של אשתי, אני אשלם", "promise"),
                                         ("זה הטלפון של אשתי, תעבירו לי את הקישור לתשלום", "how_to_pay"),
                                         ("זה הטלפון של הבן שלי, הוא בן 12", "minor"),
                                         ("זה הטלפון של המשרד, תתקשרו לנייד", "callback")])
def test_642_643_owner_phone_variants_control(text, intent):
    assert _intents(text) == [intent]


def test_plain_deceased_holds_control(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", "היי, הוא נפטר")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] == "deceased"


_QUOTED = {
    "gmail_he": "הסר\n\nבתאריך יום ה׳, 3 בדצמ׳ 2026 ב-10:00 מאת סטודיו מאיר <x@y.com>:\n> שלום דנה, השב הסר",
    "outlook_he": ("שילמתי אתמול\n\nמאת: סטודיו מאיר <x@y.com>\nנשלח: יום חמישי\nאל: דנה\nנושא: תזכורת\n\n"
                   "להסרה השיבו «הסר»."),
    "outlook_en": ("I paid yesterday\n\nFrom: Studio <x@y.com>\nSent: Thursday\nTo: Dana\nSubject: r\n\n"
                   "To stop, reply STOP."),
    "iphone_he": "שילמתי\n\nנשלח מה-iPhone שלי\n\n> ב-3 בדצמ׳ 2026, בשעה 10:00, סטודיו <x@y.com> כתב/ה:\n> השיבו הסר",
    "original": "שילמתי\n-----Original Message-----\nלהסרה השיבו הסר",
    "he_header": "שילמתי\n\n-------- הודעה מקורית --------\nמאת: סטודיו\nלהסרה השיבו הסר",
}


@pytest.mark.parametrize("key", list(_QUOTED))
def test_email_quote_stripped_control(key):
    got = _intents(strip_reply(_QUOTED[key]))
    assert got == (["opt_out"] if key == "gmail_he" else ["paid_claim"])


@pytest.mark.xfail(strict=True, reason="PPPPPP 🟠 (הרחבה) «המספר לא שייך להזמנה» ⇒ wrong_person")
def test_order_number_not_wrong_person():
    assert "wrong_person" not in _intents("המספר לא שייך להזמנה")


@pytest.mark.xfail(strict=True, reason="RRRRRR 🟠 «הטלפון של הסבתא, היא נפטרה» ⇒ בלי deceased")
def test_deceased_via_owner_phone_holds(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", "זה הטלפון של הסבתא, היא נפטרה")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] == "deceased"


@pytest.mark.xfail(strict=True, reason="RRRRRR 🟠 משפחה אבלה מקבלת «סליחה על ההטרדה»")
def test_deceased_via_owner_phone_no_bother_apology(svc, fake_gi):
    _trial(svc)
    svc.sync()
    svc.inbound("sms", "050-1234567", "זה הטלפון של הסבתא, היא נפטרה")
    bodies = " ".join(r["body"] or "" for r in svc.db.q("SELECT body FROM drafts"))
    assert "ההטרדה" not in bodies
