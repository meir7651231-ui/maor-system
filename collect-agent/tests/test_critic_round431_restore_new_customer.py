"""מבקר סבב 431 · בסיס `e0482536`.

✓ אימות: FFFFFFF ✓ (מנהל 661 — כרטיס «בדקו» לכל לקוח שהשהיה הוחזרה לו מהיומן). GGGGGGG / OOOOOOO / PPPPPPP
— עדיין פתוחים.
✓ תקיפת 661: לקוחה שהייתה בגיבוי (גם כשנוספו לקוחות אחריה) ⇒ השהיה + כרטיס (בקרה).
✓ דומיין · תשלום חלקי באמצע הסדר תשלומים — כבר מכוסה (מבקר 342 ⇒ מנהל 537 `plan_dropped_text`); לא נפתח ממצא.

QQQQQQQ 🟠 [בעלים: backend] · `app/restore_guard.py` → `holds_apply`: היומן מוחל מחדש רק על לקוחות **שקיימים
ב-DB המשוחזר** (`for row in conn.execute(_HOLD_SEL…)`). לקוחה שנוצרה **אחרי הגיבוי** (חשבונית חדשה בחשבונית
ירוקה) וכתבה «אני במצוקה» ⇒ אחרי השחזור הסנכרון יוצר אותה מחדש בלי השהיה, בלי כרטיס «בדקו» (גם התיקון של
FFFFFFF לא רואה אותה), ו-`plan()` בונה לה תזכורת. ההשהיה נשארת ביומן (לפי `customer_key` = מזהה הלקוח במקור) אבל
לא נקראת שוב. הצעה: להחיל את מצב היומן גם כשהסנכרון יוצר לקוח חדש (לפי `customer_key`), או לשמור את ההשהיות
שלא הוחלו ב-`restore_hold` עד שהלקוח יופיע.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService
from tests.conftest import gi_doc

MICHAL = "053-1111111"


def _restore_after(svc, fake_gi, clock, tmp_path, new_customer: bool):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    optout_ledger=str(tmp_path / "optout.ledger"))
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    if not new_customer:
        fake_gi.docs.append(gi_doc(5, amount="300.00", phone=MICHAL, name="מיכל"))
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    if new_customer:
        fake_gi.docs.append(gi_doc(5, amount="300.00", phone=MICHAL, name="מיכל"))
        svc.sync()
    svc.inbound("sms", MICHAL, "אני במצוקה")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl5'")["paused_reason"]
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=svc.s.optout_ledger))),
                        gi=svc.gi, clock=clock)
    restore_guard.release(s2.db, actor="owner", note="בדקתי הסרות", at=clock().isoformat())
    s2.sync()
    clock.now += timedelta(days=3)
    s2.sync()
    s2.plan()
    return s2


def _michal(s2):
    c = s2.db.one("SELECT id, paused_reason FROM customers WHERE external_id='cl5'")
    rem = s2.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=? "
                  "AND r.status NOT IN ('cancelled','rejected')", (c["id"],))
    card = s2.db.q("SELECT 1 FROM messages WHERE intent=? AND customer_id=?",
                   (restore_guard.RESTORED_HOLD_CARD, c["id"]))
    return c, rem, card


def test_existing_customer_hold_and_card_control(svc, fake_gi, clock, tmp_path):
    c, rem, card = _michal(_restore_after(svc, fake_gi, clock, tmp_path, new_customer=False))
    assert (c["paused_reason"] or "").startswith("distress") and not rem and card


@pytest.mark.xfail(strict=True, reason="QQQQQQQ — השהיה של לקוחה שנוצרה אחרי הגיבוי לא מוחלת")
def test_new_customer_after_backup_keeps_hold(svc, fake_gi, clock, tmp_path):
    c, rem, _ = _michal(_restore_after(svc, fake_gi, clock, tmp_path, new_customer=True))
    assert (c["paused_reason"] or "").startswith("distress") and not rem


@pytest.mark.xfail(strict=True, reason="QQQQQQQ — אין כרטיס «בדקו» ללקוחה שנוצרה אחרי הגיבוי")
def test_new_customer_after_backup_gets_review_card(svc, fake_gi, clock, tmp_path):
    _, _, card = _michal(_restore_after(svc, fake_gi, clock, tmp_path, new_customer=True))
    assert card
