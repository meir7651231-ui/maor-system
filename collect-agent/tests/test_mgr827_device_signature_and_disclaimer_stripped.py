"""מנהל 827 (מבקר 616, MMMMMMMMMMMMMM): חתימת מכשיר / תוכנת דואר והודעת-סודיות אוטומטית במייל נשארו בגוף אחרי
`strip_reply` ⇒ שער «משפט שלא זוהה» (605) פתח כרטיס לבעל העסק על כל «איך משלמים?» שנשלח מטלפון, ועם הודעת-סודיות
גם השהיה. התיקון (`app/channels.py`): שורה שהיא **רק** חתימת מכשיר מדולגת (מה שאחריה נשאר); הודעות-סודיות נפוצות
מזוהות כשורת חתימה (חיתוך + `_protective_tail`, כמו 124/552).
"""
import pytest

from app.channels import strip_reply
from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx

DEVICE = ["Sent from my iPhone", "Sent from my iPad", "Sent from my Galaxy", "Sent from Yahoo Mail for iPhone",
          "Sent from Yahoo Mail on Android", "Sent via BlueMail", "Get Outlook for Android", "Get Outlook for iOS",
          "Get Outlook for Android<https://aka.ms/AAb9ysg>", "Sent from Mail for Windows",
          "נשלח מה-Galaxy שלי", "נשלח מה-iPhone שלי", "נשלח מהאייפון שלי", "נשלח מהנייד", "נשלח מהטלפון שלי",
          "נשלח מתוך Outlook"]
DISCLAIMER = [
    "This e-mail message and any attachments are confidential and may be privileged.",
    "This email is confidential.",
    "This message is strictly confidential and intended for the named recipient.",
    "The information in this email is confidential and intended solely for the addressee.",
    "The information contained in this message is privileged.",
    "If you are not the intended recipient, please delete this message.",
    "This communication is intended solely for the addressee.",
    "הודעת דוא\"ל זו וכל קבציה המצורפים חסויים. אם קיבלת הודעה זו בטעות, אנא הודע לשולח ומחק אותה.",
    "הודעה זו חסויה.",
]


def _d(body):
    return respond(strip_reply(body), build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("sig", DEVICE + DISCLAIMER)
@pytest.mark.parametrize("q", ["איך משלמים?", "how do I pay?"])
@pytest.mark.parametrize("sep", ["\n\n", "\n"])
def test_signature_removed_from_body(sig, q, sep):
    assert strip_reply(q + sep + sig) == q


@pytest.mark.parametrize("sig", DEVICE + DISCLAIMER)
def test_no_card_and_no_pause(sig):
    d = _d("איך משלמים?\n\n" + sig)
    assert d.escalate == Escalation.NONE and d.stop == Stop.NONE, (d.escalate, d.stop, d.tags)


@pytest.mark.parametrize("sig", DEVICE)
def test_same_decision_as_without_signature(sig):
    a, b = _d("איך משלמים?"), _d("איך משלמים?\n\n" + sig)
    assert (a.escalate, a.stop, a.intent) == (b.escalate, b.stop, b.intent)


@pytest.mark.parametrize("sig", DEVICE)
def test_text_after_device_signature_is_kept(sig):
    # דילוג ולא חיתוך: מה שהלקוח כתב מתחת לחתימת המכשיר נשאר
    assert strip_reply("שלום\n" + sig + "\nיש לי לוקמיה") == "שלום\nיש לי לוקמיה"


@pytest.mark.parametrize("sig", DEVICE)
def test_signature_then_quote_still_cut(sig):
    body = "איך משלמים?\n\n" + sig + "\n\nOn Mon, Dec 14, 2026 at 9:00 AM Biz <a@b.co> wrote:\n> תזכורת"
    assert strip_reply(body) == "איך משלמים?"


@pytest.mark.parametrize("line", [
    "Sent from abroad: how can I pay?", "Sent from my account yesterday, did you get it?", "נשלח מהנייד, איך משלמים?",
    "נשלח מהטלפון שלי אתמול תשלום", "שלחתי מהאייפון שלי", "Sent you the money", "נשלח מהבנק"])
def test_line_with_content_is_not_a_device_signature(line):
    assert strip_reply("שלום\n" + line) == "שלום\n" + line


@pytest.mark.parametrize("sig", [DEVICE[0], DEVICE[10], DISCLAIMER[0], DISCLAIMER[7]])
def test_signature_alone_is_the_message(sig):
    assert strip_reply(sig) == sig        # שורה ראשונה — לא חתימה, זה כל מה שנכתב


@pytest.mark.parametrize("sig", DEVICE + DISCLAIMER)
@pytest.mark.parametrize("disclosure", ["יש לי לוקמיה. איך משלמים?", "אני מאושפזת כרגע"])
def test_disclosure_above_signature_still_reaches_owner(sig, disclosure):
    assert _d(disclosure + "\n\n" + sig).escalate != Escalation.NONE


@pytest.mark.parametrize("sig", DISCLAIMER)
@pytest.mark.parametrize("ps", ["נ.ב. אל תשלחו לי יותר הודעות", "הסר אותי"])
def test_protective_text_after_disclaimer_survives(sig, ps):
    # הודעת-סודיות חותכת, אבל כוונה מגינה שנכתבה אחריה נשמרת (_protective_tail, לולאה 18.11)
    assert ps in strip_reply("תודה\n" + sig + "\n" + ps)


@pytest.mark.parametrize("line", [
    "this is a confidential matter, how do I pay?", "is this email address correct?", "the information is wrong",
    "ההודעה הזו לא ברורה", "המייל הזה הגיע פעמיים"])
def test_ordinary_line_is_not_a_disclaimer(line):
    assert strip_reply("שלום\n" + line) == "שלום\n" + line


def test_source_guard():
    import inspect

    from app import channels
    src = inspect.getsource(channels._strip_top) + inspect.getsource(channels._below_quote)
    assert src.count("_is_device_signature_line(s, out)") == 2
    assert "intended\\s+recipient" in inspect.getsource(channels)
