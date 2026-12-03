"""גבי מבקר סבב 377 · VVVV 🟠 — מרוץ «חידוש» של עובד/ת מול השהיית-בעלים (תחום: מקביליות 2 משתמשים).

`app/main.py` → `resume` בודק `paused_reason in OWNER_HOLDS` על קריאה **אחת**, ואז `svc.resume_customer` קורא
**שוב** ומבצע השוואה-והחלפה מול הקריאה השנייה שלו. בעל העסק שמסמן «נפטר/ה» (`/hold`) בין שתי הקריאות ⇒
השער רואה השהיה רגילה, השירות רואה «deceased» ומוחק אותה ⇒ עובד/ת ביטל/ה השהיית-בעלים (191א) ותזכורות
חוזרות למשפחת נפטר/ת. ה-handlers סינכרוניים ⇒ רצים במקביל ב-threadpool; כאן השזירה דטרמיניסטית.
"""
import pytest

from tests.test_critic_round344_team_concurrency import _api  # noqa: F401


@pytest.mark.xfail(strict=True, reason="VVVV: השער ב-main ושה-CAS בשירות קוראים מצב שונה")
def test_staff_resume_cannot_clear_owner_hold_set_mid_request(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    o, s = hdr("owner"), hdr("staff")
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    svc.db.x("UPDATE customers SET paused_reason='distress' WHERE id=?", (cid,))   # השהיה שעובד/ת רשאי/ת לחדש
    real = svc.resume_customer

    def owner_lands_first(customer_id, actor="owner"):
        assert api.post(f"/customers/{cid}/hold", json={"reason": "deceased"}, headers=o).status_code == 200
        return real(customer_id, actor)
    monkeypatch.setattr(svc, "resume_customer", owner_lands_first)
    api.post(f"/customers/{cid}/resume", headers=s)
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] == "deceased"
