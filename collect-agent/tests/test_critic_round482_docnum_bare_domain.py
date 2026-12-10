"""מבקר סבב 482: תקיפת 734 (QQQQQQQQQ) + מספר המסמך מול דומיין חשוף.

נבדק [מאומת]:
  ✓ 734 QQQQQQQQQ: שם לקוח «noga.live» / «NOGA.LIVE» / «noga.live.» / «Noga.Shop» / «Moshe.Studio» ⇒ מנוקה («שלום,»).
    בלי חסימת-שווא: «ש.ג. שיפוצים», «A.B. Cohen», «Dr. Levi», «מ.א. חשמל», «J.Lo», «R.D. Levi», «Mrs.Cohen»,
    «St.Mary», «Dana.Levi», «Yossi.Cohen» ⇒ נשמרים. מפתח הלקוח לא נגזר מהשם (מזהה ⇒ מייל ⇒ טלפון ⇒ מסמך) ⇒ שני
    לקוחות «noga.club» / «noga.live» שהשם שלהם מנוקה לריק לא מתמזגים. שם ישן שנשמר ב-DB לפני 734 מנוקה שוב
    ב-`templates.fields` לפני ההודעה ✓.
  ℹ️ «noga.рф», «noga．live» (מלא-רוחב), «noga .live» עוברים בשם הלקוח — כמו ה-ℹ️ של 733 בשם העסק.
  🟡 RRRRRRRRR · app/security.py → clean_doc_number / customer_doc_number (`_URLISH` בלבד, בלי סיומות IANA):
    מספר מסמך מחשבונית ירוקה / CSV שהוא דומיין חשוף בסיומת שלא ברשימה — «pay.page», «inv-7.club», «INV.live» ⇒
    SMS «חשבונית pay.page ע"ס…» לצד קישור התשלום ⇒ קישור לחיץ זר בתזכורת חוב. «noga.com» / «www.x.co» כבר
    מנוקים ✓, ו-«pay-now.live» מוסתר (`_docnum_flagged`) — רק סיומות שמחוץ ל-11 ובלי מקף-תפיסה עוברות.
    אותו פער של PPPPPPPPP (733, שם העסק) ו-QQQQQQQQQ (734, שם הלקוח) — במשטח השלישי. צפוי: `customer_doc_number`
    מחזיר "" לכל דומיין בסיומת IANA (המפתח ב-DB `clean_doc_number` ביט-זהה).
"""
from __future__ import annotations

import pytest

from app.security import customer_doc_number
from tests.conftest import gi_doc


def _sms(svc, fake_gi, number):
    d = gi_doc(1, client_id="c0", name="דנה כהן", phone="050-1234500")
    d["number"] = number
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()
    rid = svc.db.one("SELECT id FROM reminders ORDER BY id")["id"]
    return [m["body"] for m in svc.preview(rid)["messages"] if m["channel"] == "sms"][0]


@pytest.mark.parametrize("num", ["noga.com", "www.x.co"])
def test_listed_domain_docnum_hidden(svc, fake_gi, num):
    sms = _sms(svc, fake_gi, num)
    assert "noga" not in sms and "x.co" not in sms


@pytest.mark.xfail(strict=True, reason="מבקר 482 RRRRRRRRR — מספר מסמך שהוא דומיין IANA מגיע ל-SMS")
@pytest.mark.parametrize("num", ["pay.page", "inv-7.club", "INV.live"])
def test_iana_domain_docnum_hidden(svc, fake_gi, num):
    assert customer_doc_number(num) == ""
    assert num not in _sms(svc, fake_gi, num)
