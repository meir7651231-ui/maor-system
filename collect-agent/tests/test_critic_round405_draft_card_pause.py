"""מבקר סבב 405 (VVVVV 🟡): `app/inbox.py` → `drafts` / `_pause_check` (+ `app/ui.html` כרטיס הטיוטה).
מנהל 622 (TTTTT/UUUUU, נדחף בזמן הסבב) הוסיף `pause_check` לכרטיס — אבל רק כשהטיוטה כוללת גבייה (קישור/סכום/הצעה),
ורק ב-/app (`web/src/pages/Inbox.tsx`). נותר:
  (א) תשובה שאינה גבייה (עותק חשבונית / שאלה כללית) ללקוח מושהה (מצוקה / עו״ד / מחלוקת / קטין) — הכרטיס לא אומר
      שהלקוח מושהה; בעל העסק מאשר בלי לדעת שהוא כותב למי שבמצוקה או מיוצג ע״י עו״ד.
  (ב) `/ui` (app/ui.html) לא מציג את `pause_check` בכלל — אותה טיוטת גבייה מוצגת בלי האזהרה (השרת עדיין דורש
      confirm_pause, אז /ui מקבל 4xx בלי הסבר מראש).
הצעה: `drafts()` מחזיר `customer_pause` (תיאור ההשהיה) לכל טיוטה של לקוח מושהה — `pause_check` נשאר לחסימה;
/ui מציג את שניהם."""
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest


def _setup(svc, pause, disputed=0):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.db.x("UPDATE customers SET paused_reason=?, disputed=? WHERE id=?", (pause, disputed, c["id"]))
    return c


def test_money_draft_has_pause_check_control(svc, fake_gi):
    """בקרה (622 מחזיק): טיוטת גבייה ללקוח במצוקה ⇒ pause_check בכרטיס."""
    c = _setup(svc, "distress")
    svc.inbound("sms", c["phone"], "איך אפשר לשלם?")
    card = next(d for d in svc.inbox.drafts() if d["customer_id"] == c["id"])
    assert card.get("pause_check")


@pytest.mark.parametrize("pause,disputed", [("distress", 0), ("legal", 1), ("minor", 0)])
@pytest.mark.xfail(strict=True, reason="VVVVV(א): טיוטה שאינה גבייה ללקוח מושהה — הכרטיס לא אומר שהוא מושהה")
def test_non_money_draft_card_shows_customer_pause(svc, fake_gi, pause, disputed):
    c = _setup(svc, pause, disputed)
    svc.inbound("sms", c["phone"], "אפשר לקבל עותק של החשבונית?")
    card = next(d for d in svc.inbox.drafts() if d["customer_id"] == c["id"])
    assert any(card.get(k) for k in card if "pause" in k), {k: card[k] for k in card if "pause" in k}


@pytest.mark.xfail(strict=True, reason="VVVVV(ב): /ui לא מציג את pause_check בכרטיס הטיוטה")
def test_simple_ui_renders_pause_check():
    html = (Path(__file__).resolve().parents[1] / "app" / "ui.html").read_text(encoding="utf-8")
    assert "pause_check" in html
