"""מנהל 769 (המשך 768, «לידיעה»): כרטיסי «אין מועד תשלום» (`nodue:{id}`) ו«חשבונית ישנה — טיפול ידני» (`old:{id}`)
בנויים באותו דפוס «פעם אחת» כמו «יתרה זניחה» — ונשארו ב«דורש טיפול שלך» גם אחרי שבעל העסק עשה בדיוק מה שהכרטיס
מבקש: השלים מועד / תיקן שנה במקור (2016 ⇒ 2026). אז נבנתה תזכורת, והכרטיס המשיך לומר «גבי לא שולחת עליה תזכורות».
עכשיו `_resolve_date_cards`: לא פתוחה / לא קיימת / התאריך תוקן ⇒ `needs_owner=0` + audit `date_card_resolved`;
כרטיס שירד **לבד** נפתח מחדש אם הבעיה חזרה; «טופל» של בעל העסק סופי."""
from tests.conftest import gi_doc

NODUE, OLD = "no_due_date", "manual_only_old"


def _card(svc, intent, iid):
    key = f"{'nodue' if intent == NODUE else 'old'}:{iid}"
    return svc.db.one("SELECT * FROM messages WHERE intent=? AND message_id=?", (intent, key))


def _resolved(svc):
    return svc.db.q("SELECT detail FROM audit WHERE action='date_card_resolved' ORDER BY id")


def _active(svc, iid):
    return [r for r in svc.db.q("SELECT id FROM reminders WHERE status IN ('pending_approval','approved')")
            if iid in svc.reminder_invoice_ids(r["id"])]


def _setup_nodue(svc, fake_gi):
    fake_gi.docs[:] = [gi_doc(1), gi_doc(2, phone="+972-52-7654321", name="יוסי לוי")]
    for d in fake_gi.docs:
        d.pop("documentDate")
        d.pop("dueDate")
    svc.sync()
    svc.plan()
    assert _card(svc, NODUE, 1)["needs_owner"] == 1 and _card(svc, NODUE, 2)["needs_owner"] == 1


def _setup_old(svc, fake_gi):
    fake_gi.docs[:] = [gi_doc(1), gi_doc(2, phone="+972-52-7654321", name="יוסי לוי")]
    for d in fake_gi.docs:
        d["documentDate"], d["dueDate"] = "2016-09-15", "2016-10-01"
    svc.sync()
    svc.plan()
    assert _card(svc, OLD, 1)["needs_owner"] == 1 and _card(svc, OLD, 2)["needs_owner"] == 1


# ───────────── אין מועד ─────────────
def test_nodue_due_added_at_source_resolves_in_sync(svc, fake_gi):
    """המועד הושלם במקור ⇒ הכרטיס יורד כבר בסנכרון, ונבנית תזכורת. הכרטיס השני (עדיין בלי מועד) נשאר."""
    _setup_nodue(svc, fake_gi)
    fake_gi.docs[0]["documentDate"], fake_gi.docs[0]["dueDate"] = "2026-09-15", "2026-10-01"
    svc.sync()
    assert _card(svc, NODUE, 1)["needs_owner"] == 0
    assert _card(svc, NODUE, 2)["needs_owner"] == 1
    assert len(_resolved(svc)) == 1 and '"why": "date_fixed"' in _resolved(svc)[0]["detail"]
    assert '"intent": "no_due_date"' in _resolved(svc)[0]["detail"]
    svc.plan()
    assert _active(svc, 1)
    assert len(_resolved(svc)) == 1   # לא נרשם פעמיים


def test_nodue_closed_at_source_resolves(svc, fake_gi):
    _setup_nodue(svc, fake_gi)
    fake_gi.docs[1]["status"] = 2
    svc.sync()
    assert _card(svc, NODUE, 2)["needs_owner"] == 0 and _card(svc, NODUE, 1)["needs_owner"] == 1
    assert '"why": "not_open"' in _resolved(svc)[0]["detail"]


def test_nodue_still_missing_stays(svc, fake_gi):
    _setup_nodue(svc, fake_gi)
    svc.sync()
    svc.plan()
    assert _card(svc, NODUE, 1)["needs_owner"] == 1 and _resolved(svc) == []
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent=?", (NODUE,))["n"] == 2


def test_nodue_owner_marks_paid_resolves_immediately(svc, fake_gi):
    _setup_nodue(svc, fake_gi)
    svc.mark_paid_outside(1)
    assert _card(svc, NODUE, 1)["needs_owner"] == 0 and _card(svc, NODUE, 2)["needs_owner"] == 1


