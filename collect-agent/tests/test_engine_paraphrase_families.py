"""גבי מנוע 28.12 · כיסוי יזום של משפחות כוונה (הוראת ראש-הצוות): טבלת פרפרזות לפני שהמבקר מוצא אותן.

ארבע משפחות — בקשת העתק / חשבונית / קבלה / פירוט, מחלוקת, קושי, קישור / תשלום תקול — בעברית ובאנגלית, עם וריאציות
פועל (רוצה / צריך / אפשר / מבקש / רציתי לבקש / אשמח ל / תשלחו / תעבירו / תשלחי; want / need / I'd like / can I get /
could you send / email me), כתיב חסר וקיצורים. וטבלת שלילה: «לא צריך חשבונית», «I don't want the receipt», «the bill
to be split», «הקישור עובד» — לא נתפסים. במכוון לא בטבלה (עמומים — נשארים ❓ לבעל העסק): «זה לא נכון», «כרגע אני לא
יכול», «I'm in debt»; «אני במצב קשה» / «struggling financially» = מצוקה (רגיש) במכוון.
"""
import itertools

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


COPY_HE = [f"{v} {o}" for v, o in itertools.product(
    ["אני רוצה", "אני צריך", "אני צריכה", "אפשר", "אפשר לקבל", "תשלח לי", "תשלחו לי", "שלחו לי", "תוכלו לשלוח לי",
     "אפשר בבקשה", "רציתי לבקש", "מבקש", "מבקשת", "תשלחי לי", "אפשר לקבל שוב", "תעבירו לי", "אני ארצה"],
    ["את החשבונית", "חשבונית", "העתק של החשבונית", "קבלה", "את הקבלה", "פירוט", "חשבונית מס"])] + [
    "צריך חשבונית", "רוצה קבלה", "תשלחו חשבונית", "חשבונית בבקשה", "קבלה בבקשה", "אפשר חשבונית?",
    "יש מצב לחשבונית?", "לא קיבלתי חשבונית, תשלחו", "לא קיבלתי את החשבונית", "תשלחו שוב את החשבונית",
    "שלחו חשבונית למייל", "אשמח לחשבונית", "אשמח לקבלה", "אשמח לפירוט", "לא קיבלתי קבלה"]
COPY_EN = [f"{v} {o}" for v, o in itertools.product(
    ["I want", "I need", "can you send me", "could you send me", "could I get", "can I get", "please send me",
     "send me",
     "could you email me", "I'd like", "I would like", "may I have"],
    ["the invoice", "an invoice", "a copy of the invoice", "the receipt", "a receipt", "the bill"])] + [
    "invoice please", "receipt please", "I never got the invoice", "I didn't receive the invoice", "need the invoice",
    "resend the invoice pls", "I never got a receipt"]


@pytest.mark.parametrize("text", COPY_HE + COPY_EN)
def test_copy_request_paraphrases(text):
    assert _d(text).intent is Intent.COPY_REQUEST


DISPUTE = [
    "אני לא חייב לכם כלום", "אני לא חייבת כלום", "זה לא החוב שלי", "החוב לא שלי", "לא הזמנתי את זה", "יש טעות בחשבון",
    "הסכום לא נכון", "החשבון שגוי", "אני לא מכיר את החוב הזה", "כבר ביטלתי את השירות", "לא קיבלתי את השירות",
    "חייבתם אותי פעמיים", "סיכמנו על סכום אחר", "אני חולק על החוב", "לא מגיע לכם כסף",
    "I don't owe you anything", "this is not my debt", "I never ordered this", "the amount is wrong",
    "there's a mistake in the bill", "I don't recognize this charge", "I cancelled the service",
    "you charged me twice", "that's not what we agreed", "that's not what we agreed on", "I dispute this charge",
    "i dont owe u anything", "not my bill", "never ordered anything from you"]


@pytest.mark.parametrize("text", DISPUTE)
def test_dispute_paraphrases(text):
    assert _d(text).intent is Intent.DISPUTE


HARDSHIP = [
    "אין לי כסף", "אין לי כסף כרגע", "אני לא יכול לשלם", "אני לא יכולה לשלם", "אני במצב כלכלי קשה", "פוטרתי מהעבודה",
    "איבדתי את העבודה", "איבדתי את הפרנסה", "אני מובטל", "אני בחובות", "אין לי אפשרות לשלם", "אני בקשיים",
    "אני בקשיים כלכליים", "קשה לי כלכלית", "אין לי מאיפה לשלם", "אין כסף", "אני על אפס",
    "I can't pay", "I don't have the money", "I lost my job", "I'm unemployed", "I'm broke", "money is tight",
    "money's really tight", "I can't afford it", "i cant pay", "no money right now", "I got laid off"]


@pytest.mark.parametrize("text", HARDSHIP)
def test_hardship_paraphrases(text):
    assert _d(text).intent is Intent.CANT_PAY


BROKEN = [
    "הקישור לא עובד", "הלינק לא עובד", "הקישור לא נפתח", "הקישור שבור", "הקישור לא תקין", "הקישור פג תוקף",
    "הקישור שלכם פג תוקף", "התשלום נכשל", "התשלום לא עבר", "ניסיתי לשלם וזה לא עבר", "הכרטיס נדחה", "האתר לא עובד",
    "יש בעיה בקישור", "יש בעיה עם הקישור", "לא מצליח לשלם בקישור", "הקישור תקוע", "אוף הקישור לא עובד",
    "לינק לא עובד", "the link doesn't work", "the link is broken", "link not working", "the payment failed",
    "my card was declined", "I tried to pay but it failed", "the page won't load", "the link won't open",
    "I can't open the link", "there's a problem with the link", "I have an issue with the link", "link is dead"]


@pytest.mark.parametrize("text", BROKEN)
def test_broken_link_paraphrases(text):
    assert "payment_failed" in _d(text).tags


@pytest.mark.parametrize("text", ["אני לא צריך חשבונית", "לא רוצה קבלה", "I don't need the invoice",
                                  "I don't want the receipt", "no need for an invoice", "no need for a receipt",
                                  "I need the bill to be split", "can you send me the link", "I want to pay the bill",
                                  "I'll pay the bill tomorrow", "צריך חשבונית מתוקנת", "אפשר חשבונית חדשה"])
def test_not_copy_request(text):
    assert _d(text).intent is not Intent.COPY_REQUEST


@pytest.mark.parametrize("text", ["הקישור עובד, תודה", "יש בעיה בחשבון", "the link works now",
                                  "I can't open the link right now, I'll pay tomorrow"])
def test_not_payment_failed(text):
    assert "payment_failed" not in _d(text).tags


@pytest.mark.parametrize("text", ["יש כסף, אשלם מחר", "איבדתי את הקישור", "money is not the issue", "אני לא בקשיים"])
def test_not_hardship(text):
    assert _d(text).intent is not Intent.CANT_PAY
