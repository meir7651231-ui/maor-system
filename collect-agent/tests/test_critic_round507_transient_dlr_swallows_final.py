"""מבקר סבב 507 · בסיס `5b25bbc4`.

LLLLLLLLLL 🟡 · `app/service.py` → `delivery_report` (+ `app/integrations/sms.py` → `DLR_019_CODES["747"]`): קוד 747
(«מנוי מחוץ לכיסוי רשת») ממופה ל-(failed, transient) — בכוונה **בלי** התראה, כי זמני. אבל השורה נרשמת
`delivery_status='failed'`, וזה סטטוס סופי: כל DLR «failed» אחריו נענה `final: True` ונזרק. כש-019 מדווחת אחר כך
שהמסירה נכשלה סופית (למשל 1 «נכשל» / 4 «נכשל סלולר» אחרי שהמכשיר לא חזר לכיסוי) — אין כרטיס «ה-SMS לא נמסר»,
אין audit. הלקוח לא קיבל את התזכורת ובעל העסק לא יודע. «נמסר» מאוחר כן מטופל (`_late_delivered`) — רק הכשל
הסופי אובד, דווקא המקרה שבגללו ויתרנו על ההתראה הראשונה.
הצעה: transient לא נחשב סופי (סטטוס ביניים, למשל `pending`/`transient`), או ש-failed לא-זמני אחרי transient
פותח את הכרטיס.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_mgr522_dlr_early_late import _cards, _cycle, _dlr, _out


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_transient_alone_no_card_control(svc, api):
    _cycle(api)
    _dlr(svc, _out(svc)["provider_id"], "747")
    assert _cards(svc) == []                 # בקרה: מחוץ לכיסוי ⇒ בלי התראה (כמתוכנן)


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLL: failed סופי אחרי 747 (transient) נזרק ⇒ אין כרטיס «לא נמסר»")
def test_final_failure_after_transient_opens_card(svc, api):
    _cycle(api)
    pid = _out(svc)["provider_id"]
    _dlr(svc, pid, "747")                    # מחוץ לכיסוי (זמני)
    _dlr(svc, pid, "1")                      # ואחר כך: נכשל סופית
    assert len(_cards(svc)) == 1
