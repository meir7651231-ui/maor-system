"""מנהל 824 → backend (הוראת Grok 20.12): `EmailIn.text` בלי `max_length` ⇒ מייל נכנס ארוך (נמדד: 960KB) נשמר במלואו
ב-messages, ו-`/owner/inbox` החזיר את כל הגוף בכל טעינת התור — כרטיס בגודל מגה לכל שורה (הלקוח/ה ומייל מזר).
הכרעה (שמרנית, הפיכה): האחסון לא נוגע (ראיה; עיון/ייצוא ב-`/customers/{cid}/data` מחזיר את המלא); רק **התצוגה**
בכרטיס מקוצרת ל-CARD_BODY_MAX (= InboundIn.text, 4000) עם הערה + `body_truncated`/`body_len`. הודעה קצרה — ביט-זהה.
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import CARD_BODY_MAX, create_app
from tests.conftest import AUTH, OWNER_TOKEN

BIG = "שלום, " + ("מילים רבות מאוד " * 3200)   # ~51K תווים (מעל התקרה פי 12; 960K נמדד ידנית)


def _api(svc):
    svc.sync()
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _cust_email(svc):
    return svc.db.one("SELECT id, email FROM customers WHERE email IS NOT NULL ORDER BY id")


def test_long_inbound_card_body_is_capped_storage_full(svc):
    api = _api(svc)
    c = _cust_email(svc)
    svc.inbound("email", "stranger@x.example", BIG)
    svc.inbound("email", c["email"], BIG)
    rows = [r for r in api.get("/owner/inbox").json() if r["direction"] == "in"]
    assert len(rows) == 2
    for r in rows:
        assert r["body_truncated"] is True and r["body_len"] == len(BIG)
        assert len(r["body"]) < CARD_BODY_MAX + 200 and r["body"].startswith(BIG[:CARD_BODY_MAX])
        assert "הטקסט המלא נשמר" in r["body"]
    # האחסון לא קוצר
    assert {m["n"] for m in svc.db.q("SELECT length(body) n FROM messages WHERE direction='in'")} == {len(BIG)}
    # העיון/ייצוא מחזיר את המלא
    data = api.get(f"/customers/{c['id']}/data").json()
    assert BIG in str(data)


def test_short_inbound_unchanged(svc):
    api = _api(svc)
    svc.inbound("email", "stranger@x.example", "שלום, מי אתם?")
    r = next(x for x in api.get("/owner/inbox").json() if x["direction"] == "in")
    assert r["body"] == "שלום, מי אתם?" and "body_truncated" not in r and "body_len" not in r


def test_exactly_at_cap_unchanged(svc):
    api = _api(svc)
    text = "א" * CARD_BODY_MAX
    svc.inbound("email", "stranger@x.example", text)
    r = next(x for x in api.get("/owner/inbox").json() if x["direction"] == "in")
    assert r["body"] == text and "body_truncated" not in r


# ─── חלק ב׳: זמן עיבוד לשולח לא מזוהה ────────────────────────────────────────────────────────────────────────
# נמדד 20.12: לשולח לא מזוהה `detect` רץ על כל הטקסט ⇒ 12.8K תווים 3.6 ש׳, 51K 13.8 ש׳, 960K ≈ 4 דקות (worker חסום).
# ללקוח מזוהה זה כבר היה חסום (`_long_message_824`: התחלה+סוף). עכשיו גם כאן — והסוף עדיין נקרא.
HUGE = "שלום, " + ("מילים רבות מאוד " * 7500)   # ~120K ⇒ לפני התיקון ≈ 30 ש׳


def _timed(svc, sender, text):
    import time
    t0 = time.monotonic()
    out = svc.inbound("email", sender, text)
    return out, time.monotonic() - t0


def test_unknown_sender_huge_body_is_fast_and_tail_opt_out_still_counts(svc):
    out, dt = _timed(svc, "stranger@x.example", HUGE + " הסירו אותי מהרשימה")
    assert out["intent"] == "unknown_sender"
    assert dt < 15, dt
    assert svc.suppressed("email", "stranger@x.example")          # «הסר» בסוף ⇒ רשימת ההסרה
    # האחסון מלא
    assert svc.db.one("SELECT length(body) n FROM messages WHERE direction='in'")["n"] == len(HUGE) + 19


def test_unknown_sender_huge_body_tail_minor_is_urgent(svc):
    out, dt = _timed(svc, "stranger2@x.example", HUGE + " אני בן 15")
    assert out["escalation"] == "urgent" and dt < 15, (out, dt)
    assert svc.db.one("SELECT intent FROM messages WHERE direction='in'")["intent"] == "unknown_sender_urgent"


def test_unknown_sender_huge_body_head_legal_is_urgent(svc):
    out, _ = _timed(svc, "stranger3@x.example", "קיבלתי מכתב מעורך הדין שלי. " + HUGE)
    assert out["escalation"] == "urgent"


def test_unknown_sender_short_unchanged(svc):
    out, _ = _timed(svc, "stranger4@x.example", "הסירו אותי מהרשימה")
    assert out["intent"] == "unknown_sender" and svc.suppressed("email", "stranger4@x.example")
