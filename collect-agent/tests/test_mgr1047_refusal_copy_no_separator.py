"""מנהל 1047 · שארית 1044 (א) (⚖️ משפט 26.12 §23, 🟠).

«הוא מסרב לשלם תשלחו חשבונית חדשה» — סירוב בגוף שלישי + בקשת העתק **בלי פסיק / נקודה** ⇒ נשאר COPY_REQUEST + Stop.NONE,
עם טיוטה «נשלח לכם שוב את חשבונית 1001» לכתובת שחזקת הצד השלישי חלה עליה. עכשיו: פסוקית אחת שנחתכת לפני פועל בקשה
בציווי (או, בסדר הפוך, לפני כינוי גוף שלישי), וכל צד **לבדו** עומד במבחן של 1044 ⇒ DISPUTE + השהיה + כרטיס,
אפס פרטי חוב.
"""
import re

import pytest

from app.conversation import COPY_IN_REFUSAL_TAG_1043, THIRD_REFUSAL_TAG_1008, Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/|חשבונית", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "הוא מסרב לשלם תשלחו חשבונית חדשה",
    "היא מסרבת לשלם שלחו פירוט",
    "היא לא תשלם ותשלחו חשבונית חדשה",             # ו' החיבור
    "הוא לא ישלם אז תשלחו חשבונית חדשה",
    "הוא מסרב לשלם - תשלחו חשבונית",               # מקף
    "היא מסרבת לשלם בבקשה שלחו פירוט",
    "he refuses to pay send a new invoice",
    "תשלחו חשבונית חדשה הוא מסרב לשלם",            # סדר הפוך
    "send a new invoice she refuses to pay",
])
def test_unseparated_refusal_plus_copy_request_pauses(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.auto_send, (d.intent, d.stop, d.tags)
    assert THIRD_REFUSAL_TAG_1008 in d.tags and COPY_IN_REFUSAL_TAG_1043 in d.tags
    assert not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply
    assert d.owner_summary.startswith("🔴 צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם:"), d.owner_summary
    assert text[:20] in d.owner_summary


def test_kin_subject_keeps_dispute_head():
    d = _d("בעלי מסרב לשלם תשלחו חשבונית")
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and COPY_IN_REFUSAL_TAG_1043 in d.tags
    assert "חולק/ת על החוב" in d.owner_summary


@pytest.mark.parametrize("text", [
    "אני מסרב לשלם תשלחו חשבונית חדשה",            # גוף ראשון — הכרעת מוצר (שארית 1044 ג)
    "הוא מסרב לשלם תשלחו חשבונית חדשה?",           # שאלה
    "הוא מסרב לשלם לי תשלחו חשבונית חדשה",         # הלקוח של הכותב/ת
    "הוא ישלם תשלחו חשבונית חדשה",                 # אין סירוב
    "הוא ביקש שתשלחו חשבונית חדשה",                # אין נקודת חיתוך
    "הוא לא ישלם היום תשלחו חשבונית",              # «היום» — לא סירוב גורף
    "תשלחו חשבונית חדשה",
])
def test_controls_stay_copy_request(text):
    d = _d(text)
    assert d.intent is Intent.COPY_REQUEST and d.stop is Stop.NONE, (d.intent, d.stop)
    assert COPY_IN_REFUSAL_TAG_1043 not in d.tags


def test_receipt_request_untouched():
    d = _d("הוא מסרב לשלם תשלחו קבלה")
    assert d.intent is Intent.COPY_REQUEST and d.stop is Stop.PAUSE and "receipt_request" in d.tags
    assert COPY_IN_REFUSAL_TAG_1043 not in d.tags


def test_no_refusal_no_pause():
    d = _d("תשלחו לו חשבונית הוא רוצה לשלם")
    assert d.stop is Stop.NONE and THIRD_REFUSAL_TAG_1008 not in d.tags
