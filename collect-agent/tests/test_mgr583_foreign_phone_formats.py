"""מנהל 583 · תקיפה עצמית של 582 (QQQQ) — זיהוי טלפון זר בגוף הודעה מעבר לפער 7 הימים.

באג: `_has_foreign_contact` הריץ את `_PHONE_RX` (רצף ספרות/מקף/רווח) ונרמל את כל הרצף כמקשה אחת ⇒
(א) טלפון שאחריו מספר נוסף — «רונית 054-7777777 3 תשלומים» / שני טלפונים «054-7777777 052-1111111» — נבלע
לרצף של 11+ ספרות ⇒ לא תקין ⇒ «לא טלפון» ⇒ פרטי הזר נמסרו בעיון של הלקוחה;
(ב) סוגריים/נקודות — «(054) 777-7777», «054.777.7777» — לא נתפסו כלל.
תיקון: מועמדים = כל תת-רצף רציף של קבוצות ספרות (מפרידים רווח/מקף/נקודה/סוגריים); טלפון תקין שאינו של
הלקוחה ⇒ זר. אסמכתא שהיא קבוצה אחת ארוכה עדיין אינה טלפון.
"""
from __future__ import annotations

from datetime import timedelta

import pytest


def _cid(svc):
    return svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]


def _start(svc):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()


@pytest.mark.parametrize("body", [
    "רונית 054-7777777 3 תשלומים",
    "רונית 054-7777777 052-1111111",
    "רונית (054) 777-7777",
    "רונית 054.777.7777",
    "רונית +972 (54) 777 7777",
])
def test_foreign_phone_formats_masked(svc, clock, body):
    _start(svc)
    svc.inbound("sms", "050-1234567", body)
    clock.now += timedelta(days=10)
    svc.inbound("sms", "050-1234567", "מספר שגוי")
    exp = svc.customer_data_export(_cid(svc))
    assert not any("רונית" in (m["body"] or "") for m in exp["messages"])
    # מנהל 587: ההודעה המוסתרת מסומנת לבעל העסק («הוסתרה — לוודא»), בלי התוכן עצמו
    rv = exp["review_before_handover"]
    assert len(rv) == 1 and rv[0]["hidden"] is True
    assert 'רונית' not in str(rv)


@pytest.mark.parametrize("body", [
    "שילמתי, אסמכתא 123456789012",
    "שילמתי 1 500 ש״ח ב-02.12.2026",
    "שילמתי, תחזרו אליי ל-050 1234567 2 פעמים ניסיתי",
])
def test_own_or_non_phone_numbers_stay_visible(svc, clock, body):
    """אסמכתא/סכום/תאריך — אינם טלפון; הטלפון של הלקוחה עצמה (גם כשמספר צמוד אחריו) אינו זר."""
    from app.service import CollectService
    assert not CollectService._has_foreign_contact(body, {"972501234567"})


def test_snapshot_rotation_uses_injected_clock(tmp_path):
    """מנהל 583: snapshot_backup(now=…) מסבב לפי אותו שעון — לא לפי השעון האמיתי (פצצת-זמן 3.12.2026)."""
    from app.backup import snapshot_backup
    from tests.test_backup import _box, _db
    db, box = _db(tmp_path), _box()
    d = tmp_path / "bk"
    for i in range(1, 6):
        snapshot_backup(db.conn, d, box, keep=3, now=f"2020010{i}T000000Z")
    assert sorted(p.name for p in d.iterdir()) == [f"gabi-2020010{i}T000000Z.gbk" for i in (3, 4, 5)]
