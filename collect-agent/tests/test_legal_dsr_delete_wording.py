"""מבקר 285ℹ️ (גבי משפט): בגבי **אין** מחיקה פרטנית ללקוח עם חוב (DPA 9.1ב, שאלה 35). לכן אף מסך לא אומר שסגירת בקשת
מחיקה «מאשרת שהמידע נמחק»: בעל העסק עלול למסור את זה ללקוח או לרשות, וזו טענה לא נכונה. במקום זה המסך אומר מה
נשמר ועד מתי (התממה 90 יום אחרי סגירת החוב, אלא שמירה משפטית). נבדק ב-/ui (ui.html) וב-/app (web, lib.check.ts)."""
from __future__ import annotations

from pathlib import Path

from app.policy import RETENTION_DAYS

ROOT = Path(__file__).resolve().parents[1]
SURFACES = (ROOT / "app" / "ui.html", ROOT / "web" / "src" / "components" / "DsrRegister.tsx",
            ROOT / "web" / "src" / "lib" / "dsr.ts")


def test_no_surface_claims_deletion_happened():
    for p in SURFACES:
        assert "מאשרת שהמידע נמחק" not in p.read_text("utf-8"), p.name


def test_deletion_rows_say_what_is_kept_and_until_when():
    ui = (ROOT / "app" / "ui.html").read_text("utf-8")
    lib = (ROOT / "web" / "src" / "lib" / "dsr.ts").read_text("utf-8")
    for text in (ui, lib):
        assert "לא מוחקת לקוח שיש לו חוב פתוח" in text
        assert f"{RETENTION_DAYS} יום" in text                     # תואם לקוד (purge_closed)
    assert 'r.kind==="deletion"' in ui and "data-dsr-delete-note" in ui


# ───────── מבקר 266ℹ️: מועד בקשה שחוצה מעבר לשעון קיץ — אותו יום במרשם ובהתראה ─────────
def test_due_date_same_day_across_dst_in_register_and_alert(svc, clock):
    from datetime import datetime, timedelta, timezone

    from app import dsr
    received = datetime(2027, 3, 10, 23, 30, tzinfo=timezone(timedelta(hours=2)))   # חורף, offset קבוע
    clock.now = datetime(2027, 3, 12, 10, 0, tzinfo=received.tzinfo)
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers LIMIT 1")["id"]
    rid = dsr.open_request(svc, cid, "deletion", "sms", received_at=received)
    row = svc.db.one("SELECT due_at FROM dsr WHERE id=?", (rid,))
    due_local = datetime.fromisoformat(row["due_at"]).astimezone(dsr.TZ).date().isoformat()
    alert = svc.db.one("SELECT body FROM messages WHERE intent='dsr' AND message_id=?", (f"dsr:{rid}:open",))
    assert due_local == "2027-04-09", row["due_at"]                 # 30 ימי לוח מ-10.3, לא 10.4
    assert "2027-04-09" in alert["body"]                             # ההתראה = המרשם


# ───────── מבקר 260ℹ️: הנוסח בייצוא העסקי מדויק לגבי צד שלישי ─────────
def test_business_export_note_matches_what_is_exported(svc, monkeypatch):
    svc.sync()
    svc.inbound("sms", "0501234567", "טעות במספר, אני לא מכיר את דנה")      # זר כותב
    out = svc.business_export()
    note = out["note"]
    assert "אינם כלולים" not in note or "מספר שגוי" not in note.split("אינם כלולים")[0]   # לא טוען שהודעת הזר הושמטה
    assert "ההודעות עצמן כלולות" in note
    # מה שהנוסח אומר שמוסתר — באמת מוסתר
    for c in out["customers"]:
        assert "blocked_phone" not in c and "blocked_email" not in c
    assert any("טעות במספר" in (m.get("body") or "") for m in out["messages"])   # ומה שאומר שכלול — כלול
