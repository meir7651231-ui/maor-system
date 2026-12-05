"""מנהל 516 — מבקר 327🟡 DD: כותרת From של המייל ללקוח כוללת את שם העסק כשם תצוגה.

היה: `build_adapters` בנה `SmtpEmail(..., email_from)` בלי from_name ⇒ From = `no-reply@example.com`,
בתיבת הלקוחה «no-reply». עכשיו: `email_from_name = business_name` (מנוקה מתווי בקרה, ≤78 תווים),
ומתעדכן כשבעל העסק משנה את שם העסק בהגדרות.
"""
from __future__ import annotations

from email.header import decode_header, make_header
from email.utils import parseaddr

from app.channels import build_adapters, sent_mark, sent_since


def _from(svc):
    svc.sync()
    svc.plan()
    m = sent_mark(svc.sender.sent)
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])
    svc.dispatch()
    return next(s["request"] for s in sent_since(svc.sender.sent, m)
                if s["channel"] == "email")["headers"]["From"]


def _decoded(frm: str) -> tuple[str, str]:
    name, addr = parseaddr(frm)
    return str(make_header(decode_header(name))), addr


def test_from_shows_business_name(svc):
    name, addr = _decoded(_from(svc))
    assert name == "סטודיו מאיר" and addr == "no-reply@example.com"


def test_from_name_strips_control_chars():
    _, email = build_adapters(email_from_name="סטודיו\r\nBcc: evil@x.example\tמאיר")
    assert "\r" not in email.from_name and "\n" not in email.from_name
    assert email.from_name == "סטודיו Bcc: evil@x.example מאיר"


def test_from_name_capped():
    _, email = build_adapters(email_from_name="א" * 200)
    assert len(email.from_name) == 78


def test_empty_name_keeps_bare_address():
    _, email = build_adapters(email_from_name="   ")
    assert email.from_name == ""


def test_source_guard():
    import inspect

    from app import service
    assert "email_from_name=s.business_name" in inspect.getsource(service.build_dry_sender)


def test_rename_business_updates_from(svc):
    svc.update_settings({"business_name": "מאפיית הכרמל"})
    name, _ = _decoded(_from(svc))
    assert name == "מאפיית הכרמל"
