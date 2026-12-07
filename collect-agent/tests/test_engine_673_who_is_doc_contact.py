"""גבי מנוע · BACKLOG מנהל 673 (נתון: גבי חיבורים 7df4ff2e — `Context.doc_contacts`).

באג: «מי זה דני?» כשדני הוא איש הקשר בחשבונית ⇒ תשובת הזיהוי הכללית («ההודעה נשלחה בנוגע לחשבונית…») שלא עונה
על השאלה; «מי זה דני שחתום על החשבונית?» / «who is Dani?» ⇒ unknown (כרטיס, בלי מענה).
תיקון: השם ב-doc_contacts ⇒ «השם דני מופיע כאיש הקשר בחשבונית שהופקה עבורכם». רק החלק שהלקוח כתב (לא חושפים שם
משפחה שלא נאמר). שם שאינו ברשימה ⇒ כמו קודם. הודעה עם עוד תוכן אחרי השאלה ⇒ לא נבלעת בתשובה אוטומטית.
"""
from dataclasses import replace

import pytest

from app.conversation import Intent, detect, respond
from evals.harness import build_ctx
from tests.test_mgr673_doc_contact_name import _ctx, _doc

CTX = replace(build_ctx({}), doc_contacts=("דני כהן", "Dani Levi", "רונית"))
NONE = build_ctx({})

KNOWN = [
    ("מי זה דני?", "דני"),
    ("מי זה דני שחתום על החשבונית?", "דני"),
    ("מי זה דני כהן?", "דני כהן"),
    ("מי זאת רונית בחשבונית?", "רונית"),
    ("מי זאת רונית?", "רונית"),
    ("who is Dani?", "Dani"),
    ("who is Dani Levi on the invoice?", "Dani Levi"),
]


@pytest.mark.parametrize("t,who", KNOWN)
def test_known_doc_contact_is_answered(t, who):
    assert Intent.WHO_IS_THIS in detect(t, CTX)
    d = respond(t, CTX)
    assert f"השם {who} מופיע כאיש הקשר בחשבונית" in (d.reply or "")
    assert "doc_contact" in d.tags


def test_first_name_only_does_not_reveal_surname():
    assert "כהן" not in (respond("מי זה דני?", CTX).reply or "")


@pytest.mark.parametrize("t", ["מי זה משה?", "who is this?", "מי זה?", "מי זה המספר הזה?"])
def test_not_a_known_contact_keeps_generic_identity_reply(t):
    d = respond(t, CTX)
    assert "doc_contact" not in d.tags
    assert "מופיע כאיש הקשר" not in (d.reply or "")


@pytest.mark.parametrize("t", ["מי זה משה שחתום על החשבונית?", "who is Moshe?", "מי זאת רונית? אני לא משלמת"])
def test_unknown_name_or_extra_content_stays_unknown(t):
    assert detect(t, CTX) == [Intent.UNKNOWN]


@pytest.mark.parametrize("t", ["מי זה דני שחתום על החשבונית?", "who is Dani?", "מי זאת רונית בחשבונית?"])
def test_without_doc_contacts_behaviour_unchanged(t):
    assert detect(t, NONE) == [Intent.UNKNOWN]


def test_phishing_concern_keeps_phish_reply():
    d = respond("מי זה דני? זה ספאם?", CTX)
    assert "phishing_concern" in d.tags and "doc_contact" not in d.tags


def test_end_to_end_from_synced_invoice(svc, fake_gi):
    fake_gi.docs[:] = [_doc("דני לוי")]
    svc.sync()
    d = respond("מי זה דני שחתום על החשבונית?", _ctx(svc))
    assert "השם דני מופיע כאיש הקשר בחשבונית" in (d.reply or "")
    assert "לוי" not in (d.reply or "")
