"""מנהל 896 (שארית 895 ד): דקדוק אחד ל«מסמך אחרי תשלום» — `app/doc_grammar.py`.

892 / 893 / 894 / 895 היו ארבע רשימות ניסוחים, כל אחת לסוג מסמך אחד, וכל סבב מבקר (673–676) מצא את הצירוף
(מסמך × ניסוח) שחסר. כאן כל תבנית מורכבת עם כל סוג מסמך — הבדיקות עוברות על המכפלה, לא על רשימה.
ההבדלים בין המסמכים (חשבונית = שם החוב; קבלה / אישור = גם אסמכתא של הלקוח) נעולים כשליליים."""
from pathlib import Path

import pytest

from app import doc_grammar as g
from app.conversation import _FINALS, _doc_asked_893, respond
from evals.harness import build_ctx

HE = {"קבלה": ("קבלה", "הקבלה", "לקבלה"), "חשבונית": ("חשבונית", "החשבונית", "לחשבונית"),
      "אישור תשלום": ("אישור תשלום", "אישור התשלום", "לאישור התשלום")}
EN = {"קבלה": "receipt", "חשבונית": "invoice", "אישור תשלום": "payment confirmation"}

# (תבנית, יחס) — {b} שם עירום, {d} מיודע, {l} עם ל', {e} אנגלית
TEMPLATES = [
    ("שילמתי, איפה {d}?", g.REQUEST), ("שילמתי, מתי אקבל את {d}?", g.REQUEST), ("שילמתי, אפשר {b}?", g.REQUEST),
    ("שילמתי, אפשר לקבל {b}?", g.REQUEST), ("שילמתי, אפשר לשלוח לי {b}?", g.REQUEST),
    ("שילמתי ועדיין לא קיבלתי {b}", g.REQUEST), ("שילמתי, תשלחו לי {b}", g.REQUEST),
    ("שילמתי, אשמח {l}", g.REQUEST), ("שילמתי, אשמח לקבל {b}", g.REQUEST), ("שילמתי, צריך {b}", g.REQUEST),
    ("שילמתי, מחכה {l}", g.REQUEST), ("שילמתי, {b} בבקשה", g.REQUEST), ("שילמתי, {b} למייל בבקשה", g.REQUEST),
    ("שילמתי, יש לכם {b}?", g.REQUEST),
    ("paid, where is my {e}?", g.REQUEST), ("paid, where’s the {e}", g.REQUEST), ("paid, send me the {e}", g.REQUEST),
    ("paid, can I get a {e}?", g.REQUEST), ("paid, I need the {e}", g.REQUEST),
    ("paid, never got the {e}", g.REQUEST), ("paid, haven’t received my {e}", g.REQUEST),
    ("paid, waiting for the {e}", g.REQUEST), ("paid, when will I get the {e}?", g.REQUEST),
    ("paid, no {e} yet", g.REQUEST),
    ("שילמתי, {d} לא הגיעה", g.ABSENT), ("שילמתי, {d} עדיין לא הגיע", g.ABSENT),
    ("שילמתי, {b} עוד לא התקבלה", g.ABSENT), ("שילמתי, {d} לא אצלי", g.ABSENT),
    ("שילמתי, עדיין אין {b}", g.ABSENT), ("שילמתי, עוד אין לי {b}", g.ABSENT),
    ("paid, the {e} never arrived", g.ABSENT), ("paid, {e} hasn't arrived yet", g.ABSENT),
    ("paid, my {e} was not sent", g.ABSENT), ("paid, the {e}, it never arrived", g.ABSENT),
    ("paid, I still don't have the {e}", g.ABSENT), ("paid, we don't have the {e} yet", g.ABSENT),
]
CASES = [(t.format(b=HE[doc][0], d=HE[doc][1], l=HE[doc][2], e=EN[doc]), doc, rel)
         for t, rel in TEMPLATES for doc in HE]


@pytest.mark.parametrize("text,doc,rel", CASES)
def test_every_template_composes_with_every_document(text, doc, rel):
    assert g.classify(text.translate(_FINALS)) == (doc, rel)


