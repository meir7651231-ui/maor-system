"""מנהל 596 («הבא (3)» של 593–595): «נסגרה בינתיים» בכרטיס אישור הרשימה.

השרת (591) מחזיר `already_closed` — חשבוניות שנסגרו בין הצגת הרשימה לאישור. שני הממשקים (/ui ו-/app) התעלמו
מהשדה וספרו אותן כ«נשמר: N פתוחות / סומנו כשולמו» ⇒ בעל העסק חשב שהסימון נרשם. עכשיו: לא נספרות ומוצגות במספרן.
"""
from __future__ import annotations

import re
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / "app" / "ui.html"


def _iid(s, num="1001"):
    return s.db.one("SELECT id FROM invoices WHERE number=?", (num,))["id"]


def test_already_closed_survives_open_list_merge(svc):
    """התשובה = done ∪ open_list(); open_list לא מחזיר already_closed ⇒ השדה מגיע ללקוח (ולא נדרס)."""
    svc.sync()
    iid = _iid(svc)
    assert "already_closed" not in svc.open_list()
    out = svc.confirm_open_list([iid], [])
    assert out["already_closed"] == []
    assert {"pending", "enabled", "planned"} <= set(out)


def test_ui_html_uses_already_closed():
    src = UI.read_text(encoding="utf-8")
    block = src[src.index('$("#olOk").onclick'):]
    block = block[:block.index("finally{olBusy=false")]
    assert "const r=await api(\"/open-list/confirm\"" in block
    assert "r.already_closed" in block
    # הספירה בניכוי מה שנסגר — לא open.length/paid.length גולמיים
    assert "נשמר: ${so} פתוחות" in block and "${sp} סומנו כשולמו" in block
    assert not re.search(r"נשמר: \$\{open\.length\}", block)
    assert "נסגרו בינתיים במקום אחר ולא שונו" in block
