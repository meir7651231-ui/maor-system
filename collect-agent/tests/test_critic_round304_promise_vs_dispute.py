"""מבקר סבב 304 (גבי מנוע): אישור «בדוק ואשר» על הבטחה ‖ מחלוקת שנכנסת באותו רגע — המחלוקת נדרסת.

נבדק [מאומת]:
  ✓ אימות 303 (מנהל 485, `_NEG_DATE`): «לא מחר»/«not tomorrow»/«לא ב-15 לחודש» ⇒ לא מועד; «לא מחר, רק ביום ראשון»
    ⇒ 28.3; «לא ב-15, רק ב-20» ⇒ 20.4. לא נשבר: «לא עד סוף החודש», «לא, מחר», «אם לא היום אז מחר», «לא מחר אבל
    מחרתיים», «not later than Monday», «no later than the 15th».
  🟡 (קיים לפני 485, לא רגרסיה) «לא יאוחר מה-15» / «לא אחרי ה-15» / «לא לפני ה-15» / «לא יאוחר ממחר» / «לא, ב-15» ⇒
    UNKNOWN (כרטיס), ו«אשלם לא יאוחר מה-15» ⇒ הבטחה בלי מועד («עד מתי?» שוב) — בעוד «no later than the 15th» ⇒ 15.4.
  ✓ המשך 482/483: `confirm_open_list` ‖ «שולם מחוץ» ⇒ החשבונית לא נדרסת (אותו closed_at), ℹ️ ה-audit של העובדת
    מייחס לה «שולמה» שבעל העסק סגר.
  🟡 H · app/service.py → decide_promise_request: «הלקוחה עדיין בהשהיית הבטחה?» נקרא **לפני** ה-batch, והעדכון
    `UPDATE customers SET paused_reason='promise:until=…' WHERE id=?` לא מותנה (בדיוק הדפוס ש-482/483 סגרו במקומות
    אחרים). לקוחה כותבת «אני לא חייבת לכם כלום, החשבונית שגויה» בזמן שבעל העסק לוחץ «אשר» ⇒ paused_reason חוזר ל-
    `promise:until=2026-11-26` (disputed=1 נשאר ולכן התזכורות עדיין חסומות), בעל העסק רואה «הבטחה» ולא «מחלוקת»,
    ובתור נוצרת טיוטה «בעל העסק אישר: התשלום צפוי עד…» ללקוחה שזה עתה חלקה על החוב.
    צפוי: עדכון מותנה `AND paused_reason=<שנקרא>` (או קריאה בתוך ה-batch) ⇒ «הלקוח כבר לא בהשהיית הבטחה».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

DANA = "050-1234567"


def _promise_request(svc):
    svc.sync()
    svc.inbound("sms", DANA, "I'll pay on November 25")
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"].startswith("promise:")
    return cid


def test_approve_without_race_control(svc):
    cid = _promise_request(svc)
    assert svc.decide_promise_request(cid, True)["paused_until"] == "2026-11-26"


def test_negated_dates_303_fixed_control():
    def d(t):
        r = respond(t, replace(build_ctx({"state": "awaiting_date"}), today=date(2027, 3, 25)))
        return r.requested_date or r.promise_date
    assert d("לא מחר") is None and d("לא מחר, רק ביום ראשון") == date(2027, 3, 28)
    assert d("לא ב-15, רק ב-20") == date(2027, 4, 20) and d("no later than the 15th") == date(2027, 4, 15)


def _after_read(svc, sql_prefix, during):
    """מנהל 486: ההתערבות רצה מיד **אחרי** הקריאה «עדיין בהשהיית הבטחה?» (מחוץ ל-batch) — זה חלון המרוץ האמיתי.
    ההוק המקורי של המבקר (בתוך ה-INSERT שבתוך ה-batch) הריץ את המחלוקת באותה טרנזקציה, ולכן כל תיקון שמבטל
    (rollback) היה מוחק גם את המחלוקת עצמה — מגבלת הסימולציה בחוט אחד (ראו מנהל 455 ב-_in_thread)."""
    orig = svc.db.one
    state = {"done": False}

    def one(sql, args=()):
        row = orig(sql, args)
        if not state["done"] and sql.startswith(sql_prefix):
            state["done"] = True
            during()
        return row
    svc.db.one = one

    def undo():
        assert state["done"], "ההתערבות לא רצה"
        svc.db.one = orig
    return undo


def test_dispute_during_approve_is_not_overwritten(svc):
    cid = _promise_request(svc)
    seen = {}
    drafts_before = svc.db.one("SELECT COUNT(*) n FROM drafts")["n"]

    def during():
        svc.inbound("sms", DANA, "אני לא חייבת לכם כלום, החשבונית שגויה")
        seen["pause"] = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"]
    undo = _after_read(svc, "SELECT paused_reason, disputed FROM customers", during)
    with pytest.raises(ValueError, match="המצב השתנה"):
        svc.decide_promise_request(cid, True)
    undo()
    assert not seen["pause"].startswith("promise:")
    row = svc.db.one("SELECT paused_reason, disputed FROM customers WHERE id=?", (cid,))
    assert row["disputed"] == 1 and row["paused_reason"] == seen["pause"]
    # ההכרעה לא נרשמה (rollback) ואין טיוטת «בעל העסק אישר»
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='promise_request_approved'")
    assert not svc.db.one("SELECT 1 FROM drafts WHERE body LIKE '%בעל העסק אישר%'")
    assert svc.db.one("SELECT COUNT(*) n FROM drafts")["n"] >= drafts_before


def test_refuse_after_dispute_sends_no_notice(svc):
    """מנהל 486: גם «סרב» על לקוחה שבינתיים חלקה — לא «בעל העסק בדק את בקשתכם» ללקוחה במחלוקת."""
    cid = _promise_request(svc)
    svc.inbound("sms", DANA, "אני לא חייבת לכם כלום, החשבונית שגויה")
    assert svc.db.one("SELECT disputed FROM customers WHERE id=?", (cid,))["disputed"] == 1
    assert svc.decide_promise_request(cid, False)["customer_update"] is None
    assert not svc.db.one("SELECT 1 FROM drafts WHERE body LIKE '%בעל העסק בדק%'")


def test_source_guard_conditional_promise_update():
    from pathlib import Path
    full = (Path(__file__).resolve().parents[1] / "app" / "service.py").read_text(encoding="utf-8")
    src = full[full.index("def decide_promise_request"):full.index("def _promise_decision_notice")]
    assert "WHERE id=? AND paused_reason=? AND disputed=?" in src


@pytest.mark.parametrize("text", ["לא יאוחר מה-15", "לא אחרי ה-15", "אשלם לא יאוחר מה-15"])
def test_hebrew_no_later_than(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=date(2027, 3, 25)))
    assert (r.requested_date or r.promise_date) == date(2027, 4, 15)
