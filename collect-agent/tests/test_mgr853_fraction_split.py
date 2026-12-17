"""מנהל 853 (מבקר 639 · JJJJJJJJJJJJJJJ): חלוקת שברים באותו משפט מסתכמת.
חוב 1,200 ₪. לפני התיקון: «שילמתי חצי בביט וחצי במזומן» / «חצי וחצי» / «שליש ושני שליש» / «50% ו-600» ⇒ partial,
והלקוח ששילם הכול קיבל «רשמנו שהעברתם חלק מהסכום». עכשיו: חלקים צמודים לפועל התשלום ומחוברים במפורש שמסתכמים
בדיוק למלוא החוב ⇒ טענת תשלום מלאה, תג fraction_split והערה בכרטיס. כל השאר — ללא שינוי.
"""
import pytest

from app.conversation import FRACTION_SPLIT_TAG, _fraction_split_853, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


FULL = [
    "שילמתי חצי וחצי",
    "שילמתי חצי בביט וחצי במזומן",
    "שילמתי חצי בביט והחצי השני במזומן",
    "שילמתי חצי ועוד חצי",
    "העברתי חצי אתמול וחצי היום",
    "שילמתי שליש ושני שליש",
    "שילמתי רבע בצ'ק ושלושה רבעים בהעברה",
    "שילמתי 1/3 ו-2/3",
    "שילמתי חצי ו-50%",
    "שילמתי 50% ו-600",
    "שילמתי חצי ו-600",
    "שילמתי חצי ו-600 ש\"ח",
    "שילמתי הכל, חצי בביט וחצי במזומן",
    "I paid half by bit and half in cash",
]


@pytest.mark.parametrize("text", FULL)
def test_split_that_sums_to_the_whole_debt_is_a_full_claim(text):
    d = _d(text)
    assert "partial" not in d.tags
    assert FRACTION_SPLIT_TAG in d.tags
    assert d.reply and "חלק מהסכום" not in d.reply and "עצרנו את התזכורות" in d.reply
    assert "1,200 ₪" in d.owner_summary and "תיאר/ה חלוקה" in d.owner_summary and "יחד מלוא החוב" in d.owner_summary
    assert d.pause_until is not None


def test_card_quotes_the_split_with_the_payment_methods():
    assert "«חצי בביט וחצי במזומן»" in _d("שילמתי חצי בביט וחצי במזומן").owner_summary
    assert "«רבע בצ'ק ושלושה רבעים בהעברה»" in _d("שילמתי רבע בצ'ק ושלושה רבעים בהעברה").owner_summary


# לא מסתכם למלוא החוב, או שהמשך המשפט עתידי / שלילי / יתרה / שאלה ⇒ נשאר חלקי, בלי התג
STILL_PARTIAL = [
    "שילמתי חצי",
    "שילמתי חצי ורבע",
    "שילמתי שליש ושליש",
    "שילמתי חצי וחצי וחצי",
    "שילמתי חצי ו-500",
    "שילמתי חצי ו-600 דולר",
    "שילמתי חצי ו-15 בחודש",
    "שילמתי חצי וחצי אשלם מחר",
    "שילמתי חצי וחצי נשאר",
    "שילמתי חצי וחצי עוד לא",
    "שילמתי חצי וחצי בשבוע הבא",
    "שילמתי חצי והחצי השני יגיע",
    "שילמתי חצי ואת החצי השני כשאקבל משכורת",
    "שילמתי חצי וחצי אני רוצה לשלם בחודש הבא",
    "שילמתי חצי וחצי?",
    "שילמתי חצי. וחצי אחר כך",
    "paid half and half later",
    "שילמתי חצי, 600",
    "שילמתי 600 שזה חצי",
    "שילמתי 50% שזה 600",
]


@pytest.mark.parametrize("text", STILL_PARTIAL)
def test_not_a_full_split_stays_partial(text):
    d = _d(text)
    assert "partial" in d.tags
    assert FRACTION_SPLIT_TAG not in d.tags
    assert "תיאר/ה חלוקה" not in d.owner_summary


def test_percent_only_split_stays_with_852():
    d = _d("שילמתי 50% בביט ו-50% במזומן")
    assert "percent_split" in d.tags and FRACTION_SPLIT_TAG not in d.tags and "partial" not in d.tags


@pytest.mark.parametrize("text,paid", [
    ("שילמתי 1200", 120000), ("שילמתי 600 ועוד 600", 120000), ("שילמתי אלף וחצי", 150000)])
def test_plain_amounts_unchanged(text, paid):
    d = _d(text)
    assert d.paid_agorot == paid and FRACTION_SPLIT_TAG not in d.tags


def test_amount_share_is_relative_to_the_debt():
    # «חצי ו-600» הוא מלוא החוב רק כשהחוב 1,200 ₪
    assert FRACTION_SPLIT_TAG in _d("שילמתי חצי ו-1,200", total=240000).tags
    assert "partial" in _d("שילמתי חצי ו-600", total=240000).tags


def test_amount_share_ignored_when_debt_unknown():
    assert _fraction_split_853("שילמתי חצי ו-600", 0) == ("", "שילמתי חצי ו-600")


def test_helper_masks_only_the_shares():
    quote, masked = _fraction_split_853("שילמתי חצי בביט וחצי במזומן", 120000)
    assert quote == "חצי בביט וחצי במזומן"
    assert masked.startswith("שילמתי ") and masked.endswith(" במזומן") and "חצי" not in masked
    assert len(masked) == len("שילמתי חצי בביט וחצי במזומן")


def test_end_to_end_reply_is_not_partial(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי בביט וחצי במזומן")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "חלק מהסכום" not in body and "עצרנו את התזכורות" in body
