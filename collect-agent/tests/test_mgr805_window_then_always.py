"""מנהל 805 (מבקר 540 · LLLLLLLLLLL 🔴, תוקף 804): מילת-תמידיות אחרי חלון הזמן שלא הייתה ברשימה («always», «from now
on», «beyond», «every day», «onwards», «henceforth») או שבאה בפסוקית נפרדת («today. and forever.») ⇒ 804 הפך סירוב
תמידי מפורש להשהיה. כאן: התמידיות גוברת — וגם הגבולות: היתר / מעבר ערוץ אחרי החלון אינם תמידיות.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", [
    "do not contact me this week and beyond",
    "don't email me today! Forever!",
    "do not text me tonight. Always.",
    "don't text me today and every single day",
    "do not message me this month and all future months",
    "stop texting me today and from now on please",
    "stop texting me today and from here on",
    "stop contacting me tonight and for the rest of my life",
    "stop texting me today — for good",
    "stop texting me today. not ever.",
])
def test_window_then_permanence_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", [
    "stop texting me today, after that ok",
    "please stop messaging me until Sunday",
    "do not contact me before Sunday",
    "don't text me today, always text me after 5pm",
    "do not text me until Sunday and from now on use email",
    "do not text me on Shabbat, every other day is fine",
    "don't text me today, every other day works",
    "don't text me today and every day before 9am",
    "don't text me today. Never mind, I paid",
    "do not text me on Shabbat. every other day is fine",
    "don't text me tonight - call me tomorrow",
    "stop texting me today. thanks!",
])
def test_window_with_permission_or_channel_change_stays_window(text):
    assert Intent.OPT_OUT not in detect(text)


def test_e2e_today_and_from_now_on_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "stop texting me today and from now on")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1


def test_e2e_window_only_pauses_without_optout(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "stop texting me today, after that ok")
    c = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not c["opted_out"] and c["paused_reason"]
