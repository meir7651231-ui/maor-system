"""מבקר סבב 573 · VVVVVVVVVVVV 🟡 «גבי חיבורים» — תקיפת התיקון של RRRRRRRRRRRR (569): מילות חסימה חדשות רק בקטגוריה.

התיקון הוסיף `inforu_dlr_category` שמזהה «blocked»/«block»/«blacklisted»/«blacklist» ⇒ `category='blocked'`. אבל
המצב עצמו נקבע ב-`parse_inforu_dlr` מול `_DLR_FAILED`, שמכיל רק «blocked» ⇒ «Blacklisted»/«Block»/«blacklist» ⇒
`st='unknown'` ⇒ `delivery_report` לא מעדכן ולא פותח כרטיס. כלומר בדיוק המילים שהתיקון הכריז עליהן «חסימה»
נבלעות בשקט: ההודעה נשארת «נשלחה», בלי «נחסם» ובלי «לא נמסר» — שלוש וריאציות שהקוד עצמו מכיר כחסימה לא פותחות
כלום (רק «Blocked» המדויק מכוסה).

רכיב: app/integrations/sms.py → `parse_inforu_dlr` / `_DLR_FAILED` מול `inforu_dlr_category`. תיקון מוצע: קטגוריה
blocked ⇒ מצב failed (מקור אמת אחד למילים).
"""
import pytest

from app.inforu_mock import InforUMock
from tests.test_inforu_dlr import URL, api, via_backup  # noqa: F401  (fixtures)


def _state(svc, row):
    st, cat = svc.db.one("SELECT delivery_status, delivery_category FROM messages WHERE id=?", (row["id"],))
    card = svc.db.one("SELECT body FROM messages WHERE direction='system' AND needs_owner=1 AND customer_id=?",
                      (row["customer_id"],))
    return st, cat, card


def test_control_blocked_word_fixed(api, svc, via_backup):  # noqa: F811
    api.post(URL, content=InforUMock.dlr(via_backup["provider_id"], "Blocked"))
    st, cat, card = _state(svc, via_backup)
    assert (st, cat) == ("failed", "blocked") and card is not None


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVV: Blacklisted/Block ⇒ unknown ⇒ בלי כרטיס")
@pytest.mark.parametrize("word", ["Blacklisted", "Block", "blacklist"])
def test_other_block_words_open_blocked_card(api, svc, via_backup, word):  # noqa: F811
    api.post(URL, content=InforUMock.dlr(via_backup["provider_id"], word))
    st, cat, card = _state(svc, via_backup)
    assert (st, cat) == ("failed", "blocked") and card is not None
