"""מנהל 791 (מבקר 527 VVVVVVVVVV): חשבונית שעברה ב-CSV ללקוח אחר וחזרה ⇒ הקישור /p/ של הנמען המקורי חי שוב.

הבאג: `_moved_landing` לא בדק אם החשבונית חזרה ל-`from` ⇒ 409 בתשלום וכרטיס «עברה ללקוח/ה אחר/ת» בזמן שהחוב
שוב על שמו. התיקון: `_returned_invoice` — החשבונית עכשיו אצל ה-`from` של המעבר שבו הקוד יצא, והקודים של אותו
לקוח לא בוטלו מאז ⇒ העמוד מתנהג כקישור רגיל. השומרים כאן: מה ש**לא** חוזר לחיים.
"""
from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import OWNER_TOKEN
from tests.test_critic_round239_inherited_optout import DANA, MICHAL, _row, _sent_to_dana


def _code(svc):
    return svc.db.one("SELECT short_code FROM invoices WHERE number='9001'")["short_code"]


def _back(svc, clock):
    _sent_to_dana(svc, clock)
    code = _code(svc)
    clock.now += timedelta(hours=1)
    svc.import_csv(_row("מיכל לוי", MICHAL))
    clock.now += timedelta(hours=1)
    svc.import_csv(_row("דנה כהן", DANA))
    dana = svc.db.one("SELECT id FROM customers WHERE phone=?", (DANA,))["id"]
    return code, dana


def _api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})))


def test_moved_back_pay_redirects(svc, clock):
    code, _ = _back(svc, clock)
    info = svc.landing(code)
    assert info["open"] is True and info["pay_url"] and info["number"] == "9001"
    assert _api(svc).get(f"/p/{code}/pay", follow_redirects=False).status_code == 302


def test_moved_back_paid_claim_reaches_dana(svc, clock):
    code, dana = _back(svc, clock)
    assert _api(svc).post(f"/p/{code}/paid", data={}, follow_redirects=False).status_code == 303
    assert svc.db.one("SELECT 1 FROM messages WHERE customer_id=? AND direction='in' AND channel='web'", (dana,))
    assert not svc.db.q("SELECT 1 FROM messages WHERE intent='landing_moved'")


def test_moved_back_stop_removes_dana_only(svc, clock):
    code, dana = _back(svc, clock)
    svc.landing_action(code, "stop")
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (dana,))["opted_out"] == 1
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone=?", (MICHAL,))["opted_out"] == 0


def test_moved_back_payer_view(svc, clock):
    code, _ = _back(svc, clock)
    v = svc.payer_view(code)
    assert v["open"] is True and v["can_pay"] and v["currency"]


def test_moved_again_old_link_dead(svc, clock):
    """דנה ⇒ מיכל ⇒ דנה ⇒ מיכל: הקישור הראשון של דנה שוב מת."""
    code, _ = _back(svc, clock)
    clock.now += timedelta(hours=1)
    svc.import_csv(_row("מיכל לוי", MICHAL))
    info = svc.landing(code)
    assert info["open"] is False and info.get("moved")
    assert _api(svc).get(f"/p/{code}/pay", follow_redirects=False).status_code == 409


def test_revoked_after_return_stays_dead(svc, clock):
    """163: אחרי החזרה התברר שהכתובת של דנה שגויה ⇒ הקודים בוטלו ⇒ הקישור הישן לא חוזר לחיים אצל זר."""
    code, dana = _back(svc, clock)
    svc.revoke_short_codes(dana, "wrong_number")
    info = svc.landing(code)
    assert info["open"] is False and info.get("moved") and info["pay_url"] is None
    assert svc.db.one("SELECT 1 FROM audit WHERE action='short_codes_revoked'")


def test_revoke_without_codes_or_moves_not_audited(svc, clock):
    """שומר: לקוח בלי קוד חי ובלי מעבר ⇒ אין audit ביטול (ההתנהגות הקודמת)."""
    _sent_to_dana(svc, clock)
    dana = svc.db.one("SELECT id FROM customers WHERE phone=?", (DANA,))["id"]
    assert svc.revoke_short_codes(dana, "wrong_number") == 1
    n = svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='short_codes_revoked'")["n"]
    assert svc.revoke_short_codes(dana, "wrong_number") == 0
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='short_codes_revoked'")["n"] == n


def test_purged_after_return_is_404(svc, clock):
    code, _ = _back(svc, clock)
    svc.db.x("UPDATE invoices SET purged_at='2026-12-12T00:00:00' WHERE number='9001'")
    assert _api(svc).get(f"/p/{code}").status_code == 404
