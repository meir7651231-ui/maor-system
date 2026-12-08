"""מנהל 686 (QA, «הבא» 1 של 685 — נמצא בזמן כתיבת ה-e2e): שורת ההסדר «תשלום לא התקבל» בלוח «הסדרי תשלומים»
(/app/ וגם /ui) אמרה תמיד «התזכורות הרגילות חזרו — ממתינות לאישורכם». אבל `_release_plan_pause` משחרר רק את השהיית
**ההסדר**: לקוח שבמחלוקת / כתב «שילמתי» / ביקש הסרה / הבטיח מועד נשאר עצור, וכרטיס `plan_missed` של אותו הסדר אומר
«התזכורות לא חוזרות עד שתבדקו ותחדשו אותן» ⇒ שני משפטים סותרים על אותו הסדר באותו מסך, ובעל העסק מחכה לתזכורות
שלא יבואו. עכשיו `/plans` מחזיר `reminders_held` (opted_out / promise / paused) **לפי המצב הנוכחי** של הלקוח —
בעל העסק חידש ⇒ הדגל יורד — ושני המסכים מחליפים את הרמז."""
from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
PLANS_TS = (ROOT / "web" / "src" / "lib" / "plans.ts").read_text(encoding="utf-8")
DANA = "050-1234567"


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _approved(svc):
    svc.sync()
    pid = svc.propose_plan(1, 2)
    svc.approve_plan(pid, confirm_amount=True)
    return pid


def _miss(svc, clock):
    clock.now += timedelta(days=20)
    svc.sync()
    svc.plan()


def _row(api, pid):
    return next(p for p in api.get("/plans").json() if p["id"] == pid)


def _card(svc, pid):
    return svc.db.one("SELECT body FROM messages WHERE message_id=?", (f"plan_missed:{pid}",))["body"]


def test_control_missed_without_hold_has_no_flag(svc, api, clock):
    pid = _approved(svc)
    assert "reminders_held" not in _row(api, pid)          # מאושר — אין דגל
    _miss(svc, clock)
    r = _row(api, pid)
    assert r["status"] == "missed" and "reminders_held" not in r
    assert "חוזרות לאישורכם" in _card(svc, pid)


@pytest.mark.parametrize("text", ["הסכום לא נכון", "שילמתי את הכל"])
def test_missed_plan_of_paused_customer_is_flagged_like_the_card(svc, api, clock, text):
    pid = _approved(svc)
    svc.inbound("sms", DANA, text)
    _miss(svc, clock)
    r = _row(api, pid)
    assert r["status"] == "missed" and r["reminders_held"] == "paused"
    assert "לא חוזרות" in _card(svc, pid)                   # הלוח והכרטיס אומרים אותו דבר


def test_missed_plan_of_opted_out_customer(svc, api, clock):
    pid = _approved(svc)
    svc.inbound("sms", DANA, "הסר")
    _miss(svc, clock)
    assert _row(api, pid)["reminders_held"] == "opted_out"


def test_flag_follows_current_state_not_the_moment_of_miss(svc, api, clock):
    """הדגל חי: השהיה שנוספה אחרי ההחמצה ⇒ מופיע; בעל העסק שחרר ⇒ יורד (הרמז חוזר ל«חזרו»)."""
    pid = _approved(svc)
    _miss(svc, clock)
    assert "reminders_held" not in _row(api, pid)
    svc.db.x("UPDATE customers SET paused_reason='dispute' WHERE id=1")
    assert _row(api, pid)["reminders_held"] == "paused"
    svc.db.x("UPDATE customers SET paused_reason='promise:until=2099-01-01' WHERE id=1")
    assert _row(api, pid)["reminders_held"] == "promise"
    svc.db.x("UPDATE customers SET paused_reason=NULL, disputed=1 WHERE id=1")
    assert _row(api, pid)["reminders_held"] == "paused"
    svc.db.x("UPDATE customers SET disputed=0 WHERE id=1")
    assert "reminders_held" not in _row(api, pid)


def test_deleted_customer_row_does_not_break_the_board(svc, api, clock):
    pid = _approved(svc)
    _miss(svc, clock)
    svc.db.x("PRAGMA foreign_keys=OFF")
    svc.db.x("UPDATE plans SET customer_id=999999 WHERE id=?", (pid,))
    r = _row(api, pid)
    assert r["status"] == "missed" and "reminders_held" not in r


def test_both_dashboards_carry_the_same_three_hints():
    """הגנת-מקור: /ui ו-/app/ מחזיקים אותם שלושה נוסחים, ואף אחד מהם לא מבטיח «חזרו»."""
    for key in ("opted_out", "promise", "paused"):
        ts = re.search(rf"{key}: '([^']+)'", PLANS_TS).group(1)
        assert f'{key}:"{ts}"' in UI, key
        assert "הרגילות חזרו" not in ts
    assert "p.reminders_held?(PL_HELD[p.reminders_held]||PL_HELD.paused)" in UI
    assert "MISSED_HELD_HINT[p.reminders_held] ?? MISSED_HELD_HINT.paused" in PLANS_TS
