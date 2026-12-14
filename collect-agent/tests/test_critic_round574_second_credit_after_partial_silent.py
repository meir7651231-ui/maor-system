"""מבקר סבב 574 · WWWWWWWWWWWW 🟡 «גבי חיבורים» — תקיפת התיקון של SSSSSSSSSSSS (570): זיכוי שני אחרי הבדיקה נבלע.

התיקון מחיל `credit_after_partial` גם ברענון שלפני שליחה — אבל פריט ה-review הוא **החוב** (`(doc, …)`), לא הזיכוי.
`_hold_customer_for_credit` מזהה התראה לפי `credit:{cid}:{מזהי המסמכים}` ⇒ המפתח הוא מזהה החוב. אחרי שבעל העסק
בדק את הזיכוי הראשון וחידש, **כל** זיכוי חדש על אותו חוב נותן את אותו מפתח ⇒ «כבר התרענו» ⇒ אין השהיה, `credit =
e.certain = 0` ⇒ התזכורת יוצאת על היתרה המלאה, בלי שבעל העסק שמע על הזיכוי השני. בזיכוי מקושר רגיל (`credit_unlinked`
/`credit_multi_invoice`) המפתח הוא מזהה **הזיכוי** ⇒ זיכוי חדש ⇒ התראה חדשה. (אותו דפוס גם ב-`net_credits` בסנכרון.)

רכיב: app/integrations/sources.py → `credits_on_doc` (`unsure.append((doc, "credit_after_partial"))`) ;
app/greeninvoice.py → `net_credits` (`review.append((d, "credit_after_partial"))`) ; app/service.py →
`_hold_customer_for_credit` (מפתח לפי מזהי ה-review). תיקון מוצע: לרשום את מזהה הזיכוי (או זוג חוב+זיכוי) במפתח.
"""
import pytest

from tests.test_credit_all_sources import _cid, _icount, _notes, _reminder_for

DEAL = "icount:deal-3002"


def _reviewed_first_credit(clock):
    svc, m = _icount(clock)
    svc.sync()
    rid = _reminder_for(svc, DEAL)
    svc.approve(rid)
    m.credit("deal", 3002, 300, links=[("deal", 3002)])
    svc.dispatch()
    cid = _cid(svc, DEAL)
    assert svc._customer_block(cid) == "credit_review" and len(_notes(svc)) == 1   # תיקון 570 ✓
    svc.resume_customer(cid)
    return svc, m, cid


def test_control_resume_after_review_sends_owner_decision(clock):
    svc, _, cid = _reviewed_first_credit(clock)
    rid2 = _reminder_for(svc, DEAL)
    svc.approve(rid2)
    svc.dispatch()
    assert svc._reminder(rid2)["status"].startswith("sent") and len(_notes(svc)) == 1


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWW: זיכוי שני על חוב «נסגר חלקית» ⇒ אותו מפתח ⇒ בלי השהיה ובלי התראה")
def test_second_new_credit_holds_again(clock):
    svc, m, cid = _reviewed_first_credit(clock)
    rid2 = _reminder_for(svc, DEAL)
    svc.approve(rid2)
    m.credit("deal", 3002, 100, links=[("deal", 3002)])
    svc.dispatch()
    assert svc._customer_block(cid) == "credit_review" and len(_notes(svc)) == 2
