"""מנהל 768 (מבקר 509🟡 NNNNNNNNNN): כרטיס «יתרה זניחה» (765, `tiny:{id}`) נפתח פעם אחת ולא ירד לבד — גם אחרי שבעל
העסק תיקן את הסכום במקור (הכרטיס «גבי לא שולחת תזכורת» סתר תזכורת שנבנתה על הסכום החדש) או סגר את החשבונית.
עכשיו `_resolve_negligible_cards`: לא פתוחה / לא קיימת / היתרה כבר לא זניחה ⇒ `needs_owner=0` + audit; בסנכרון,
בתכנון (לפני שער הניסיון) וב«שולם» ידני. כרטיס שירד לבד נפתח מחדש אם היתרה שוב זניחה; «טופל» של בעל העסק סופי."""
from tests.conftest import gi_doc

INTENT = "negligible_balance"


def _card(svc, iid):
    return svc.db.one("SELECT * FROM messages WHERE intent=? AND message_id=?", (INTENT, f"tiny:{iid}"))


def _resolved(svc):
    return svc.db.q("SELECT detail FROM audit WHERE action='negligible_card_resolved' ORDER BY id")


def _setup(svc, fake_gi, amount="0.50"):
    fake_gi.docs[:] = [gi_doc(1, amount=amount), gi_doc(2, phone="+972-52-7654321", name="יוסי לוי", amount="0.30")]
    svc.sync()
    svc.plan()
    assert _card(svc, 1)["needs_owner"] == 1 and _card(svc, 2)["needs_owner"] == 1


def test_amount_fixed_resolves_already_in_sync_before_plan(svc, fake_gi):
    """הכרטיס יורד כבר בסנכרון — לא נשאר «גבי לא שולחת» עד התכנון הבא. הכרטיס השני (עדיין זניח) נשאר."""
    _setup(svc, fake_gi)
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    assert _card(svc, 1)["needs_owner"] == 0
    assert _card(svc, 2)["needs_owner"] == 1
    assert len(_resolved(svc)) == 1 and '"why": "amount_changed"' in _resolved(svc)[0]["detail"]
    assert svc.plan()   # תזכורת על 500 ₪
    assert len(_resolved(svc)) == 1   # לא נרשם פעמיים


def test_closed_at_source_resolves_with_why_not_open(svc, fake_gi):
    _setup(svc, fake_gi)
    fake_gi.docs[1]["status"] = 2
    svc.sync()
    assert _card(svc, 2)["needs_owner"] == 0 and _card(svc, 1)["needs_owner"] == 1
    assert '"why": "not_open"' in _resolved(svc)[0]["detail"]


def test_exactly_at_threshold_resolves_just_below_stays(svc, fake_gi):
    _setup(svc, fake_gi)
    fake_gi.docs[0]["amount"] = "0.99"
    svc.sync()
    svc.plan()
    assert _card(svc, 1)["needs_owner"] == 1
    fake_gi.docs[0]["amount"] = "1.00"
    svc.sync()
    assert _card(svc, 1)["needs_owner"] == 0


def test_open_card_text_follows_current_balance(svc, fake_gi):
    """0.50 ⇒ 0.40: עדיין זניחה — הכרטיס נשאר, והנוסח מציג את היתרה של עכשיו. בלי כרטיס שני ובלי audit נוסף."""
    _setup(svc, fake_gi)
    assert "0.50 ₪" in _card(svc, 1)["body"]
    fake_gi.docs[0]["amount"] = "0.40"
    svc.sync()
    svc.plan()
    c = _card(svc, 1)
    assert c["needs_owner"] == 1 and "0.40 ₪" in c["body"] and "0.50" not in c["body"]
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent=?", (INTENT,))["n"] == 2
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=?", (INTENT,))["n"] == 2
    assert _resolved(svc) == []


