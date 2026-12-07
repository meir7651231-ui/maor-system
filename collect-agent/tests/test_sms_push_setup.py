"""גבי חיבורים · כתובות ה-push של ספקי ה-SMS (יום ההשקה, עובדים מול מוק — לא מחכים לחשבון של מאיר).

היה: כתובת ה-DLR של InforU נבנתה `?k={key}` בלי קידוד ⇒ מפתח עם `+`/`&`/`#` נשבר בדרך, וכל דוחות המסירה של
ספק הגיבוי נדחו ב-403 בשקט. ל-019 לא היה כלי שמדפיס את שלוש הכתובות (סוג לכל push) — הוראה בטקסט בלבד.
עכשיו: `app/sms_push.py` (מקור אחד, מקודד) + `scripts/sms_push_setup.py` (הדפסה + בדיקה עצמית בלי רשת).
"""
from __future__ import annotations

from dataclasses import replace
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from app.demo import build_demo_service, demo_settings
from app.main import create_app
from app.service import build_dry_sender
from app.sms_push import TYPES_019, check, inforu_dlr_url, mask, push_urls_019
from scripts import sms_push_setup
from tests.conftest import OWNER_TOKEN

NASTY = "Ab3+x/y&type=blacklist#frag=%41 z"      # כל מה שהיה שובר URL לא מקודד
BASE = "https://pay.studio.example.co.il"


def _q(url):
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def test_019_urls_one_per_type_key_roundtrips():
    urls = push_urls_019(BASE + "/", NASTY)
    assert set(urls) == set(TYPES_019) == {"dlr", "incoming_sms", "blacklist"}
    for t, u in urls.items():
        assert u.startswith(BASE + "/webhooks/sms/019?") and "#" not in u
        assert _q(u) == {"k": NASTY, "type": t}


def test_inforu_url_roundtrips_and_empty_without_key():
    assert _q(inforu_dlr_url(BASE, NASTY)) == {"k": NASTY}
    assert inforu_dlr_url(BASE, "") == ""


def test_service_inforu_dlr_url_is_encoded():
    """מה שבאמת נשלח ל-InforU בכל בקשה (DeliveryNotificationUrl) — המפתח חוזר שלם."""
    s = replace(demo_settings(), sms_webhook_key=NASTY, public_base_url=BASE)
    inforu = [a for a in build_dry_sender(s).chain if a.provider == "inforu"][0]
    assert _q(inforu.dlr_url) == {"k": NASTY}


def test_encoded_url_is_accepted_by_the_real_route():
    svc, _, _ = build_demo_service()
    svc.s = replace(svc.s, sms_webhook_key=NASTY)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    u = urlsplit(inforu_dlr_url(BASE, NASTY))
    assert api.post(f"{u.path}?{u.query}", content="{}", headers={"content-type": "application/json"}
                    ).status_code == 200
    u = urlsplit(push_urls_019(BASE, NASTY)["blacklist"])
    r = api.post(f"{u.path}?{u.query}", content="phone=972500000099",
                 headers={"content-type": "application/x-www-form-urlencoded"})
    assert r.status_code == 200 and r.json()["kind"] == "blacklist"


@pytest.mark.parametrize("base,key,needle", [
    ("http://pay.studio.co.il", "k" * 32, "https"),
    ("https://gabi.example", "k" * 32, "דוגמה"),
    ("https://localhost:8000", "k" * 32, "דוגמה"),
    ("https://pay.studio.co.il?x=1", "k" * 32, "בלי ?"),
    ("https://pay.studio.co.il", "", "ריק"),
    ("https://pay.studio.co.il", "short", "קצר"),
])
def test_check_flags_what_would_silently_break(base, key, needle):
    assert any(needle in p for p in check(base, key))


def test_check_ok():
    assert check("https://pay.studio.co.il", "k" * 32) == []


def test_cli_masks_key_unless_asked():
    env = {"PUBLIC_BASE_URL": BASE, "SMS_WEBHOOK_KEY": "S3cretKey-" + "z" * 20}
    lines: list[str] = []
    assert sms_push_setup.main([], env, lines.append) == 0
    text = "\n".join(lines)
    assert "S3cretKey" not in text and text.count("k=***") == 4
    assert all(f"type={t}" in text for t in TYPES_019)
    lines.clear()
    assert sms_push_setup.main(["--show-key"], env, lines.append) == 0
    assert "S3cretKey" in "\n".join(lines)
    assert mask("https://x/?k=a%2Bb", "a+b") == "https://x/?k=***"


def test_cli_exit_codes():
    assert sms_push_setup.main([], {}, lambda _: None) == 2
    assert sms_push_setup.main([], {"PUBLIC_BASE_URL": "https://gabi.example", "SMS_WEBHOOK_KEY": "x"},
                               lambda _: None) == 1


def test_self_test_passes_without_network():
    lines: list[str] = []
    assert sms_push_setup.main(["--self-test"], None, lines.append) == 0
    assert lines[-1] == "תקין ✓" and sum("✓" in x for x in lines) == 6
