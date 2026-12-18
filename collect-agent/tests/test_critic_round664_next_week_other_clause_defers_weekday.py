"""מבקר 664 (IIIIIIIIIIIIIIII 🟠, רגרסיה של מנהל 881): «שבוע הבא» מפסוקית אחרת דוחה את היום של השבוע.
היום ראשון 8.11. 881 סגר את «ביום שלישי, לא השבוע אלא בשבוע הבא» (⇒ 17.11), אבל עכשיו כל «שבוע הבא» במשפט מושך
את היום לשבוע הבא גם כשהוא שייך לפסוקית אחרת:
  «בשבוע הבא יש לי חתונה אז אשלם ביום רביעי» ⇒ 18.11 (לפני 881: 11.11 — הלקוח משלם לפני האירוע);
  «בשבוע הבא יש לי מבחנים, אז ביום שלישי אשלם» ⇒ 17.11 (היה 10.11);
  «אשלם 600 ביום שלישי ו-600 בשבוע הבא» / «אשלם 500 ביום שלישי ואת היתר בשבוע הבא» ⇒ 17.11 (היה 10.11) —
  התשלום הראשון ביום שלישי השבוע; התזכורת עליו נדחית בשבוע וללקוח נכתב «עד יום שלישי 17.11».
בקרות: «בשבוע הבא אני טס אז אשלם כבר ביום שלישי» / «אשלם חצי ביום שלישי ואת השאר בשבוע הבא» ⇒ 10.11;
«אשלם ביום שלישי, לא השבוע אלא בשבוע הבא» ⇒ 17.11 (881).
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIII: «שבוע הבא» מפסוקית אחרת ⇒ היום נדחה לשבוע הבא")
@pytest.mark.parametrize("text", ["בשבוע הבא יש לי חתונה אז אשלם ביום רביעי",
                                  "בשבוע הבא יש לי מבחנים, אז ביום שלישי אשלם",
                                  "אשלם 600 ביום שלישי ו-600 בשבוע הבא",
                                  "אשלם 500 ביום שלישי ואת היתר בשבוע הבא"])
def test_weekday_this_week_when_next_week_is_other_clause(text):
    d = _d(text)
    assert d.promise_date is None or d.promise_date <= date(2026, 11, 11), d.promise_date


@pytest.mark.parametrize("text,expected", [("בשבוע הבא אני טס אז אשלם כבר ביום שלישי", date(2026, 11, 10)),
                                           ("אשלם חצי ביום שלישי ואת השאר בשבוע הבא", date(2026, 11, 10)),
                                           ("אשלם ביום שלישי, לא השבוע אלא בשבוע הבא", date(2026, 11, 17))])
def test_control_dates(text, expected):
    assert _d(text).promise_date == expected


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIII: טיוטה «עד יום שלישי 17.11» לתשלום ראשון של השבוע")
def test_end_to_end_first_installment_this_tuesday(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם 600 ביום שלישי ו-600 בשבוע הבא")
    assert "17.11" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_half_tuesday(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם חצי ביום שלישי ואת השאר בשבוע הבא")
    assert "10.11" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
