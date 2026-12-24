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


# מנהל 876: שלושת הראשונים נסגרו. «שוב פעם הודעה?? אמרתי לכם» נשאר אז xfail כהכרעת מוצר («אמרתי לכם» בלי תוכן).
# גבי backend 24.12 (הוראת Grok — לסגור): «אמרתי לכם» **לבדו** נשאר «לא ברור» + כרטיס; אבל כשכל ההודעה היא מחאה על
# עוד הודעה + «אמרתי / ביקשתי לכם» תלוי בסופה, מה שנאמר הוא שלא לשלוח ⇒ הסרה (הצד השמרני, §30א), מסומנת
# `opt_out_inferred` + כרטיס כדי שבעל העסק יראה שההסרה הוסקה ויוכל לחדש.
@pytest.mark.parametrize("text", ["ביקשתי מכם לא לפנות אליי", "אמרתי לך די", "אמרתי לכם כבר לא לשלוח"])
def test_repeated_stop_variant_is_opt_out(text):
    assert _d(text).intent == Intent.OPT_OUT


def test_dangling_i_told_you_is_opt_out():
    assert _d("שוב פעם הודעה?? אמרתי לכם").intent == Intent.OPT_OUT


INFERRED = ["שוב פעם הודעה?? אמרתי לכם", "עוד סמס?! ביקשתי מכם כבר", "אמרתי לכם כבר. שוב הודעה?",
            "שוב הודעה, נו באמת, אמרתי לכם כמה פעמים", "שוב אתם שולחים לי?? אמרתי לכם"]


@pytest.mark.parametrize("text", INFERRED)
def test_inferred_stop_is_permanent_marked_and_reaches_owner(text):
    from app.conversation import Escalation, Stop
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT, (d.intent, d.stop)
    assert "opt_out_inferred" in d.tags and d.escalate != Escalation.NONE
    head = d.owner_summary.split("ההודעה:")[0]
    assert "הוסקה מההקשר" in head and "אפשר לחדש" in head


@pytest.mark.parametrize("text", ["אמרתי לכם", "ביקשתי מכם כבר", "שוב פעם הודעה??", "עוד הודעה?"])
def test_half_of_the_pattern_alone_is_not_removal(text):
    """«אמרתי לכם» בלי מחאה על ההודעה, או מחאה בלי «אמרתי לכם» — לא מסירים לצמיתות על ניחוש (הכרעת 876 נשמרת)."""
    d = _d(text)
    assert d.intent != Intent.OPT_OUT and "opt_out_inferred" not in d.tags


@pytest.mark.parametrize("text,intent", [("שוב פעם הודעה?? אמרתי לכם, שילמתי כבר", Intent.PAID_CLAIM),
                                         ("שוב פעם הודעה?? אמרתי לכם שאשלם ביום ראשון", Intent.PROMISE),
                                         ("שוב הודעה? אמרתי לכם שזו לא החשבונית שלי", None)])
def test_told_you_with_content_is_read_by_its_content(text, intent):
    d = _d(text)
    assert "opt_out_inferred" not in d.tags and d.intent != Intent.OPT_OUT
    assert intent is None or d.intent == intent


def test_explicit_stop_is_not_marked_inferred():
    from app.conversation import Escalation
    d = _d("אמרתי לכם להפסיק")
    assert d.intent == Intent.OPT_OUT and "opt_out_inferred" not in d.tags and d.escalate == Escalation.NONE


def test_end_to_end_inferred_stop_removes_and_opens_card(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שוב פעם הודעה?? אמרתי לכם")
    cust = svc.db.one("SELECT opted_out FROM customers WHERE phone LIKE '%1234567'")
    row = svc.db.one("SELECT needs_owner, intent FROM messages WHERE direction='in'")
    assert out["intent"] == "opt_out" and out["stop"] == "permanent" and "opt_out_inferred" in out["tags"]
    assert cust["opted_out"] == 1 and row["needs_owner"] == 1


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
