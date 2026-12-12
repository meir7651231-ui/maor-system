"""מנהל 799 — מבקר 534 (DDDDDDDDDDD) + 534ב (EEEEEEEEEEE).

DDDDDDDDDDD: «wrong amount» / «incorrect amount» / «amount is too high» בתשובת SMS קצרה = מחלוקת (כמו «סכום שגוי»).
EEEEEEEEEEE: מילת-תמידיות אחרי חלון הזמן של 798 («tonight or ever again») גוברת עליו ⇒ הסרה.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", [
    "wrong amount", "Wrong amount!", "WRONG AMOUNT", "incorrect amount", "wrong sum", "wrong total",
    "That's the wrong amount", "this is the wrong amount", "it's an incorrect amount", "you put the wrong amount",
    "Hi, wrong amount", "no, wrong amount", "amount is too high", "amount too high", "The amount is way too high",
    "amount incorrect", "amount not correct", "amount is not right", "your amount is wrong",
    "wrong amount, I'll pay the right one tomorrow",
])
def test_short_wrong_amount_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", [
    "I paid the wrong amount", "sorry, I sent the wrong amount", "did I pay the wrong amount?",
    "is that the wrong amount?", "wrong amount?", "is the amount wrong?", "is the amount too high?",
    "not the wrong amount", "the amount is not wrong", "amount is too high for me",
    "the amount is too high for me right now", "amount is too much to pay this month",
    "what is the amount", "amount is fine",
])
def test_lookalikes_are_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)


@pytest.mark.parametrize("text", ["wrong amount", "amount is too high"])
def test_inbound_short_wrong_amount_marks_dispute(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT disputed FROM customers WHERE phone='050-1234567'")["disputed"] == 1


def test_inbound_own_mistake_is_not_dispute(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "sorry, I sent the wrong amount")
    assert svc.db.one("SELECT disputed FROM customers WHERE phone='050-1234567'")["disputed"] == 0


@pytest.mark.parametrize("text", [
    "Do not contact me tonight or ever again", "Do not text me today or ever",
    "Do not contact me today, tomorrow or ever",
    "Do not text me on Shabbat or any other day", "don't contact me this week or after that",
    "don't text me today, not ever", "do not message me before Sunday or at all", "don't text me tonight or any time",
    "do not contact me ever, not today not tomorrow", "do not contact me until further notice",
    "Never text me this week and never again",
])
def test_window_then_forever_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", [
    "do not contact me before Sunday", "Do not contact me today or tomorrow", "Never text me on Shabbat",
    "don't ever text me on Shabbat", "Do not text me today, and never on Shabbat",
    "don't text me until next week", "do not contact me this weekend",
])
def test_window_alone_stays_798(text):
    assert Intent.OPT_OUT not in detect(text)


def test_inbound_today_or_ever_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Do not text me today or ever")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1


def test_inbound_window_alone_pauses_without_optout(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Do not contact me today or tomorrow")
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert row["opted_out"] == 0 and row["paused_reason"]
