"""מנהל 797 (מבקר 532 · AAAAAAAAAAA): בקשת הסרה באנגלית במילים מלאות — «Do not contact me» ואחיותיה.

הבאג: החוק של סבב 94 (`do\\s*n'?t`) תפס רק את הקיצור «don't contact me». «Do not contact me», «Never text me»,
«don't send me messages», «I do not want to be contacted», «don't contact this number» ⇒ [UNKNOWN] ⇒ הלקוחה נשארה
בסבב התזכורות. כאן: המשפחה כולה ⇒ OPT_OUT, והצורות הדומות שאינן בקשת הסרה (תלונה, תנאי, מושא אחר) ⇒ לא.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect

OPT_OUT = [
    "Do not contact me", "DO NOT CONTACT ME", "Do not  contact  me!!", "do not contact me anymore",
    "Do not text me", "do not email me", "do not e-mail me", "do not message my number again",
    "do not contact this number", "don't contact this number", "do not write to me", "don't write me again",
    "do not bother me", "don't bother me", "do not harass me",
    "Never contact me again", "never message me", "Never ever text me",
    "Please do not contact me", "please do not send me reminders, I know",
    "Do not send me messages", "do not send any more messages", "don't send me messages",
    "dont send me any more texts", "don’t send us emails",
    "I told you not to contact me", "I asked you 3 times not to text me",
    "I don't want to be contacted", "I do not want to receive any more texts", "i dont want to receive texts",
    "i dont want any more messages", "I don't want your messages", "I do not wish to receive messages",
    "we do not want further reminders",
    # יחד עם כוונה אחרת — ההסרה לא נבלעת
    "Do not contact me. I paid already", "do not contact me, I will pay tomorrow", "do not text me, call me instead",
]

NOT_OPT_OUT = [
    "you never text me back", "they never email me the invoice", "why did you never message me about the discount",
    "if you do not contact me by Friday I will sue", "do not hesitate to contact me",
    "do not send me the link", "do not send the invoice again, I have it", "do not call me",
    "I do not want to pay", "I do not want to be charged", "I do not want to be late",
    "I don't want to miss the reminder date", "do not worry I will pay", "I never got the message",
    "I do not have your email", "you do not need to text me, I paid", "please do not forget to send me the reminder",
    "who told you to contact me", "do not text me the link, email it", "dont text me the link, email it",
    "don't email me the invoice", "Do not message me the details", "I want to be contacted by email", "never mind",
]


@pytest.mark.parametrize("text", OPT_OUT)
def test_spelled_out_request_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", NOT_OPT_OUT)
def test_lookalikes_are_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", ["Do not contact me", "Never text me again", "I do not wish to receive messages"])
def test_inbound_sms_opts_out(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1


def test_inbound_lookalike_does_not_opt_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "you never text me back")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 0
