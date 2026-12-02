"""מבקר סבב 358: תקיפת מנהל 557 (SSS — צירוף פרסומי כשם עסק; TTT — e2e ui-messages) + תשלום חלקי מעמוד /p/.

נבדק [מאומת]:
  ✓ 557 TTT: web/e2e/ui-messages.mjs משווה את גוף הטיוטה בלי הטוקן, ו**עדיין** מוכיח מיומן היוצאים שהנוסח הערוך יצא
    («תודה רבה!») ושהטיוטה המקורית לא יצאה; 20/20 מסעות.
  ✓ 557 SSS: «מבצע הנחה», «מבצע - הנחה», «הנחה מיוחדת», «מבצע מיוחד», «מבצע חדש», «חדש ומבצע»,
    «מבצעי סוף שנה», «קנו עכשיו», «הנחה חדשה», «מבצע ענק», «הנחה בלעדית», «הזמינו עכשיו» ⇒ נחסמים;
    17 שמות לגיטימיים («דור חדש בע"מ», «מבצעים הנדסה», «אחים מבצעים», «בית מיוחד», «המבצע הגדול הפקות»,
    «הנחות פלוס», «קנו בע"מ»…) ⇒ מתקבלים.
  ✓ «שילמתי» מ-/p/ ⇒ paid_claim; המקור מראה תשלום חלקי (1,200 ⇒ 500) ⇒ ההשהיה נשמרת עד שבעל העסק מכריע, אין תזכורת על
    500 שנותרו (שמרני). ℹ️ אין אות לבעל העסק שהמקור כבר מראה תשלום חלקי (קרוב ל-326ℹ️).
  🟡 UUU (שארית SSS) · app/compliance.py (רשימת הצירופים הפרסומיים בשם העסק): צירופים שלא ברשימה עוברים — «מבצע מטורף»,
    «הנחה ענקית», «מבצע השבוע», «קנו מהר», «חסלו מלאי», «סייל ענק». זו משפחת «רשימת מילים» (346⇒347⇒348⇒356⇒357): כל
    תיקון סוגר את הדוגמאות ומשאיר את הסמוכות. הצעה מבנית: «מבצע»/«הנחה»/«סייל» + כל תואר/כימות ⇒ חסום, או שם העסק
    כפי שרשום (ח.פ./ע.מ., vat_id) כמקור — לא טקסט חופשי.
"""
from __future__ import annotations

from pathlib import Path

import pytest


def _ok(svc, name):
    try:
        svc.update_settings({"business_name": name}, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


@pytest.mark.parametrize("name", ["מבצע הנחה", "הנחה מיוחדת", "קנו עכשיו", "מבצע ענק", "הזמינו עכשיו"])
def test_557_promo_blocked(svc, name):
    assert not _ok(svc, name)


@pytest.mark.parametrize("name", ["דור חדש בע\"מ", "מבצעים הנדסה", "בית מיוחד", "המבצע הגדול הפקות", "קנו בע\"מ"])
def test_557_legit_accepted(svc, name):
    assert _ok(svc, name)


def test_557_ui_messages_still_proves_edited_text_sent():
    src = (Path(__file__).resolve().parents[1] / "web" / "e2e" / "ui-messages.mjs").read_text(encoding="utf-8")
    assert "outA.some(m => m.body.includes('תודה רבה!'))" in src and "יצאה גם/במקום הטיוטה המקורית" in src


def test_paid_click_then_partial_source_keeps_hold(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import OWNER_TOKEN
    svc.sync()
    svc.plan()
    code = svc.db.one("SELECT short_code FROM invoices WHERE number='1001'")["short_code"]
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), follow_redirects=False)
    assert api.post(f"/p/{code}/paid").status_code == 303
    fake_gi.docs[0]["amount"] = "500.00"
    svc.sync()
    assert svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl1'")["paused_reason"] == "paid_claim"


@pytest.mark.xfail(strict=True, reason="UUU: צירוף פרסומי שלא ברשימה עובר כשם העסק")
@pytest.mark.parametrize("name", ["מבצע מטורף", "הנחה ענקית", "מבצע השבוע", "קנו מהר", "חסלו מלאי", "סייל ענק"])
def test_promo_phrase_outside_list_blocked(svc, name):
    assert not _ok(svc, name)
