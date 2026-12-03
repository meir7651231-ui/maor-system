"""מנהל 597 — סגירת BBBBB (מבקר 385): קלט שבור בעמוד התשלום הציבורי לא מפיל ל-500 ולא חושף הודעות Python."""
from __future__ import annotations

from app.main import _installments, _public_err
from tests.test_critic_round350_customer_pages import _links

FORM = {"content-type": "application/x-www-form-urlencoded"}


def test_installments_parser():
    assert _installments("3") == 3 and _installments("12") == 12 and _installments(6) == 6
    for bad in ("²", "٣", "", None, "1234", "9" * 5000, "-1", " 3", True, False, 10**9, -2, 3.5, [3]):
        assert _installments(bad) is None, bad


def test_public_err_hides_python_text():
    assert _public_err(ValueError("פעולה לא מוכרת")) == "פעולה לא מוכרת"
    msg = _public_err(ValueError("invalid literal for int() with base 10: '²'"))
    assert "int()" not in msg and "בעל העסק" in msg


def test_valid_plan_still_works(svc, fake_gi):
    api, codes, _ = _links(svc)
    r = api.post(f"/p/{codes[0]}/plan", content=b"n=3", headers=FORM, follow_redirects=False)
    assert r.status_code == 303
    r = api.post(f"/api/pay/{codes[1]}/plan", json={"installments": 3})
    assert r.status_code == 200 and r.json()["action"] == "plan"


def test_non_dict_json_body_not_500(svc, fake_gi):
    api, codes, _ = _links(svc)
    r = api.post(f"/api/pay/{codes[0]}/plan", json=["x"])
    assert r.status_code < 500
