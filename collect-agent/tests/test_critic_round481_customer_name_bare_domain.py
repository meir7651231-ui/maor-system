"""מבקר סבב 481: תקיפת 733 (PPPPPPPPP) + שם הלקוח מול דומיין חשוף.

נבדק [מאומת]:
  ✓ 733 PPPPPPPPP: «noga.live» / «.club» / «.pro» / «pay.page» / «NOGA.LIVE» / «noga.live!» / «noga．live» (מלא-רוחב)
    ⇒ נחסמים בשם העסק. בלי חסימת-שווא: «ש.ג. שיפוצים», «A.B. Cohen», «Dr. Levi», «מ.א. חשמל», «סטודיו v2.0»,
    «Noga Inc.», «St. Mary Clinic», «Mr.Fix», «Café.Paris» ⇒ מתקבלים. («Yoga.Life» / «Cohen.Law» נחסמים — אלה
    באמת דומיינים לחיצים, לא חסימת-שווא.)
  ℹ️ 733: סיומות IDN הוצאו במכוון מ-app/tlds.py — «noga.рф», «noga.xn--p1ai», «noga.קום» עוברים בשם העסק.
  🟡 QQQQQQQQQ · app/security.py → clean_client_name (`_URLISH` — רשימת 11 סיומות סגורה):
    שם לקוח שהוא דומיין חשוף בסיומת שלא ברשימה — «pay-now.live», «noga.club», «pay.page» (מחשבונית ירוקה / CSV)
    ⇒ SMS «שלום pay-now.live,» לצד קישור התשלום; `compliance.violations` בודק רק http/www ⇒ לא חוסם. הטלפון הופך
    אותו לקישור לחיץ זר בתזכורת חוב. «noga.com» / «noga.co.il» / «www.noga.com» כבר מנוקים ✓ — אותו פער
    כמו PPPPPPPPP בשם העסק, רק בשם הלקוח (733 תיקן את `compliance.has_bare_domain`, לא את `_URLISH`).
    צפוי: כל סיומת IANA (app/tlds.py) מנוקה מהשם, כמו .com היום.
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _sms(svc, fake_gi, name):
    fake_gi.docs[:] = [gi_doc(1, client_id="c0", name=name, phone="050-1234500")]
    svc.sync()
    svc.plan()
    rid = svc.db.one("SELECT id FROM reminders ORDER BY id")["id"]
    pv = svc.preview(rid)
    return [m["body"] for m in pv["messages"] if m["channel"] == "sms"][0]


@pytest.mark.parametrize("name", ["www.noga.com", "noga.com", "noga.co.il"])
def test_listed_domain_customer_name_dropped(svc, fake_gi, name):
    sms = _sms(svc, fake_gi, name)
    assert "noga" not in sms and ": שלום, " in sms


@pytest.mark.xfail(strict=True, reason="מבקר 481 QQQQQQQQQ — דומיין חשוף בשם הלקוח מגיע ל-SMS")
@pytest.mark.parametrize("name", ["pay-now.live", "noga.club", "pay.page"])
def test_bare_domain_customer_name_not_sent(svc, fake_gi, name):
    sms = _sms(svc, fake_gi, name)
    assert name not in sms
