"""מבקר 333ℹ️ · הכרעת Grok 21.12 (הנוסח ללקוח): «אשלם ביום חמישי» (13.11), חמישי עבר בלי תשלום ⇒ התזכורת הבאה הייתה
«תזכורת ידידותית» גנרית שלא מזכירה את ההבטחה. עכשיו — בתזכורת הראשונה שאחרי הבטחה שפגה (אותו תנאי של האות
`promise_lapsed` לבעלים): «שלום {name}, ציינת שתוכל/י לשלם עד {date} — רק מוודאים שהכול בסדר» + קישור.
כללים: SMS ≤2 חלקים עם הוראת הפסקה, מראה אנגלית, נוסח מאוחד לכמה חשבוניות, בלי «חוב»/איום/שיווק, בגרסת הנוסחים
(ר-12). «תזכורת אוטומטית אחרונה» לא מוחלפת. תזכורת שנייה אחרי הפקיעה — רגילה.
"""
import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import compliance, templates
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import _promise_then_lapse
from tests.test_units import sms_segments

LAPSED = (templates.PROMISE_LAPSED, templates.PROMISE_LAPSED_MULTI, templates.PROMISE_LAPSED_EN,
          templates.PROMISE_LAPSED_MULTI_EN)


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


# ── התבניות ──
@pytest.mark.parametrize("lang", ["he", "en"])
@pytest.mark.parametrize("two_way", [False, True])
@pytest.mark.parametrize("multi", [False, True])
def test_sms_two_segments_with_stop(lang, two_way, multi):
    base = dict(biz="סטודיו מאיר" if lang == "he" else "Studio Meir", name="אלכסנדרה" if lang == "he" else
                "Alexandra", currency="ILS", link="x", unsub="u", short="https://gabi.co.il/p/Ab3dE9x",
                two_way=two_way, lang=lang)
    if multi:
        f = templates.fields_multi(invoices=[("10234", 9_999_999), ("10235", 5_000)], **base)
        st = templates.lapsed_step((templates.STEPS_MULTI_EN if lang == "en" else templates.STEPS_MULTI)[0], lang=lang)
    else:
        f = templates.fields(num="10234", amount_agorot=9_999_999, **base)
        st = templates.lapsed_step((templates.STEPS_EN if lang == "en" else templates.STEPS)[0], lang=lang)
    f["date"] = "30.11"
    sms = templates.render_sms(st, f)
    assert sms_segments(sms)["segments"] <= 2, (len(sms), sms)
    assert f["stop"] in sms and f["short"] in sms and sms.startswith(f["biz"] + ":")
    assert "30.11" in sms


def test_english_mirror_same_placeholders():
    ph = re.compile(r"\{(\w+)\}")
    for he, en in ((templates.PROMISE_LAPSED, templates.PROMISE_LAPSED_EN),
                   (templates.PROMISE_LAPSED_MULTI, templates.PROMISE_LAPSED_MULTI_EN)):
        for fld in he.__dict__:
            if fld != "key":
                assert set(ph.findall(getattr(he, fld))) == set(ph.findall(getattr(en, fld))), fld


def test_no_debt_threat_marketing_and_compliance():
    for st in LAPSED:
        txt = " ".join(v for k, v in st.__dict__.items() if k != "key")
        assert "חוב" not in txt and "debt" not in txt.lower()
        for bad in templates.MARKETING_WORDS + templates.THREAT_WORDS:
            assert bad not in txt
    f = templates.fields(biz="סטודיו מאיר", name="דנה כהן", num="1001", amount_agorot=120000, currency="ILS",
                         link="https://pay.example/p", unsub="https://pay.example/u", short="https://g.example/p/x")
    f["date"] = "13.11"
    for key in templates.PROMISE_LAPSED_STEPS:
        st = templates.lapsed_step(next(s for s in templates.STEPS if s.key == key))
        assert st.key == key
        sms = templates.render_sms(st, f)
        assert not compliance.violations(sms, compliance.Rules(
            business="סטודיו מאיר", payment_link=f["short"], doc_numbers=("1001",),
            max_sms_chars=templates.SMS_HARD_MAX, allow_debt_word=templates.debt_word_allowed(st.key))), sms


def test_final_step_not_replaced():
    assert templates.lapsed_step(templates.STEPS[2]) is templates.STEPS[2]


def test_in_template_version(monkeypatch):
    before = templates.template_version()
    monkeypatch.setattr(templates, "PROMISE_LAPSED", templates.Step("promise_lapsed", "x {stop}", "s", "e"))
    assert templates.template_version() != before


# ── מקצה לקצה ──
def test_first_reminder_after_lapse_uses_wording_email_too(api, svc, clock):
    rid = _promise_then_lapse(api, svc, clock)
    r = svc._reminder(rid)
    assert "ציינת שתוכל/י לשלם עד 12.11 — רק מוודאים שהכול בסדר" in r["body"]
    assert r["step"] in (0, 1)


def test_second_reminder_after_lapse_is_regular(api, svc, clock):
    rid = _promise_then_lapse(api, svc, clock)
    api.post(f"/reminders/{rid}/approve")
    api.post("/dispatch")
    assert svc._reminder(rid)["sent_at"]
    clock.now += timedelta(days=10)
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine and all("ציינת" not in svc._reminder(i)["body"] for i in mine)


def test_other_customers_regular_wording(api, svc, clock):
    _promise_then_lapse(api, svc, clock)
    others = [r for r in svc.db.q("SELECT r.body FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                                  "WHERE i.customer_id<>1 AND r.status='pending_approval'")]
    assert others and all("ציינת" not in r["body"] for r in others)
