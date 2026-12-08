"""מנהל 562 (STATUS «הבא» עיצוב): 💱 `paid_foreign_currency` בכרטיס.

באג: המנוע סימן «שילמתי 300 דולר» על חוב שקלי בתג (540/541), אבל התג לא נשמר בטיוטה ⇒ כרטיס «טוען/ת ששילם/ה»
בתיבה הציג רק «✓ שולם · #1 · 120 ₪» — הזמנה לסגור את כל החשבונית בלי המרה. עכשיו: `drafts.tags` (allowlist
`_CARD_TAGS`) ⇒ `/conversation/drafts` מחזיר `tags` ⇒ הכרטיס מציג תווית+הערה ומבקש «במלואו אחרי המרה»."""
from __future__ import annotations

import json

from tests.conftest import gi_doc


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_foreign_paid_tag_reaches_card(svc, fake_gi):
    r, d = _draft(svc, fake_gi, "שילמתי 300 דולר")
    assert "paid_foreign_currency" in r["tags"]
    assert d["intent"] == "paid_claim"
    assert d["tags"] == ["paid_foreign_currency"]


def test_regular_paid_claim_has_no_card_tags(svc, fake_gi):
    _, d = _draft(svc, fake_gi, "שילמתי")
    assert d["tags"] == []


def test_only_allowlisted_tags_stored(svc, fake_gi):
    """תגים פנימיים (partial, sensitive…) לא נחשפים לממשק."""
    r, d = _draft(svc, fake_gi, "שילמתי 300")
    assert "partial" in r["tags"]
    assert d["tags"] == []
    raw = svc.db.one("SELECT tags FROM drafts WHERE id=?", (r["draft_id"],))["tags"]
    assert json.loads(raw) == []


def test_legacy_and_corrupt_tags_column_safe(svc, fake_gi):
    r, _ = _draft(svc, fake_gi, "שילמתי 300 דולר")
    for raw in (None, "", "not json", '{"a":1}', '["paid_foreign_currency","sensitive"]'):
        svc.db.x("UPDATE drafts SET tags=? WHERE id=?", (raw, r["draft_id"]))
        d = next(x for x in svc.inbox.drafts() if x["id"] == r["draft_id"])
        want = ["paid_foreign_currency"] if raw and raw.startswith("[") else []
        assert d["tags"] == want, raw


def test_old_db_without_tags_column_migrates(svc, fake_gi):
    """DB מלפני העמודה ⇒ ALTER TABLE (כמו total_agorot/claimed_at); שורה ישנה ⇒ tags=[]."""
    from app.inbox import ConversationInbox
    r, _ = _draft(svc, fake_gi, "שילמתי 300 דולר")
    with svc.db.lock:
        svc.db.conn.execute("ALTER TABLE drafts DROP COLUMN tags")
        svc.db.conn.commit()
    assert "tags" not in {c[1] for c in svc.db.conn.execute("PRAGMA table_info(drafts)")}
    inbox = ConversationInbox(svc, llm=None)
    assert "tags" in {c[1] for c in svc.db.conn.execute("PRAGMA table_info(drafts)")}
    assert next(x for x in inbox.drafts() if x["id"] == r["draft_id"])["tags"] == []


def test_api_returns_tags(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "I paid $300")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    rows = c.get("/conversation/drafts").json()
    row = next(x for x in rows if x["id"] == r["draft_id"])
    assert row["tags"] == ["paid_foreign_currency", "en_free_text"]   # מנהל 697: ההודעה באנגלית ⇒ גם 🌐
