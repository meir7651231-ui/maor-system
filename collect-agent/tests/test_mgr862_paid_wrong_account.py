"""מנהל 862 (מבקר 646 QQQQQQQQQQQQQQQ): תשלום שהלך לחשבון / נמען שגוי אינו טענת תשלום רגילה.
לפני: «שילמתי לחשבון הלא נכון» ⇒ «תודה שעדכנתם… עצרנו את התזכורות» + כרטיס «טוען/ת ששילם/ה 1,200 ₪» בלי שום סימון
שהכסף לא הגיע; «העברתי בטעות לחשבון של מישהו אחר» ⇒ «טעות במספר» והלקוח האמיתי הוסר.
עכשיו: תג paid_wrong_account, כרטיס ⚠️ לבעל העסק, בלי מענה אוטומטי; ההשהיה הקצרה של טענת תשלום נשארת.
"""
import pytest

from app.conversation import PAID_WRONG_ACCOUNT_TAG, Intent, State, Stop, _wrong_account_claim_862, normalize, respond
from evals.harness import build_ctx


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


FLAGGED = [
    "שילמתי לחשבון הלא נכון", "שילמתי בטעות לחשבון אחר", "שילמתי 1200 אבל לחברה הלא נכונה",
    "העברתי את ה-1200 לספק אחר בטעות", "העברתי בטעות לחשבון של מישהו אחר",
    "בטעות העברתי לחשבון אחר", "שילמנו לחשבון בנק לא נכון", "העברתי בביט למספר הלא נכון",
    "הפקדתי בטעות לחברה אחרת", "I paid to the wrong account", "I transferred it to the wrong company",
]


@pytest.mark.parametrize("text", FLAGGED)
def test_wrong_account_card_no_thanks(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM
    assert PAID_WRONG_ACCOUNT_TAG in d.tags
    assert d.reply is None and d.auto_send is False
    assert d.stop is not Stop.PERMANENT
    assert d.pause_until is not None          # לא רודפים אחרי מי שכתב ששילם — עד שבעל העסק בודק
    assert "חשבון / לנמען שגוי" in d.owner_summary and "הכסף לא הגיע" in d.owner_summary
    assert "טוען/ת ששילם/ה" not in d.owner_summary
    assert any("לחשבון הנכון" in a for a in d.owner_actions)


def test_shagui_is_wrong_account_since_863():
    """עד 862 «שגוי» נשאר מחלוקת («חולק/ת על החוב»); מנהל 863 — אותו טיפול כמו «הלא נכון» (tests/test_mgr863_*)."""
    d = _d("העברתי לחשבון שגוי")
    assert d.intent is Intent.PAID_CLAIM and PAID_WRONG_ACCOUNT_TAG in d.tags and d.reply is None


def test_summary_quotes_original_message_not_stripped():
    d = _d("העברתי בטעות לחשבון של מישהו אחר")
    assert '"העברתי בטעות לחשבון של מישהו אחר"' in d.owner_summary
    assert "המספר הוסר" not in d.owner_summary


def test_partial_split_keeps_amount_and_gets_tag():
    d = _d("שילמתי 600 לחשבון הלא נכון ו-600 לחשבון שלכם")
    assert d.intent is Intent.PAID_CLAIM and PAID_WRONG_ACCOUNT_TAG in d.tags and d.reply is None


# ── מה שבמכוון לא השתנה ──
@pytest.mark.parametrize("text", [
    "שילמתי", "שילמתי 1200", "שילמתי מחשבון אחר", "שילמתי מהחשבון של אשתי",
    "שילמתי לחשבון אחר",                                   # בלי «בטעות» — ייתכן חשבון אחר של העסק
    "שילמתי בטעות לחשבון אחר אבל כבר העברתי שוב",           # תשלום חוזר ⇒ טענת תשלום רגילה
    "שילמתי לחשבון הנכון", "שילמתי בטעות פעמיים",
])
def test_plain_paid_claim_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags
    assert d.reply and "עצרנו את התזכורות" in d.reply


@pytest.mark.parametrize("text", ["זה לא המספר של דנה", "שלחתם למספר הלא נכון", "טעות במספר",
                                  "זה המספר של מישהו אחר"])
def test_real_wrong_person_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags


def test_wrong_person_with_own_signal_stays():
    """«זה לא המספר שלי» עומד בפני עצמו — גם אם באותה הודעה יש «לחשבון של מישהו אחר»."""
    d = _d("זה לא המספר שלי, והעברתי בטעות לחשבון של מישהו אחר")
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags
    assert d.intent is Intent.WRONG_PERSON


def test_opt_out_wins():
    d = _d("שילמתי לחשבון הלא נכון, תסירו אותי")
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags


def test_negated_is_not_flagged():
    assert PAID_WRONG_ACCOUNT_TAG not in _d("לא שילמתי לחשבון הלא נכון").tags


def test_no_pay_verb_no_match():
    assert _wrong_account_claim_862(normalize("החשבונית נשלחה לחברה הלא נכונה")) is None
    assert _wrong_account_claim_862(normalize("שילמתי לחשבון הלא נכון")) is not None


def test_opted_out_customer_untouched():
    d = _d("שילמתי לחשבון הלא נכון", state=State.OPTED_OUT)
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags


def test_end_to_end_card_pause_and_no_auto_reply(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי בטעות לחשבון אחר")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "עצרנו את התזכורות" not in (row["body"] or "")


def test_end_to_end_someone_elses_account_not_removed(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "העברתי בטעות לחשבון של מישהו אחר")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "לא נפנה שוב" not in (row["body"] or "")
    assert svc.db.one("SELECT 1 AS x FROM suppressions LIMIT 1") is None
