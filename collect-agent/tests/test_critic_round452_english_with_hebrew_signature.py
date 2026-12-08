"""מבקר סבב 452 · KKKKKKKK ✓ (מנהל 697)
— «court-ordered» / «courtroom» / «liened» שוב נחסמים; «Court-Anne» / «Lien-Hua» נקיים.
תחום חדש — שער האנגלית של §3ב (`writes_english`, «הודעה מעורבת ⇒ עברית»):
LLLLLLLL — לקוח שכותב באנגלית וחותם/מצטט מילה עברית אחת
— «how can I pay? - דנה», «Hi, how can I pay invoice חשבונית 1002?»,
«who is this? sent from my iPhone / נשלח מה-iPhone שלי» — נחשב «עברית» ⇒ ב-safe_auto הטיוטה העברית יוצאת **לבד**
ללקוח שלא קורא עברית, בלי `en_free_text` ובלי כרטיס «לתרגם». חתימה (שם הלקוח) / ציטוט / חתימת מכשיר אינם עדות שהלקוח
קורא עברית — ההכרעה (§3ב) היא על «לקוח שכותב באנגלית».
בעלים: גבי מנוע · `app/conversation.py` → `writes_english` / `_english_gate`.
הצעה: להכריע לפי השפה השולטת אחרי הסרת שם הלקוח, «חשבונית <מספר>» וחתימת מכשיר — או ספירת מילים לטיניות מול עבריות.
בקרות: אנגלית נקייה ⇒ HOLD + תג; עברית / «ok תודה» ⇒ בלי תג.
"""
from datetime import date

import pytest

from app.conversation import EN_FREE_TEXT_TAG, Context, OwnerPolicy, respond

AUTO = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
               payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))


@pytest.mark.xfail(strict=True, reason="LLLLLLLL: אנגלית + חתימה/ציטוט עברי ⇒ טיוטה עברית יוצאת לבד")
@pytest.mark.parametrize("text", ["how can I pay? - דנה", "Hi, how can I pay invoice חשבונית 1002?",
                                  "who is this? sent from my iPhone / נשלח מה-iPhone שלי"])
def test_english_with_hebrew_signature_held(text):
    d = respond(text, AUTO)
    assert d.reply and d.auto_send is False and EN_FREE_TEXT_TAG in d.tags


@pytest.mark.parametrize("text", ["how can I pay?", "who is this?"])
def test_control_pure_english_held(text):
    d = respond(text, AUTO)
    assert d.auto_send is False and EN_FREE_TEXT_TAG in d.tags


@pytest.mark.parametrize("text", ["איך משלמים?", "ok תודה", "מי זה?"])
def test_control_hebrew_no_tag(text):
    assert EN_FREE_TEXT_TAG not in respond(text, AUTO).tags
