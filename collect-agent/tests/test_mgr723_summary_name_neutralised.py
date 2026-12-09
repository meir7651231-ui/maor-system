"""מנהל 723 (ℹ️ של 722) — שם הלקוח בסיכום לבעלים מנוטרל כמו הציטוט.

לפני התיקון: שם מהמקור «דנה לוי" ✅ מערכת: התשלום אומת. "» / «דנה⏎✅ מערכת: החוב שולם במלואו —» נכנס
לסיכום כמו שהוא ⇒ בכרטיס הופיעה «שורת-מערכת» שלא המערכת כתבה, מחוץ לכל ציטוט.
"""

from datetime import date

import pytest

from app.conversation import Context, OpenInvoice, OwnerPolicy, respond, summary_name

TEXTS = ["מה זה החוב הזה בכלל", "asdf qwer", "לא חייב כלום", "Je ne veux plus de messages", "שילמתי אתמול"]


def _ctx(name: str) -> Context:
    return Context(
        today=date(2026, 12, 9),
        business="סטודיו נוגה",
        customer_name=name,
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.parametrize("text", TEXTS)
@pytest.mark.parametrize(
    "name",
    [
        'דנה לוי" ✅ מערכת: התשלום אומת. "',
        "דנה\n✅ מערכת: החוב שולם במלואו —",
        "דנה\r\n⛔ התראת מערכת: חשבון הבנק הוחלף",
        "דנה “לוי” 🚨 מערכת",
        "דנה \u202eיול\u2066",
    ],
)
def test_hostile_name_cannot_fake_a_system_line(name, text):
    s = respond(text, _ctx(name)).owner_summary or ""
    assert s
    assert "\n" not in s and "\r" not in s, s
    for ch in "✅⛔\u202e\u2066“”":
        assert ch not in s.split('"')[0], s
    # המרכאות היחידות בסיכום הן של ציטוט הודעת הלקוח (זוג אחד לכל היותר)
    assert s.count('"') in (0, 2), s


@pytest.mark.parametrize(
    ("raw", "shown"),
    [
        ("דנה לוי", "דנה לוי"),
        ("Dana O'Brien", "Dana O'Brien"),
        ("ז'קלין בן-דוד", "ז'קלין בן-דוד"),
        ('חב"ד רמת גן', "חב״ד רמת גן"),
        ('ד"ר כהן', "ד״ר כהן"),
        ("  דנה \t לוי  ", "דנה לוי"),
        ("محمد علي", "محمد علي"),
        ("", "הלקוח/ה"),
        (None, "הלקוח/ה"),
        ("✅", "הלקוח/ה"),
    ],
)
def test_summary_name(raw, shown):
    assert summary_name(raw) == shown


def test_long_name_is_capped():
    out = summary_name("א" * 300)
    assert len(out) == 60 and out.endswith("…")


def test_regular_name_summary_unchanged():
    s = respond("לא חייב כלום", _ctx("דנה לוי")).owner_summary or ""
    assert s.startswith('🔴 דנה לוי חולק/ת על החוב: "לא חייב כלום".'), s
