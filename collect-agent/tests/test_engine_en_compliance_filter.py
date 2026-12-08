"""משפט 8.12 §5 ממצא 1 (הכרעת Grok §3ב): מסנן הניסוח היה עברי בלבד.

לפני: «we will sue you / collection agency», «final warning… your employer», «special offer, 50% discount»,
«late fees and interest», «pay now or else» ⇒ אפס הפרות — הגנות §3.1 לא חלו על אנגלית (לא על תבנית מתורגמת
ולא על טיוטה שבעל העסק עורך). עכשיו `EN_LEGAL_BLACKLIST` / `EN_MARKETING_BLACKLIST` באותן קטגוריות.
בקרות (חיובי-שווא): שם עסק באנגלית שמכיל מילה מהרשימה מוסר לפני הבדיקה; תבנית תזכורת נקייה עוברת; «interested»,
«courteous», «supporting» לא נתפסים; עברית ביט-זהה."""
from __future__ import annotations

import pytest

from app import compliance

R = compliance.Rules(business="Studio Meir", payment_link="https://pay.example/x")


@pytest.mark.parametrize("text,cat", [
    ("Studio Meir: we will sue you", "court"),
    ("Studio Meir: this goes to a collection agency", "enforcement"),
    ("Studio Meir: our lawyer will contact you", "lawyer"),
    ("Studio Meir: final notice for invoice 1042", "warning_letter"),
    ("Studio Meir: we will contact your employer", "third_party"),
    ("Studio Meir: late fees and interest will be added", "fees"),
    ("Studio Meir: pay now or else", "threat"),
    ("Studio Meir: invoice 1042 is overdue", "judgmental"),
    ("Studio Meir: please pay immediately", "pressure"),
    ("Studio Meir: this will affect your credit score", "credit"),
    ("Studio Meir: special offer this week", "marketing"),
    ("Studio Meir: 50% off if you pay today", "discount"),
    ("Studio Meir: we may garnish your wages", "seizure"),
    ("Studio Meir: we will report you to the police", "police"),
])
def test_english_violation_caught(text, cat):
    assert cat in compliance.violations(text, R)


@pytest.mark.parametrize("text,business", [
    ("Studio Meir: a reminder about invoice 1042 for 1,200 ₪. To pay: https://pay.example/x Reply STOP to opt out.",
     "Studio Meir"),
    ("Food Court Cafe: a reminder about invoice 1042. To pay: https://pay.example/x", "Food Court Cafe"),
    ("Interest Lab: thank you, payment received.", "Interest Lab"),
    ("Studio Meir: if you're interested in a payment plan, reply here. We appreciate your support.", "Studio Meir"),
])
def test_clean_english_passes(text, business):
    r = compliance.Rules(business=business, payment_link="https://pay.example/x")
    assert compliance.violations(text, r) == []


def test_allow_discount_respected_in_english():
    r = compliance.Rules(business="Studio Meir", allow_discount=True)
    assert "discount" not in compliance.violations("Studio Meir: 10% discount for early payment", r)


def test_hebrew_unchanged():
    assert compliance.violations("סטודיו מאיר: תזכורת על חשבונית 1042 ע\"ס 1,200 ₪. לתשלום: https://pay.example/x",
                                 compliance.Rules(business="סטודיו מאיר", payment_link="https://pay.example/x")) == []


def test_stop_instruction_not_shouting_but_caps_still_are():
    assert compliance.violations("Studio Meir: invoice 1042. Reply STOP to opt out.", R) == []
    assert compliance.violations("Studio Meir: Text STOP to unsubscribe", compliance.Rules(business="")) == []
    assert "pressure" in compliance.violations("Studio Meir: PAY TODAY. Reply STOP to opt out.", R)
    assert "pressure" in compliance.violations("Studio Meir: STOP ignoring us", R)
