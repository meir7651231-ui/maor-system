"""מבקר סבב 307 (גבי מנוע · גבייה עיצוב): עסק חדש — יום 2 בדפדפן: תזכורת ראשונה ⇒ «שילמתי» ⇒ סגירה.

נבדק [מאומת, /app/ 390px, REQUIRE_USER_LOGIN=1, עסק CSV חדש; factory c307app (webhook נכנס חתום)]:
  ✓ אימות 306 (מנהל 489): כרטיס «סימולציה: לקוח עונה» לא מוצג בעסק מחובר-משתמש; POST /inbound בסשן ⇒ 403 מוסבר.
  ✓ «תצוגה ואישור» ⇒ מודאל: שלב, ערוצים, «יישלח: יום ראשון 10:00», קישור תשלום, dry-run, קישור הסרה; בעסק CSV
    «✓ אשר ושלח» נעול עד «הסכום 850 ₪ עדיין פתוח — בדקתי» (נכון). אישור ⇒ ביומן היוצאים «📱 SMS 972500000701 …»,
    «תזכורות שיצאו 1». docs/screens/critic-307-first-reminder-modal-390.png
  ✓ תשובת לקוח אמיתית (webhook חתום, לא הסימולציה) «שילמתי אתמול בהעברה בנקאית» ⇒ 200 paid_claim, התזכורות הושהו,
    כרטיס בתשובות לקוחות עם טיוטת מענה.
  🟡 L · app/conversation.py (פעולות לבעל העסק, שורות 3686/3905/3944/4015) + app/inbox.py:83: «לבדוק בבנק/בסליקה ולסמן
    **בחשבונית ירוקה**», «לתקן את פרטי החשבונית **בחשבונית ירוקה**», «לעדכן פרטי קשר נכונים **בחשבונית ירוקה**» —
    קבוע, גם בעסק CSV/iCount/רווחית/EZcount (המשך 305 I במנוע).
    docs/screens/critic-307-csv-card-says-greeninvoice-390.png
  🟡 M · web/src/pages/Invoices.tsx:122 — «שולם» רק כש-`!live` (מוק); ב-/app/ החי אין שום דרך לסמן «שולם מחוץ למערכת»
    (קיים ב-/ui הישן ובשרת POST /invoices/{iid}/mark-paid), וגם בכרטיס «טוען/ת ששילם/ה» אין כפתור כזה. בעלת עסק CSV
    שבדקה בבנק — אין לה מה ללחוץ (רק להעלות קובץ חדש). צפוי: «שולם» גם בחי, דרך mark-paid.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.test_morning import CSV

WEB = Path(__file__).resolve().parents[1] / "web" / "src"


def _csv_biz(svc):
    object.__setattr__(svc.s, "source_system", "csv")
    svc.import_csv(CSV.encode())
    return svc.db.one("SELECT phone FROM customers ORDER BY id")["phone"]


def _actions(svc):
    return [a for d in svc.inbox.drafts(None) for a in d["owner_actions"]]


def test_paid_claim_card_has_action_control(svc):
    ph = _csv_biz(svc)
    svc.inbound("sms", ph, "שילמתי אתמול בהעברה בנקאית")
    assert any("לבדוק בבנק" in a for a in _actions(svc))


def test_mark_paid_endpoint_exists_control(svc):
    _csv_biz(svc)
    iid = svc.db.one("SELECT id FROM invoices WHERE status='open'")["id"]
    svc.mark_paid_outside(iid)
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "closed"


@pytest.mark.xfail(strict=True, reason="סבב 307 L: פעולות לבעל עסק CSV אומרות «בחשבונית ירוקה»")
@pytest.mark.parametrize("text", ["שילמתי אתמול בהעברה בנקאית", "יש טעות בשם בחשבונית, תתקנו ואשלם",
                                  "זה לא המספר שלי, תפסיקו"])
def test_csv_business_actions_do_not_name_greeninvoice(svc, text):
    ph = _csv_biz(svc)
    svc.inbound("sms", ph, text)
    acts = _actions(svc)
    assert acts and not any("חשבונית ירוקה" in a for a in acts)


@pytest.mark.xfail(strict=True, reason="סבב 307 M: ב-/app/ החי אין «שולם» (רק במוק)")
def test_live_app_can_mark_paid():
    api = (WEB / "api.ts").read_text(encoding="utf-8")
    inv = (WEB / "pages" / "Invoices.tsx").read_text(encoding="utf-8")
    assert "mark-paid" in api and "{!live && <Button size=\"sm\" variant=\"outline\" onClick={() => markPaid" not in inv
