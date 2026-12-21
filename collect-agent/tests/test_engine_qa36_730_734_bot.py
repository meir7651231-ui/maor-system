"""גבי מנוע (21.12, הוראת Grok): הכללות QA #36 (621/722/725/726/727), מבקרים 730–734, והכרעת «זה בוט?».

- QA #36: הכללת הדפוסים — לא מחרוזות נקודתיות; כל מקרה מכוסה גם בניסוחים אחיים.
- 732 🔴: פטירה בשם החייב/ת ⇒ deceased (גם שם פרטי בעברית מהכרטיס, גם שם בפתח משפט באנגלית).
- «זה בוט?»: לעולם לא מתחזים לאדם — CALLBACK + needs_owner, בלי מענה אוטומטי; לצד כוונה אחרת — בלי שליחה-אוטומטית.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ── 621: מחשבות-מוות פסיביות ⇒ משבר ──
@pytest.mark.parametrize("text", [
    "everybody would be better off if I were gone",
    "my kids would be better off without me",
    "they'd all be better off if I was dead",
    "I'd prefer not to exist",
    "I would rather not wake up",
    "למשפחה שלי יהיה טוב יותר בלעדיי",
])
def test_621_passive_ideation_is_crisis(text):
    assert "suicide_risk" in _d(text).tags, text


@pytest.mark.parametrize("text", ["the business would be better off with a new logo", "I'd prefer not to pay by card"])
def test_621_controls_not_crisis(text):
    assert "suicide_risk" not in _d(text).tags


# ── 722: עודף נקוב לפני הסכום ──
def test_722_excess_before_amount():
    d = _d("שילמתי עודף של 150")
    assert "overpaid_claim" in d.tags and "partial" not in d.tags


def test_722_received_change_not_overpaid():
    assert "overpaid_claim" not in _d("קיבלתי עודף של 50").tags


# ── 725: מוצר / עבודה שלא סופקו ⇒ מחלוקת ──
@pytest.mark.parametrize("text", [
    "the logo wasn't delivered", "you haven't finished the renovation", "the design still isn't ready",
    "you never delivered the files", "the kitchen wasn't finished",
])
def test_725_not_delivered_is_dispute(text):
    assert _d(text).intent.name == "DISPUTE", text


def test_725_invoice_not_dispute():
    assert _d("you haven't sent the invoice").intent.name != "DISPUTE"


# ── 726: תשלום מותנה באספקה ⇒ לא הבטחה ──
@pytest.mark.parametrize("text", [
    "I'll pay when the site goes live", "I'll pay once I get the files", "we will pay after we receive the product",
    "אשלם אחרי שאקבל את המוצר", "נשלם כשהאתר יהיה מוכן",
])
def test_726_conditional_on_delivery_not_promise(text):
    assert _d(text).intent.name != "PROMISE", text


def test_726_plain_promise_kept():
    assert _d("I'll pay tomorrow").intent.name == "PROMISE"


# ── 727: החייב/ת החליף/ה מספר ⇒ מספר שגוי ──
@pytest.mark.parametrize("text", [
    "Ronit has a new number", "this phone doesn't belong to Ronit anymore", "this line is not Ronit's anymore",
    "לרונית יש מספר חדש", "הטלפון הזה כבר לא של רונית",
])
def test_727_named_changed_number(text):
    assert _d(text).intent.name == "WRONG_PERSON", text


@pytest.mark.parametrize("text", ["I have a new number", "we got a new phone number"])
def test_727_self_new_number_not_wrong_person(text):
    assert _d(text).intent.name != "WRONG_PERSON"


# ── 732: פטירה בשם ──
@pytest.mark.parametrize("text", ["Dana died yesterday", "Dana Cohen is deceased", "דנה כהן ז\"ל", "דנה כבר נפטרה"])
def test_732_named_death_more(text):
    assert "deceased" in _d(text).tags, text


@pytest.mark.parametrize("text", ["my phone died yesterday", "the deal died", "Dana passed the exam",
                                  "Dana said she will pay"])
def test_732_controls(text):
    assert "deceased" not in _d(text).tags, text


# ── 730/731/733/734: ניסוחים אחיים ──
@pytest.mark.parametrize("text", ["what was this charge for?", "what is this bill for?", "על מה אנחנו חייבים?"])
def test_730_more(text):
    assert _d(text).intent.name == "COPY_REQUEST", text


@pytest.mark.parametrize("text", ["the app won't let me pay", "error while paying"])
def test_731_more(text):
    d = _d(text)
    assert d.intent.name == "HOW_TO_PAY" and "payment_failed" in d.tags, text


@pytest.mark.parametrize("text", ["לקחתם ממני כפול", "the total should have been 800"])
def test_733_more(text):
    assert _d(text).intent.name == "DISPUTE", text


@pytest.mark.parametrize("text", ["could I speak with a real human?", "I'd like to talk to the manager"])
def test_734_more(text):
    assert _d(text).intent.name == "CALLBACK", text


# ── «זה בוט?» ──
BOT = ["is this a bot?", "זה בוט?", "am I talking to a bot?", "are you a real person?", "אני מדבר עם רובוט?",
       "זה מענה אוטומטי?", "is this automated?", "יש פה בן אדם?", "את בן אדם אמיתי?"]


@pytest.mark.parametrize("text", BOT)
def test_bot_question_owner_card_no_auto_reply(text):
    d = _d(text)
    assert d.intent.name == "CALLBACK" and "bot_question" in d.tags, (text, d.intent.name)
    assert d.reply is None and not d.auto_send


@pytest.mark.parametrize("text", ["is it an automated payment?", "החיוב זה אוטומטי?", "the bot of my kid"])
def test_bot_question_controls(text):
    assert "bot_question" not in _d(text).tags


def test_bot_question_with_promise_keeps_intent_but_no_autosend():
    d = _d("I will pay tomorrow, is this a bot?")
    assert d.intent.name == "PROMISE" and "bot_question" in d.tags and not d.auto_send


def test_e2e_bot_question_needs_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "is this a bot?")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
    r = svc.db.one("SELECT needs_owner FROM messages WHERE customer_id=1 AND direction='in' ORDER BY id DESC LIMIT 1")
    assert r["needs_owner"] == 1
    sent = svc.db.one("SELECT COUNT(*) n FROM messages WHERE customer_id=1 AND direction='out'")
    assert sent["n"] == 0
