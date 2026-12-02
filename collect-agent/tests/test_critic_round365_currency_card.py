"""מבקר סבב 365: תקיפת מנהל 568 (BBBB — מטבע לא מוכר מה-API) + מסלול האישור החד-פעמי של שם העסק (565).

נבדק [מאומת]:
  ✓ 568 BBBB: «XYZ», «BTC», «XAU», «XXX» ⇒ המסמך לא נקלט + כרטיס לבעל העסק; תקינים מנורמלים — «€»⇒EUR, «$»/«usd»⇒USD,
    «NIS»/«₪»/«ILS »⇒ILS, «eur»⇒EUR; GBP/JPY/CHF ⇒ נשלחים.
  ✓ 567: מספר-לחץ מוסתר גם בעמוד /p/ ובתשובות השיחה — 20 המסעות ירוקים.
  ✓ אישור חד-פעמי (565): שם פרסומי בלי אישור ⇒ PromoNameNeedsAck; אישור ⇒ נרשם (name/by/at) ונכנס לייצוא העסקי;
    שינוי קל («מבצע הנחה גדול») ⇒ דורש אישור חדש. ℹ️ חזרה לשם שאושר בעבר (אחרי שם ניטרלי) ⇒ האישור הישן תקף בלי חידוש.
  🟡 CCCC · app/service.py → sync (כרטיס «מסמך פגום», malformed): מסמך שנדחה בגלל **מטבע** לא מוכר מקבל כרטיס
    «1 מסמכים… הגיעו עם נתון לא תקין **(סכום או תאריך)**, ולכן דולגו» — הסיבה בכרטיס שגויה, ואין מספר מסמך: בעל העסק
    יבדוק סכום/תאריך תקינים ולא ימצא את הבעיה.
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _sync_cur(svc, fake_gi, cur):
    d = gi_doc(1)
    d["currency"] = cur
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()


@pytest.mark.parametrize("cur", ["XYZ", "BTC", "XXX"])
def test_568_unknown_currency_rejected_with_card(svc, fake_gi, cur):
    _sync_cur(svc, fake_gi, cur)
    assert svc.db.one("SELECT count(*) n FROM invoices")["n"] == 0
    assert svc.db.one("SELECT count(*) n FROM messages WHERE needs_owner=1")["n"] == 1


@pytest.mark.parametrize(("cur", "norm"), [("€", "EUR"), ("usd", "USD"), ("NIS", "ILS"),
                                         ("ILS ", "ILS"), ("GBP", "GBP")])
def test_568_valid_currencies_normalized(svc, fake_gi, cur, norm):
    _sync_cur(svc, fake_gi, cur)
    assert svc.db.one("SELECT currency FROM invoices")["currency"] == norm


def test_565_ack_bound_to_exact_name(svc):
    from app.service import PromoNameNeedsAck
    with pytest.raises(PromoNameNeedsAck):
        svc.update_settings({"business_name": "מבצע הנחה"}, "owner", True)
    svc.update_settings({"business_name": "מבצע הנחה", "business_name_promo_ack": True}, "owner", True)
    with pytest.raises(PromoNameNeedsAck):
        svc.update_settings({"business_name": "מבצע הנחה גדול"}, "owner", True)


@pytest.mark.xfail(strict=True, reason="CCCC: כרטיס «מסמך פגום» אומר «סכום או תאריך» כשהסיבה היא מטבע")
def test_malformed_card_names_currency(svc, fake_gi):
    _sync_cur(svc, fake_gi, "XYZ")
    body = svc.db.one("SELECT body FROM messages WHERE needs_owner=1")["body"]
    assert "מטבע" in body
