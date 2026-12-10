"""מנהל 755 · «טופל» שסורב מוצג כסירוב בשני הממשקים (frontend, «הבא» של 754).

השרת מסרב ל«טופל» ב-200 עם `done: false` + `reason` (עצירת שחזור 177א · מייל חוזר 192 · בדיקת זיכוי 754). כרטיס
`credit_review` הוא היחיד מהשלושה שמציג כפתור «✓ טופל» רגיל — ושני הממשקים התעלמו מהגוף: `/app/` הציג «סומן כטופל»,
ו-`/ui` גם הוריד את הכרטיס מהמסך עד הרענון הבא. בעל העסק חשב שסגר, והלקוח נשאר מושהה.
התיקון: `web/src/lib/failure.ts` → `doneRefusal` (טהור) + `Dashboard.tsx` → `act`; `app/ui.html` → מאזין `#niList`.
ההתנהגות בדפדפן נבדקת ב-`web/e2e/done-refused.mjs`; כאן: החוזה ב-HTTP + הגנות-מקור.
"""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_credit_netting_and_plan_total import _admin, _doc, _svc

ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
DASH = (ROOT / "web" / "src" / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
FAILURE = (ROOT / "web" / "src" / "lib" / "failure.ts").read_text(encoding="utf-8")


def test_http_refusal_is_200_with_done_false_and_hebrew_reason(clock):
    """החוזה שהממשקים נשענים עליו: סירוב «טופל» על credit_review הוא 200 (לא 4xx) עם done=false ו-reason."""
    svc, mock = _svc(clock, [_doc(1)])
    _admin(mock, "/_mock/documents/doc1/credit", {"amount": 300, "link": False})
    svc.sync()
    card = svc.db.one("SELECT id FROM messages WHERE intent='credit_review' AND needs_owner=1")["id"]
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    r = api.post(f"/owner/inbox/{card}/done")
    assert r.status_code == 200
    body = r.json()
    assert body["done"] is False and body["credit_review"] is True
    assert "חידוש" in body["reason"]
    assert any(m["id"] == card for m in api.get("/owner/inbox").json()), "הכרטיס ירד למרות הסירוב"


def test_ui_html_checks_done_false_before_removing_card():
    """הגנת-מקור: ב-/ui בדיקת done===false קודמת להסרת הכרטיס מהרשימה ול«סומן כטופל»."""
    a = UI.index("/owner/inbox/${encodeURIComponent(id)}/done")
    refuse, remove = UI.index("r.done===false", a), UI.index("niItems=niItems.filter", a)
    said = UI.index("סומן כטופל", a)
    assert a < refuse < remove < said
    assert "r.reason" in UI[refuse:remove] and "return" in UI[refuse:remove]


def test_app_dashboard_act_shows_refusal_instead_of_success_toast():
    """הגנת-מקור: ב-/app/ `act` בודק doneRefusal לפני ה-toast של ההצלחה, ומציג אותו כ«לא בוצע»."""
    a = DASH.index("const act = async")
    body = DASH[a:DASH.index("};", DASH.index("showToast(", a))]
    assert body.index("doneRefusal(res)") < body.index("showToast(")
    assert "showFail(failPrefix('לא בוצע', refused))" in body
    assert "export function doneRefusal" in FAILURE and "x.done !== false" in FAILURE
