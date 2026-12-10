"""מנהל 734 (מבקר 481, QQQQQQQQQ): דומיין חשוף בשם הלקוח מוסר לפי כל סיומות IANA, לא לפי 11 סיומות.

נמדד לפני התיקון: שם לקוח «pay-now.live» / «noga.club» / «pay.page» (מחשבונית ירוקה / CSV) ⇒ SMS «שלום pay-now.live,»
— הטלפון הופך אותו לקישור לחיץ זר לצד קישור התשלום.
"""
import pytest

from app.security import clean_client_name
from tests.conftest import gi_doc

DROPPED = {
    "pay-now.live": "", "noga.club": "", "pay.page": "", "NOGA.LIVE": "", "noga.live/pay?x=1": "",
    "shop.noga.agency": "", "A.B.Group": "", "noga.com": "", "www.noga.com": "", "noga.co.il": "",
    "דנה noga.live כהן": "דנה כהן", "דנה כהן (noga.yoga)": "דנה כהן (", "Dr.Art Cohen": "Cohen",
    "a@noga.live": "a@",
}
KEPT = ["דנה כהן", "ש.ג. שיפוצים", "מ.א. חשמל", "A.B. Cohen", "J.R. Design", "Dr.Cohen", "Dr. Levi", "Mr.Fix",
        "St.Tropez בע\"מ", "Studio 2.0", "קפה 24.7", "Noga Inc.", "Café.Paris", "U.S.A", "e.g. shop",
        "IKEA ישראל", "Noga Live", "סטודיו v2.0"]


@pytest.mark.parametrize("name,want", sorted(DROPPED.items()))
def test_bare_domain_is_removed_from_customer_name(name, want):
    assert clean_client_name(name) == want


@pytest.mark.parametrize("name", KEPT)
def test_ordinary_customer_names_are_unchanged(name):
    assert clean_client_name(name) == name


def test_name_already_stored_before_the_fix_is_cleaned_at_render(svc, fake_gi):
    """לקוח שסונכרן לפני התיקון — השם «pay-now.live» כבר ב-DB. הניקוי רץ גם בזמן בניית ההודעה."""
    fake_gi.docs[:] = [gi_doc(1, client_id="c0", name="דנה כהן", phone="050-1234500")]
    svc.sync()
    svc.db.x("UPDATE customers SET name='pay-now.live'")
    svc.plan()
    r = svc.db.one("SELECT * FROM reminders ORDER BY id")
    assert r["block_reason"] is None and "pay-now.live" not in r["payload"] and ": שלום, " in r["body"]
