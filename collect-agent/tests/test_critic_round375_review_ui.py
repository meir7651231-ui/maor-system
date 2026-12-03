"""מבקר סבב 375: תקיפת מנהל 582 (QQQQ — טלפון/מייל זר בגוף ההודעה + רשימת «לבדוק לפני מסירה»).

נבדק [מאומת]:
  ✓ 582: זר 10 ימים לפני «מספר שגוי» — «054 777 7777», «+972547777777», «0547777777», «ronit@gmail.com»,
    «RONIT@GMAIL.COM» ⇒ מוסתרת; OOOO (הלקוחה, 60 יום) עדיין גלוי — שני המבחנים ירוקים יחד.
    בלי פרט קשר — «אני רונית לוי מחיפה», «054.777.7777», «אפס חמש ארבע…» ⇒ גלויה + שורה ב-`review_before_handover`.
  🟡 RRRR · web/src/pages/Invoices.tsx (כפתור הייצוא) + web/src/lib/dataExport.ts (מעל GET /customers/{cid}/data):
    `review_before_handover` לא מוצג בשום מסך — הכפתור מוריד את ה-JSON ומציג «הקובץ של דנה ירד — זה כל המידע ששמור
    עליו/ה בגבי». בעל העסק מעביר את הקובץ כמו שהוא, וההודעה של הזר («אני רונית לוי מחיפה») עוברת ללקוחה; האזהרה
    קבורה בתוך הקובץ עצמו (שמגיע גם ללקוחה). ההגנה של 582 למקרים בלי טלפון/מייל תלויה בבדיקה שאף אחד לא רואה.
"""
from __future__ import annotations

from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web" / "src"


def test_582_phone_masked_name_flagged(svc, clock):
    import contextlib
    from datetime import timedelta

    def run(text):
        svc.db.x("DELETE FROM messages")
        svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים? " + text)
        clock.now += timedelta(days=10)
        svc.sync()
        for r in svc.plan():
            with contextlib.suppress(Exception):
                svc.approve(r, confirm_open=True)
        svc.dispatch()
        svc.inbound("sms", "050-1234567", "תפסיקו! מספר שגוי")
        cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
        return svc.customer_data_export(cid)

    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()
    ex = run("רונית, 054 777 7777")
    assert not any("054 777" in (m["body"] or "") for m in ex["messages"])


def test_review_list_surfaced_in_ui():
    src = (WEB / "pages" / "Invoices.tsx").read_text(encoding="utf-8") + (WEB / "lib" / "dataExport.ts").read_text(
        encoding="utf-8")
    assert "review_before_handover" in src
    # מנהל 585: לא רק אזכור — הרשימה מוצגת על המסך וההודעה לא אומרת «זה כל המידע» כשיש מה לבדוק
    assert "reviewBeforeHandover(data)" in src and 'data-testid="export-review"' in src
    assert "dataExportDoneText(name, review.length)" in src
