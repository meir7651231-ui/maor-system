"""מבקר סבב 428 · בסיס `ce24fe88`.

✓ אימות: HHHHHHH ✓ (מנהל 657 — `ProviderError.account`) · KKKKKKK ✓ (מנהל 658 — כרטיס `wrong_number_new_contact`).
EEEEEEE / FFFFFFF / GGGGGGG — עדיין פתוחים.
✓ תקיפת 657: דחייה של נמען בודד («user blocked», «unknown user», «invalid destination») ⇒ מעבר ל-InforU, ה-SMS יוצא,
אין כרטיס השבתה (נבדק בבדיקה זמנית).
תקיפת 658: הספק מחזיר את מספר הזר בפורמט אחר («0501234567», «+972-50-…») ⇒ נשמר בעמודה,
אבל השער חוסם (`opted_out` לפי גיבוב) גם אחרי «חידוש» — לא נשלח לזר (נבדק בבדיקה זמנית).
✓ דומיין · מייל נכנס HTML בלבד: «<div dir=rtl>הסר</div>», «<p>הסר&nbsp;אותי</p>» ⇒ opt_out; HTML מלא «אני במצוקה» ⇒
distress (בקרה).

LLLLLLL 🟠 [בעלים: מנוע AI] · `app/service.py` → `_email_subject_text` / `app/conversation.py` → `detect`: לקוחה ששילמה
בהעברה שולחת **אסמכתא** (קובץ מצורף, גוף ריק) עם נושא «אסמכתא העברה בנקאית» ⇒ `{"ignored": true}` — בלי כרטיס, בלי
השהיה, התזכורות ממשיכות; נושא «קבלה על התשלום» ⇒ `copy_request` — המערכת מציעה לשלוח לה **עותק חשבונית** במקום
להבין שזו הוכחת תשלום. הצעה: «אסמכתא/קבלה על התשלום/אישור העברה/צילום העברה» ⇒ paid_claim.

MMMMMMM 🟡 [בעלים: backend] · `app/main.py` → `EmailIn` (אין שדה קבצים מצורפים) + `app/service.py` → `_email_webhook`
(`if not addr or not body: ignored`): מייל מלקוחה **מוכרת** עם קובץ מצורף בלבד (בלי גוף ובלי נושא) ⇒ נבלע בשקט —
בעל העסק לא יודע שהלקוחה כתבה. הצעה: כתובת מוכרת + גוף ריק ⇒ כרטיס «התקבל מייל בלי טקסט (אולי קובץ מצורף) — בדקו
בתיבה», בלי השהיה אוטומטית.
"""
from __future__ import annotations

import pytest

from tests.test_critic_round125_email_subject import _post, api  # noqa: F401 — fixture
from tests.test_flow import first_cycle


def _cust(svc):
    return svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")


@pytest.mark.parametrize("text,intent", [("<div dir='rtl'>הסר</div>", "opt_out"), ("<p>הסר&nbsp;אותי</p>", "opt_out"),
                                         ("<html><body><div>אני במצוקה</div><br></body></html>", "distress")])
def test_html_only_body_control(api, svc, text, intent):  # noqa: F811
    first_cycle(api)
    assert _post(api, "", text=text).get("intent") == intent


@pytest.mark.parametrize("subject", ["אסמכתא העברה בנקאית", "קבלה על התשלום"])
@pytest.mark.xfail(strict=True, reason="LLLLLLL — אסמכתת תשלום בנושא (גוף ריק) לא מזוהה כ«שילמתי»")
def test_payment_proof_subject_is_paid_claim(api, svc, subject):  # noqa: F811
    first_cycle(api)
    r = _post(api, subject)
    assert r.get("intent") == "paid_claim", r
    assert (_cust(svc)["paused_reason"] or "").startswith("paid_claim")


@pytest.mark.xfail(strict=True, reason="MMMMMMM — מייל מלקוחה מוכרת בלי טקסט ובלי נושא נבלע בשקט")
def test_attachment_only_email_reaches_owner(api, svc):  # noqa: F811
    first_cycle(api)
    _post(api, "")
    assert svc.db.q("SELECT 1 FROM messages WHERE needs_owner=1")
