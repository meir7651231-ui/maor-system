"""מנהל 691 (STATUS «הבא» 6 של 687–690 — backend): הסדר שנתוניו נפגמו אחרי שהסולם מוצה.

באג (אותו דפוס כמו 687 ב-`plan_missed`): כרטיס `plan_corrupt` הבטיח «התזכורות הרגילות… חוזרות לאישורכם» בלי לבדוק
שכל התזכורות על החוב כבר נשלחו — `_plan_customer` עוצר ב-`max_reminders` ולא יוצר אף תזכורת ⇒ בעל העסק מחכה
לתזכורות שלא יבואו. עכשיו הכרטיס אומר שלא יישלחו נוספות. סולם חלקי / בלי מיצוי ⇒ ביט-זהה."""
from __future__ import annotations

from datetime import timedelta

from app.policy import MAX_REMINDERS_PER_INVOICE
from app.service import plan_corrupt_text

N = MAX_REMINDERS_PER_INVOICE


def _send_reminders(svc, clock, want):
    svc.sync()
    for _ in range(40):
        if len(svc.episode_sent(1)) >= want:
            break
        svc.sync()
        for r in svc.plan():
            svc.approve(r)
        svc.dispatch()
        clock.now += timedelta(days=1)
    assert len(svc.episode_sent(1)) == want


def _corrupt_plan(svc, clock, sent):
    _send_reminders(svc, clock, sent)
    pid = svc.propose_plan(1, 2)
    svc.approve_plan(pid, confirm_amount=True)
    svc.db.x("UPDATE plans SET installments=? WHERE id=?", ("{not json", pid))
    assert svc._sweep_plans()["corrupt"] == [pid]
    return pid, svc.db.one("SELECT body FROM messages WHERE message_id=?", (f"plan_corrupt:{pid}",))["body"]


def test_card_does_not_promise_reminders_when_ladder_is_exhausted(svc, clock):
    _, body = _corrupt_plan(svc, clock, N)
    assert f"{N} התזכורות על החוב הזה כבר נשלחו" in body and "לא ישלח תזכורות נוספות" in body
    assert "חוזרות לאישורכם" not in body and "עד שתבדקו ותחדשו" not in body
    assert "נפגמו" in body and "הסדר חדש" in body and "פנו לתמיכה" in body


def test_and_indeed_no_reminder_is_planned_afterwards(svc, clock):
    """הכרטיס אומר אמת: אחרי הביטול התכנון לא יוצר אף תזכורת."""
    _corrupt_plan(svc, clock, N)
    for _ in range(5):
        clock.now += timedelta(days=2)
        svc.sync()
        assert svc.plan() == []


def test_control_partial_ladder_unchanged(svc, clock):
    _, body = _corrupt_plan(svc, clock, 1)
    assert "חוזרות לאישורכם" in body and "כבר נשלחו" not in body


def test_text_variants():
    ex = plan_corrupt_text("דנה", "approved", exhausted=True)
    assert "חוזרות לאישורכם" not in ex and "לא ישלח תזכורות נוספות" in ex and "הסדר התשלומים של דנה" in ex
    both = plan_corrupt_text("דנה", "proposed", still_paused=True, exhausted=True)
    assert "השהיה נוספת" in both and "גם אחרי חידוש" in both and "עד שתבדקו ותחדשו" not in both
    assert "הצעת הסדר התשלומים" in both
    hold = plan_corrupt_text("דנה", "approved", owner_hold="minor", exhausted=True)
    assert hold == plan_corrupt_text("דנה", "approved", owner_hold="minor")     # ר-6 גובר, בלי שינוי
    for st in ("approved", "proposed"):
        for paused in (False, True):                                             # בלי מיצוי ⇒ ביט-זהה
            assert plan_corrupt_text("דנה", st, still_paused=paused) == \
                plan_corrupt_text("דנה", st, still_paused=paused, exhausted=False)
    assert plan_corrupt_text("דנה", "approved") == (
        "נתוני הסדר התשלומים של דנה נפגמו ואי אפשר לעקוב אחריו. ההסדר בוטל כדי שהחוב לא ייתקע בלי מעקב, "
        "והתזכורות הרגילות על החשבוניות שלו חוזרות לאישורכם. אפשר להציע הסדר חדש; אם זה חוזר — פנו לתמיכה.")
    assert "050" not in ex and "@" not in ex and "  " not in ex + both
