"""מבקר סבב 568 · QQQQQQQQQQQQ 🟡 «גבי חיבורים» — זיכוי EZcount «סגור» (לא מבוטל) נזרק בשקט.

`map_ezcount_doc` מאחד ל-`closed` גם «is_closed»/«closed»/status «closed»/«paid» — כולם ⇒ `status=1`.
`EZcountClient.iter_credits` מחזיר רק `inv.status == 0` ⇒ חשבונית זיכוי שהונפקה ומסומנת סגורה (מצב טבעי
לזיכוי — אין עליה יתרה לגבות) לא נכנסת ל-`net_credits` בכלל: אין קיזוז ואין review. הלקוח שזוכה במלואו
ממשיך לקבל תזכורת על הסכום המלא. ב-iCount הוכרע הפוך במפורש (סבב 21: «סטטוס של זיכוי לא מתועד ⇒ גם
«סגור» נספר; מבוטל לא») — רק ביטול מוציא זיכוי.

רכיב: app/integrations/ezcount.py → `EZcountClient.iter_credits` (`inv.status == 0`) +
`map_ezcount_doc` (סגור ומבוטל מאוחדים ל-status=1). תיקון מוצע: בזיכוי לסנן רק ביטול
(is_cancelled/cancelled/status «cancelled»); סגור/שולם ⇒ עדיין זיכוי תקף.
"""
import pytest

from tests.test_credit_all_sources import _ezcount, _open


def test_control_open_linked_credit_nets(clock):
    svc, m = _ezcount(clock)
    m.credit("ez-0001", 300)
    svc.sync()
    assert _open(svc) == {"ezcount:ez-0001": 150_000}


def test_control_cancelled_credit_ignored(clock):
    svc, m = _ezcount(clock)
    cu = m.credit("ez-0001", 300)
    m.docs[cu]["is_cancelled"] = True
    svc.sync()
    assert _open(svc) == {"ezcount:ez-0001": 180_000}


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQ: זיכוי EZcount «סגור» לא-מבוטל נזרק ⇒ אין קיזוז ואין review")
@pytest.mark.parametrize("mark", [{"is_closed": True}, {"status": "closed"}, {"status": "paid"}])
def test_closed_not_cancelled_credit_still_nets(clock, mark):
    svc, m = _ezcount(clock)
    cu = m.credit("ez-0001", 300)
    m.docs[cu].update(mark)
    res = svc.sync()
    assert _open(svc) == {"ezcount:ez-0001": 150_000} or res.get("review", 0) >= 1
