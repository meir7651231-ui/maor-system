"""מבקר סבב 571 · TTTTTTTTTTTT 🟡 «גבי חיבורים» — PAYMENT_LINK עם `invoice=` קבוע ⇒ כל הלקוחות לאותה חשבונית.

`paylinks.with_invoice_param` משתמש ב-`q.setdefault("invoice", number)`: אם הקישור הקבוע של העסק כבר מכיל
`invoice=1001` (בעל העסק העתיק את הקישור מעמוד תשלום של חשבונית מסוימת — הדבר הטבעי להעתיק), כל תזכורת לכל
לקוח מקבלת `invoice=1001` — הלקוח רואה/משלם על מסמך של לקוח אחר, ותשלומו לא משויך לחשבונית שלו. גם המסלול
«מספר מוסתר» (מנהל 563/566, `number=""`) נשאר עם `invoice=1001` — המספר שהוסתר מהנוסח מוחלף במספר זר.
`config` מאמת רק https; אין אזהרה על פרמטר קבוע. בנוסף, `dict(parse_qsl(...))` מוחק פרמטרים כפולים/ריקים
של הקישור של העסק (`item=a&item=b` ⇒ `item=b`).

רכיב: app/paylinks.py → `with_invoice_param` (setdefault + dict(parse_qsl)) ; app/config.py → בדיקת PAYMENT_LINK.
תיקון מוצע: להחליף `invoice` הקיים במספר של המסמך (ולהסיר אותו כשהמספר מוסתר), או לדחות בטעינה PAYMENT_LINK
עם `invoice=`; לשמור את שאר הפרמטרים כפי שהם (keep_blank_values, רשימת זוגות).
"""

from app import paylinks

ALLOWED = ("greeninvoice.co.il",)
STATIC = "https://www.greeninvoice.co.il/pay/abc?invoice=1001"


def test_control_plain_static_gets_own_number():
    a = paylinks.resolve(doc_link="", static_link="https://www.greeninvoice.co.il/pay/abc", number="2002",
                         allowed=ALLOWED)
    assert a.endswith("invoice=2002")


def test_static_with_fixed_invoice_param_is_not_shared():
    a = paylinks.resolve(doc_link="", static_link=STATIC, number="2002", allowed=ALLOWED)
    b = paylinks.resolve(doc_link="", static_link=STATIC, number="3003", allowed=ALLOWED)
    hidden = paylinks.resolve(doc_link="", static_link=STATIC, number="", allowed=ALLOWED)
    assert a != b and "1001" not in a and "1001" not in b and "1001" not in hidden


def test_business_params_preserved():
    out = paylinks.with_invoice_param("https://www.greeninvoice.co.il/pay/abc?item=a&item=b&ref=", "2002")
    assert "item=a" in out and "item=b" in out and "ref=" in out


def test_fixed_invoice_replaced_and_hidden_removed():
    """גבי backend (14.12): invoice קבוע מוחלף במספר הלקוח; מספר מוסתר ⇒ בלי invoice; שאר הפרמטרים נשמרים."""
    base = "https://www.greeninvoice.co.il/pay/abc?ref=x&invoice=1001"
    assert paylinks.with_invoice_param(base, "2002") == "https://www.greeninvoice.co.il/pay/abc?ref=x&invoice=2002"
    assert paylinks.with_invoice_param(base, "") == "https://www.greeninvoice.co.il/pay/abc?ref=x"
    assert paylinks.with_invoice_param("https://www.greeninvoice.co.il/pay/abc", "") == \
        "https://www.greeninvoice.co.il/pay/abc"