def test_nodue_due_fixed_in_open_list_resolves_immediately(svc, fake_gi):
    """בעל העסק השלים מועד ברשימת הפתוחות (בגבי, לא במקור) ⇒ הכרטיס יורד מיד."""
    _setup_nodue(svc, fake_gi)
    svc.db.x("UPDATE invoices SET due=NULL, due_estimated=0")   # מבודד את המסלול מכל הערכת מועד בסנכרון
    out = svc.confirm_open_list([1], [], due={1: "2026-10-01"})
    assert out["due_fixed"] == [1]
    assert _card(svc, NODUE, 1)["needs_owner"] == 0 and _card(svc, NODUE, 2)["needs_owner"] == 1


def test_nodue_auto_resolved_reopens_when_due_missing_again(svc, fake_gi):
    """ירד לבד (מועד הושלם), ואחר כך המועד נמחק שוב במקור ⇒ אותו כרטיס נפתח מחדש — לא שתיקה, לא כרטיס כפול."""
    _setup_nodue(svc, fake_gi)
    svc.db.x("UPDATE invoices SET due='2026-10-01' WHERE id=1")
    assert svc._resolve_date_cards() == 1
    svc.db.x("UPDATE invoices SET due=NULL WHERE id=1")
    svc.plan()
    c = _card(svc, NODUE, 1)
    assert c["needs_owner"] == 1 and c["payload"] is None
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent=? AND message_id='nodue:1'", (NODUE,))["n"] == 1
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=? AND detail LIKE '%again%'", (NODUE,))["n"] == 1


def test_nodue_owner_done_stays_final(svc, fake_gi):
    _setup_nodue(svc, fake_gi)
    svc.owner_message_done(_card(svc, NODUE, 1)["id"])
    svc.sync()
    svc.plan()
    assert _card(svc, NODUE, 1)["needs_owner"] == 0
    assert _resolved(svc) == []


# ───────────── ישנה מ-3 שנים ─────────────
def test_old_year_fixed_at_source_resolves_and_reminder_is_built(svc, fake_gi):
    """2016 ⇒ 2026 (טעות בשנה, כמו שהכרטיס רומז) ⇒ הכרטיס יורד בסנכרון ונבנית תזכורת."""
    _setup_old(svc, fake_gi)
    assert not _active(svc, 1)
    fake_gi.docs[0]["documentDate"], fake_gi.docs[0]["dueDate"] = "2026-09-15", "2026-10-01"
    svc.sync()
    assert _card(svc, OLD, 1)["needs_owner"] == 0 and _card(svc, OLD, 2)["needs_owner"] == 1
    detail = _resolved(svc)[0]["detail"]
    assert '"why": "date_fixed"' in detail and '"intent": "manual_only_old"' in detail
    svc.plan()
    assert _active(svc, 1) and not _active(svc, 2)


def test_old_closed_resolves_and_still_old_stays(svc, fake_gi):
    _setup_old(svc, fake_gi)
    fake_gi.docs[0]["status"] = 2
    svc.sync()
    svc.plan()
    assert _card(svc, OLD, 1)["needs_owner"] == 0 and _card(svc, OLD, 2)["needs_owner"] == 1
    assert len(_resolved(svc)) == 1 and '"why": "not_open"' in _resolved(svc)[0]["detail"]


def test_old_exact_boundary(svc, fake_gi):
    """בדיוק על הסף (MANUAL_ONLY_AFTER_DAYS) — לא ישנה ⇒ יורד; יום אחד מעבר ⇒ נשאר."""
    from datetime import timedelta

    from app.policy import MANUAL_ONLY_AFTER_DAYS
    _setup_old(svc, fake_gi)
    today = svc.clock().date()
    svc.db.x("UPDATE invoices SET issued=?, due=? WHERE id=1",
             ((today - timedelta(days=MANUAL_ONLY_AFTER_DAYS + 1)).isoformat(),) * 2)
    svc.db.x("UPDATE invoices SET issued=?, due=? WHERE id=2",
             ((today - timedelta(days=MANUAL_ONLY_AFTER_DAYS)).isoformat(),) * 2)
    assert svc._resolve_date_cards() == 1
    assert _card(svc, OLD, 1)["needs_owner"] == 1 and _card(svc, OLD, 2)["needs_owner"] == 0


