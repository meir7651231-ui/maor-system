"""מנהל 634: מסך «יומן פעולות» (web/src/pages/AuditLog.tsx) קורא את GET /audit.

ratchet: כל מפתח ב-AUDIT_LABEL (web/src/lib/auditLog.ts) הוא קוד-פעולה שהשרת באמת רושם — תווית לקוד
שלא קיים (שגיאת כתיב / פעולה ששונה שמה) הייתה מסתירה את השינוי. ובדיקת החוזה: השורות שהמסך מצפה להן
(id/at/actor/action/detail), overrides כמערך ב-detail, ו-?all=1 לבעלים בלבד.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _server_src() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "app").rglob("*.py"))


def _labels() -> list[str]:
    ts = (ROOT / "web/src/lib/auditLog.ts").read_text(encoding="utf-8")
    body = ts.split("export const AUDIT_LABEL", 1)[1].split("};", 1)[0]
    return re.findall(r"\b([a-z_0-9]+):\s*'", body)


def test_every_label_is_a_real_server_action():
    src = _server_src()
    labels = _labels()
    assert len(labels) >= 40
    missing = sorted(k for k in labels if f'"{k}"' not in src)
    assert not missing, f"תוויות לקודים שהשרת לא רושם: {missing}"


def test_screen_contract_with_server(svc):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import OWNER_TOKEN
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    h = {"Authorization": "Bearer " + OWNER_TOKEN}
    svc.audit("owner", "draft_approved", {"draft": 1, "overrides": ["hold"]})
    rows = c.get("/audit", headers=h).json()
    r = next(x for x in rows if x["action"] == "draft_approved")
    assert {"id", "at", "actor", "action", "detail"} <= set(r)
    assert json.loads(r["detail"])["overrides"] == ["hold"]
    assert re.match(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", r["at"])   # auditLog.ts ddmmhhmm
    assert c.get("/audit?all=1", headers=h).status_code == 200      # בעלים ⇒ היומן המלא
    assert any(x["action"] == "audit_export" for x in c.get("/audit", headers=h).json())


def test_mgr635_customer_keys_in_audit_detail():
    """מנהל 635: הסינון «פעולות על לקוח» (auditCustomers ב-auditLog.ts) מזהה customer / customer_id / customers.
    ratchet: אף קריאת audit בשרת לא רושמת לקוח במפתח אחר (cid / customer_ids / client) — אחרת הפעולה נעלמת מהסינון."""
    src = _server_src()
    calls = re.findall(r"\.audit\([^\n]*", src)
    assert len(calls) > 100
    bad = [c for c in calls if re.search(r'"(cid|customer_ids|client|client_id|cust)":', c)]
    assert not bad, bad
    ts = (ROOT / "web/src/lib/auditLog.ts").read_text(encoding="utf-8")
    for k in ("'customer'", "'customer_id'", "d.customers"):
        assert k in ts
