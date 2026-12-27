"""מנהל 1044 · שארית 1043 (ג) (⚖️ משפט 26.12 §23).

«הוא מסרב לשלם, תשלחו חשבונית חדשה» / «היא לא תשלם. שלחו פירוט» / «he refuses to pay, send a new invoice» — סירוב בגוף
שלישי + בקשת העתק **בלי** «עד ש» ⇒ היו COPY_REQUEST + Stop.NONE, עם טיוטה «נשלח לכם שוב את חשבונית 1001» לכתובת שחזקת
הצד השלישי חלה עליה. עכשיו: בדיוק שתי פסוקיות, אחת לבדה סירוב בגוף שלישי והשנייה לבדה בקשת העתק ⇒ DISPUTE + השהיה +
כרטיס, אפס פרטי חוב במענה; הבקשה נשארת בציטוט ובתג copy_request_in_refusal.
"""
import re

import pytest

from app.conversation import COPY_IN_REFUSAL_TAG_1043, THIRD_REFUSAL_TAG_1008, Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/|חשבונית", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "הוא מסרב לשלם, תשלחו חשבונית חדשה",
    "היא מסרבת לשלם. תשלחו חשבונית",
    "הוא לא ישלם, תשלחו חשבונית חדשה",
    "היא לא תשלם, שלחו פירוט",
    "he refuses to pay, send a new invoice",
    "תשלחו חשבונית חדשה, הוא מסרב לשלם",          # סדר הפוך
])
def test_third_person_refusal_plus_copy_request_pauses(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.auto_send, (d.intent, d.stop, d.tags)
    assert THIRD_REFUSAL_TAG_1008 in d.tags and COPY_IN_REFUSAL_TAG_1043 in d.tags
    assert not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply
    assert d.owner_summary.startswith("🔴 צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם:"), d.owner_summary
    assert text[:20] in d.owner_summary


def test_kin_subject_keeps_dispute_head():
    d = _d("בעלי מסרב לשלם, תשלחו חשבונית")
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and COPY_IN_REFUSAL_TAG_1043 in d.tags
    assert "חולק/ת על החוב" in d.owner_summary


@pytest.mark.parametrize("text", [
    "אני מסרב לשלם, תשלחו חשבונית חדשה",           # גוף ראשון — לא §23
    "הוא מסרב לשלם, תשלחו חשבונית חדשה?",          # שאלה
    "הוא מסרב לשלם לי, תשלחו חשבונית חדשה",        # הלקוח של הכותב/ת
    "הוא ביקש שתשלחו חשבונית חדשה",               # בלי מפריד ובלי סירוב (בלי מפריד + סירוב ⇒ מנהל 1047)
    "הוא ישלם, תשלחו חשבונית חדשה",                # אין סירוב
    "תשלחו חשבונית חדשה, תודה",
    "אשתי אמרה, היא לא תשלם, תשלחו חשבונית",       # שלוש פסוקיות — מחוץ למסגרת
])
def test_controls_stay_copy_request(text):
    d = _d(text)
    assert d.intent is Intent.COPY_REQUEST and d.stop is Stop.NONE, (d.intent, d.stop)
    assert COPY_IN_REFUSAL_TAG_1043 not in d.tags


def test_receipt_request_untouched():
    d = _d("הם מסרבים לשלם, תשלחו קבלה")
    assert d.intent is Intent.COPY_REQUEST and d.stop is Stop.PAUSE and "receipt_request" in d.tags


def test_plain_refusal_has_no_copy_tag():
    assert COPY_IN_REFUSAL_TAG_1043 not in _d("הוא מסרב לשלם").tags
