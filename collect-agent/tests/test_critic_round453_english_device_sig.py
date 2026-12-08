"""מבקר סבב 453 · LLLLLLLL ✓ (מנהל 699: `customer_writes_english` — שפה שולטת אחרי הסרת חתימה/ציטוט/שמות) — תקיפה:
NNNNNNNN — `_DEVICE_SIG` מסיר רק חתימת מכשיר **עברית** («נשלח מה-iPhone שלי»); חתימה אנגלית («Sent from my Samsung
Galaxy smartphone.», «Sent from Yahoo Mail on Android») נספרת כמילים לטיניות ⇒ הודעה עברית קצרה («איך משלמים?»,
«שילמתי, תודה») ⇒ «אנגלית» ⇒ בלי מענה אוטומטי, ובעל העסק מקבל כרטיס 🌐 «לתרגם» — ועלול לתרגם לאנגלית ללקוחה שכתבה
בעברית (ואז שורת ההסרה האנגלית של 698).
בעלים: גבי מנוע · `app/conversation.py` → `_DEVICE_SIG` / `customer_writes_english`.
הצעה: גם «Sent from (my)? …» / «Get Outlook for …» / «Sent via …» בסוף ההודעה.
בקרות: «…Sent from my iPhone» (קצר) ⇒ עברית; אנגלית נקייה ⇒ אנגלית; «how can I pay? - דנה» ⇒ אנגלית (699 עומד).
"""
from datetime import date

import pytest

from app.conversation import Context, customer_writes_english

C = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי")


@pytest.mark.xfail(strict=True, reason="NNNNNNNN: חתימת מכשיר אנגלית הופכת הודעה עברית לאנגלית")
@pytest.mark.parametrize("text", ["איך משלמים?\nSent from Yahoo Mail on Android",
                                  "שילמתי, תודה\nSent from my Samsung Galaxy smartphone."])
def test_hebrew_with_english_device_sig_is_hebrew(text):
    assert not customer_writes_english(text, C)


@pytest.mark.parametrize("text", ["איך משלמים?\nSent from my iPhone", "איך משלמים?\nנשלח מה-iPhone שלי"])
def test_control_short_sig_hebrew(text):
    assert not customer_writes_english(text, C)


@pytest.mark.parametrize("text", ["how can I pay?", "how can I pay? - דנה"])
def test_control_english(text):
    assert customer_writes_english(text, C)
