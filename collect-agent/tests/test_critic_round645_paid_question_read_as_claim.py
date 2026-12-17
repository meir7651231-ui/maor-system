"""מבקר 645 (PPPPPPPPPPPPPPP 🟠, תקיפת מנהל 858/643): שאלה «שילמתי?» / «סיימתי לשלם?» נקראת כטענת תשלום.
חוב 1,200 ₪. «שילמתי?», «שילמתי? אני לא זוכר», «סיימתי לשלם?», «כבר סיימתי לשלם?» ⇒ PAID_CLAIM: השהיית תזכורות
עד 15.11, ללקוח «תודה שעדכנתם… עצרנו את התזכורות», וכרטיס «טוען/ת ששילם/ה 1,200 ₪» — על שאלה של לקוח שלא יודע
אם שילם. מנגד «האם סיימתי לשלם?» / «אני לא זוכר אם סיימתי לשלם» / «did I finish paying?» ⇒ UNKNOWN (תקין).
בקרות: «סיימתי לשלם» ⇒ PAID_CLAIM (858); «האם סיימתי לשלם?» ⇒ לא PAID_CLAIM; «שילמתי» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPP: שאלה ⇒ PAID_CLAIM + השהיה")
@pytest.mark.parametrize("text", ["שילמתי?", "שילמתי? אני לא זוכר", "סיימתי לשלם?", "כבר סיימתי לשלם?"])
def test_question_not_claim(text):
    d = _d(text)
    assert d.intent != Intent.PAID_CLAIM or d.pause_until is None, (d.intent, d.pause_until)


def test_control_statement():
    assert _d("סיימתי לשלם").intent == Intent.PAID_CLAIM


def test_control_explicit_question():
    assert _d("האם סיימתי לשלם?").intent != Intent.PAID_CLAIM


def test_control_plain_paid():
    assert _d("שילמתי").intent == Intent.PAID_CLAIM


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPP: מקצה לקצה — «עצרנו את התזכורות» על שאלה")
def test_end_to_end_question(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי? אני לא זוכר")
    assert "עצרנו את התזכורות" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_explicit_question(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "האם סיימתי לשלם?")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "עצרנו את התזכורות" not in (row["body"] or "")
