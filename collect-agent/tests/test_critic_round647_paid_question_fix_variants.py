"""מבקר 647 (RRRRRRRRRRRRRRR 🟠, תקיפת תיקון PPPPPPPPPPPPPPP — `_PAID_Q_BARE`, גבי מנוע 09f9e140): התיקון מעוגן ^…$
ותופס רק את השאלה החשופה. כל פתיח שגרתי או המשך-ספק מחזירים את הבאג: «היי, שילמתי?», «רגע, שילמתי?»,
«תגידו, שילמתי?», «שילמתי או שלא?», «שילמתי?? בטוח?», «שילמתי? כי אני לא בטוח», «שילמתי? לא נראה לי» ⇒ PAID_CLAIM,
השהיה עד 15.11 + «תודה שעדכנתם… עצרנו את התזכורות» — על לקוח ששואל אם שילם.
בקרות (תיקון 645 עומד): «שילמתי?» / «שילמתי או לא?» / «שילמתי? אני לא זוכר» ⇒ לא PAID_CLAIM; «שילמתי» /
«שילמתי!» / «שילמתי, למה אתם שולחים לי?» ⇒ PAID_CLAIM (הצד הבטוח, כמו ב-test_engine_qa33).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRR: שאלה עם פתיח/המשך-ספק ⇒ PAID_CLAIM + השהיה")
@pytest.mark.parametrize("text", ["היי, שילמתי?", "רגע, שילמתי?", "תגידו, שילמתי?", "שילמתי או שלא?",
                                  "שילמתי?? בטוח?", "שילמתי? כי אני לא בטוח", "שילמתי? לא נראה לי"])
def test_question_variant_not_claim(text):
    d = _d(text)
    assert d.intent != Intent.PAID_CLAIM or d.pause_until is None, (d.intent, d.pause_until)


@pytest.mark.parametrize("text", ["שילמתי?", "שילמתי או לא?", "שילמתי? אני לא זוכר"])
def test_control_bare_question(text):
    assert _d(text).intent != Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["שילמתי", "שילמתי!", "שילמתי, למה אתם שולחים לי?"])
def test_control_claim(text):
    assert _d(text).intent == Intent.PAID_CLAIM


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRR: מקצה לקצה — «עצרנו את התזכורות» על «היי, שילמתי?»")
def test_end_to_end_greeting_question(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "היי, שילמתי?")
    assert "עצרנו את התזכורות" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_bare_question(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי?")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "עצרנו את התזכורות" not in (row["body"] or "")
