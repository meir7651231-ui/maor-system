"""מנהל 631 — «הבא» 2 של 630: קישור /p (ו-/pay, /api/pay) שיצא ללקוח שסומן אחר כך ר-6 / מצוקה.

313 הסתיר תשלום/פריסה/«שילמתי», אבל העמוד עדיין הציג **בגדול** את הסכום (וסכום+מועד לכל חשבונית ברשימה
המאוחדת) — בזמן ש-625 חוסם כל סכום/יתרה בנוסח שבעל העסק שולח ללקוח מסומן. עכשיו השרת לא מחזיר סכום/מועד
ללקוח מסומן (landing + payer_view) והעמודים לא מציירים שורת סכום. בלי סימון / אחרי «חידוש» ⇒ ביט-זהה."""
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN


def _code(svc):
    svc.sync()
    return svc._short_code(svc._invoice(svc.db.one("SELECT id FROM invoices WHERE customer_id=1")["id"]))


def _amount_text(svc):
    inv = svc.db.one("SELECT amount_agorot, currency FROM invoices WHERE customer_id=1")
    from app import templates
    return templates.fmt_amount(inv["amount_agorot"], inv["currency"])


@pytest.mark.parametrize("reason", ["minor", "deceased", "insolvency"])
def test_held_landing_has_no_amount(svc, reason):
    code = _code(svc)
    svc.set_hold(1, reason)
    info = svc.landing(code)
    assert info["held"] and info["amount"] == "" and info["total"] == "" and info["total_agorot"] == 0
    assert info["due"] is None
    assert all(i["amount"] == "" and i["amount_agorot"] == 0 and i["due"] is None for i in info["invoices"])
    v = svc.payer_view(code)
    assert v["amount"] == "" and v["amount_agorot"] == 0 and v["total"] == "" and v["due"] is None


def test_distress_landing_has_no_amount(svc):
    code = _code(svc)
    svc.inbound("sms", "0501234567", "אני במצב קשה מאוד, אין לי כוח לחיות")
    assert svc.landing(code)["amount"] == ""


def test_http_held_pages_show_no_amount(svc):
    code = _code(svc)
    amt = _amount_text(svc)
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    assert amt in c.get(f"/p/{code}").text   # בקרה: לפני הסימון הסכום מוצג
    svc.set_hold(1, "minor")
    html = c.get(f"/p/{code}").text
    assert 'data-testid="landing-held"' in html
    assert amt not in html and 'class="amt"' not in html
    api = c.get(f"/api/pay/{code}").json()
    assert api["held"] is True and api["amount"] == "" and api["amount_agorot"] == 0
    assert amt not in str(api)


def test_control_resume_restores_amount(svc):
    code = _code(svc)
    amt = _amount_text(svc)
    svc.set_hold(1, "minor")
    svc.resume_customer(1)
    info = svc.landing(code)
    assert not info["held"] and info["amount"] == amt and info["total"]
    assert svc.payer_view(code)["amount_agorot"] > 0


def test_control_soft_pause_keeps_amount(svc):
    code = _code(svc)
    svc.inbound("sms", "0501234567", "אשלם ביום חמישי")
    assert svc.landing(code)["amount"] == _amount_text(svc)


def test_source_guard_pay_tsx_hides_empty_amount():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "web/src/pages/Pay.tsx").read_text(encoding="utf-8")
    assert "{v.amount && <div" in src and "{v.total && <div" in src and "{i.amount && <b" in src
