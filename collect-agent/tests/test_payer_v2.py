"""עמוד החייב v2 (/pay/{code}) + KPI עשירים וגרף הגבייה בדשבורד."""
from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_flow import first_cycle


def _code(api, svc):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    sms = next(m for m in api.get("/outbox").json()["messages"] if m["channel"] == "sms")
    return sms["body"].split("/p/")[1].split()[0]


def _api(svc, tmp_path=None):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_payer_api_is_public_and_minimal(svc):
    api = _api(svc)
    code = _code(api, svc)
    pub = TestClient(create_app(svc, owner_token=OWNER_TOKEN))      # בלי טוקן בעלים
    v = pub.get(f"/api/pay/{code}").json()
    assert v["number"] == "1001" and v["amount_agorot"] == 120000 and v["open"] is True
    # review חור 4: כפתור ניטרלי אחד + הדומיין המדויק של היעד (בלי Bit/Apple — סימני מסחר)
    assert v["methods"] == ["page"] and v["dry_run"] is True
    assert v["pay_host"] == "www.greeninvoice.co.il" and v["pay_provider"] == "חשבונית ירוקה"
    # מנהל 1020: הקוד האקראי עצמו חוזר בתשובה ועלול להכיל «972» / «050» במקרה (נכשל פעם בשער ה-push) — מוציאים אותו
    flat = str(v).replace(code, "")
    for leak in ("050", "972", "@example.com", "unsub", "_cust", "phone", "email"):
        assert leak not in flat, leak                                  # בלי פרטי קשר/טוקן הסרה
    assert pub.get("/api/pay/nope").status_code == 404


def test_payer_api_carries_privacy_texts(svc):
    """ר-13 (מבקר: Pay.tsx בלי פרטיות): עמוד ה-web מקבל את אותם טקסטים כמו /p — בעל השליטה הוא העסק,
    שמירה 90 יום, דרך לעיון/מחיקה, ותווית «טיוטה לעו״ד». מקור יחיד: legal.privacy_points."""
    api = _api(svc)
    code = _code(api, svc)
    v = TestClient(create_app(svc, owner_token=OWNER_TOKEN)).get(f"/api/pay/{code}").json()
    lg = v["legal"]
    assert v["business"] in lg["why"] and "אינה הודעה פרסומית" in lg["why"]
    assert v["business"] in lg["controller"] and "90 יום" in lg["retention"]
    assert "למחיקה" in lg["contact"] and "טיוטה" in lg["label"]
    assert all("<" not in t for t in lg.values())                    # טקסט נקי, בלי HTML


def test_payer_go_redirects_only_to_verified_link(svc):
    api = _api(svc)
    code = _code(api, svc)
    pub = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    r = pub.get(f"/pay/{code}/go?method=page", follow_redirects=False)
    # עמוד התשלום של העסק (review חור 3: לא נוצר דף תשלום/קבלה ב-GI)
    assert r.status_code == 302 and r.headers["location"].startswith(
        "https://www.greeninvoice.co.il/pay/studio")
    for m in ("paypal", "bit", "apple_pay"):   # review חור 4: אין יותר כפתורי מותג
        assert pub.get(f"/pay/{code}/go?method={m}", follow_redirects=False).status_code == 409
    assert pub.get(f"/pay/{code}/go", follow_redirects=False).status_code == 302   # ברירת מחדל
    assert svc.db.one("SELECT 1 FROM audit WHERE action='pay_click' AND detail LIKE '%page%'")


def test_payer_actions_paid_plan_stop(svc):
    api = _api(svc)
    code = _code(api, svc)
    pub = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    assert pub.post(f"/api/pay/{code}/hack").status_code == 400
    r = pub.post(f"/api/pay/{code}/plan", json={"installments": 3}).json()
    assert r == {"action": "plan", "ok": True}
    assert api.get("/plans").json()                                  # הצעת פריסה לאישור הבעלים
    assert pub.post(f"/api/pay/{code}/stop").json()["ok"]
    assert pub.get(f"/api/pay/{code}").json()["opted_out"] is True


def test_pay_page_serves_spa_with_base_or_falls_back(svc, tmp_path, monkeypatch):
    api = _api(svc)
    code = _code(api, svc)
    monkeypatch.setenv("WEB_DIST", str(tmp_path / "none"))
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    r = c.get(f"/pay/{code}", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == f"/p/{code}"   # בלי build ⇒ עמוד השרת
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html><head><title>x</title></head><body></body></html>")
    monkeypatch.setenv("WEB_DIST", str(dist))
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    r = c.get(f"/pay/{code}")
    assert r.status_code == 200 and '<base href="/app/">' in r.text
    assert r.headers["x-robots-tag"] == "noindex"
    assert c.get("/pay/nope").status_code == 404


def test_dashboard_rich_kpis_and_weekly_series(svc, fake_gi, clock):
    api = _api(svc)
    _code(api, svc)
    api.post("/inbound", json={"sender": "050-1234567", "text": "איך משלמים?"})
    clock.now += timedelta(days=1)
    fake_gi.docs = [d for d in fake_gi.docs if d["id"] != "doc2"]     # יוסי שילם
    api.post("/sync")
    d = api.get("/dashboard").json()
    t = d["totals"]
    assert t["collected_agorot"] == 120000 and t["open_agorot"] == 120000
    assert t["recovery_rate_pct"] == 50 and t["reminders_sent"] == 1
    assert t["customers_messaged"] == 1 and t["reply_rate_pct"] == 100
    assert t["avg_days_overdue"] > 0 and "at_risk_agorot" in t
    s = d["series"]
    assert len(s) == 8 and sum(w["collected_agorot"] for w in s) == 120000 and s[-1]["count"] == 1
