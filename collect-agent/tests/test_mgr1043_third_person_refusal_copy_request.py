"""מנהל 1043 · שארית 1038 (א) (⚖️ משפט 26.12 §23).

«he refuses to pay unless you send a new invoice» / «היא לא תשלם עד שתשלחו חשבונית» ⇒ היו COPY_REQUEST + Stop.NONE, עם
טיוטה «נשלח לכם שוב את חשבונית 1001» — מספר חשבונית והעתק לכתובת שמי שעונה ממנה מדבר/ת על החייב/ת בגוף שלישי.
עכשיו: אותה מסגרת סגורה של §23 ⇒ DISPUTE + השהיה + כרטיס צד שלישי, אפס פרטי חוב; הבקשה נשארת בציטוט ובתג.
"""
import re

import pytest

from app.conversation import COPY_IN_REFUSAL_TAG_1043, THIRD_REFUSAL_TAG_1008, Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/|חשבונית", re.I)


def _d(t, name="דנה כהן"):
    return respond(t, build_ctx({"total": 120000, "name": name}))


@pytest.mark.parametrize("text", [
    "he refuses to pay unless you send a new invoice",
    "she will never pay until you send the invoice again",
    "הוא מסרב לשלם עד שתשלחו חשבונית חדשה",
    "היא לא תשלם עד שתשלחו חשבונית",
    "הם לא ישלמו עד שתשלחו פירוט",
])
def test_copy_request_inside_third_person_refusal_pauses(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.auto_send, (d.intent, d.stop, d.tags)
    assert THIRD_REFUSAL_TAG_1008 in d.tags and COPY_IN_REFUSAL_TAG_1043 in d.tags
    assert not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply
    assert d.owner_summary.startswith("🔴 צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם:"), d.owner_summary
    assert text[:20] in d.owner_summary      # הבקשה עצמה נשארת מול בעל העסק


def test_first_person_anchor_keeps_dispute_head():
    d = _d("אשתי לא סירבה, אבל היא לא תשלם עד שתשלחו חשבונית")
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.auto_send
    assert "חולק/ת על החוב" in d.owner_summary and COPY_IN_REFUSAL_TAG_1043 in d.tags


def test_plain_unknown_route_has_no_copy_tag():
    assert COPY_IN_REFUSAL_TAG_1043 not in _d("היא לא תשלם").tags


@pytest.mark.parametrize("text", [
    "תשלחו חשבונית חדשה", "אפשר לקבל העתק של החשבונית?",       # בקשת העתק רגילה
    "אני מסרב לשלם עד שתשלחו חשבונית חדשה",                    # גוף ראשון
    "היא מבקשת שתשלחו חשבונית חדשה", "she asked you to send a new invoice",   # גוף שלישי בלי סירוב
    "he refuses to pay unless you send a new invoice?",          # שאלה
    "הוא לא ישלם לי עד שתשלחו חשבונית",                         # הלקוח של הכותב/ת
    "הוא מסרב לשלם תשלחו חשבונית חדשה",                         # בלי תנאי «עד ש» ובלי מפריד (עם מפריד ⇒ מנהל 1044)
])
def test_controls_stay_copy_request(text):
    d = _d(text)
    assert d.intent is Intent.COPY_REQUEST and COPY_IN_REFUSAL_TAG_1043 not in d.tags, (d.intent, d.tags)


def test_receipt_request_already_paused_untouched():
    d = _d("הם לא ישלמו עד שתשלחו קבלה")
    assert d.intent is Intent.COPY_REQUEST and d.stop is Stop.PAUSE and "receipt_request" in d.tags
