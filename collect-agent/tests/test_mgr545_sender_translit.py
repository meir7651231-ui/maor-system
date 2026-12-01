"""מנהל 545: מבקר 348 MMM — תעתיק עברי של רשויות גובות/אוכפות כשם שולח SMS ⇒ נחסם.

«Hotzlap» (הוצל"פ), «MasHachnasa» (מס הכנסה), «Arnona», «Iriya», «Bituah», «DoarIsrael», «IEC» (חברת החשמל) עברו
את `sender_id_violations` ⇒ תזכורת חוב מ-«Hotzlap» = בדיוק ההתחזות ש-KKK (544) בא למנוע.
בקרות חיובי-שווא: שמות עסק רגילים שמכילים רצפים דומים («Hotlap», «Irie», «Doari», «Iecho», «Pieces»…) עוברים.
"""
from __future__ import annotations

import pytest

from app.compliance import sender_id_violations


@pytest.mark.parametrize("sid", [
    "Hotzlap", "HOTZLAP", "Hotzalap", "Hotzelap", "Hozlap", "Hotsalap", "Hotzlap1", "HotzlapIL",
    "MasHachnasa", "Mas-Hahnasa", "Hachnasa", "Arnona", "ArnonaTLV", "Iriya", "IriyatTA", "Iria", "Iriya1",
    "Bituah", "BituahLeumi", "DoarIsrael", "Doar", "Doar1", "IEC", "IEC1", "IEC-IL",
])
def test_translit_authority_sender_blocked(sid):
    assert sender_id_violations(sid) == ["brand_sender"]


@pytest.mark.parametrize("sid", [
    "Hotlap", "Irie", "IrieCafe", "Iris", "Doari", "Doarte", "Iecho", "Pieces", "Science", "Nieces",
    "Arnon", "ArnonStudio", "Max", "Cal", "Taxi", "StudioMeir", "Visual", "Govinda",
])
def test_ordinary_sender_allowed(sid):
    assert not sender_id_violations(sid)
