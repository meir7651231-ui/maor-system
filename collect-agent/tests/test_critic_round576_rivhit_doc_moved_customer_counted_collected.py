"""מבקר סבב 576 · YYYYYYYYYYYY 🟡 «גבי חיבורים» — מסמך ברווחית שהועבר ללקוח אחר ⇒ «נגבה» על חוב שלא שולם.

`rivhit_external_id` בונה את המזהה מ-`customer_id:document_type:document_number`. הנהלת חשבונות שמתקנת את הלקוח על
חשבונית (מעבירה את 7001 משירה (21) לעומר (22)) ⇒ אותה חשבונית מקבלת מזהה חדש `rivhit:22:1:7001`, והישן נעלם מהחיפוש.
`_cancelled_at_source` ⇒ `get_document("rivhit:21:1:7001")` מחפש **רק אצל לקוח 21** (`_open_docs(customer_id=cid…)`)
⇒ לא נמצא ⇒ `status=1` ⇒ הישנה נסגרת `close_reason=None` ⇒ לוח הבקרה: 2,200 ₪ «נגבה», בעוד שהחוב עדיין פתוח
(אצל עומר). מנגנון «חשבונית שעברה לקוח» (`_rotate_code_on_move`) לא מופעל כי המזהה השתנה. (בחשבונית ירוקה/iCount
המזהה לא תלוי בלקוח ⇒ שם זה מעבר, לא «שולם».)

רכיב: app/integrations/rivhit.py → `rivhit_external_id` (הלקוח חלק מהמזהה) + `RivhitClient.get_document` (חיפוש רק אצל
הלקוח הישן). תיקון מוצע: מזהה לפי `document_type:document_number` (או ב-get_document חיפוש בלי customer_id ⇒ «עבר»,
לא «שולם»).
"""
import pytest

from tests.test_credit_all_sources import _open, _rivhit


def _move_7001_to_22(m):
    d = m.docs.pop((21, 1, 7001))
    d.update(customer_id=22, customer_name="עומר טל (דמו)")
    m.docs[(22, 1, 7001)] = d


def test_control_really_paid_is_collected(clock):
    svc, m = _rivhit(clock)
    svc.sync()
    m.docs.pop((21, 1, 7001))                       # נסגרה ברווחית (שולמה)
    svc.sync()
    assert svc.dashboard()["totals"]["collected_agorot"] == 220_000


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYY: מסמך שעבר לקוח ברווחית ⇒ הישן נסגר «נגבה» 2,200")
def test_moved_doc_is_not_collected(clock):
    svc, m = _rivhit(clock)
    svc.sync()
    _move_7001_to_22(m)
    svc.sync()
    assert "rivhit:22:1:7001" in _open(svc)          # החוב עדיין פתוח (אצל הלקוח החדש)
    assert svc.dashboard()["totals"]["collected_agorot"] == 0
