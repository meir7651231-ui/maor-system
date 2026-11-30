"""מנהל 520 (מבקר 330🟡 FF): כרטיסי מערכת לבעל העסק (DLR «SMS לא נמסר», email bounce) ושגיאת האישור no_contact
אמרו «בחשבונית ירוקה» קבוע — גם בעסק CSV/iCount/רווחית/EZcount. עכשיו:
  · `/owner/inbox` ממפה את גוף השורות direction='system' בקריאה דרך `source_wording` (כמו owner_actions, 490)
    ⇒ גם כרטיסים ישנים וגם עסק שהחליף מקור מקבלים את שם המקור הנוכחי;
  · טקסט שהלקוח כתב (direction='in') לא משוכתב;
  · שגיאת no_contact באישור — שם המקור של העסק;
  · חשבונית ירוקה ⇒ ביט-זהה.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_morning import CSV

APP = Path(__file__).resolve().parents[1] / "app"
BOUNCE = ("המייל ללקוח חזר (הכתובת לא קיימת או חסומה). מיילים לכתובת הזו נעצרו; SMS ממשיך. "
          "אחרי תיקון הכתובת בחשבונית ירוקה המיילים יחזרו לכתובת החדשה.")


def _seed(svc, system):
    object.__setattr__(svc.s, "source_system", system)
    svc.import_csv(CSV.encode())
    cid = svc.db.one("SELECT id FROM customers ORDER BY id")["id"]
    now = "2026-11-30T10:00:00+02:00"
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at)"
             " VALUES(?,'system','email',?,'email_bounced',1,?)", (cid, BOUNCE, now))
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at)"
             " VALUES(?,'in','sms',?,'unknown',1,?)", (cid, "שילמתי בחשבונית ירוקה אתמול", now))
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    return {r["direction"]: r["body"] for r in api.get("/owner/inbox", headers=AUTH).json()}


@pytest.mark.parametrize(("system", "want"), [("csv", "במערכת החשבוניות שלכם"), ("icount", "ב-iCount"),
                                              ("rivhit", "ברווחית"), ("ezcount", "ב-EZcount")])
def test_bounce_card_names_business_source(svc, system, want):
    bodies = _seed(svc, system)
    assert "חשבונית ירוקה" not in bodies["system"] and want in bodies["system"], bodies["system"]


def test_customer_text_not_rewritten(svc):
    assert _seed(svc, "csv")["in"] == "שילמתי בחשבונית ירוקה אתמול"


def test_greeninvoice_bit_identical(svc):
    assert _seed(svc, "greeninvoice")["system"] == BOUNCE


def test_stored_body_untouched(svc):
    _seed(svc, "csv")
    assert svc.db.one("SELECT body FROM messages WHERE intent='email_bounced'")["body"] == BOUNCE


def test_no_contact_error_names_business_source(svc):
    object.__setattr__(svc.s, "source_system", "csv")
    svc._switch_source("csv")
    svc.import_csv(CSV.encode())
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    rid = svc.plan()[0]
    svc.db.x("UPDATE reminders SET block_reason='no_contact' WHERE id=?", (rid,))
    with pytest.raises(ValueError) as e:
        svc.approve(rid, confirm_open=True)
    msg = str(e.value)
    assert "אין נייד או מייל" in msg and "חשבונית ירוקה" not in msg and "במערכת החשבוניות שלכם" in msg, msg


def test_source_guard():
    main = (APP / "main.py").read_text(encoding="utf-8")
    block = main[main.index("def owner_inbox"):main.index("def owner_inbox_done")]
    assert "source_wording" in block and "direction" in block
    svc = (APP / "service.py").read_text(encoding="utf-8")
    i = svc.index('"no_contact": ')
    assert "source_wording(" in svc[i:i + 80]
