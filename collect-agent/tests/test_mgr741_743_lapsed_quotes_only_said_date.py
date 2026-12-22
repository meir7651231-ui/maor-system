"""מבקר 741 (HHHHHHHHHHHHHHHHHHH) + 743 (JJJJJJJJJJJJJJJJJJJ) · הכרעת Grok 22.12: נוסח ההבטחה שפגה מצטט {date} **רק**
כשהלקוח/ה נקב/ה בתאריך מפורש — לעולם לא סוף-ההשהיה (תאריך+1), התקרה (max_defer_days) או ברירת-המחדל של «עד מתי?».
בלי תאריך מפורש ⇒ נוסח עדין בלי תאריך («בהמשך להודעתך על התשלום — רק מוודאים שהכול בסדר»).
התאריך נלקח מ-audit `promise_said` (נרשם בהבטחה מתוארכת בתוך התקרה, או כשבעל העסק אישר את המועד המבוקש).
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import templates
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle
from tests.test_units import sms_segments

NODATE = "בהמשך להודעתך על התשלום — רק מוודאים שהכול בסדר"


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _promise(api, text):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    r = api.post("/inbound", json={"sender": "0501234567", "text": text}).json()
    assert r["intent"] == "promise"


def _next_body(api, svc, clock, days):
    clock.now += timedelta(days=days)
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine
    return svc._reminder(mine[0])["body"]


@pytest.mark.parametrize("text", ["אשלם", "I'll pay soon", "אשלם אחרי חנוכה"])
def test_undated_gets_gentle_text_without_date(api, svc, clock, text):
    _promise(api, text)
    body = _next_body(api, svc, clock, 8)
    assert NODATE in body and "ציינת" not in body, body


def test_said_date_quoted_not_pause_end(api, svc, clock):
    _promise(api, "אשלם ביום חמישי")   # היום 8.11 ⇒ 12.11; ההשהיה עד 13.11
    body = _next_body(api, svc, clock, 8)
    assert "ציינת שתוכל/י לשלם עד 12.11 " in body and "13.11" not in body, body


def test_over_limit_not_approved_no_date(api, svc, clock):
    _promise(api, "אשלם ב-30.11")
    body = _next_body(api, svc, clock, 16)
    assert NODATE in body and "ציינת" not in body and "23.11" not in body, body


def test_over_limit_approved_quotes_requested_date(api, svc, clock):
    _promise(api, "אשלם ב-30.11")
    svc.decide_promise_request(1, True)
    body = _next_body(api, svc, clock, 25)   # 3.12 — אחרי 30.11 (+יום חסד)
    assert "ציינת שתוכל/י לשלם עד 30.11 " in body, body


def test_promise_said_audit_only_for_explicit(api, svc, clock):
    _promise(api, "אשלם")
    # מבקר 752: גם הבטחה בלי תאריך נרשמת — said=null (ההבטחה האחרונה קובעת ומבטלת תאריך קודם)
    rows = svc.db.q("SELECT json_extract(detail,'$.said') s FROM audit WHERE action='promise_said'")
    assert [r["s"] for r in rows] == [None]


@pytest.mark.parametrize("lang", ["he", "en"])
@pytest.mark.parametrize("multi", [False, True])
def test_nodate_templates_two_segments_stop_no_date(lang, multi):
    base = dict(biz="סטודיו מאיר" if lang == "he" else "Studio Meir", name="אלכסנדרה" if lang == "he" else
                "Alexandra", currency="ILS", link="x", unsub="u", short="https://gabi.co.il/p/Ab3dE9x",
                two_way=True, lang=lang)
    if multi:
        f = templates.fields_multi(invoices=[("10234", 9_999_999), ("10235", 5_000)], **base)
        st = (templates.STEPS_MULTI_EN if lang == "en" else templates.STEPS_MULTI)[0]
    else:
        f = templates.fields(num="10234", amount_agorot=9_999_999, **base)
        st = (templates.STEPS_EN if lang == "en" else templates.STEPS)[0]
    st = templates.lapsed_step(st, lang=lang, dated=False)
    assert st.key == "friendly"
    sms = templates.render_sms(st, f)
    assert sms_segments(sms)["segments"] <= 2 and f["stop"] in sms
    assert "{date}" not in " ".join(v for k, v in st.__dict__.items() if k != "key")
    for bad in ("חוב", "debt", *templates.MARKETING_WORDS, *templates.THREAT_WORDS):
        assert bad not in sms


def test_nodate_in_template_version(monkeypatch):
    before = templates.template_version()
    monkeypatch.setattr(templates, "PROMISE_LAPSED_NODATE", templates.Step("promise_lapsed", "x {stop}", "s", "e"))
    assert templates.template_version() != before
