"""מנהל 808 (מבקר 542 · NNNNNNNNNNN 🔴, רגרסיה מ-806): היתר **לערוץ אחר** אחרי סירוב תמידי ל-SMS אינו מבטל את ההסרה.

806 בדק היתר בכל שארית המשפט; «you can email me» / «feel free to email» / «a letter works» / «you can call my lawyer»
נספרו כהיתר לחזור ולשלוח ⇒ «stop texting me today and every day, you can email me» ⇒ «לא ברור», opted_out=0.
עכשיו: היתר לערוץ אחר אינו היתר; היתר סתמי («beyond that you can», «is fine», «that works») נשאר חלון (806).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", [
    "stop texting me today and every day, you can contact me by email",
    "stop texting me today and from now on, you may call me",
    "stop texting me today and always, feel free to email",
    "stop texting me today and every day, a letter works",
    "stop texting me today and always, you can reach my accountant",
    "stop texting me today and every day, you can whatsapp me",
    "stop texting me today and always, go ahead and email me",
    "stop texting me tonight, beyond that you can email me",
])
def test_other_channel_permit_keeps_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", [
    "stop texting me tonight, beyond that you can",
    "stop texting me tonight, beyond that you can text me",
    "Do not text me today, every day after that is fine",
    "do not contact me today, from now on only after 5pm",
    "stop texting me this week and onwards, that works",
    "do not contact me today - always available tomorrow",
    "stop texting me today, you can email me",
])
def test_same_channel_or_generic_permit_stays_window(text):
    assert Intent.OPT_OUT not in detect(text)


def test_inbound_other_channel_permit_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "stop texting me today and from now on, you can email me instead")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1