# מה שהמכפלה **לא** אמורה לתפוס — ההבדלים בין המסמכים, כנתונים מפורשים ב-`Doc`.
NOT_A_REQUEST = [
    # חשבונית = שם החוב
    "שילמתי את החשבונית", "שלחו לי חשבונית ושילמתי", "שילמתי על חשבונית 1234", "I paid the invoice, please confirm",
    "paid the invoice", "paid, where is the invoice number?", "paid, need the invoice number",
    "שילמתי, החשבונית שגויה",
    # קבלה / אישור תשלום = אסמכתא שהלקוח מחזיק
    "שילמתי, מצרף קבלה", "שילמתי, יש לי קבלה", "שילמתי, אפשר לשלוח קבלה?", "I paid, I'll send the receipt",
    "I paid, I'll send the proof of payment", "I paid, will send the payment confirmation tomorrow",
    "שילמתי, יש לי אישור תשלום", "שילמתי, שולח לכם אישור תשלום", "paid, attached the receipt, please confirm",
    "שילמתי ואין לי אישור תשלום", "שילמתי, אין לי קבלה להראות", "paid, I don't have a receipt",
    # שלילה / כבר הגיע
    "שילמתי, לא צריך קבלה", "שילמתי, אל תשלחו קבלה", "paid, don't send me a receipt", "paid, I don't need an invoice",
    "שילמתי, הקבלה הגיעה תודה", "paid, receipt not needed",
    # נמען שאינו הלקוח — גם כשהשם מיודע (894 סימן את אלה בטעות)
    "שילמתי, הקבלה לא נשלחה אליכם", "שילמתי, החשבונית לא נשלחה אליכם", "paid, receipt not received by the bank",
    # עבר, לא ציווי
    "ושלחו לי קבלה אחרי ששילמתי",
]


@pytest.mark.parametrize("text", NOT_A_REQUEST)
def test_not_a_document_request(text):
    assert g.classify(text.translate(_FINALS)) == ("", "")
    assert _doc_asked_893(text) == ""


def test_tax_invoice_receipt_is_an_invoice():
    for text in ("שילמתי, חשבונית מס קבלה בבקשה", "שילמתי, צריך חשבונית מס קבלה", "שילמתי, חשבונית מס קבלה לא הגיעה"):
        assert g.classify(text.translate(_FINALS))[0] == "חשבונית", text


def test_wrong_receipt_wins_and_is_receipt_only():
    assert g.classify("שילמתי, הקבלה שגויה, תשלחו קבלה") == ("קבלה", g.WRONG)
    assert _doc_asked_893("שילמתי, הקבלה שגויה") == "קבלה שגויה"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ניסוחים שלפני 896 נבלעו (צירוף מסמך × תבנית שלא היה באף רשימה) — מקצה לקצה.
NEW_END_TO_END = [
    ("שילמתי, מתי אקבל את החשבונית?", "חשבונית"), ("שילמתי, מחכה לחשבונית", "חשבונית"),
    ("שילמתי, אפשר לשלוח לי חשבונית?", "חשבונית"), ("שילמתי, עדיין אין אישור תשלום", "אישור תשלום"),
    ("paid, payment confirmation never arrived", "אישור תשלום"), ("paid, the receipt, it never arrived", "קבלה"),
    ("I paid, when will I get the invoice?", "חשבונית"), ("שילמתי, הקבלה לא הגיע", "קבלה"),
]


@pytest.mark.parametrize("text,doc", NEW_END_TO_END)
def test_new_combinations_reach_owner(text, doc):
    d = _d(text)
    pre = (d.owner_summary or "").split("ההודעה:")[0]
    assert d.intent.name == "PAID_CLAIM" and "receipt_request" in d.tags, (d.intent, d.tags)
    assert f"ביקש/ה {doc}" in pre and "טוען/ת ששילם/ה" in pre


def test_classify_normalizes_finals_itself():
    """טקסט גולמי (אותיות סופיות) ומנורמל נותנים אותה תוצאה — הקורא לא צריך לזכור לנרמל (לקח 281)."""
    raw = "שילמתי, עדיין אין אישור תשלום"
    assert g.classify(raw) == g.classify(raw.translate(_FINALS)) == ("אישור תשלום", g.ABSENT)
    assert g.classify("שילמתי, הקבלה עם טעות") == ("קבלה", g.WRONG)


def test_plain_paid_claim_unchanged():
    d = _d("שילמתי 1200")
    assert d.intent.name == "PAID_CLAIM" and "receipt_request" not in d.tags
    assert "קבלה" not in d.reply and "חשבונית" not in (d.owner_summary or "").split("ההודעה:")[0]


def test_single_grammar_source_guard():
    """הגנת-מקור: רשימות 892–895 לא חוזרות ל-conversation.py — תבנית חדשה נכנסת ל-doc_grammar פעם אחת."""
    src = (Path(__file__).parents[1] / "app" / "conversation.py").read_text(encoding="utf-8")
    for gone in ("_RECEIPT_ASK_892_RX", "_INVOICE_ASK_893_RX", "_CONFIRM_ASK_893_RX", "_RECEIPT_ASK_894_RX",
                 "_INVOICE_ASK_894_RX", "_DOC_ABSENT_895_RX", "_RECEIPT_WRONG_894_RX"):
        assert gone not in src, gone
    assert "doc_grammar.classify(" in src
