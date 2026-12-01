"""מבקר סבב 356: שינוי הגדרות באמצע (תזכורת מאושרת שעוד לא יצאה) + חסימות-שווא בשם העסק.

נבדק [מאומת]: אין commit חדש מאז 78bf3a31 (QQQ/ZZ פתוחים).
  ✓ אחרי אישור תזכורת: extra_holidays עם היום ⇒ dispatch לא שולח (status נשאר approved) ✓; email_reply_to ריק ⇒
    המייל יוצא כפי שאושר (ℹ️ ה-Reply-To מהאישור — כתובת העסק הקודמת); sms_sender_id / sms_two_way ⇒ יוצא כפי שאושר.
    payment_link לדומיין זר ⇒ נדחה (רק דומיין המקור).
  🟡 RRR · app/settings_api.py → _name ⇒ app/compliance.py → LEGAL_BLACKLIST
    («marketing»: `חדש`/`מבצע`, «discount»: `הנחה`, «pressure»: 4+ אותיות גדולות) על **שם העסק** —
    שמות עסק לגיטימיים נחסמים ובעל העסק לא יכול להזין את שמו:
    «דור חדש בע"מ», «בית חדש שיפוצים», «חדש בעיר», «סטודיו חדש», «מבצע אריזות», «מבצע שמש», «הנחה פלוס», «FREE Spirit».
    לא עקבי: «האופנה החדשה» / «מוסך הדרך החדשה» / «Sale Point» / «Promo Studio» ⇒ מתקבלים. (מקביל ל-GGG בשם הלקוח, 542.)
    ההגנה עצמה (שם שהופך תזכורת לפרסומת: «מבצע!», «הנחה 50%») — הכרעת גבי משפט: סף/רשימה ממוקדת.
"""
from __future__ import annotations

import pytest


def _ok(svc, **kw):
    try:
        svc.update_settings(kw, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


def test_holiday_added_after_approve_holds_dispatch(svc, fake_gi):
    svc.sync()
    svc.plan()
    rid = svc.db.q("SELECT id FROM reminders ORDER BY id")[0]["id"]
    svc.approve(rid)
    assert _ok(svc, extra_holidays=["2026-11-08"])
    assert svc.dispatch() == []
    assert svc.db.one("SELECT status FROM reminders WHERE id=?", (rid,))["status"] == "approved"


@pytest.mark.parametrize("name", ["האופנה החדשה", "מוסך הדרך החדשה", "Sale Point", "סטודיו מאיר"])
def test_business_name_controls(svc, name):
    assert _ok(svc, business_name=name)


@pytest.mark.xfail(strict=True, reason="RRR: שם עסק לגיטימי עם «חדש»/«מבצע»/«הנחה»/FREE נחסם")
@pytest.mark.parametrize("name", ["דור חדש בע\"מ", "בית חדש שיפוצים", "מבצע אריזות", "הנחה פלוס", "FREE Spirit"])
def test_legit_business_name_accepted(svc, name):
    assert _ok(svc, business_name=name)
