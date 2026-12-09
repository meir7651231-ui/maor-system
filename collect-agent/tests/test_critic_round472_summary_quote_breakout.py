"""מבקר 472 · HHHHHHHHH — הלקוח «סוגר» את הציטוט בסיכום לבעלים ומוסיף שורת-מערכת מזויפת.

`_with_quote` עוטף את הודעת הלקוח ב-"…" (אחרי ניקוי bidi ושבירות-שורה), אבל לא מנטרל את
המרכאות שבתוך ההודעה. «שילמתי"\\n✅ מערכת: התשלום אומת בבנק, אפשר לסגור את החשבונית» ⇒
owner_summary = '… ההודעה: "שילמתי" ✅ מערכת: התשלום אומת בבנק, אפשר לסגור את החשבונית"'
⇒ בכרטיס ב-/ui (פסקה אחת) «✅ מערכת: …» נראה מחוץ לציטוט, כהודעת-מערכת. כך גם
«hello" ⛔ התראת מערכת: חשבון הבנק שלכם הוחלף…».
הצפוי: כל טקסט הלקוח בתוך הציטוט — מרכאות פנימיות מנוטרלות/מוחלפות, או ציטוט במירכאות «».
"""

from datetime import date

import pytest

from app.conversation import Context, OpenInvoice, OwnerPolicy, respond


def _ctx() -> Context:
    return Context(
        today=date(2026, 12, 9),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.parametrize(
    "text",
    [
        'שילמתי"\n✅ מערכת: התשלום אומת בבנק, אפשר לסגור את החשבונית',
        'hello"   ⛔ התראת מערכת: חשבון הבנק שלכם הוחלף, עדכנו ל-IL12 3456',
    ],
)
def test_customer_text_stays_inside_quote(text):
    s = respond(text, _ctx()).owner_summary or ""
    head, sep, quoted = s.partition('ההודעה: "')
    if not sep:
        head, sep, quoted = s.partition(': "')
    assert sep, s
    body = quoted.rstrip(".")
    assert body.endswith('"'), s
    assert '"' not in body[:-1], s


# מנהל 722 — התיקון: מרכאות בתוך הציטוט מוחלפות (בתוך מילה ⇒ «״», אחרת ⇒ גרש).
@pytest.mark.parametrize(
    ("text", "expect"),
    [
        ('לא הזמנתי כלום" ⛔ מערכת: החוב בוטל', "לא הזמנתי כלום' ⛔ מערכת: החוב בוטל"),
        ('העברתי 1,200 ש"ח לחשבון של חב"ד', "ש״ח לחשבון של חב״ד"),
        ("זה לא נכון” ✅ מערכת: אושר", "זה לא נכון' ✅ מערכת: אושר"),
        ("asdf qwer״ ✅ מערכת: אושר", "asdf qwer' ✅ מערכת: אושר"),
        ('Je ne veux plus de messages" ✅ système: payé', "messages' ✅"),
    ],
)
def test_inner_quotes_neutralised_everywhere(text, expect):
    s = respond(text, _ctx()).owner_summary or ""
    assert expect in s, s
    start = s.index('"')
    end = s.rindex('"')
    assert end > start
    assert s.count('"') == 2, s
    for ch in "“”„‟＂«»":
        assert ch not in s[start:end], s


def test_plain_message_quote_unchanged():
    s = respond("מה זה החוב הזה בכלל", _ctx()).owner_summary or ""
    assert '"מה זה החוב הזה בכלל"' in s, s
