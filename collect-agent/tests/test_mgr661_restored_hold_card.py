"""מנהל 661 (מבקר 423 · FFFFFFF 🟠): פנייה רגישה שהגיעה אחרי הגיבוי («אני במצוקה» / «אני בן 15» / «הוא נפטר»)
⇒ בשחזור ההודעה והכרטיס נמחקו; ההשהיה חזרה מהיומן בלי מטפל. עכשיו כרטיס needs_owner אחד ללקוח
(`restored_hold_review`), בלי ציטוט ההודעה, ומניין בהודעת העצירה."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService

CARD = restore_guard.RESTORED_HOLD_CARD


def _restore(svc, clock, tmp_path, *texts, release=True):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    optout_ledger=str(tmp_path / "optout.ledger"))
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    for t in texts:
        svc.inbound("sms", "050-1234567", t)
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=svc.s.optout_ledger))),
                        gi=svc.gi, clock=clock)
    if release:
        restore_guard.release(s2.db, actor="owner", note="בדקתי הסרות", at=clock().isoformat())
    return s2


def _cards(s):
    return s.db.q("SELECT customer_id, body, needs_owner FROM messages WHERE intent=?", (CARD,))


@pytest.mark.parametrize("text,label", [("אני במצוקה", "מצוקה"), ("אני בן 15", "קטין/ה"), ("הוא נפטר", "פטירה")])
def test_one_card_per_customer_without_quote(svc, clock, tmp_path, text, label):
    s2 = _restore(svc, clock, tmp_path, text)
    cards = _cards(s2)
    assert len(cards) == 1 and cards[0]["customer_id"] == 1 and cards[0]["needs_owner"] == 1
    assert label in cards[0]["body"] and text not in cards[0]["body"]


def test_card_survives_release_and_hold_message_counts_it(svc, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path, "אני במצוקה", release=False)
    hold = s2.db.one("SELECT body FROM messages WHERE intent=?", (restore_guard.HOLD_INTENT,))["body"]
    assert "כרטיסי «בדקו»" in hold
    restore_guard.release(s2.db, actor="owner", note="בדקתי הסרות", at=clock().isoformat())
    assert _cards(s2)[0]["needs_owner"] == 1   # השחרור מוריד רק את כרטיס העצירה


def test_two_sensitive_messages_one_card(svc, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path, "אני במצוקה", "הוא נפטר")
    assert len(_cards(s2)) == 1


def test_no_card_without_new_hold(svc, clock, tmp_path):
    s2 = _restore(svc, clock, tmp_path)   # אין פנייה אחרי הגיבוי
    assert not _cards(s2)


def test_released_hold_after_backup_no_card(svc, clock, tmp_path):
    """השהיה ושחרור שניהם אחרי הגיבוי ⇒ המצב האחרון ביומן = משוחרר ⇒ אין מה להחזיר, אין כרטיס."""
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    optout_ledger=str(tmp_path / "optout.ledger"))
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    svc.inbound("sms", "050-1234567", "אני במצוקה")
    svc._ledger_hold(1, "owner", pause=None, disputed=False)
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=svc.s.optout_ledger))),
                        gi=svc.gi, clock=clock)
    assert not _cards(s2)


def test_web_label_exists():
    src = (Path(__file__).resolve().parents[1] / "web/src/lib/notices.ts").read_text(encoding="utf-8")
    assert f"{CARD}:" in src
