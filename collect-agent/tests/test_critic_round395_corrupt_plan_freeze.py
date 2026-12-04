"""מבקר סבב 395 — הסדר / תזכורת פגומים אחרי 608.

IIIII 🟠 (`app/service.py` → `_sweep_plans`): ‏602 מדלג על הסדר עם installments פגום (`if not items: continue`) לפני כל
בדיקה ⇒ הסדר `approved`/`proposed` פגום **נשאר כך לנצח**: `_in_live_plan` אמת ⇒ החשבונית לא מקבלת תזכורות, אין
החמצה (missed), אין פקיעת הצעה, אין כרטיס «דורש טיפול», ואין endpoint לבטל הסדר (רק `/plans/{pid}/approve`).
608 מציג תג «פנו לתמיכה» — אבל החוב קפוא בשקט. בקרה: הסדר תקין באותו תרחיש ⇒ missed/superseded + תזכורת.

JJJJJ 🟡 (`web/src/components/MessagePreview.tsx` + `app/service.py` → `approve`): תזכורת עם payload פגום ⇒ התצוגה
המקדימה (603: messages=[], corrupt) מוצגת **בלי נוסח ובלי אזהרה**, ו«✓ אשר ושלח» פעיל (Playwright, דסקטופ+390px);
השרת מאשר (status=approved) ורק השליחה מבטלת (602) — אישור של נוסח שלא הוצג. גם `corrupt_settings` (606) לא מוצג."""
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from tests.test_mgr602_corrupt_plans_dispatch import _approved_plan

ROOT = Path(__file__).resolve().parents[1]


def _age(svc, clock, pid, corrupt):
    p = svc.db.one("SELECT * FROM plans WHERE id=?", (pid,))
    if corrupt:
        svc.db.x("UPDATE plans SET installments='{not json' WHERE id=?", (pid,))
    for _ in range(9):   # 90 יום, הניסיון בתוקף
        clock.now += timedelta(days=10)
        svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
        svc.plan()
    st = svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"]
    n = svc.db.one("SELECT COUNT(*) n FROM reminders WHERE invoice_id=?", (p["invoice_id"],))["n"]
    return st, n, svc._in_live_plan(p["invoice_id"])


@pytest.mark.parametrize("which", [0, 1], ids=["approved", "proposed"])
def test_control_healthy_plan_releases(svc, clock, which):
    pid = _approved_plan(svc)[which]
    st, n, live = _age(svc, clock, pid, corrupt=False)
    assert st in ("missed", "superseded") and n >= 1 and not live


@pytest.mark.xfail(strict=True, reason="IIIII: הסדר פגום מקפיא את החוב לנצח בלי כרטיס לבעל העסק")
@pytest.mark.parametrize("which", [0, 1], ids=["approved", "proposed"])
def test_corrupt_plan_does_not_freeze_debt(svc, clock, which):
    pid = _approved_plan(svc)[which]
    st, n, live = _age(svc, clock, pid, corrupt=True)
    card = svc.db.one("SELECT 1 FROM messages WHERE direction='system' AND intent LIKE '%corrupt%'")
    assert (not live and n >= 1) or card, (st, n, live)


@pytest.mark.xfail(strict=True, reason="JJJJJ: אישור תזכורת שה-payload שלה פגום — נוסח שלא הוצג")
def test_corrupt_reminder_not_approvable(svc):
    svc.sync()
    rid = svc.plan()[0]
    svc.db.x("UPDATE reminders SET payload='{not json' WHERE id=?", (rid,))
    assert svc.preview(rid)["corrupt"] is True
    with pytest.raises(ValueError):
        svc.approve(rid, confirm_open=True)


@pytest.mark.xfail(strict=True, reason="JJJJJ: MessagePreview לא קורא corrupt ⇒ בלי נוסח, אישור פעיל")
def test_preview_ui_reads_corrupt():
    assert "corrupt" in (ROOT / "web/src/components/MessagePreview.tsx").read_text(encoding="utf-8")


@pytest.mark.xfail(strict=True, reason="JJJJJ: corrupt_settings (606) לא מוצג במסך ההגדרות")
def test_settings_ui_reads_corrupt_settings():
    src = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "web/src").rglob("*.tsx"))
    assert "corrupt_settings" in src
