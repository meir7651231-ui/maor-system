"""מנהל 673 · גבי חיבורים (משימת מקשר): הלקוח שואל «מי זה דני?» על איש הקשר שחתום/מופיע במסמך, ולמנוע לא היה השם.

חוזה מול גבי מנוע: `Context.doc_contacts: tuple[str, ...]` (שמות אנשי הקשר במסמכים הפתוחים, בלי כפילויות; () = אין)
ו-`Context.contact_name -> str | None` (השם כשהוא יחיד; None כשאין או כשיש כמה שונים).
מקורות: חשבונית ירוקה `client.contactPerson` (מחרוזת או {name}; לאמת מול התיעוד) · CSV עמודת «איש קשר».
iCount / EZcount / Rivhit: אין שדה מוכר בלי מסמכי API ⇒ "" (לא ממציאים שם-שדה).
פרט אישי ⇒ מתרוקן בהתממת החשבונית (90 יום; לקוח מותמם רק אחרי שכל החשבוניות שלו הותממו).
"""
from __future__ import annotations

import dataclasses
from datetime import timedelta

import pytest

from app import csv_import
from app.conversation import Context
from app.greeninvoice import clean_contact_name, map_document
from app.integrations import ezcount, icount, rivhit
from tests.conftest import gi_doc


def _doc(contact, i=1):
    d = gi_doc(i)
    if contact is not ...:
        d["client"]["contactPerson"] = contact
    return d


# ---------------------------------------------------------------- ניקוי
@pytest.mark.parametrize("raw,out", [
    ("דני לוי", "דני לוי"), ("  Danny   Levi ", "Danny Levi"), ({"name": "רותי"}, "רותי"),
    ("\u200fדני\u200e", "דני"), ("דני\nלוי", "דני לוי"),
    ("", ""), (None, ""), (5, ""), ("050-1234567", ""), ("dani@x.co.il", ""), ("https://x.co", ""),
    ("12345", ""), ("א" * 61, ""), ("---", ""),
])
def test_clean_contact_name(raw, out):
    assert clean_contact_name(raw) == out


# ---------------------------------------------------------------- מקורות
@pytest.mark.parametrize("contact,out", [("דני לוי", "דני לוי"), ({"name": "דני"}, "דני"),
                                         (..., ""), (None, ""), ("050-7654321", "")])
def test_greeninvoice_contact_person(contact, out):
    assert map_document(_doc(contact)).contact_name == out


def test_csv_contact_column_and_absent():
    with_col = "מספר מסמך,שם לקוח,טלפון,יתרה,איש קשר\n101,סטודיו בע\"מ,050-1234567,500,דני לוי\n"
    without = "מספר מסמך,שם לקוח,טלפון,יתרה\n101,סטודיו בע\"מ,050-1234567,500\n"
    assert csv_import.parse(with_col).invoices[0].contact_name == "דני לוי"
    assert csv_import.parse(without).invoices[0].contact_name == ""
    # «איש קשר» לא נבלע כשם הלקוח
    assert csv_import.parse(with_col).invoices[0].client_name == 'סטודיו בע"מ'


def test_other_adapters_do_not_invent_a_field():
    for mod in (icount, ezcount, rivhit):
        src = open(mod.__file__, encoding="utf-8").read()
        assert "contact_name=" not in src, mod.__name__


# ---------------------------------------------------------------- הקשר המנוע (חוזה)
def test_context_contract():
    f = {x.name: x for x in dataclasses.fields(Context)}
    assert "doc_contacts" in f and f["doc_contacts"].default == ()
    c = Context(today=None, business="ב")
    assert c.contact_name is None
    assert dataclasses.replace(c, doc_contacts=("דני",)).contact_name == "דני"
    assert dataclasses.replace(c, doc_contacts=("דני", "רותי")).contact_name is None


def _ctx(svc):
    cust = svc.db.one("SELECT * FROM customers ORDER BY id LIMIT 1")
    return svc.inbox._context(cust, "sms")


def test_sync_to_context_end_to_end(svc, fake_gi):
    fake_gi.docs[:] = [_doc("דני לוי", 1), _doc("דני לוי", 2), _doc({"name": "רותי"}, 3)]
    for d in fake_gi.docs:
        d["client"]["id"] = "cl1"
    svc.sync()
    ctx = _ctx(svc)
    assert ctx.doc_contacts == ("דני לוי", "רותי") and ctx.contact_name is None
    # הוסר במקור ⇒ יורד גם אצלנו (המקור קובע)
    for d in fake_gi.docs:
        d["client"].pop("contactPerson", None)
    svc.sync()
    assert _ctx(svc).doc_contacts == ()
    assert svc.db.one("SELECT COUNT(*) n FROM invoices WHERE contact_name IS NOT NULL")["n"] == 0


def test_single_contact_and_none(svc, fake_gi):
    fake_gi.docs[:] = [_doc("דני לוי")]
    svc.sync()
    assert _ctx(svc).contact_name == "דני לוי"
    fake_gi.docs[:] = [_doc(...)]
    svc.sync()
    assert _ctx(svc).contact_name is None


def test_purge_clears_contact_name(svc, fake_gi, clock):
    fake_gi.docs[:] = [_doc("דני לוי")]
    svc.sync()
    fake_gi.docs[:] = []
    svc.sync()                                              # נעלם מהמקור ⇒ נסגר
    assert svc.db.one("SELECT status FROM invoices")["status"] == "closed"
    clock.now += timedelta(days=120)
    svc.purge_closed()
    row = svc.db.one("SELECT purged_at, contact_name FROM invoices")
    assert row["purged_at"] and row["contact_name"] is None


def test_purge_closed_invoice_while_customer_still_owes(svc, fake_gi, clock):
    """חשבונית ישנה שנסגרה מתרוקנת גם כשהלקוח עוד חייב בחשבונית אחרת (אין התממת לקוח) — המחיקה לפי חשבונית."""
    fake_gi.docs[:] = [_doc("דני לוי", 1), _doc("רותי", 2)]
    for d in fake_gi.docs:
        d["client"]["id"] = "cl1"
    svc.sync()
    fake_gi.docs[:] = [fake_gi.docs[1]]
    svc.sync()
    clock.now += timedelta(days=120)
    svc.purge_closed()
    rows = {r["external_id"]: r["contact_name"] for r in svc.db.q("SELECT external_id, contact_name FROM invoices")}
    assert rows == {"doc1": None, "doc2": "רותי"}
    assert _ctx(svc).doc_contacts == ("רותי",)
