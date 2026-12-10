"""מבקר 487 · WWWWWWWWW: «שולם» ידני ששוחזר מהיומן כותב closed_at בלי אזור-זמן ⇒ מדדי הבטא נופלים.

`restore_guard._iso_at` מחזיר `datetime.now().isoformat()` (נאיבי) כש-`at` חסר/פגום, ומקבל גם ISO נאיבי
כמו שהוא. השירות עצמו כותב תמיד עם היסט (`service._iso`). `beta_metrics` משווה closed_at מול sent_at של
התזכורת (עם היסט) ⇒ TypeError: can't compare offset-naive and offset-aware ⇒ `python -m app.beta_metrics`
נופל לכל העסק בגלל שורה אחת. מצופה: closed_at נשמר עם היסט (או שההשוואה עמידה) והחשבונית נספרת.
"""
import pytest

from app import restore_guard as rg
from app.beta_metrics import beta_metrics


def _sent_then_restored_paid(svc, at):
    svc.sync()
    i = svc.db.one("SELECT id, external_id FROM invoices WHERE number='1002'")
    svc.db.x("INSERT INTO reminders(invoice_id, step, template_key, scheduled_for, status, requires_approval, "
             "body, payload, sent_at) VALUES(?, 9, 't', '2026-11-01', 'sent_dry_run', 0, 'x', '[]', "
             "'2026-11-01T09:00:00+02:00')", (i["id"],))
    rg.paid_marks_apply(svc.db.conn, [{"kind": "inv_paid", "key": rg.invoice_key(i["external_id"], i["id"]),
                                       "paid": True, "at": at}])


@pytest.mark.parametrize("at", [None, "garbage", "2026-11-02T10:00:00"])
def test_beta_metrics_survives_restored_paid_mark(svc, at):
    _sent_then_restored_paid(svc, at)
    try:
        m = beta_metrics(svc.db)
    except TypeError as e:
        m = {"error": str(e)}
    assert m.get("closed_after_reminder") == 1, m


# ---------- מנהל 741: התיקון ----------
from datetime import datetime  # noqa: E402


@pytest.mark.parametrize("v", [None, "", "garbage", 5, True, {"a": 1}, [1], "2026-11-02T10:00:00", "2026-11-02",
                               "2026-11-02T10:00:00.123456", "9999-99-99"])
def test_iso_at_always_has_offset(v):
    out = rg._iso_at(v)
    assert isinstance(out, str) and datetime.fromisoformat(out).utcoffset() is not None, out


@pytest.mark.parametrize("v", ["2026-11-02T10:00:00+02:00", "2026-07-02T10:00:00+03:00", "2026-11-02T08:00:00+00:00"])
def test_iso_at_aware_value_is_kept_bit_identical(v):
    assert rg._iso_at(v) == v


def test_iso_at_naive_is_read_as_israel_wall_clock():
    assert rg._iso_at("2026-11-02T10:00:00") == "2026-11-02T10:00:00+02:00"   # שעון חורף
    assert rg._iso_at("2026-07-02T10:00:00") == "2026-07-02T10:00:00+03:00"   # שעון קיץ


def test_restored_paid_mark_stores_offset_in_both_columns(svc):
    _sent_then_restored_paid(svc, "2026-11-02T10:00:00")
    r = svc.db.one("SELECT closed_at, owner_paid_at, status FROM invoices WHERE number='1002'")
    assert r["status"] == "closed"
    assert r["closed_at"] == r["owner_paid_at"] == "2026-11-02T10:00:00+02:00"


def test_restored_paid_before_the_reminder_is_not_counted(svc):
    _sent_then_restored_paid(svc, "2026-10-30T10:00:00")   # שולם לפני שיצאה התזכורת (1.11)
    assert beta_metrics(svc.db)["closed_after_reminder"] == 0


@pytest.mark.parametrize("stored", ["2026-11-02T10:00:00", "2026-11-02"])
def test_beta_metrics_reads_naive_value_already_in_db(svc, stored):
    """שחזור שרץ לפני התיקון כבר השאיר closed_at נאיבי ב-DB — המדדים לא נופלים גם עליו."""
    _sent_then_restored_paid(svc, "2026-11-02T10:00:00+02:00")
    svc.db.x("UPDATE invoices SET closed_at=? WHERE number='1002'", (stored,))
    assert beta_metrics(svc.db)["closed_after_reminder"] == 1


@pytest.mark.parametrize("col", ["closed_at", "sent_at"])
def test_beta_metrics_skips_unparseable_timestamp(svc, col):
    _sent_then_restored_paid(svc, "2026-11-02T10:00:00+02:00")
    if col == "closed_at":
        svc.db.x("UPDATE invoices SET closed_at='5' WHERE number='1002'")
    else:
        svc.db.x("UPDATE reminders SET sent_at='nope' WHERE step=9")
    m = beta_metrics(svc.db)
    assert m["closed_after_reminder"] == 0


def test_beta_metrics_naive_sent_at_against_aware_close(svc):
    _sent_then_restored_paid(svc, "2026-11-02T10:00:00+02:00")
    svc.db.x("UPDATE reminders SET sent_at='2026-11-01T09:00:00' WHERE step=9")
    assert beta_metrics(svc.db)["closed_after_reminder"] == 1


def test_hold_card_still_shows_date_for_naive_at():
    assert rg._iso_valid("2026-11-02T10:00:00") and rg._iso_valid("2026-11-02T10:00:00+02:00")
    assert not rg._iso_valid("garbage") and not rg._iso_valid(None) and not rg._iso_valid(5)
