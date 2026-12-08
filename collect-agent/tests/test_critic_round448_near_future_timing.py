"""מבקר סבב 448 · EEEEEEEE ✓ (מנהל 692: שלילה גורפת אחרי התואר = מחלוקת) — תקיפת התיקון:
FFFFFFFF — הזיהוי רחב מדי: «ולא בעתיד **הקרוב**, רק בחודש הבא» / «וגם לא אחר כך **החודש**, רק בחודש הבא»
/ «not ever late, will pay the 10th» הם **עיתוי** (הלקוח אומר מתי ישלם), אבל נספרים כמחלוקת ⇒ השהיה מיותרת
וכרטיס דחוף לבעלים על לקוח שמבטיח לשלם. «בעתיד הקרוב» / «אחר כך החודש» אינם «אף פעם»; «never late» אינו «never owe».
בעלים: גבי מנוע · `app/conversation.py` → `RX[Intent.DISPUTE]` / `_HE_OWE_TIMING`.
בקרות: «…עכשיו ולא בעתיד» / «now or ever» ⇒ מחלוקת; «I never miss a payment» / «אף פעם לא איחרתי» ⇒ לא מחלוקת;
«…וגם לא בימים הקרובים, רק בסוף החודש» ⇒ לא מחלוקת (כבר תקין).
"""
import pytest

from app.conversation import Intent, detect


@pytest.mark.xfail(strict=True, reason="FFFFFFFF: עיתוי קרוב אחרי התואר נספר כשלילה גורפת")
@pytest.mark.parametrize("text", ["אני לא חייבת את זה עכשיו ולא בעתיד הקרוב, רק בחודש הבא",
                                  "אני לא חייבת את זה עכשיו ולא בעתיד הקרוב",
                                  "אני לא חייבת את זה עכשיו וגם לא אחר כך החודש, רק בחודש הבא",
                                  "I don't owe it now — not ever late, will pay the 10th"])
def test_near_future_timing_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)


@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו ולא בעתיד", "I don't owe this now or ever",
                                  "אני לא חייבת את זה עכשיו וגם לא אחר כך"])
def test_control_sweeping_never_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", ["I never miss a payment", "אף פעם לא איחרתי בתשלום",
                                  "אני לא חייבת אותה עכשיו וגם לא בימים הקרובים, רק בסוף החודש",
                                  "I don't owe this now or in the next 2 weeks"])
def test_control_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)
