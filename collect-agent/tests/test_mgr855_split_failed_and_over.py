"""מנהל 855 (מבקר 640 · KKKKKKKKKKKKKKK): חלוקת שברים שחלק ממנה חזר אינה תשלום מלא; חלוקה עם סכום מעל החוב מסומנת.
חוב 1,200 ₪.
(א) «שילמתי חצי וחצי ממנו חזר» היה fraction_split ⇒ «עצרנו את התזכורות». עכשיו: חלקי + paid_part_failed + הערה בכרטיס.
(ב) «שילמתי 50% ו-700» (1,300) היה «חלק מהסכום». עכשיו: overpaid_claim עם הסכום המחושב.
"""
import pytest

from app.conversation import FRACTION_SPLIT_TAG, PAID_PART_FAILED_TAG, _fraction_split_853, _share_scan_855, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


FAILED_PART = [
    "שילמתי חצי וחצי ממנו חזר",
    "שילמתי חצי בביט וחצי בצ'ק שחזר",
    "שילמתי חצי בביט וחצי בכרטיס שנדחה",
    "שילמתי שליש ושני שליש אבל נכשל",
    "שילמתי רבע ושלושה רבעים שהוחזרו",
    "שילמתי חצי וחצי והוא בוטל",
    "שילמתי חצי ו-600 שחזר",
    "paid half and half bounced",
    "paid half by bit and half by card that was declined",
]


@pytest.mark.parametrize("text", FAILED_PART)
def test_split_with_a_failed_part_is_not_a_full_payment(text):
    d = _d(text)
    assert FRACTION_SPLIT_TAG not in d.tags, d.tags
    assert PAID_PART_FAILED_TAG in d.tags and "partial" in d.tags, d.tags
    assert "payment_failed" not in d.tags, d.tags
    assert "עצרנו את התזכורות" not in (d.reply or "")
    assert "חלק מהסכום" in (d.reply or "")


def test_failed_part_card_tells_the_owner():
    d = _d("שילמתי חצי וחצי ממנו חזר")
    assert "«חצי וחצי ממנו חזר»" in d.owner_summary and "לא נספר כתשלום מלא" in d.owner_summary
    assert any("איזה חלק חזר" in a for a in d.owner_actions)


OVER = [
    ("שילמתי 50% ו-700", "1,300 ₪"),
    ("שילמתי חצי ו-700", "1,300 ₪"),
    ("שילמתי שליש ו-900", "1,300 ₪"),
    ("שילמתי חצי בביט ועוד 1,200 בהעברה", "1,800 ₪"),
    ("שילמתי שליש ו-900 ועוד 300", "1,600 ₪"),
    ("paid half and 700", "1,300 ₪"),
]


@pytest.mark.parametrize("text,said", OVER)
def test_split_with_an_amount_over_the_debt_is_flagged(text, said):
    d = _d(text)
    assert "overpaid_claim" in d.tags and "partial" not in d.tags and FRACTION_SPLIT_TAG not in d.tags, d.tags
    assert said in d.owner_summary and "יותר מהחוב" in d.owner_summary and "תיאר/ה חלוקה" in d.owner_summary
    assert "חלק מהסכום" not in (d.reply or "")
    assert d.pause_until is not None


def test_over_with_returned_change_is_netted():
    d = _d("שילמתי 50% ו-700 וקיבלתי 100 בחזרה")
    assert "overpaid_claim" not in d.tags and "partial" not in d.tags, d.tags
    assert "נטו 1,200 ₪" in d.owner_summary


# במכוון לא השתנה
UNCHANGED = [
    ("שילמתי חצי בביט וחצי במזומן", FRACTION_SPLIT_TAG),
    ("שילמתי חצי ו-600", FRACTION_SPLIT_TAG),
    ("שילמתי 50% ו-600", FRACTION_SPLIT_TAG),
    ("שילמתי חצי וחצי, חזרתי מחו\"ל", FRACTION_SPLIT_TAG),
    ("שילמתי חצי וחצי וחצי", "partial"),          # שברים בלבד מעל החוב — אין סכום שנאמר
    ("שילמתי חצי ו-500", "partial"),
    ("שילמתי חצי ורבע", "partial"),
    ("שילמתי חצי וחצי לא חזר", "fraction_split"),  # מנהל 857 (מבקר 642): «לא חזר» אינו כישלון ואינו שלילת התשלום ⇒ מלא
    ("שילמתי חצי וחצי עוד לא חזר", "partial"),     # «עוד לא» ⇒ נחסם כמו ב-853, בלי תג כישלון
    ("שילמתי חצי ו-700 שנדחה", "partial"),         # מעל החוב + כישלון ⇒ לא מנחשים
    ("שילמתי חצי", "partial"),
    ("שילמתי 600 בביט ו-600 בצ'ק שחזר", PAID_PART_FAILED_TAG),
    ("שילמתי 1200 בצ'ק שחזר", "payment_failed"),
    ("שילמתי חצי בצ'ק שחזר", "payment_failed"),
    ("שילמתי 2400", "overpaid_claim"),
    ("שילמתי 110%", "overpaid_claim"),
]


@pytest.mark.parametrize("text,tag", UNCHANGED)
def test_unchanged(text, tag):
    assert tag in _d(text).tags, _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי חצי וחצי עוד לא חזר", "שילמתי חצי ו-700 שנדחה", "שילמתי חצי וחצי וחצי",
                                  "שילמתי חצי"])
def test_no_new_tags_where_nothing_changed(text):
    tags = _d(text).tags
    assert PAID_PART_FAILED_TAG not in tags and "overpaid_claim" not in tags and FRACTION_SPLIT_TAG not in tags, tags


def test_scan_kinds():
    assert _share_scan_855("שילמתי חצי בביט וחצי במזומן", 120000)[0] == "full"
    assert _share_scan_855("שילמתי חצי וחצי ממנו חזר", 120000)[0] == "failed"
    kind, quote, masked, agorot = _share_scan_855("שילמתי 50% ו-700", 120000)
    assert (kind, quote, agorot) == ("over", "50% ו-700", 130000)
    assert "700" not in masked and len(masked) == len("שילמתי 50% ו-700")
    assert _share_scan_855("שילמתי 50% ו-700", 0)[0] == ""          # חוב לא ידוע / מטבעות מעורבים
    assert _share_scan_855("שילמתי חצי וחצי וחצי", 120000)[0] == ""
    assert _share_scan_855("שילמתי 1200", 120000)[0] == ""


def test_853_wrapper_keeps_its_contract():
    assert _fraction_split_853("שילמתי 50% ו-700", 120000) == ("", "שילמתי 50% ו-700")
    assert _fraction_split_853("שילמתי חצי וחצי ממנו חזר", 120000) == ("", "שילמתי חצי וחצי ממנו חזר")
    assert _fraction_split_853("שילמתי חצי וחצי", 120000)[0] == "חצי וחצי"


def test_mixed_currency_debt_is_untouched():
    from dataclasses import replace

    from app.conversation import OpenInvoice
    base = build_ctx({"name": "דנה כהן"})
    ctx = replace(base, invoices=(OpenInvoice("1001", 60000), OpenInvoice("1002", 60000, currency="USD")))
    assert ctx.mixed_currency
    tags = respond("שילמתי 50% ו-700", ctx).tags
    assert "overpaid_claim" not in tags and FRACTION_SPLIT_TAG not in tags, tags


def test_end_to_end_over(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 50% ו-700")
    assert "עצרנו את התזכורות" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
