"""מנהל 592 · סריקת check-then-write ב-`service.py` (המשך 590–591): הקוד הקצר והעברת חשבונית בין לקוחות.

1. `_short_code(inv_row)`: «אין קוד?» (מהשורה שהועברה) ואז `UPDATE … SET short_code=?` בלי תנאי:
   א. שתי הנפקות מקבילות (תזכורת + עמוד/תשובה בשיחה) ⇒ השנייה דורסת ⇒ הקישור בהודעה הראשונה מחזיר 404.
   ב. שורה ישנה (נקראה לפני `revoke_short_codes` — «זה לא המספר שלי») ⇒ הקוד המבוטל נשלח שוב ⇒ 404.
2. מעבר חשבונית (219א / 396 / 409): «אצל מי?» ואז `UPDATE invoices SET customer_id=?` בלי תנאי ⇒ שני מעברים
   מקבילים (סנכרון + קובץ) ⇒ audit `csv_contact_changed` כפול עם `from` שגוי. עכשיו `_move_invoice` מותנה
   `customer_id=from` + סיבוב הקוד באותה טרנזקציה.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta

H = "מספר מסמך,שם לקוח,טלפון,מייל,סכום,סטטוס,תאריך,תאריך לתשלום\n"
DANA, MICHAL, RINA = "050-1234567", "050-0000999", "050-0000888"


def _row(name, phone):
    return (H + f"9001,{name},{phone},,1200,פתוח,01/10/26,15/10/26\n").encode()


def _hook_first(svc, monkeypatch, match, inner):
    """מריץ `inner` פעם אחת — רגע לפני הכתיבה הראשונה ש-`match(sql)`. עוטף גם `x` וגם `update`."""
    state = {"done": False}
    for name in ("x", "update"):
        real = getattr(svc.db, name)

        def hooked(sql, args=(), _real=real):
            if not state["done"] and match(sql):
                state["done"] = True
                inner()
            return _real(sql, args)
        monkeypatch.setattr(svc.db, name, hooked)
    return state


def _inv(svc, num="1001"):
    return svc.db.one("SELECT * FROM invoices WHERE number=?", (num,))


def test_concurrent_issue_keeps_first_code(svc, monkeypatch):
    svc.sync()
    row = _inv(svc)
    assert row["short_code"] is None
    other = {}
    st = _hook_first(svc, monkeypatch, lambda sql: "SET short_code=?" in sql,
                     lambda: other.setdefault("code", svc._short_code(_inv(svc))))
    mine = svc._short_code(row)
    assert st["done"]
    stored = _inv(svc)["short_code"]
    assert mine == other["code"] == stored        # שתי ההודעות נושאות קוד אחד וחי
    assert svc.landing(mine)["number"] == "1001"


def test_stale_row_after_revoke_gets_fresh_code(svc):
    svc.sync()
    row = _inv(svc)
    old = svc._short_code(row)
    stale = _inv(svc)                              # נקראה לפני הביטול
    assert svc.revoke_short_codes(stale["customer_id"], "wrong_number") >= 1
    new = svc._short_code(stale)
    assert new != old and _inv(svc)["short_code"] == new
    try:
        svc.landing(old)
        raise AssertionError("הקוד המבוטל עדיין חי")
    except KeyError:
        pass


def test_existing_code_stable(svc):
    svc.sync()
    a = svc._short_code(_inv(svc))
    assert svc._short_code(_inv(svc)) == a == _inv(svc)["short_code"]


def _csv_to_dana(svc, clock):
    svc.s = replace(svc.s, source_system="csv")
    svc.db.x("DELETE FROM invoices")
    svc.import_csv(_row("דנה כהן", DANA))
    clock.now += timedelta(days=1)
    rids = svc.plan()
    svc.approve(rids[0], confirm_open=True)
    svc.dispatch()
    clock.now += timedelta(days=1)


def _moves(svc):
    return svc.db.q("SELECT detail FROM audit WHERE action='csv_contact_changed' ORDER BY id")


def test_concurrent_move_single_audit(svc, clock, monkeypatch):
    """קובץ אחד מעביר לרינה; באמצע (אחרי «אצל מי?») קובץ מקבילי מעביר למיכל ⇒ אחד מנצח, audit אחד לכל מעבר
    אמיתי, וה-`from` של כל audit נכון."""
    _csv_to_dana(svc, clock)
    st = _hook_first(svc, monkeypatch, lambda sql: "UPDATE invoices SET customer_id=?" in sql,
                     lambda: svc.import_csv(_row("מיכל לוי", MICHAL)))
    svc.import_csv(_row("רינה לוי", RINA))
    assert st["done"]
    moves = [json.loads(m["detail"]) for m in _moves(svc)]
    dana = svc.db.one("SELECT id FROM customers WHERE phone=?", (DANA,))["id"]
    michal = svc.db.one("SELECT id FROM customers WHERE phone=?", (MICHAL,))["id"]
    owner = _inv(svc, "9001")["customer_id"]
    # המעבר הפנימי (למיכל) קרה; המעבר החיצוני (מדנה) כבר לא חל ⇒ לא נרשם שוב «מדנה»
    assert [m["from"] for m in moves].count(dana) == 1, moves
    assert moves[0]["to"] == michal
    # כל audit מתאר שרשרת עקבית: from של מעבר = to של הקודם
    for a, b in zip(moves, moves[1:], strict=False):
        assert b["from"] == a["to"], moves
    assert owner == moves[-1]["to"]


def test_serial_move_unchanged(svc, clock):
    """שומר: מעבר סדרתי — audit אחד, הקוד הישן מסובב ומוביל לעמוד «עברה» של דנה."""
    _csv_to_dana(svc, clock)
    old = _inv(svc, "9001")["short_code"]
    assert old
    svc.import_csv(_row("מיכל לוי", MICHAL))
    assert len(_moves(svc)) == 1
    assert _inv(svc, "9001")["short_code"] is None
    assert svc.landing(old).get("moved") is True
