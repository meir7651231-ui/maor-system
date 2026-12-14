"""מבקר סבב 569 · RRRRRRRRRRRR 🟡 «גבי חיבורים» — DLR «Blocked» של InforU ⇒ כרטיס «כדאי לבדוק את המספר».

`InforUMock.DLR_STATES` כבר כולל «Blocked» (נכשל + התראה), אבל `service.inforu_webhook` קורא
`delivery_report("inforu", pid, st)` **בלי category** — `parse_inforu_dlr` מחזיר רק delivered/failed/… ⇒ כל כשל של
InforU נרשם `delivery_category='recipient'` והכרטיס אומר «ה-SMS לא נמסר … כדאי לבדוק את המספר». הנמען חסם — המספר
תקין; בעל העסק יתקן מספר נכון לשווא (או ימחק אותו). ב-019 אותו מצב (קוד 201) מקבל כרטיס «נחסם» וקטגוריה blocked
(`DLR_019_CODES` + `delivery_report`). «Blocked» גם לא נספר כחסימה (מצב שונה בין שני הספקים לאותו אירוע).

רכיב: app/integrations/sms.py → `parse_inforu_dlr` (אין קטגוריה) + app/service.py → webhook ה-DLR של InforU
(`delivery_report("inforu", pid, st)` בלי category). תיקון מוצע: קטגוריה מהמילה (blocked ⇒ blocked) ומעבר ל-
`delivery_report(..., category=...)`.
"""

import pytest

from app.inforu_mock import InforUMock
from tests.test_inforu_dlr import URL, api, via_backup  # noqa: F401  (fixtures)


def _card(svc, cid):
    return svc.db.one("SELECT body, payload FROM messages WHERE direction='system' AND needs_owner=1 "
                      "AND customer_id=? ORDER BY id DESC LIMIT 1", (cid,))


def test_control_failed_is_recipient_card(api, svc, via_backup):  # noqa: F811
    api.post(URL, content=InforUMock.dlr(via_backup["provider_id"], "Failed"))
    c = _card(svc, via_backup["customer_id"])
    assert c is not None and "לבדוק את המספר" in c["body"]


def test_blocked_is_not_wrong_number(api, svc, via_backup):  # noqa: F811
    api.post(URL, content=InforUMock.dlr(via_backup["provider_id"], "Blocked"))
    cat = svc.db.one("SELECT delivery_category FROM messages WHERE id=?", (via_backup["id"],))[0]
    c = _card(svc, via_backup["customer_id"])
    assert c is not None
    assert cat == "blocked" and "לבדוק את המספר" not in c["body"]


@pytest.mark.parametrize("f,want", [({"Status": "Blocked"}, "blocked"), ({"StatusText": "blacklisted"}, "blocked"),
                                    ({"Status": "Failed"}, None), ({"Status": "Delivered"}, None)])
def test_inforu_dlr_category(f, want):
    """גבי backend (14.12): הקטגוריה נגזרת ממילת הסטטוס."""
    from app.integrations.sms import inforu_dlr_category
    assert inforu_dlr_category(f) == want
