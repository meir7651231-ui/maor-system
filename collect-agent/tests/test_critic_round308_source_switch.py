"""מבקר סבב 308 (גבי חיבורים · גבי מנוע): החלפת מקור באמצע — חשבונית ירוקה (API) ⇒ CSV.

נבדק [מאומת]:
  ✓ אימות 307 (מנהל 490), בדפדפן 390px (מסע עסק חדש, יום 2, עד הסוף): «לבדוק בבנק/בסליקה ולסמן במערכת החשבוניות
    שלכם» (לא «חשבונית ירוקה»); «✓ אשר ושלח» על הטיוטה ⇒ «המענה אושר ונשלח (dry-run)»; «שולם» בחי (חימוש «לאשר:
    שולם?» ⇒ «✓ סומן כשולם — התזכורות… בוטלו») ⇒ החשבונית יורדת, «נגבה 850 ₪», «שיעור החזר 41%».
    docs/screens/critic-308-new-biz-collected-390.png. ℹ️ בכרטיס «טוען/ת ששילם/ה» עצמו אין «שולם» — צריך לעבור לחשבוניות.
  ✓ אחרי ההחלפה תזכורות מאושרות על חשבוניות API **לא** יוצאות (block_reason=refresh_failed) — אין שליחה שגויה.
  🟡 N · app/service.py → _merge_csv_twin («CSV: מספר שכבר מגיע מה-API ⇒ השורה מדולגת — ה-API הוא מקור האמת») +
    _switch_source: אחרי מעבר ל-CSV ה-API כבר לא מקור — אבל החשבוניות שבאו ממנו נשארות יתומות:
    (1) קובץ CSV עם אותו מספר ⇒ «✓ יובאו 0», בלי שגיאה ובלי הסבר; גם שורה «שולם» (יתרה 0) לא סוגרת אותן;
    (2) plan() ממשיך להכין עליהן תזכורות לאישור, ואחרי אישור הן תקועות «מאושרת, ממתינה: לא הצלחנו לוודא את הסכום מול
    מערכת החשבוניות. ננסה שוב אוטומטית» — לתמיד (אין API לנסות מולו). צפוי: במעבר — החשבוניות מהמקור הקודם עוברות
    לבעלות הקובץ (או מוצגות כ«מהמקור הקודם — העלו בקובץ / סמנו שולם»), והסיבה בתזכורת ניתנת לפעולה.
"""
from __future__ import annotations

import pytest

CSV_HDR = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n"


def _switched(svc):
    svc.sync()
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    assert svc.s.source_system == "csv"


def test_api_reminders_not_sent_after_switch_control(svc):
    _switched(svc)
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])
    assert svc.dispatch() == []


@pytest.mark.xfail(strict=True, reason="סבב 308 N: CSV עם מספר של חשבונית API ⇒ «יובאו 0» בלי הסבר")
def test_csv_row_of_former_api_invoice_is_not_silently_dropped(svc):
    _switched(svc)
    r = svc.import_csv((CSV_HDR + "1001,דנה כהן,050-1234567,1200,2026-10-01\n").encode())
    assert r["imported"] == 1 or r.get("errors") or r.get("skipped")


@pytest.mark.xfail(strict=True, reason="סבב 308 N: אחרי מעבר ל-CSV שורה «שולם» לא סוגרת חשבונית שבאה מה-API")
def test_csv_paid_row_closes_former_api_invoice(svc):
    _switched(svc)
    svc.import_csv((CSV_HDR + "1001,דנה כהן,050-1234567,0,2026-10-01\n").encode())
    assert svc.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "closed"


@pytest.mark.xfail(strict=True, reason="סבב 308 N: תזכורת על חשבונית API אחרי מעבר — «ננסה שוב אוטומטית» לתמיד")
def test_reminder_on_former_api_invoice_has_actionable_reason(svc):
    _switched(svc)
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])
    svc.dispatch()
    reasons = {r["block_reason"] for r in svc.db.q("SELECT block_reason FROM reminders")}
    assert "refresh_failed" not in reasons