def test_auto_resolved_card_reopens_when_negligible_again(svc, fake_gi):
    """תוקן ל-500 ⇒ ירד; אחר כך שולם חלקית ונשארו 0.20 ₪ ⇒ אותו כרטיס נפתח מחדש (לא שתיקה, לא כרטיס כפול)."""
    _setup(svc, fake_gi)
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    svc.plan()
    assert _card(svc, 1)["needs_owner"] == 0
    fake_gi.docs[0]["amount"] = "0.20"
    svc.sync()
    svc.plan()
    c = _card(svc, 1)
    assert c["needs_owner"] == 1 and "0.20 ₪" in c["body"] and c["payload"] is None
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent=? AND message_id='tiny:1'", (INTENT,))["n"] == 1
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=? AND detail LIKE '%again%'", (INTENT,))["n"] == 1
    # אין תזכורת פעילה על 0.20 ₪
    assert not [r for r in svc.db.q("SELECT id FROM reminders WHERE status IN ('pending_approval','approved')")
                if 1 in svc.reminder_invoice_ids(r["id"])]


def test_owner_done_stays_final(svc, fake_gi):
    """«טופל» של בעל העסק — כמו ב-765: הכרטיס לא חוזר בתכנון הבא, וגם לא אחרי שינוי יתרה זניחה אחרת."""
    _setup(svc, fake_gi)
    svc.owner_message_done(_card(svc, 1)["id"])
    fake_gi.docs[0]["amount"] = "0.40"
    svc.sync()
    svc.plan()
    assert _card(svc, 1)["needs_owner"] == 0
    assert _resolved(svc) == []   # «טופל» ידני אינו הורדה אוטומטית


def test_owner_marks_paid_resolves_immediately(svc, fake_gi):
    """«שולם» על שארית העיגול (מה שהכרטיס מציע) ⇒ הכרטיס יורד מיד, בלי לחכות לסנכרון/תכנון."""
    _setup(svc, fake_gi)
    svc.mark_paid_outside(1)
    assert _card(svc, 1)["needs_owner"] == 0 and _card(svc, 2)["needs_owner"] == 1
    assert '"why": "not_open"' in _resolved(svc)[0]["detail"]


def test_reopened_invoice_gets_card_back(svc, fake_gi):
    """«שולם» בוטל (reopen) והיתרה עדיין זניחה ⇒ הכרטיס חוזר בתכנון — אחרת חשבונית פתוחה בלי תזכורת ובלי כרטיס."""
    _setup(svc, fake_gi)
    svc.mark_paid_outside(1)
    svc.reopen_invoice(1)
    svc.plan()
    assert _card(svc, 1)["needs_owner"] == 1


def test_resolves_even_when_trial_inactive(svc, fake_gi, monkeypatch):
    """ניקוי פנימי, לא שליחה ⇒ לפני שער הניסיון/המנוי: גם עסק שהשליחה שלו עצורה לא נשאר עם כרטיס שגוי."""
    _setup(svc, fake_gi)
    svc.db.x("UPDATE invoices SET amount_agorot=50000 WHERE id=1")
    monkeypatch.setattr(svc, "trial", lambda: {"active": False})
    monkeypatch.setattr(svc, "_notify_orbit_billing", lambda t: None)
    assert svc.plan() == []
    assert _card(svc, 1)["needs_owner"] == 0 and _card(svc, 2)["needs_owner"] == 1


def test_missing_invoice_and_malformed_key_are_safe(svc, fake_gi):
    _setup(svc, fake_gi)
    svc.db.x("UPDATE messages SET message_id='tiny:abc' WHERE message_id='tiny:2'")
    svc.db.x("UPDATE messages SET message_id='tiny:999' WHERE message_id='tiny:1'")
    assert svc._resolve_negligible_cards() == 1   # 999 לא קיימת ⇒ יורד; מפתח שבור ⇒ מדולג, לא נופל
    assert svc.db.one("SELECT needs_owner FROM messages WHERE message_id='tiny:abc'")["needs_owner"] == 1


def test_only_filter_touches_single_invoice(svc, fake_gi):
    _setup(svc, fake_gi)
    svc.db.x("UPDATE invoices SET amount_agorot=50000")
    assert svc._resolve_negligible_cards(only=2) == 1
    assert _card(svc, 1)["needs_owner"] == 1 and _card(svc, 2)["needs_owner"] == 0
