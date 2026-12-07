"""יום ההשקה: כתובות ה-push של ספקי ה-SMS + בדיקה עצמית שכל סוג מגיע לטיפול הנכון. **בלי רשת.**

    PUBLIC_BASE_URL=https://… SMS_WEBHOOK_KEY=… python3 -I scripts/sms_push_setup.py            # מה להדביק (מפתח מוסתר)
    PUBLIC_BASE_URL=https://… SMS_WEBHOOK_KEY=… python3 -I scripts/sms_push_setup.py --show-key # עם המפתח, להדבקה
    python3 -I scripts/sms_push_setup.py --self-test                                            # בדיקה עצמית (מוק)

019: מגדירים push_url **לכל סוג בנפרד** (dlr / incoming_sms / blacklist) — בגוף ה-push אין type. כתובת קיימת לא
מוחלפת אצלם (517) ⇒ מוחקים ישנה ואז מגדירים. InforU: הכתובת נשלחת אוטומטית בכל שליחה (DeliveryNotificationUrl).

--self-test: שרת גבי בתוך התהליך (DEMO, TestClient) עם מפתח זמני. כל URL שהכלי מדפיס נשלח עם גוף בצורה של 019/InforU,
ונבדק שהוא הגיע לטיפול הנכון: DLR ⇒ דוח מסירה · SMS נכנס ⇒ שיחה · blacklist ⇒ חסימת המספר · מפתח שגוי ⇒ 403.
קוד יציאה: 0 = תקין · 1 = בעיה · 2 = שגיאת שימוש. המפתח לא מודפס בלי --show-key.
"""
from __future__ import annotations

import argparse
import os
import secrets
import sys
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.sms_push import TYPES_019, check, inforu_dlr_url, mask, push_urls_019  # noqa: E402

FORM = {"content-type": "application/x-www-form-urlencoded"}


def _path(url: str) -> str:
    u = urlsplit(url)
    return f"{u.path}?{u.query}"


def self_test(out=print) -> list[str]:
    """מחזיר רשימת כשלים (ריק = עבר). הכול בתוך התהליך."""
    from fastapi.testclient import TestClient

    from app.demo import build_demo_service
    from app.main import create_app

    key = secrets.token_urlsafe(18) + "+&#"           # גם תווים שהיו שוברים URL לא מקודד
    base = "https://gabi.selftest.invalid"
    svc, _, _ = build_demo_service()
    svc.s = replace(svc.s, sms_webhook_key=key, public_base_url=base)
    svc.sync()
    token = secrets.token_urlsafe(32)
    api = TestClient(create_app(svc, owner_token=token))
    urls = push_urls_019(base, key)
    cust = svc.db.one("SELECT phone FROM customers WHERE phone<>'' ORDER BY id LIMIT 1")
    phone = "972" + cust["phone"].replace("-", "")[1:]
    fails: list[str] = []

    def post(url: str, body: str, *, json_body: bool = False):
        h = {"content-type": "application/json"} if json_body else FORM
        return api.post(_path(url), content=body, headers=h)

    cases = {
        "dlr": (urlencode({"status": "102", "shipment_id": "selftest-1", "phone": phone}), "dlr"),
        "incoming_sms": (urlencode({"message": "בדיקה", "phone": phone, "dest": "Gabi"}), "incoming_sms"),
        "blacklist": (urlencode({"phone": phone}), "blacklist"),
    }
    for t in TYPES_019:
        body, kind = cases[t]
        r = post(urls[t], body)
        got = r.json().get("kind") if r.status_code == 200 else r.status_code
        ok = got == kind
        out(f"  {'✓' if ok else '✗'} 019 {t:<13} ⇒ {got}")
        if not ok:
            fails.append(f"019 {t}: {got}")
    if not svc.suppressed("sms", cust["phone"]):
        fails.append("019 blacklist: המספר לא נחסם")
        out("  ✗ 019 blacklist ⇒ המספר לא נחסם")
    r = post(inforu_dlr_url(base, key), '{"CustomerMessageId":"selftest-2","Status":"2"}', json_body=True)
    ok = r.status_code == 200 and r.json().get("ok") is True
    out(f"  {'✓' if ok else '✗'} InforU DLR      ⇒ {r.status_code}")
    if not ok:
        fails.append(f"InforU: {r.status_code}")
    bad = push_urls_019(base, key + "x")["dlr"]
    r = post(bad, cases["dlr"][0])
    ok = r.status_code == 403
    out(f"  {'✓' if ok else '✗'} מפתח שגוי       ⇒ {r.status_code}")
    if not ok:
        fails.append(f"מפתח שגוי: {r.status_code}")
    sent = svc.db.one("SELECT COUNT(*) n FROM messages WHERE direction='out'")["n"]
    if sent:
        fails.append("הבדיקה העצמית שלחה הודעות")
    return fails


def main(argv: list[str] | None = None, env: dict[str, str] | None = None, out=print) -> int:
    ap = argparse.ArgumentParser(description="כתובות push לספקי ה-SMS + בדיקה עצמית (בלי רשת)")
    ap.add_argument("--show-key", action="store_true", help="להדפיס את המפתח המלא (להדבקה בממשק הספק)")
    ap.add_argument("--self-test", action="store_true", help="בדיקה עצמית בתוך התהליך, בלי רשת")
    a = ap.parse_args(argv)
    if a.self_test:
        out("בדיקה עצמית (בתוך התהליך, בלי רשת):")
        fails = self_test(out)
        out("תקין ✓" if not fails else f"נכשל: {fails}")
        return 1 if fails else 0
    e = os.environ if env is None else env
    base, key = e.get("PUBLIC_BASE_URL", "").rstrip("/"), e.get("SMS_WEBHOOK_KEY", "")
    if not base and not key:
        out("חסרים PUBLIC_BASE_URL ו-SMS_WEBHOOK_KEY (או --self-test)")
        return 2
    show = (lambda u: u) if a.show_key else (lambda u: mask(u, key))
    out("019 — push_url לכל סוג (בממשק 019 או ב-API; כתובת קיימת לא מוחלפת — 517):")
    for t, u in push_urls_019(base, key).items():
        out(f"  {t:<13} {show(u)}")
    iu = inforu_dlr_url(base, key)
    out("InforU — DeliveryNotificationUrl (נשלח אוטומטית בכל שליחה, אין מה להגדיר):")
    out(f"  dlr           {show(iu) if iu else '— (אין מפתח ⇒ לא נשלח)'}")
    problems = check(base, key)
    for p in problems:
        out(f"  ⚠ {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
