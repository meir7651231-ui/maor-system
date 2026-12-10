"""מבקר 489 · YYYYYYYYY: אותה חשבונית ב-CSV עם ובלי אפס מוביל («01001» / «1001») ⇒ חוב כפול בתזכורת ללקוח.

תוכנת הנהלת החשבונות מייצאת מספר מסמך כטקסט («01001»). בעל העסק פותח את הקובץ הבא ב-Excel ושומר — Excel
מוחק את האפס («1001»; אותו דפוס שכבר מטופל בטלפונים, `_EXCEL_NUM_PHONE`). `service.import_csv` מזהה
חשבונית לפי המחרוזת המדויקת ⇒ נוצרת חשבונית פתוחה שנייה לאותו חוב, והתזכורת המאוחדת דורשת מהלקוח
«חשבוניות 01001, 1001 (סה"כ 1,600 ₪)» במקום 800 ₪. מצופה: מספר מסמך מספרי מנורמל (או התאמה מסומנת
לבדיקת בעל העסק) — לא חשבונית שנייה שנכנסת לתזכורת.
"""
from dataclasses import replace

import pytest

H = "מספר מסמך,שם לקוח,טלפון,מייל,סכום,סטטוס,תאריך,תאריך לתשלום\n"


def _imp(svc, num):
    svc.import_csv((H + f"{num},דנה כהן,050-1234567,d@x.example,800,פתוח,01/10/26,15/10/26\n").encode())


@pytest.mark.xfail(strict=True, reason="YYYYYYYYY: «01001» ו-«1001» נקלטות כשתי חשבוניות פתוחות")
def test_excel_stripped_leading_zero_not_double_debt(svc):
    svc.s = replace(svc.s, source_system="csv")
    _imp(svc, "01001")   # ייצוא מקורי מהנהלת החשבונות
    _imp(svc, "1001")    # אותו קובץ אחרי פתיחה ושמירה ב-Excel
    svc.plan()
    bodies = [r["body"] for r in svc.db.q("SELECT body FROM reminders")]
    assert bodies and not any("1,600" in b for b in bodies), bodies
    assert svc.db.one("SELECT COUNT(*) n FROM invoices WHERE status='open'")["n"] == 1
