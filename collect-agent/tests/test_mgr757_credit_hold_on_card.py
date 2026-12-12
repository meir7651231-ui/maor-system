"""מנהל 757 (frontend, מ«הבא» של 756): ב-/ui «בדקתי — חדש תזכורות» מוצג רק כשהלקוח עוד מושהה credit_review.

עד עכשיו /ui הציג את הכפתור על כל כרטיס 🧾 עם לקוח (המסך לא מחזיק את מצב ההשהיה ליד הכרטיס), ולחיצה אחרי
«חידוש» החזירה «כבר חודשו». עכשיו `GET /owner/inbox` מחזיר `credit_hold` חי על כרטיסי credit_review."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_mgr756_credit_review_resume_on_card import _card, svc  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def api(svc):  # noqa: F811
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _row(api, mid):
    return next(m for m in api.get("/owner/inbox").json() if m["id"] == mid)


def test_credit_hold_true_while_paused_for_credit_review(svc, api):  # noqa: F811
    card = _card(svc)
    assert _row(api, card["id"])["credit_hold"] is True
    assert svc.credit_hold_live(card["customer_id"]) is True


def test_credit_hold_false_after_regular_resume(svc, api):  # noqa: F811
    card = _card(svc)
    svc.resume_customer(card["customer_id"], "owner")
    assert _row(api, card["id"])["credit_hold"] is False   # הכרטיס נשאר, הכפתור כבר לא רלוונטי


@pytest.mark.parametrize("sql", [
    "UPDATE customers SET paused_reason='deceased' WHERE id=?",
    "UPDATE customers SET disputed=1 WHERE id=?",
    "UPDATE customers SET paused_reason='credit_review:until=2099-01-01' WHERE id=?",
])
def test_credit_hold_false_when_hold_is_not_only_credit_review(svc, api, sql):  # noqa: F811
    """אותו תנאי כמו resume_customer(expect_reason=…): השהיה אחרת / מחלוקת ⇒ הכפתור היה מסורב ⇒ לא מוצג."""
    card = _card(svc)
    svc.db.x(sql, (card["customer_id"],))
    assert _row(api, card["id"])["credit_hold"] is False
    with pytest.raises(ValueError):
        svc.resume_credit_review(card["id"], "owner")


def test_flag_agrees_with_the_endpoint(svc, api):  # noqa: F811
    card = _card(svc)
    assert _row(api, card["id"])["credit_hold"] is True
    assert api.post(f"/owner/inbox/{card['id']}/resume-credit-review").status_code == 200


def test_card_without_customer_and_deleted_customer(svc, api):  # noqa: F811
    assert svc.credit_hold_live(None) is False
    assert svc.credit_hold_live(10**9) is False


def test_other_cards_do_not_carry_the_flag(svc, api):  # noqa: F811
    card = _card(svc)
    svc.db.x("UPDATE messages SET intent='max_reminders' WHERE id=?", (card["id"],))
    assert "credit_hold" not in _row(api, card["id"])


def test_source_guards():
    ui = (ROOT / "app/ui.html").read_text(encoding="utf-8")
    assert "creditHold:r.credit_hold===true" in ui   # שדה חסר / לא בוליאני ⇒ בלי כפתור (לא «מוצג כברירת מחדל»)
    assert re.search(r'i==="credit_review"&&r\.cid!=null&&r\.creditHold\)ctl=`<button[^`]*ui-notice-credit-resume', ui)
