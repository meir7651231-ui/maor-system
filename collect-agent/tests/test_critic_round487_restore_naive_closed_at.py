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


@pytest.mark.xfail(strict=True, reason="WWWWWWWWW: closed_at נאיבי משחזור מפיל את beta_metrics")
@pytest.mark.parametrize("at", [None, "garbage", "2026-11-02T10:00:00"])
def test_beta_metrics_survives_restored_paid_mark(svc, at):
    _sent_then_restored_paid(svc, at)
    try:
        m = beta_metrics(svc.db)
    except TypeError as e:
        m = {"error": str(e)}
    assert m.get("closed_after_reminder") == 1, m
