"""מנהל 859 (מבקר 644 · OOOOOOOOOOOOOOO): «חזר אבל העברתי שוב» בחלוקת סכומים. חוב 1,200 ₪.
לפני: «שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב» ⇒ partial 600, הלקוח קיבל «חלק מהסכום (600 ₪)» על תשלום מלא.
עכשיו: החלק שחזר ושולם מחדש נספר, והחלוקה מסתכמת כרגיל. הבקרות נועלות את מה שבמכוון לא השתנה.
"""
import pytest

from app.conversation import _amount_split_repaid_859, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב",
    "שילמתי 600 בביט ו-600 בכרטיס שנדחה אבל שילמתי שוב",
    "שילמתי 600 בביט ו-600 בצ'ק שחזר, אחר כך העברתי שוב",
    "שילמתי 600 ו-600 שחזר אבל העברתי שוב",
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אז העברתי בביט",
    "I paid 600 by bit and 600 by check that bounced but I paid again",
])
def test_repaid_amount_split_is_full(text):
    d = _d(text)
    assert d.paid_agorot == 120000, d.paid_agorot
    assert "partial" not in d.tags and "paid_part_failed" not in d.tags, d.tags
    assert "עצרנו את התזכורות" in d.reply and "חלק מהסכום" not in d.reply


def test_repaid_split_below_debt_sums_both_parts():
    d = _d("שילמתי 400 בביט ו-400 בצ'ק שחזר אבל העברתי שוב")
    assert d.paid_agorot == 80000 and "partial" in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.parametrize("text", [
    "שילמתי 600 בביט ו-600 בצ'ק שחזר",                          # בלי תשלום חוזר
    "שילמתי 600 ו-600 שחזר",
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב 300",        # תשלום חוזר עם סכום
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב רק חצי",     # תשלום חוזר חלקי
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל אעביר שוב מחר",         # עתידי
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל לא העברתי שוב",         # שלול
    "שילמתי 600 בביט ו-600 בצ'ק שחזר ועוד לא שילמתי שוב",
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב וגם הוא חזר",  # גם התשלום החוזר נכשל
])
def test_controls_stay_partial(text):
    d = _d(text)
    assert d.paid_agorot == 60000 and "partial" in d.tags, (d.paid_agorot, d.tags)


def test_control_failed_part_tag_kept():
    assert "paid_part_failed" in _d("שילמתי 600 בביט ו-600 בצ'ק שחזר").tags
    assert "paid_part_failed" in _d("שילמתי 600 בביט ו-600 בצ'ק שחזר אבל אעביר שוב מחר").tags


@pytest.mark.parametrize("text", [
    "שילמתי 1200 בצ'ק שחזר אבל העברתי שוב",   # סכום יחיד — לא חלוקה, הטקסט לא משתנה
    "שילמתי 600 בביט ו-600 בצ'ק",
    "שילמתי 1200",
])
def test_helper_leaves_non_split_text_alone(text):
    assert _amount_split_repaid_859(text) == text


def test_helper_strips_only_the_failure_and_repayment():
    assert _amount_split_repaid_859("שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב") == "שילמתי 600 בביט ו-600 בצ'ק"


def test_end_to_end_repaid(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "חלק מהסכום" not in body and "עצרנו את התזכורות" in body
