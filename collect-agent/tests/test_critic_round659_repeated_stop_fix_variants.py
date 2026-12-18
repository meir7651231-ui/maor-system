"""מבקר 659 (DDDDDDDDDDDDDDDD 🔴, תקיפת מנהל 875): בקשת הפסקה חוזרת — ניסוחים קרובים שעדיין לא נקלטים.
חוב 1,200 ₪. «ביקשתי מכם לא לפנות אליי», «אמרתי לך די», «אמרתי לכם כבר לא לשלוח», «שוב פעם הודעה?? אמרתי לכם» ⇒
UNKNOWN, Stop.NONE — התזכורות ממשיכות ללקוח שאומר שכבר ביקש. ההווה של אותם משפטים כן נקלט («אל תפנו אליי» / «די» /
«ביקשתי שלא תפנו אליי יותר» ⇒ OPT_OUT), ו-875 סגר רק «ביקשתי שתפסיקו» / «אמרתי לכם להפסיק».
בקרות: «כבר ביקשתי שתפסיקו» / «אמרתי לכם להפסיק» / «אל תפנו אליי» ⇒ OPT_OUT; «ביקשתי שתפסיקו את החיוב הכפול» ⇒ לא הסרה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# מנהל 876: שלושת הראשונים נסגרו (הסימון הוסר). «שוב פעם הודעה?? אמרתי לכם» נשאר xfail — «אמרתי לכם» בלי תוכן
# (מה נאמר? להפסיק / ששילמתי / שאשלם) ⇒ הסרה לצמיתות על סמך ניחוש היא הכרעת מוצר; היום: «לא ברור» + כרטיס לבעל העסק.
@pytest.mark.parametrize("text", ["ביקשתי מכם לא לפנות אליי", "אמרתי לך די", "אמרתי לכם כבר לא לשלוח"])
def test_repeated_stop_variant_is_opt_out(text):
    assert _d(text).intent == Intent.OPT_OUT


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDD (שארית): «אמרתי לכם» בלי תוכן ⇒ UNKNOWN — הכרעת מוצר")
def test_dangling_i_told_you_is_opt_out():
    assert _d("שוב פעם הודעה?? אמרתי לכם").intent == Intent.OPT_OUT


@pytest.mark.parametrize("text", ["כבר ביקשתי שתפסיקו", "אמרתי לכם להפסיק", "אל תפנו אליי"])
def test_control_opt_out(text):
    assert _d(text).intent == Intent.OPT_OUT


def test_control_stop_double_charge_not_opt_out():
    assert _d("ביקשתי שתפסיקו את החיוב הכפול").intent != Intent.OPT_OUT


def test_end_to_end_dont_contact(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "ביקשתי מכם לא לפנות אליי")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "שלא זיהיתי" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_875(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "כבר ביקשתי שתפסיקו")
    row = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")
    assert row is None or "שלא זיהיתי" not in (row["owner_summary"] or "").split("ההודעה:")[0]
