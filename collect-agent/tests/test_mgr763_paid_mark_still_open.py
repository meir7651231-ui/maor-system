"""מנהל 763 (מבקר 326ℹ️): בעל העסק סימן «שולם מחוץ למערכת», והמקור ממשיך להחזיר את המסמך כפתוח. לפי התכנון
הסנכרון לא פותח אותה מחדש — אבל סימון בטעות של חשבונית לא נכונה נשאר שקט לתמיד: החוב ירד מהגבייה ונספר «נגבה».
עכשיו: אחרי `PAID_MARK_STILL_OPEN_DAYS` ימים ⇒ כרטיס אחד לסימון («סגרו במקור / בטלו את הסימון»). הכרטיס יורד לבד
כשהסימון בוטל או כשהמסמך נסגר גם במקור; «טופל» — של בעל העסק בלבד, ואחריו לא חוזר. שום סטטוס לא משתנה."""
from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import totp
from app.main import create_app
from app.secretbox import generate_key
from app.service import _OWNER_ONLY_NOTICES, PAID_MARK_STILL_OPEN_DAYS, paid_mark_still_open_text
from app.users import Users
from tests.conftest import OWNER_TOKEN, gi_doc

INTENT = "paid_mark_still_open"


def _iid(svc, number="1001"):
    return svc.db.one("SELECT id FROM invoices WHERE number=?", (number,))["id"]


def _cards(svc, open_only=True):
    rows = svc.db.q("SELECT * FROM messages WHERE intent=?", (INTENT,))
    return [r for r in rows if r["needs_owner"] or not open_only]


def _marked(svc, clock, fake_gi, extra=()):
    """1001 סומנה «שולם»; במקור היא נשארת פתוחה (וגם 1002 ומה שב-extra)."""
    fake_gi.docs[:] = [gi_doc(1), gi_doc(2, phone="052-7654321", name="יוסי לוי"), *extra]
    svc.sync()
    svc.mark_paid_outside(_iid(svc))
    return _iid(svc)


def _sync_after(svc, clock, days):
    clock.now += timedelta(days=days)
    return svc.sync()


def test_no_card_before_threshold(svc, clock, fake_gi):
    _marked(svc, clock, fake_gi)
    svc.sync()
    _sync_after(svc, clock, PAID_MARK_STILL_OPEN_DAYS - 1)
    assert not _cards(svc, open_only=False)


def test_card_after_threshold_and_nothing_else_changes(svc, clock, fake_gi):
    iid = _marked(svc, clock, fake_gi)
    reminders = svc.db.one("SELECT COUNT(*) n FROM reminders")["n"]
    _sync_after(svc, clock, PAID_MARK_STILL_OPEN_DAYS)
    (card,) = _cards(svc)
    assert "1001" in card["body"] and "חשבונית ירוקה" in card["body"] and "בטל סימון" in card["body"]
    assert f"לפני {PAID_MARK_STILL_OPEN_DAYS} ימים" in card["body"]
    inv = svc.db.one("SELECT * FROM invoices WHERE id=?", (iid,))
    assert card["customer_id"] == inv["customer_id"]
    assert inv["status"] == "closed" and inv["owner_paid_at"]          # לא נפתחה
    assert svc.db.one("SELECT COUNT(*) n FROM reminders")["n"] == reminders   # לא נוצרה תזכורת
    assert svc.db.one("SELECT 1 FROM audit WHERE action='paid_mark_still_open'")
    assert svc.db.one("SELECT 1 FROM messages WHERE intent='api_reopened'") is None


def test_card_has_no_amount_or_contact(svc, clock, fake_gi):
    _marked(svc, clock, fake_gi)
    _sync_after(svc, clock, 5)
    body = _cards(svc)[0]["body"]
    for leak in ("1200", "1,200", "050", "דנה", "example.com"):
        assert leak not in body
    a = svc.db.one("SELECT detail FROM audit WHERE action='paid_mark_still_open'")["detail"]
    assert "1001" not in a and "דנה" not in a


def test_one_card_across_many_syncs(svc, clock, fake_gi):
    _marked(svc, clock, fake_gi)
    for _ in range(4):
        _sync_after(svc, clock, 2)
    assert len(_cards(svc, open_only=False)) == 1


def test_owner_done_card_does_not_return(svc, clock, fake_gi):
    _marked(svc, clock, fake_gi)
    _sync_after(svc, clock, 4)
    svc.owner_message_done(_cards(svc)[0]["id"], "owner")
    _sync_after(svc, clock, 4)
    assert not _cards(svc) and len(_cards(svc, open_only=False)) == 1


def test_undo_mark_drops_card_and_remark_counts_again(svc, clock, fake_gi):
    iid = _marked(svc, clock, fake_gi)
    _sync_after(svc, clock, 4)
    assert _cards(svc)
    svc.reopen_invoice(iid)
    assert not _cards(svc)
    why = svc.db.one("SELECT detail FROM audit WHERE action='paid_mark_card_resolved'")["detail"]
    assert "mark_undone" in why
    svc.sync()
    svc.mark_paid_outside(iid)
    _sync_after(svc, clock, PAID_MARK_STILL_OPEN_DAYS - 1)
    assert not _cards(svc)                                   # הספירה מתחילה מהסימון החדש
    _sync_after(svc, clock, 1)
    assert len(_cards(svc)) == 1 and len(_cards(svc, open_only=False)) == 2


