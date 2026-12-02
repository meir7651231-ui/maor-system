"""מבקר סבב 362: תקיפת מנהל 563 (YYY — טלפון במספר החשבונית) + ביצועים.

נבדק [מאומת]:
  ✓ 563 YYY: «1001 התקשרו 050-9999999», «050-9999999», «0509999999», «+972509999999», «03-5551234» במספר החשבונית ⇒
    לא מגיעים ללקוח («חשבונית ע"ס…»); המפתח ב-DB נשמר. מספרים לגיטימיים — «2026-0012», «INV-050-123», «12/2026», «0501»,
    «20260012», «SO-2026-000123», «100-200-300», «05-2026», «9999999» ⇒ מוצגים כמו שהם.
  ✓ 562 (תג 💱 בכרטיס התיבה) — 20 המסעות ירוקים.
  ℹ️ XXX (361) — נשאר פתוח עד הכרעת בעלים (563 לא שינה את המסנן).
  🟡 ZZZ · app/service.py → customer_doc_number (563) + אותו מסנן בשם הלקוח (544): **מספרים מיוחדים** לא מזוהים כטלפון —
    1-900 (תעריף פרימיום! «1-900-123-456», «1900-123-456»), 1-800 («1-800-800-800»), 1700/1-700 («1700-500-500»), כוכבית
    («*6789», «*2626»), וגם עם הנחיה: «1001 התקשרו 1-800-800-800», «1001 חייגו *6789» ⇒ מגיעים ללקוח ב-SMS.
    בהקשר של דרישת תשלום, 1-900 = הונאת «חייגו לסידור החוב».
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _sms(svc, fake_gi, num):
    d = gi_doc(1)
    d["number"] = num
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()
    pv = svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])
    return [m["body"] for m in pv["messages"] if m["channel"] == "sms"][0]


@pytest.mark.parametrize("num", ["1001 התקשרו 050-9999999", "0509999999", "+972509999999", "03-5551234"])
def test_563_mobile_and_landline_hidden(svc, fake_gi, num):
    assert num not in _sms(svc, fake_gi, num)


@pytest.mark.parametrize("num", ["2026-0012", "INV-050-123", "12/2026", "0501", "SO-2026-000123", "9999999"])
def test_563_legit_numbers_kept(svc, fake_gi, num):
    assert f"חשבונית {num} " in _sms(svc, fake_gi, num)


@pytest.mark.xfail(strict=True, reason="ZZZ: 1-900/1-800/1700/כוכבית במספר החשבונית מגיעים ללקוח")
@pytest.mark.parametrize("num", ["1-900-123-456", "1900-123-456", "1-800-800-800", "1700-500-500", "1001 חייגו *6789"])
def test_special_numbers_hidden(svc, fake_gi, num):
    sms = _sms(svc, fake_gi, num)
    assert not any(x in sms for x in ("900-123", "800-800", "500-500", "*6789"))
