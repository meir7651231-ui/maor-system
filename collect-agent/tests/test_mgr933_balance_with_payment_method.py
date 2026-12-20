"""מנהל 933 (מבקר 705 · XXXXXXXXXXXXXXXXX 🟠, שארית 932 (ב)): «שילמתי את היתרה» + אמצעי-תשלום + סכום ⇒ חלקי.
חוב 1,200 ₪. היה: «I paid the remaining balance via Bit: 300» / «שילמתי בביט את היתרה, 300» ⇒ «ששילם/ה 1,200 ₪.
התזכורות הושהו» — חוב של 900 ₪ נשכח. עכשיו «איך שולם» מותר איפה ש-«מתי שולם» מותר (932), עד שני מאפיינים ברצף.
ננעל גם מה שבמכוון לא השתנה: «כל היתרה» / «in full» ⇒ מלא; מילת-יחס שאינה אמצעי («on the invoice», «בחשבונית») ⇒
מלא; בלי סכום ⇒ מלא; עתיד ⇒ הבטחה; «…, 300 left» / «היתרה היא 300» ⇒ יתרה שנשארה ולא סכום ששולם.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    # אמצעי אחרי המושא, לפני המפריד
    "I paid the remaining balance via Bit: 300", "I paid the remaining balance by transfer: 300",
    "I paid the remaining balance by bank transfer: 300", "I paid the remaining balance with my card: 300",
    "I paid the balance in cash, 300", "I paid off the balance by check: 300",
    "I paid the remaining balance through the app: 300", "I paid the remaining balance using PayPal: 300",
    "שילמתי את היתרה בביט, 300", "שילמתי את היתרה בהעברה, 300", "שילמתי את היתרה בהעברה בנקאית, 300",
    "העברתי את היתרה במזומן, 300", "שילמתי את היתרה דרך האפליקציה, 300", "שילמתי את יתרת החוב בפייבוקס, 300",
    # אמצעי בין הפועל למושא
    "I paid via Bit the remaining balance: 300", "I paid by transfer the balance, 300",
    "שילמתי בביט את היתרה, 300", "שילמתי בהעברה את היתרה, 300", "שילמתי דרך האפליקציה את היתרה, 300",
    "שילמתי באשראי את היתרה של 300", "שילמתי עם הכרטיס את היתרה, 300",
    # אמצעי + זמן, בשני הסדרים
    "I paid the balance through the app yesterday: 300", "I paid the remaining balance yesterday via Bit: 300",
    "שילמתי אתמול בביט את היתרה, 300", "שילמתי את היתרה אתמול בביט, 300", "שילמתי את היתרה בביט לפני יומיים, 300",
])
def test_method_keeps_partial(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot == 30000
    assert FULL not in _pre(d)


@pytest.mark.parametrize("text", [
    "I paid the whole balance via Bit: 300", "I paid by transfer the whole balance: 300",
    "I paid the balance in full: 300", "I paid the balance in full via Bit: 300",
    "שילמתי את כל היתרה בביט, 300", "שילמתי בביט את כל היתרה, 300",
    # מילת-יחס שאינה אמצעי תשלום — לא נוגעים (932)
    "I paid the remaining balance on my card: 300", "I paid the balance on the invoice: 300",
    "שילמתי את היתרה בחשבונית, 300",
    # בלי סכום / הסכום הוא מלוא החוב
    "I paid the remaining balance via Bit", "שילמתי בביט את היתרה", "I paid the remaining balance via Bit: 1200",
])
def test_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags
    assert FULL in _pre(d)


@pytest.mark.parametrize("text", ["I will pay the balance via Bit: 300", "אשלם את היתרה בביט, 300"])
def test_future_stays_promise(text):
    d = _d(text)
    assert "partial" not in d.tags and FULL not in _pre(d)
    assert "שישלם" in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי בביט, היתרה היא 300", "I paid the balance via Bit, 300 left",
                                  "I paid the deposit via Bit, the balance: 300", "שילמתי בביט את המקדמה, היתרה 300"])
def test_remaining_amount_is_not_paid_amount(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot is None


def test_end_to_end_method(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי את היתרה בהעברה, 300")
    assert FULL not in (out.get("owner_summary") or "").split("ההודעה:")[0]