def test_old_auto_resolved_reopens_and_owner_done_final(svc, fake_gi):
    _setup_old(svc, fake_gi)
    svc.owner_message_done(_card(svc, OLD, 2)["id"])
    svc.db.x("UPDATE invoices SET issued='2026-09-15', due='2026-10-01'")
    assert svc._resolve_date_cards() == 1   # רק 1 — 2 כבר «טופל» ידנית
    svc.plan()
    assert _active(svc, 1)   # נבנתה תזכורת על התאריך המתוקן — חייבת להתבטל כשהכרטיס נפתח מחדש
    svc.db.x("UPDATE invoices SET issued='2016-09-15', due='2016-10-01'")
    svc.plan()
    c = _card(svc, OLD, 1)
    assert c["needs_owner"] == 1 and c["payload"] is None and "2016" in c["body"]
    assert _card(svc, OLD, 2)["needs_owner"] == 0   # «טופל» ידני סופי
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent=?", (OLD,))["n"] == 2
    assert not _active(svc, 1)


def test_nodue_becomes_old_swaps_cards(svc, fake_gi):
    """הושלם מועד — אבל ישן מ-3 שנים ⇒ «אין מועד» יורד, «ישנה» נפתח. לא שני כרטיסים סותרים."""
    _setup_nodue(svc, fake_gi)
    fake_gi.docs[0]["documentDate"], fake_gi.docs[0]["dueDate"] = "2016-09-15", "2016-10-01"
    svc.sync()
    svc.plan()
    assert _card(svc, NODUE, 1)["needs_owner"] == 0 and _card(svc, OLD, 1)["needs_owner"] == 1


# ───────────── כללי ─────────────
def test_resolves_even_when_trial_inactive(svc, fake_gi, monkeypatch):
    _setup_nodue(svc, fake_gi)
    svc.db.x("UPDATE invoices SET due='2026-10-01' WHERE id=1")
    monkeypatch.setattr(svc, "trial", lambda: {"active": False})
    monkeypatch.setattr(svc, "_notify_orbit_billing", lambda t: None)
    assert svc.plan() == []
    assert _card(svc, NODUE, 1)["needs_owner"] == 0 and _card(svc, NODUE, 2)["needs_owner"] == 1


def test_missing_invoice_malformed_key_and_only(svc, fake_gi):
    _setup_nodue(svc, fake_gi)
    svc.db.x("UPDATE invoices SET due='2026-10-01'")
    assert svc._resolve_date_cards(only=2) == 1
    assert _card(svc, NODUE, 1)["needs_owner"] == 1
    svc.db.x("UPDATE messages SET message_id='nodue:abc' WHERE message_id='nodue:1'")
    svc.db.x("UPDATE messages SET needs_owner=1, message_id='nodue:999' WHERE message_id='nodue:2'")
    assert svc._resolve_date_cards() == 1   # 999 לא קיימת ⇒ יורד; מפתח שבור ⇒ מדולג
    assert svc.db.one("SELECT needs_owner FROM messages WHERE message_id='nodue:abc'")["needs_owner"] == 1


def test_negligible_cards_untouched(svc, fake_gi):
    """לא נוגע בכרטיסי 768 (ולהפך): כרטיס «יתרה זניחה» פתוח נשאר."""
    fake_gi.docs[:] = [gi_doc(1, amount="0.50")]
    svc.sync()
    svc.plan()
    assert svc._resolve_date_cards() == 0
    assert svc.db.one("SELECT needs_owner FROM messages WHERE message_id='tiny:1'")["needs_owner"] == 1


def test_sync_updates_issue_date_fixed_at_source_but_never_erases(svc, fake_gi):
    """שורש: `issued` לא התעדכן ב-ON CONFLICT ⇒ תיקון שנה במקור לא נקלט אף פעם. מקור בלי תאריך לא מוחק ידוע."""
    fake_gi.docs[:] = [gi_doc(1)]
    fake_gi.docs[0]["documentDate"] = "2016-09-15"
    svc.sync()
    assert svc.db.one("SELECT issued FROM invoices WHERE id=1")["issued"] == "2016-09-15"
    fake_gi.docs[0]["documentDate"] = "2026-09-15"
    svc.sync()
    assert svc.db.one("SELECT issued FROM invoices WHERE id=1")["issued"] == "2026-09-15"
    fake_gi.docs[0].pop("documentDate")
    svc.sync()
    assert svc.db.one("SELECT issued FROM invoices WHERE id=1")["issued"] == "2026-09-15"
