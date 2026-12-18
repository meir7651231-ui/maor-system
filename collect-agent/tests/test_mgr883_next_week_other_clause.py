"""מנהל 883 (מבקר 664 IIIIIIIIIIIIIIII 🟠, רגרסיה של 881): «שבוע הבא» של פסוקית אחרת לא דוחה את יום השבוע.
היום ראשון 8.11. אירוע בשבוע הבא («יש לי חתונה», «אין לי זמן») או איבר שני בפיצול («ו-600 בשבוע הבא»,
«ואת היתר בשבוע הבא», «ועוד 600 בשבוע הבא») ⇒ התשלום (הראשון) ביום של השבוע. הכרעות 879 / 881 נשארות.
"""
from datetime import date

import pytest

from app.conversation import _next_week_scopes_weekday_881, normalize, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"})).promise_date


@pytest.mark.parametrize("text,expected", [
    ("בשבוע הבא יש לי חתונה אז אשלם ביום רביעי", date(2026, 11, 11)),
    ("בשבוע הבא יש לי מבחנים, אז ביום שלישי אשלם", date(2026, 11, 10)),
    ("בשבוע הבא יש לנו אירוע, אשלם ביום שלישי", date(2026, 11, 10)),
    ("בשבוע הבא אין לי זמן אז אשלם ביום שלישי", date(2026, 11, 10)),
    ("אשלם ביום רביעי כי בשבוע הבא יש לי חתונה", date(2026, 11, 11)),
    ("אשלם 600 ביום שלישי ו-600 בשבוע הבא", date(2026, 11, 10)),
    ("אשלם 500 ביום שלישי ואת היתר בשבוע הבא", date(2026, 11, 10)),
    ("אשלם 500 ביום שלישי והיתר בשבוע הבא", date(2026, 11, 10)),
    ("אשלם 600 ביום שלישי ועוד 600 בשבוע הבא", date(2026, 11, 10)),
])
def test_other_clause_keeps_this_week(text, expected):
    assert _d(text) == expected


@pytest.mark.parametrize("text,expected", [
    ("אשלם ביום שלישי, לא השבוע אלא בשבוע הבא", date(2026, 11, 17)),      # 881
    ("אשלם ביום שלישי, אבל של שבוע הבא", date(2026, 11, 17)),
    ("בשבוע הבא אני אשלם, אולי ביום רביעי", date(2026, 11, 18)),
    ("אשלם בשבוע הבא איפשהו ביום שלישי", date(2026, 11, 17)),
    ("אשלם בשבוע הבא אחרי יום שלישי", date(2026, 11, 17)),
    ("בשבוע הבא אקבל משכורת, ביום שלישי אשלם", date(2026, 11, 17)),       # «שבוע הבא» הוא זמן התשלום
    ("אשלם בשבוע הבא ביום שלישי", date(2026, 11, 17)),                    # 879
    ("בשבוע הבא אני טס אז אשלם כבר ביום שלישי", date(2026, 11, 10)),
])
def test_unchanged(text, expected):
    assert _d(text) == expected


@pytest.mark.parametrize("text,scopes", [
    ("בשבוע הבא יש לי חתונה אז אשלם ביום רביעי", False),
    ("אשלם 600 ביום שלישי ו-600 בשבוע הבא", False),
    ("אשלם ביום שלישי, לא השבוע אלא בשבוע הבא", True),
])
def test_scope_helper(text, scopes):
    assert _next_week_scopes_weekday_881(normalize(text)) is scopes


def test_end_to_end_draft_names_this_tuesday(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם 500 ביום שלישי ואת היתר בשבוע הבא")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "17.11" not in body
