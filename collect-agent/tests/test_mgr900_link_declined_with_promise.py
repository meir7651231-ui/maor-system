"""מנהל 900 (שארית 882 (א) 🟠): «don't send me the link, I'll pay tomorrow» ⇒ הבטחה, והמענה נגמר ב«לתשלום: <קישור>».

הלקוח ביקש במפורש לא לקבל את הקישור וקיבל אותו. 882 סגר רק את המקרה שבו בקשת הקישור היא הכוונה עצמה.
עכשיו: סירוב לקישור (ציווי בשלילה / «אין צורך בקישור») ⇒ נספח הקישור יורד מהטיוטה. הכוונה, המועד וההשהיה לא משתנים.
מה שבמכוון לא השתנה ננעל כאן: הבטחה בלי סירוב, תנאי, בקשה חיובית לצד הסירוב, תלונה שהקישור לא הגיע.
"""
from dataclasses import replace

import pytest

from app.conversation import LINK_DECLINED_TAG, link_declined_900, normalize, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


DECLINED = [
    "don't send me the link, I'll pay tomorrow",
    "do not send me the link again, I'll pay tomorrow",
    "Don’t send me the payment link, I will pay tomorrow",
    "don't send the link, I'll pay tomorrow",
    "don't send me the link yet, I'll pay friday",
    "please don't text us a payment link, we'll pay tomorrow",
    "no need to send me the link, I'll pay tomorrow",
    "I'll pay tomorrow, no need for the link",
    "I'll pay tomorrow, I don't need the link",
    "I don't want the link, I'll pay tomorrow",
    "אל תשלחו לי את הקישור, אשלם מחר",
    "אל תשלחו לי שוב את הקישור, אני אשלם ביום חמישי",
    "אשלם מחר, אל תשלחו קישור",
    "אל תשלח לי לינק, אשלם מחר",
    "אין צורך בקישור, אשלם מחר בהעברה",
    "אשלם מחר. לא צריך את הקישור, יש לי",
    "אין צורך לשלוח לי את הקישור, אשלם מחר",
]


@pytest.mark.parametrize("text", DECLINED)
def test_declined_link_is_not_attached_to_promise_reply(text):
    d = _d(text)
    assert d.intent.value == "promise", d.intent
    assert d.reply and "רשמנו שהתשלום צפוי" in d.reply
    assert "https://" not in d.reply and "לתשלום:" not in d.reply
    assert LINK_DECLINED_TAG in d.tags


@pytest.mark.parametrize("text", DECLINED)
def test_only_the_link_changes(text):
    """אותה הודעה בלי הסירוב: אותה כוונה, אותו מועד, אותה השהיה — ההבדל היחיד הוא נספח הקישור."""
    d = _d(text)
    base = _d("אשלם מחר" if "מחר" in text or "tomorrow" in text else
              "אשלם ביום חמישי" if "חמישי" in text else "I'll pay friday")
    # ההסלמה לא מושווית: «…שוב…» מעלה כרטיס מרצפת ההגנה (שארית 880 (א)), בלי קשר לשער הזה.
    assert (d.intent, d.promise_date, d.pause_until, d.stop, d.next_state) == \
           (base.intent, base.promise_date, base.pause_until, base.stop, base.next_state)
    assert "https://" in base.reply and LINK_DECLINED_TAG not in base.tags


@pytest.mark.parametrize("text", [
    "I'll pay tomorrow",
    "אשלם מחר",
    # תלונה שהקישור לא הגיע — לא סירוב
    "לא קיבלתי את הקישור, אשלם מחר",
    "you didn't send me the link, I'll pay tomorrow",
    # בקשה חיובית לצד הסירוב
    "don't send the link again, I lost the link, I'll pay tomorrow",
    "don't send me the link. will pay on friday. how do I pay?",
    "אל תשלחו שוב את הקישור, איבדתי את הקישור, אשלם מחר",
])
def test_link_stays_when_not_declined(text):
    d = _d(text)
    assert d.intent.value == "promise", d.intent
    assert "https://" in (d.reply or "")
    assert LINK_DECLINED_TAG not in d.tags


@pytest.mark.parametrize("text,expected", [
    ("don't send me the link", True),
    ("אל תשלחו לי את הקישור", True),
    ("no need for the link", True),
    # תנאי / הצעה = דרישה לקישור
    ("if you don't send me the link I can't pay", False),
    ("why don't you send me the link", False),
    ("אם לא תשלחו לי את הקישור לא אשלם", False),
    ("עד שלא תשלחו את הקישור לא אשלם", False),
    ("למה לא תשלחו לי את הקישור", False),
    # עבר / העדר — לא ציווי בשלילה
    ("you didn't send me the link", False),
    ("לא שלחתם לי את הקישור", False),
    ("לא הצלחתי לקבל את הקישור", False),
    ("I don't have the link", False),
    # בקשה חיובית במקום אחר בהודעה
    ("don't send me the link again, send me the link tomorrow", False),
    ("send me the link", False),
    ("", False),
])
def test_link_declined_predicate(text, expected):
    assert link_declined_900(normalize(text)) is expected


def test_how_to_pay_reply_is_not_emptied():
    """כשהקישור הוא התשובה עצמה («איך משלמים») השער לא נוגע — זה התחום של 882 / שארית 882 (ב)."""
    d = _d("do not send me the link, how can I pay by bank transfer?")
    assert d.intent.value == "how_to_pay"
    assert LINK_DECLINED_TAG not in d.tags


def test_no_link_configured_is_untouched():
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    d = respond("don't send me the link, I'll pay tomorrow", replace(ctx, payment_link=""))
    assert d.intent.value == "promise" and LINK_DECLINED_TAG not in d.tags
