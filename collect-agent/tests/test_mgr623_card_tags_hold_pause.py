"""מנהל 623 (STATUS «הבא» 3 של 621–622): ⛔ «מסומן — תשובת גבייה לא נוסחה» (ר-6) ו-⚠ «בהשהיה — הטיוטה כוללת גבייה»
(מצוקה/עו״ד/מחלוקת) הופיעו רק בתוך שורת הסיכום — `_CARD_TAGS` לא שמר את התגים, אז `/conversation/drafts` החזיר
`tags=[]` והכרטיס בתור נראה כמו כל בקשת תשלום. עכשיו שני התגים נשמרים ומגיעים לכרטיס (צ׳יפ בראשו)."""
import pytest

from app.inbox import _CARD_TAGS

PHONE = "050-1234567"


def _listed(svc, did):
    return next(d for d in svc.inbox.drafts() if d["id"] == did)


def test_allowlist_has_both():
    assert {"owner_hold_money", "hard_pause_money", "paid_foreign_currency"} <= set(_CARD_TAGS)


@pytest.mark.parametrize("reason", ["minor", "deceased", "insolvency"])
def test_hold_tag_reaches_card(svc, reason):
    svc.sync()
    svc.set_hold(1, reason, "", "owner")
    did = svc.inbound("sms", PHONE, "איך אפשר לשלם?")["draft_id"]
    assert _listed(svc, did)["tags"] == ["owner_hold_money"]


@pytest.mark.parametrize("reason,disputed", [("distress", 0), ("legal", 0), ("dispute", 1)])
def test_pause_tag_reaches_card(svc, reason, disputed):
    svc.sync()
    svc.db.x("UPDATE customers SET paused_reason=?, disputed=? WHERE id=1", (reason, disputed))
    did = svc.inbound("sms", PHONE, "איך אפשר לשלם?")["draft_id"]
    assert _listed(svc, did)["tags"] == ["hard_pause_money"]


def test_no_pause_no_tag(svc):
    svc.sync()
    did = svc.inbound("sms", PHONE, "איך אפשר לשלם?")["draft_id"]
    assert _listed(svc, did)["tags"] == []


def test_api_returns_tags():
    """הגנת-מקור: `/conversation/drafts` מחזיר את `_card_tags(r)` (ולא את כל תגי המנוע)."""
    import pathlib
    src = pathlib.Path(__file__).resolve().parents[1].joinpath("app/inbox.py").read_text(encoding="utf-8")
    assert '"tags": _card_tags(r)' in src


# ---- מבקר 405 · VVVVV 🟡: `customer_pause` חי לכל כרטיס (גם בלי גבייה) + /ui מציג pause_check ----
from app.inbox import _customer_pause_he  # noqa: E402


@pytest.mark.parametrize("reason,disputed,want", [
    ("distress", 0, "מצוקה"), ("legal", 0, "הליך משפטי / עו״ד"), ("dispute", 0, "מחלוקת"),
    (None, 1, "מחלוקת"), ("minor", 0, "מסומן/ת: קטין/ה"), ("deceased:x", 0, "מסומן/ת: נפטר/ה"),
    ("insolvency", 1, "מסומן/ת: הליך חדלות פירעון"),
    ("promise:until=2026-12-31", 0, None), (None, 0, None), ("", None, None)])
def test_customer_pause_he(reason, disputed, want):
    assert _customer_pause_he(reason, disputed) == want


def test_non_money_card_shows_pause_live(svc):
    """עותק חשבונית ממי שמיוצג ע״י עו״ד ⇒ customer_pause (ו-pause_check ריק — אין גבייה); הוסרה ההשהיה ⇒ None."""
    svc.sync()
    svc.db.x("UPDATE customers SET paused_reason='legal' WHERE id=1")
    did = svc.inbound("sms", PHONE, "אפשר לקבל עותק של החשבונית?")["draft_id"]
    card = _listed(svc, did)
    assert card["customer_pause"] == "הליך משפטי / עו״ד"
    assert "_c_paused" not in card and "_c_disputed" not in card     # לא דולף לממשק
    svc.db.x("UPDATE customers SET paused_reason=NULL WHERE id=1")
    assert _listed(svc, did)["customer_pause"] is None


def test_ui_and_app_render_pause():
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    ui = root.joinpath("app/ui.html").read_text(encoding="utf-8")
    assert "d.customer_pause" in ui and "data-pause" in ui and "confirm_pause:true" in ui
    tsx = root.joinpath("web/src/pages/Inbox.tsx").read_text(encoding="utf-8")
    assert 'data-testid="draft-customer-pause"' in tsx
