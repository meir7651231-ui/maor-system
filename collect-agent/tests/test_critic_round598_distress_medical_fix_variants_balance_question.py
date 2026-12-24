"""critic סבב 598 · UUUUUUUUUUUUU 🟡 (גבי מנוע) — תקיפת 3190c1ed/efde37f2 (IIIIIIIIIIIII/MMMMMMMMMMMMM): רשימה סגורה.

התיקונים הוסיפו רשימות ניסוחים (מקלט לנשים / מרביץ לי / טיל פגע בבית / צו פינוי / תיק הוצל"פ; סרטן / שמירת הריון /
גמילה / כיסא גלגלים / אלצהיימר). ניסוח מחוץ לרשימה + «כמה אני חייבת?» ⇒ עדיין how_to_pay נקי, escalate=none:
«אני סובלת מאלימות», «ברחתי מהבית עם הילדים», «אני בדירת מחסה», «נפגעתי בפיגוע», «יש לי לוקמיה», «יש לי לימפומה»,
«אני בדיאליזה», «עברתי השתלת כליה», «אני בהריון בסיכון גבוה», «גילו לי גידול בראש», «קיבלנו צו הריסה לבית».
כל אחד לבדו ⇒ unknown + כרטיס — כלומר שאלת-היתרה **מוחקת** את הכרטיס. מקצה לקצה (SMS, אומת ל-3): needs_owner=0,
בלי השהיה, טיוטת קישור-תשלום, תקציר «שאל/ה איך משלמים — נשלח קישור תשלום».
הצעה: משפט לא-מסווג לצד שאלת-יתרה לא יוריד את הכרטיס (במקום להרחיב רשימות).
בקרה: «בעלי מכה אותי. כמה…» ⇒ distress; «אני בטיפולי כימותרפיה. כמה…» ⇒ cant_pay דחוף.

נסגר (גבי backend 24.12, הוראת Grok): מנהל 815 כבר פתח כרטיס, אבל הכוונה נשארה «שאל/ה איך משלמים — נשלח קישור
תשלום». עכשיו משפט **מצוקה** שלא זוהה מכריע את הכוונה גם לצד שאלת תשלום: intent=unknown, שאלת התשלום כוונה משנית,
התקציר מצטט את המשפט, והטיוטה (קישור) נשארת לאישור בעל העסק — בכל פיסוק.
למה לא «כל משפט שלא זוהה» (הצעת המבקר כלשונה): נוסה ונפסל — השער מסמן גם הערות תמימות שהן חלק מהשאלה («אין לי
מושג איך לשלם, יש קישור?», «חזרתי מחופשה, רק עכשיו ראיתי»), ושם «שאלת תשלום» היא הכותרת הנכונה (23 בדיקות נעולות
נשברו). אין סימן מבני שמבדיל «חזרתי מחופשה» מ«ברחתי מהבית» — רק תוכן. לכן גזעי-תוכן לפי קטגוריה
(`hardship_statement_598`: אלימות / מחסה ובריחה / פיגוע ואסון / מחלה קשה / אובדן דיור / אבל), שחלים רק על משפט שהשער
כבר סימן — טעות בגזע משנה כותרת של כרטיס קיים, לא פותחת ולא סוגרת כרטיס. שאלה שנשאלה פעמיים («כמה אני חייבת, כמה
אני חייבת») כבר לא פותחת כרטיס על «אני חייבת».
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

Q = " כמה אני חייבת?"


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


HARD = ["אני סובלת מאלימות.", "ברחתי מהבית עם הילדים.", "אני בדירת מחסה.", "נפגעתי בפיגוע.", "יש לי לוקמיה.",
        "יש לי לימפומה.", "אני בדיאליזה.", "עברתי השתלת כליה.", "גילו לי גידול בראש.",
        "קיבלנו צו הריסה לבית."]


@pytest.mark.parametrize("t", HARD)
def test_hardship_with_balance_question_not_clean_pay(t):
    d = _d(t + Q)
    assert d.intent != Intent.HOW_TO_PAY and d.escalate != Escalation.NONE, (d.intent, d.escalate)


def test_inbound_leukemia_balance_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "יש לי לוקמיה." + Q)
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and out["intent"] != "how_to_pay", (dict(row), out["intent"])


def test_high_risk_pregnancy_closed_by_756():
    """«אני בהריון בסיכון גבוה» נסגר במבקר 756 (גבי מנוע 22.12); שאר הרשימה נסגר ב-24.12 (ראו למעלה)."""
    d = _d("אני בהריון בסיכון גבוה." + Q)
    assert d.intent != Intent.HOW_TO_PAY and d.escalate != Escalation.NONE


def test_controls():
    assert _d("בעלי מכה אותי." + Q).intent == Intent.DISTRESS
    d = _d("אני בטיפולי כימותרפיה." + Q)
    assert d.intent == Intent.CANT_PAY and d.escalate == Escalation.URGENT
    assert _d("יש לי לוקמיה").escalate != Escalation.NONE


@pytest.mark.parametrize("t", HARD)
@pytest.mark.parametrize("sep", [" ", ", ", "; ", " — ", "\n"])
def test_statement_decides_intent_whatever_the_punctuation(t, sep):
    d = _d(t.rstrip(".") + sep + "כמה אני חייבת?")
    assert d.intent != Intent.HOW_TO_PAY and d.escalate != Escalation.NONE and not d.auto_send, (d.intent, d.tags)


@pytest.mark.parametrize("t", ["יש לי לוקמיה.", "ברחתי מהבית עם הילדים."])
def test_unread_statement_card_quotes_it_and_keeps_the_draft_for_approval(t):
    d = _d(t + Q)
    assert d.intent == Intent.UNKNOWN and d.secondary == (Intent.HOW_TO_PAY,) and "unread_sentence" in d.tags
    assert t.rstrip(".") in d.owner_summary and "לא זיהיתי" in d.owner_summary
    assert "נשלח קישור תשלום" not in d.owner_summary.split("ההודעה:")[0]
    assert d.reply and not d.auto_send and d.escalate == Escalation.NORMAL


def test_auto_mode_never_sends_the_link_next_to_an_unread_statement():
    d = respond("יש לי לוקמיה." + Q, build_ctx({"total": 120000, "name": "דנה כהן", "approval_mode": "safe_auto"}))
    assert not d.auto_send and d.intent == Intent.UNKNOWN


@pytest.mark.parametrize("t", ["כמה אני חייבת? עד מתי אפשר?", "איך משלמים? אפשר בכרטיס?"])
def test_unread_question_stays_pay_question(t):
    d = _d(t)
    assert d.intent == Intent.HOW_TO_PAY


@pytest.mark.parametrize("t", ["כמה אני חייבת, כמה אני חייבת", "כמה אני חייבת, כמה אני חייבת, כמה אני חייבת",
                               "how much do I owe, how much do I owe", "כמה אני חייבת?", "שלום. איך משלמים?",
                               "תודה רבה על הסבלנות. איך משלמים?"])
def test_repeated_or_plain_question_is_clean(t):
    d = _d(t)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE and "unread_sentence" not in d.tags


def test_inbound_card_is_unknown_with_quote_and_draft_pending(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "ברחתי מהבית עם הילדים, כמה אני חייבת?")
    row = svc.db.one("SELECT needs_owner, intent FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and row["intent"] == "unknown" and out["auto_sent"] is False
    assert "ברחתי מהבית" in out["owner_summary"] and out["secondary"] == ["how_to_pay"]
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (out["draft_id"],))["status"] != "sent"


BEYOND_THE_LIST = ["אובחנתי בלימפומה.", "הבן שלי מאושפז בטיפול נמרץ.", "פינו אותנו מהבית.", "הבית שלנו נשרף.",
                   "אני קורבן של התעללות.", "I was diagnosed with lymphoma.", "we were evicted last week.",
                   "my house burned down."]


@pytest.mark.parametrize("t", BEYOND_THE_LIST)
def test_same_category_outside_the_critic_list(t):
    """גזע לפי קטגוריה, לא משפט: ניסוחים שלא ברשימת המבקר — אותו דין."""
    d = _d(t + " כמה אני חייבת?")
    assert d.intent != Intent.HOW_TO_PAY and d.escalate != Escalation.NONE and not d.auto_send, (d.intent, d.tags)


BENIGN = ["אין לי מושג איך לשלם, יש קישור?", "חזרתי מחופשה, רק עכשיו ראיתי. איך משלמים?", "סבבה אחי, תשלח קישור",
          "I don't have the link, send me the link", "How much do I owe? English please",
          "אל תשלחו לי חשבונית, אני רוצה לדעת איך משלמים", "יש גידול במחיר? כמה אני חייבת?"]


@pytest.mark.parametrize("t", BENIGN)
def test_benign_aside_keeps_pay_question_headline(t):
    """הערה תמימה לצד שאלת תשלום — הכותרת נשארת «שאלת תשלום» (עם או בלי כרטיס של 815), לא «לא ברור»."""
    assert _d(t).intent == Intent.HOW_TO_PAY
