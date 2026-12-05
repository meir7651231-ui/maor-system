"""מנהל 609 — «הבא (2)» של 608: תזכורת שה-payload שלה פגום.

603 החזיר בתצוגה המקדימה `corrupt: true` + `messages: []` (במקום 500), אבל:
  א. **שרת:** `approve` לא בדק את ה-payload ⇒ בעל העסק «אישר» הודעה שלא ראה (200), וריצת השליחה ביטלה אותה בשקט
     (602) — מבחינתו התזכורת אושרה ויצאה. עכשיו: 409 בעברית, התזכורת מבוטלת (`payload_corrupt`) ונרשמת ביומן.
  ב. **/app ו-/ui:** אף ממשק לא קרא את `Preview.corrupt` ⇒ «אישור ושליחה» פעיל מעל נוסח ריק («אין מספר נייד»
     מטעה). עכשיו: הודעה גלויה + כפתור אישור כבוי; `payload_corrupt` קיבל תווית עברית ברשימות.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.channels import sent_mark, sent_since
from app.main import create_app
from app.service import REMINDER_CORRUPT_HE
from tests.conftest import AUTH, OWNER_TOKEN

ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT / "app/ui.html").read_text(encoding="utf-8")
API_TS = (ROOT / "web/src/api.ts").read_text(encoding="utf-8")
MP = (ROOT / "web/src/components/MessagePreview.tsx").read_text(encoding="utf-8")

DEEP = "[" * 5000 + "]" * 5000
JUNK = ("{bad", DEEP, '{"a":1}', '[{"channel":"sms"}]', '[1,2]', "null")


def _api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH, raise_server_exceptions=False)


def _status(svc, rid):
    r = svc.db.one("SELECT status, block_reason FROM reminders WHERE id=?", (rid,))
    return r["status"], r["block_reason"]


@pytest.mark.parametrize("junk", JUNK)
def test_approve_corrupt_payload_refused_and_cancelled(svc, junk):
    svc.sync()
    rids = svc.plan()
    svc.db.x("UPDATE reminders SET payload=? WHERE id=?", (junk, rids[0]))
    with pytest.raises(ValueError, match="פגומים"):
        svc.approve(rids[0], confirm_open=True, confirm_amount=True)
    assert _status(svc, rids[0]) == ("cancelled", "payload_corrupt")
    row = svc.db.one("SELECT actor, detail FROM audit WHERE action='reminder_payload_corrupt'")
    assert row and row["actor"] == "system" and '"approve"' in row["detail"]


@pytest.mark.parametrize("junk", JUNK[:3])
def test_approve_corrupt_payload_api_409_hebrew(svc, junk):
    svc.sync()
    rids = svc.plan()
    svc.db.x("UPDATE reminders SET payload=? WHERE id=?", (junk, rids[0]))
    api = _api(svc)
    r = api.post(f"/reminders/{rids[0]}/approve", json={"confirm_open": True, "confirm_amount": True})
    assert r.status_code == 409, (r.status_code, r.text[:200])
    assert r.json()["detail"] == REMINDER_CORRUPT_HE
    # ניסיון שני ⇒ «כבר לא ממתינה» (מבוטלת), לא שוב ביטול/רישום כפול ביומן
    r2 = api.post(f"/reminders/{rids[0]}/approve", json={"confirm_open": True, "confirm_amount": True})
    assert r2.status_code == 409
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='reminder_payload_corrupt'")["n"] == 1


def test_healthy_reminder_still_approves(svc):
    svc.sync()
    rids = svc.plan()
    svc.db.x("UPDATE reminders SET payload=? WHERE id=?", ("{bad", rids[0]))
    out = svc.approve(rids[1], confirm_open=True, confirm_amount=True)   # השכנה התקינה — ביט-זהה
    assert out["status"] == "approved"
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='reminder_payload_corrupt'")


def test_corrupt_refusal_does_not_send(svc):
    svc.sync()
    rids = svc.plan()
    svc.db.x("UPDATE reminders SET payload=? WHERE id=?", ("{bad", rids[0]))
    with pytest.raises(ValueError):
        svc.approve(rids[0], confirm_open=True, confirm_amount=True)
    mark = sent_mark(svc.sender.sent)
    svc.dispatch()
    assert _status(svc, rids[0])[0] == "cancelled"
    assert sent_since(svc.sender.sent, mark) == []   # שום תזכורת לא אושרה ⇒ שום דבר לא יצא


def test_reject_still_works_on_corrupt(svc):
    """הממשק מציע «דחייה» על תזכורת פגומה — הדחייה לא נוגעת ב-payload."""
    svc.sync()
    rids = svc.plan()
    svc.db.x("UPDATE reminders SET payload=? WHERE id=?", (DEEP, rids[0]))
    assert svc.reject(rids[0])["status"] == "rejected"


# ---------- ממשקים: ratchet-מקור ----------

def _ts_str(name: str) -> str:
    m = re.search(rf"export const {name} = '([^']+)'", API_TS)
    assert m, name
    return m.group(1)


def test_corrupt_text_identical_app_and_ui():
    want = _ts_str("REMINDER_CORRUPT")
    assert f'const PV_CORRUPT="{want}";' in UI
    label = re.search(r"payload_corrupt: '([^']+)'", API_TS).group(1)
    assert f'payload_corrupt:"{label}"' in UI


def test_ui_disables_approve_on_corrupt():
    assert '!HARD.includes(p.block_reason)&&!p.corrupt' in UI
    assert 'id="pvCorrupt"' in UI
    assert '${p.corrupt?"":`<div class="previews">' in UI


def test_app_disables_approve_on_corrupt():
    assert "!!pv && previewApprovable(pv) && blockKind" in MP
    assert 'data-testid="mp-corrupt"' in MP
    assert "export const previewApprovable" in API_TS


def test_settings_screen_shows_corrupt_settings():
    """מבקר 395 · JJJJJ (חלק ג׳): corrupt_settings (606) לא הוצג באף מסך."""
    st = (ROOT / "web/src/pages/Settings.tsx").read_text(encoding="utf-8")
    lib = (ROOT / "web/src/lib/settings.ts").read_text(encoding="utf-8")
    assert 'data-testid="settings-corrupt"' in st and "corruptSettingsText(server?.corrupt_settings)" in st
    assert "corrupt_settings?: string[]" in lib
