"""מבקר סבב 445 · AAAAAAAA ✓ (מנהל 689: «I don't owe this/that/it» = מחלוקת) — תקיפת התיקון מול טבלת העיתוי
(`tests/test_engine_dispute_timing_table.py`: «לא חייבת אותה עכשיו» ערום / «…עכשיו, אשלם בסוף החודש» ⇒ **לא** מחלוקת).
DDDDDDDD — התיקון לא כיבד את הכלל: «I don't owe this yet, it's due next week», «I don't owe this now, I'll pay on the
10th», «I don't owe it until next month» ⇒ מחלוקת (disputed + השהיה + כרטיס דחוף) על לקוח שאומר מתי ישלם. וגם בעברית,
כשהמושא «את זה» במקום «אותה» — «אני לא חייבת את זה עכשיו, אשלם בסוף החודש» ⇒ מחלוקת (הטבלה בודקת רק «אותה/אותו»).
בעלים: גבי מנוע · `app/conversation.py` → `RX[Intent.DISPUTE]` (+ הרחבת הטבלה ל«את זה» ולאנגלית).
בקרות: «I don't owe this», «I don't owe this, it's wrong» ⇒ מחלוקת.
"""
import pytest

from app.conversation import Intent, detect


@pytest.mark.xfail(strict=True, reason="DDDDDDDD: עיתוי באנגלית / «את זה» מזוהה כמחלוקת")
@pytest.mark.parametrize("text", ["I don't owe this yet, it's due next week",
                                  "I don't owe this now, I'll pay on the 10th",
                                  "I don't owe it until next month", "I don't owe this until the 15th",
                                  "אני לא חייבת את זה עכשיו, אשלם בסוף החודש", "אני לא חייבת את זה עדיין"])
def test_owe_timing_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)


@pytest.mark.parametrize("text", ["I don't owe this", "I don't owe this, it's wrong", "we don't owe you anything",
                                  "אני לא חייבת אותה עכשיו כי היא שגויה"])
def test_control_owe_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו", "אני לא חייבת אותה עכשיו, אשלם בסוף החודש"])
def test_control_hebrew_timing_table_holds(text):
    assert Intent.DISPUTE not in detect(text)
