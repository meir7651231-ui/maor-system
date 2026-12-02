"""מנהל 578 · LLLL (מבקר 371): ייצוא העיון אחרי התכתבות עם זר שענה «מספר שגוי» באמצע השיחה.

ההודעה המוקדמת של הזר (באותו ערוץ, לפני הסימון) מיוצאת כשורה בלי תוכן, וההסדר שהוצע לו לא מופיע
בשורת השיחה. מה שאינו של הזר — נשאר ביט-זהה.
"""
from __future__ import annotations


def _setup(svc):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()
    return svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]


def test_stranger_chain_rows_kept_without_body(svc, fake_gi):
    cid = _setup(svc)
    svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים?")
    svc.inbound("sms", "050-1234567", "זה מספר שגוי, אני לא דנה")
    exp = svc.customer_data_export(cid)
    ins = [m for m in exp["messages"] if m["direction"] == "in"]
    assert len(ins) == 2
    assert all(m["body"] == svc._EXPORT_THIRD_PARTY_NOTE for m in ins)
    assert all(m["created_at"] for m in ins)
    assert exp["conversation"] is None or exp["conversation"]["offered_plan"] is None


def test_no_stranger_export_unchanged(svc, fake_gi):
    cid = _setup(svc)
    svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים?")
    exp = svc.customer_data_export(cid)
    assert any("שלושה תשלומים" in m["body"] for m in exp["messages"])
    conv = exp["conversation"]
    raw = svc.db.one("SELECT offered_plan FROM conversations WHERE customer_id=?", (cid,))
    assert conv is not None and conv["offered_plan"] == raw["offered_plan"]


def test_db_untouched(svc, fake_gi):
    cid = _setup(svc)
    svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים?")
    svc.inbound("sms", "050-1234567", "זה מספר שגוי")
    svc.customer_data_export(cid)
    bodies = [r["body"] for r in svc.db.q("SELECT body FROM messages WHERE customer_id=? AND direction='in'", (cid,))]
    assert "אפשר בשלושה תשלומים?" in bodies
