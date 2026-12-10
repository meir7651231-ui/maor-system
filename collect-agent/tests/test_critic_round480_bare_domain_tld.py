"""מבקר סבב 480: תקיפת 731 (OOOOOOOOO) + שם העסק מול רשימת סיומות-הדומיין של BARE_DOMAIN.

נבדק [מאומת]:
  ✓ 731 OOOOOOOOO: `\\`, `%5c` בתוך ה-host, tab/שורה חדשה, רווח, «。» מלא-רוחב, IDN לא-ASCII, פורט שגוי,
    `https:/\\evil.com`, `https:\\\\evil.com`, `@` אחרי `\\` ⇒ נדחים (`domain_allowed`).
    תת-דומיין punycode של greeninvoice עצמו מותר (תקין). אותו שער חל על doc_link של חשבונית ירוקה
    (`resolve`) ועל השמירה בהגדרות; `pay_destination` בדף /p נגזר מקישור שכבר עבר את השער.
  🟡 PPPPPPPPP · app/compliance.py → BARE_DOMAIN (דרך business_name_evasions ⇒ settings_api._name):
    רשימת הסיומות סגורה וחלקית — «פיצה noga.live», «noga.club», «noga.pro», «pay.page», «noga.vip», «noga.tech»,
    «noga.space», «noga.ws» ⇒ מתקבלים כשם העסק. השם פותח כל SMS, ו-Android/iOS מזהים כל TLD של IANA כקישור
    לחיץ ⇒ קישור זר בתזכורת חוב, לצד קישור התשלום (בדיוק JJJ של סבב 347, רק בסיומת שלא ברשימה).
    («noga.com», «noga.co.il», «paynow.top» ⇒ נדחים ✓.)
"""
from __future__ import annotations

import pytest

from app import compliance
from app.settings_api import SettingsIn


@pytest.mark.parametrize("name", ["פיצה noga.com", "סטודיו noga.co.il", "סטודיו www.x.co"])
def test_listed_tld_still_blocked(name):
    with pytest.raises(ValueError):
        SettingsIn(business_name=name)


@pytest.mark.xfail(strict=True, reason="מבקר 480 PPPPPPPPP — סיומת שלא ברשימת BARE_DOMAIN עוברת")
@pytest.mark.parametrize("name", ["פיצה noga.live", "פיצה noga.club", "פיצה noga.pro", "פיצה pay.page",
                                  "פיצה noga.vip", "פיצה noga.tech", "פיצה noga.space", "פיצה noga.ws"])
def test_unlisted_tld_blocked(name):
    assert "foreign_link" in compliance.business_name_evasions(name)
    with pytest.raises(ValueError):
        SettingsIn(business_name=name)
