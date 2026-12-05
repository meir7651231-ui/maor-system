"""מנהל 483 (STATUS 482 «הבא» מנוע, המשך 477/482): מסלולי בעל-העסק שמשחררים עצירה — קראו מצב ואז עדכנו לפי מזהה בלבד.

• `resume_customer` («חידוש תזכורות») — הלקוח כתב בינתיים «אני חולק על החשבון» (disputed=1 / השהיה חדשה) ⇒ החידוש
  שנלחץ על המצב הישן מחק את המחלוקת ⇒ תזכורות חזרו למי שבמחלוקת.
• `lift_inherited_optout` («זה אדם אחר שלא ביקש הסרה») — הלקוחה ביקשה הסרה בעצמה בין הבדיקה לעדכון ⇒ ההסרה
  האמיתית שלה בוטלה (§30א).
בשני המקרים: השוואה-והחלפה באותה פקודת UPDATE; שינוי בינתיים ⇒ ValueError, המצב החדש נשמר, בלי audit של הצלחה.
"""
from __future__ import annotations

import inspect
import re

import pytest

from app import service as service_mod
from tests.test_critic_round239_inherited_optout import MICHAL
from tests.test_critic_round240_inherited_optout_export import _inherited


def _paused(svc, reason="promise:until=2020-01-01"):
    svc.sync()
    cid = svc.db.one("SELECT customer_id FROM invoices ORDER BY id LIMIT 1")["customer_id"]
    svc.db.x("UPDATE customers SET paused_reason=? WHERE id=?", (reason, cid))
    return cid


def _after_first_customer_read(svc, inject):
    real = svc.db.one
    state = {"done": False}

    def one(sql, args=()):
        row = real(sql, args)
        if not state["done"] and sql.startswith("SELECT * FROM customers WHERE id=?"):
            state["done"] = True
            inject()
        return row
    svc.db.one = one
    return real


def test_resume_does_not_clear_dispute_written_meanwhile(svc):
    cid = _paused(svc)
    real = _after_first_customer_read(svc, lambda: svc.db.x(
        "UPDATE customers SET paused_reason='dispute', disputed=1 WHERE id=?", (cid,)))
    try:
        with pytest.raises(ValueError):
            svc.resume_customer(cid)
    finally:
        svc.db.one = real
    row = svc.db.one("SELECT paused_reason, disputed FROM customers WHERE id=?", (cid,))
    assert (row["paused_reason"], row["disputed"]) == ("dispute", 1)
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='resume_customer'")


def test_resume_normal_path(svc):
    cid = _paused(svc)
    svc.db.x("UPDATE customers SET disputed=1 WHERE id=?", (cid,))
    out = svc.resume_customer(cid)
    assert (out["paused_reason"], out["disputed"]) == (None, 0)
    assert svc.db.one("SELECT 1 FROM audit WHERE action='resume_customer'")


def test_resume_twice_second_says_not_paused(svc):
    cid = _paused(svc)
    svc.resume_customer(cid)
    with pytest.raises(ValueError):
        svc.resume_customer(cid)
    assert len(svc.db.q("SELECT 1 FROM audit WHERE action='resume_customer'")) == 1


def test_lift_does_not_undo_real_optout_written_meanwhile(svc, clock):
    m = _inherited(svc, clock)
    real = svc._inherited_optout

    def check_then_customer_opts_out(cid):
        ok = real(cid)
        svc._opt_out(cid, "sms")          # «הסר אותי» שלה נכנס בין הבדיקה לעדכון
        return ok
    svc._inherited_optout = check_then_customer_opts_out
    try:
        with pytest.raises(ValueError):
            svc.lift_inherited_optout(m, "owner")
    finally:
        svc._inherited_optout = real
    # הכרעת ראש צוות 5.12 (QA #27): ההסרה לא עוברת — במקומה השהיית-בדיקה עד שבעל העסק מאשר
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (m,))["paused_reason"] == "inherited_optout"
    assert svc.suppressed("sms", MICHAL)
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='inherited_optout_lifted'")


def test_lift_refused_when_address_suppressed_meanwhile(svc, clock):
    """רק הכתובת נוספה לרשימת ההסרה (לקוח אחר עם אותו טלפון) — גם זה נתפס באותה פקודה."""
    m = _inherited(svc, clock)
    real = svc._inherited_optout

    def check_then_suppress(cid):
        ok = real(cid)
        svc.suppress("sms", MICHAL, "opt_out")
        return ok
    svc._inherited_optout = check_then_suppress
    try:
        with pytest.raises(ValueError):
            svc.lift_inherited_optout(m, "owner")
    finally:
        svc._inherited_optout = real
    # הכרעת ראש צוות 5.12 (QA #27): ההסרה לא עוברת — במקומה השהיית-בדיקה עד שבעל העסק מאשר
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (m,))["paused_reason"] == "inherited_optout"


def test_lift_normal_path_still_works(svc, clock):
    m = _inherited(svc, clock)
    assert svc.lift_inherited_optout(m, "owner")["opted_out"] == 0


def test_source_guard_release_paths_are_conditional():
    """הגנת-מקור: שני מסלולי השחרור לא חוזרים ל-x לפי מזהה בלבד."""
    src = inspect.getsource(service_mod)
    assert "AND paused_reason IS ? AND disputed=?" in src
    assert not re.search(r'x\("UPDATE customers SET paused_reason=NULL, disputed=0 WHERE id=\?"', src)
    assert not re.search(r'x\("UPDATE customers SET opted_out=0 WHERE id=\?"', src)
