"""מנהל 860 (שאריות 857 + 859): כרטיס בעל העסק מציין שחלק מהתשלום חזר ושולם מחדש. חוב 1,200 ₪.
לפני: «שילמתי חצי וחצי חזר אבל העברתי שוב» / «600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב» ⇒ כרטיס זהה לתשלום רגיל
(«טוען/ת ששילם/ה 1,200 ₪») — בעל העסק לא ידע שיש שתי תנועות לבדוק: זו שחזרה וזו שבאה במקומה.
עכשיו: תג `paid_part_repaid` + הערה בסיכום + פעולה. התשובה ללקוח, הסכום, המצב וההשהיה — ללא שינוי.
"""
import pytest

from app.conversation import PAID_PART_REPAID_TAG, _share_scan_855, _share_scan_860, respond
from evals.harness import build_ctx

NOTE = "חזר / לא עבר ושולם מחדש — לאמת שגם התשלום החוזר התקבל"
ACTION = "לאמת בבנק/בסליקה שהתשלום החוזר (במקום החלק שחזר) התקבל"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי חזר אבל העברתי שוב",                         # 857 — חלוקת שברים
    "שילמתי חצי בביט וחצי בצ'ק, חזר אבל שילמתי שוב",
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב",              # 859 — חלוקת סכומים
    "שילמתי 600 בביט ו-600 בכרטיס שנדחה אבל שילמתי שוב",
    "שילמתי 600 ו-600 שחזר אבל העברתי שוב",
    "I paid 600 by bit and 600 by check that bounced but I paid again",
])
def test_repaid_full_claim_is_flagged_for_owner(text):
    d = _d(text)
    assert PAID_PART_REPAID_TAG in d.tags, d.tags
    assert NOTE in d.owner_summary, d.owner_summary
    assert ACTION in d.owner_actions, d.owner_actions
    # התשובה ללקוח והסיווג — כמו ב-857 / 859
    assert "partial" not in d.tags and "paid_part_failed" not in d.tags, d.tags
    assert "עצרנו את התזכורות" in d.reply and "חזר" not in d.reply


def test_repaid_partial_split_is_flagged_too():
    d = _d("שילמתי 400 בביט ו-400 בצ'ק שחזר אבל העברתי שוב")
    assert d.paid_agorot == 80000 and "partial" in d.tags
    assert PAID_PART_REPAID_TAG in d.tags and NOTE in d.owner_summary


@pytest.mark.parametrize("text", [
    "שילמתי 1200",                                                # תשלום רגיל
    "שילמתי חצי בביט וחצי במזומן",                                 # חלוקה בלי כישלון
    "שילמתי 600 בביט ו-600 בהעברה",
    "שילמתי חצי וחצי לא חזר",                                      # «לא חזר» אינו תשלום חוזר
    "שילמתי 600 בביט ו-600 בצ'ק שחזר",                             # חזר ולא שולם מחדש ⇒ paid_part_failed, לא repaid
    "שילמתי חצי וחצי חזר",
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב 300",           # תשלום חוזר עם סכום — לא נספר (859)
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל אעביר שוב מחר",            # עתידי
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל לא העברתי שוב",            # שלול
    "שילמתי 600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב וגם הוא חזר",   # גם התשלום החוזר נכשל
    "שילמתי 1200 בצ'ק שחזר אבל העברתי שוב",                         # סכום יחיד — מחוץ להיקף 859
])
def test_controls_not_flagged(text):
    d = _d(text)
    assert PAID_PART_REPAID_TAG not in d.tags, d.tags
    assert NOTE not in (d.owner_summary or ""), d.owner_summary
    assert ACTION not in d.owner_actions


def test_failed_and_repaid_tags_are_mutually_exclusive():
    d = _d("שילמתי חצי וחצי חזר")
    assert "paid_part_failed" in d.tags and PAID_PART_REPAID_TAG not in d.tags


@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי חזר אבל העברתי שוב", "שילמתי חצי בביט וחצי במזומן", "שילמתי חצי וחצי חזר", "שילמתי 1200", "",
])
def test_scan_855_is_the_first_four_of_scan_860(text):
    full = _share_scan_860(text, 120000)
    assert _share_scan_855(text, 120000) == full[:4] and isinstance(full[4], bool)


def test_scan_860_repaid_flag():
    assert _share_scan_860("שילמתי חצי וחצי חזר אבל העברתי שוב", 120000)[4] is True
    assert _share_scan_860("שילמתי חצי בביט וחצי במזומן", 120000)[4] is False
    assert _share_scan_860("שילמתי חצי וחצי חזר", 120000)[4] is False