def test_closed_at_source_drops_card(svc, clock, fake_gi):
    _marked(svc, clock, fake_gi)
    _sync_after(svc, clock, 4)
    assert _cards(svc)
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]   # הופקה קבלה במקור
    _sync_after(svc, clock, 1)
    assert not _cards(svc)
    why = svc.db.one("SELECT detail FROM audit WHERE action='paid_mark_card_resolved'")["detail"]
    assert "closed_at_source" in why


def test_closed_at_source_before_threshold_never_cards(svc, clock, fake_gi):
    _marked(svc, clock, fake_gi)
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
    _sync_after(svc, clock, 10)
    assert not _cards(svc, open_only=False)


def test_mass_vanish_does_not_drop_card(svc, clock, fake_gi):
    """תשובה ריקה מהמקור (תקלה) אינה «נסגרה במקור» — כמו שהיא לא סוגרת חובות (416)."""
    _marked(svc, clock, fake_gi, extra=[gi_doc(4, phone="054-1112222", name="רוני")])
    _sync_after(svc, clock, 4)
    assert _cards(svc)
    fake_gi.docs[:] = []
    out = _sync_after(svc, clock, 1)
    assert out.get("vanish_held")
    assert _cards(svc)


def test_partial_ingest_does_not_drop_card(svc, clock, fake_gi):
    """סנכרון לא-מלא (מסמך פגום ⇒ full=False): העדר מסמך אינו סגירה."""
    _marked(svc, clock, fake_gi)
    _sync_after(svc, clock, 4)
    assert _cards(svc)
    svc.ingest([], full=False)
    assert _cards(svc)


def test_csv_file_listing_it_open_is_not_a_signal(svc, clock):
    svc.s = replace(svc.s, source_system="csv")
    svc.db.x("DELETE FROM invoices")
    data = ("מספר מסמך,שם לקוח,טלפון,סכום,סטטוס,תאריך,תאריך לתשלום\n"
            "7001,רוני,0541112222,500,פתוח,01/11/26,15/11/26\n").encode()
    svc.import_csv(data)
    svc.mark_paid_outside(_iid(svc, "7001"))
    clock.now += timedelta(days=6)
    svc.import_csv(data)
    assert not _cards(svc, open_only=False)
    assert svc.db.one("SELECT status FROM invoices WHERE number='7001'")["status"] == "closed"


def test_unreadable_mark_time_is_skipped(svc, clock, fake_gi):
    iid = _marked(svc, clock, fake_gi)
    svc.db.x("UPDATE invoices SET owner_paid_at='לא תאריך' WHERE id=?", (iid,))
    _sync_after(svc, clock, 9)
    assert not _cards(svc, open_only=False)


def test_staff_cannot_dismiss(svc, clock, fake_gi, monkeypatch):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    u = Users(svc.db, svc.clock)
    pw = "correct-horse-battery-9"
    regs = {"owner": u.create("owner@s.example", "בעלים", pw), "staff": u.create("staff@s.example", "עובד", pw)}
    _marked(svc, clock, fake_gi)
    _sync_after(svc, clock, 4)
    card = _cards(svc)[0]["id"]
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    def hdr(who):
        tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": pw,
                                            "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
        return {"Authorization": f"Bearer {tok.json()['token']}"}
    assert api.post(f"/owner/inbox/{card}/done", headers=hdr("staff")).status_code == 403
    assert _cards(svc)
    owner = hdr("owner")
    assert INTENT in [m["intent"] for m in api.get("/owner/inbox", headers=owner).json()]
    assert api.post(f"/owner/inbox/{card}/done", headers=owner).status_code == 200
    assert not _cards(svc)


def test_owner_only_registered():
    assert INTENT in _OWNER_ONLY_NOTICES


@pytest.mark.parametrize("days", [3, 10, 45])
def test_text_is_pure_and_names_both_ways_out(days):
    t = paid_mark_still_open_text("1001", days, "iCount")
    assert "1001" in t and f"לפני {days} ימים" in t and t.count("iCount") == 2
    assert "בטל סימון" in t and "לא נשלחות עליה תזכורות" in t


def test_undo_of_one_invoice_keeps_the_other_card(svc, clock, fake_gi):
    """ביטול סימון של חשבונית אחת (בלי סנכרון) לא מוריד כרטיס של חשבונית אחרת שעדיין מסומנת."""
    _marked(svc, clock, fake_gi)
    other = _iid(svc, "1002")
    svc.mark_paid_outside(other)
    _sync_after(svc, clock, 4)
    assert len(_cards(svc)) == 2
    svc.reopen_invoice(other)
    (left,) = _cards(svc)
    assert "1001" in left["body"]


def test_card_of_a_replaced_mark_drops(svc, clock, fake_gi):
    """רגע הסימון השתנה (למשל יומן השלילות הוחל אחרי שחזור) ⇒ הכרטיס של הסימון הקודם כבר לא מתאר את המצב."""
    iid = _marked(svc, clock, fake_gi)
    _sync_after(svc, clock, 4)
    assert _cards(svc)
    svc.db.x("UPDATE invoices SET owner_paid_at=? WHERE id=?", (clock().isoformat(timespec="seconds"), iid))
    svc._resolve_paid_mark_cards()
    assert not _cards(svc)
