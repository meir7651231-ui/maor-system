"""מבקר 723 (PPPPPPPPPPPPPPPPPP 🟠): תאריך בפורמט שנה-ראשונה (ISO) בהבטחה ⇒ התאריך אובד («בלי תאריך»).
«אשלם ב-2026-11-20», «אשלם עד 2026-11-20», «I'll pay by 2026-11-20», «I will pay 2026-11-25», «אשלם ב-2026/11/20»,
«I'll pay 2026.11.20» ⇒ PROMISE בלי promise_date — בעל העסק מקבל «אמר/ה שישלם/תשלם (בלי תאריך)» והבוט שואל
«עד איזה תאריך?» על תאריך מפורש (היום בהקשר הבדיקה: 8.11.2026).
בקרות: «אשלם ב-20.11.2026» / «אשלם 20/11/26» / «I'll pay November 20» / «אשלם ב-20 בנובמבר» ⇒ 2026-11-20.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text,iso", [("אשלם ב-2026-11-20", "2026-11-20"), ("אשלם עד 2026-11-20", "2026-11-20"),
                                      ("I'll pay by 2026-11-20", "2026-11-20"),
                                      ("אשלם ב-2026/11/20", "2026-11-20"),
                                      ("I'll pay 2026.11.20", "2026-11-20")])
def test_iso_promise_date(text, iso):
    d = _d(text)
    assert str(d.promise_date) == iso and "בלי תאריך" not in _pre(d), (d.promise_date, _pre(d))


@pytest.mark.parametrize("text", ["אשלם ב-20.11.2026", "אשלם 20/11/26", "I'll pay November 20", "אשלם ב-20 בנובמבר"])
def test_control_other_formats(text):
    assert str(_d(text).promise_date) == "2026-11-20"


def test_end_to_end_iso(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם ב-2026-11-20")
    assert "בלי תאריך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_dotted(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם ב-20.11.2026")
    assert "בלי תאריך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_iso_over_limit_same_as_dotted():
    """גבי מנוע: 25.11 = 17 ימים (מעל 14) ⇒ אותו דין של «25.11.2026» (over_limit, עד 22.11) — לא «בלי תאריך»."""
    iso, dotted = _d("I will pay 2026-11-25"), _d("I will pay 25.11.2026")
    assert (iso.promise_date, iso.tags) == (dotted.promise_date, dotted.tags) and "promise_over_limit" in iso.tags
