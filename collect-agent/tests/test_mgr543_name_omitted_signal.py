"""מנהל 543 (הבא של 542): שם לקוח שנתפס במסנן הניסוח מושמט מהפנייה («שלום,»), אבל בעל העסק ראה בתצוגה המקדימה
«שלום,» בלי שום הסבר — וחשב שהמערכת שכחה את השם. עכשיו /preview מחזיר `name_omitted` והתצוגה (ui.html + web)
מסמנת «שם הלקוח הושמט». שם שהתבנית משמיטה ממילא (ריק/מספר/שם פרטי ארוך) לא מסומן — זו לא החלטת המסנן."""
from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from app.channels import Message
from app.service import CollectService
from tests.conftest import gi_doc

ROOT = Path(__file__).resolve().parents[1]
BLOCKED = ["IKEA ישראל", "NVIDIA Israel", "עו״ד רחל לוי", "משה פרקליט", "רחל עקל", "BDI בע\"מ", "דנה תביעות"]


def _pv(svc, fake_gi, names):
    fake_gi.docs[:] = [gi_doc(i + 1, client_id=f"c{i}", name=n, phone=f"050-12345{i:02d}")
                       for i, n in enumerate(names)]
    svc.sync()
    svc.plan()
    rows = svc.db.q("SELECT r.id, c.name FROM reminders r JOIN invoices i ON i.id = r.invoice_id "
                    "JOIN customers c ON c.id = i.customer_id ORDER BY r.id")
    return {r["name"]: svc.preview(r["id"]) for r in rows}


@pytest.mark.parametrize("name", BLOCKED)
def test_filtered_name_is_flagged(svc, fake_gi, name):
    pv = next(iter(_pv(svc, fake_gi, [name]).values()))
    assert pv["block_reason"] is None and pv["messages"]
    assert pv["name_omitted"] is True


@pytest.mark.parametrize("name", ["דנה כהן", "מר דוד כהן", "הורי איתי", "סטודיו אור בע\"מ", "Dana Cohen"])
def test_ordinary_name_not_flagged(svc, fake_gi, name):
    pv = next(iter(_pv(svc, fake_gi, [name]).values()))
    assert pv["block_reason"] is None and pv["name_omitted"] is False


@pytest.mark.parametrize("name", ["", "0501234567", "None", "לא ידוע"])
def test_template_omission_not_flagged(svc, fake_gi, name):
    """שם ריק/מספר/ממלא-מקום ⇒ «שלום,» בכל מקרה (התבנית) ⇒ אין סימון."""
    pv = next(iter(_pv(svc, fake_gi, [name]).values()))
    assert pv["name_omitted"] is False


def test_mixed_batch(svc, fake_gi):
    pvs = _pv(svc, fake_gi, ["דנה כהן", "משה פרקליט", "רחל לוי"])
    assert {n: p["name_omitted"] for n, p in pvs.items()} == {
        "דנה כהן": False, "משה פרקליט": True, "רחל לוי": False}


def test_compliance_block_not_flagged(svc, fake_gi):
    """נוסח שנחסם כולו (שם עסק בעייתי) ⇒ אין הודעות ⇒ הסיבה מוצגת כחסימה, לא «השם הושמט»."""
    svc.s = dataclasses.replace(svc.s, business_name="משרד עורכי דין כהן")
    pv = _pv(svc, fake_gi, ["דנה כהן"])["דנה כהן"]
    assert pv["block_reason"] == "business_name_invalid" and pv["name_omitted"] is False   # מנהל 734


def test_helper_exact_per_channel():
    sms_named = Message("sms", "0501234567", "עסק: שלום דנה, חשבונית 1 ...")
    sms_bare = Message("sms", "0501234567", "עסק: שלום, חשבונית 1 ...")
    mail_named = Message("email", "a@b.co", "שלום דנה כהן,\n\nזו תזכורת")
    mail_bare = Message("email", "a@b.co", "שלום לקוח/ה יקר/ה,\n\nזו תזכורת")
    f = CollectService.name_omitted
    assert f("דנה כהן", [sms_named, mail_named]) is False
    assert f("דנה כהן", [sms_bare, mail_bare]) is True
    assert f("דנה כהן", [sms_named, mail_bare]) is True        # מייל בלבד השמיט
    assert f("דנה כהן", []) is False
    # שם פרטי ארוך מ-FIRST_MAX ⇒ ה-SMS ממילא «שלום,» (התבנית) — לא סימון; המייל עדיין נבדק
    long = "א" * 25 + " כהן"
    assert f(long, [sms_bare]) is False
    assert f(long, [sms_bare, Message("email", "a@b.co", f"שלום {long},\n")]) is False


def test_surfaces_show_signal():
    """הגנת-מקור: שני הממשקים מציגים את הסימון."""
    ui = (ROOT / "app/ui.html").read_text(encoding="utf-8")
    assert "p.name_omitted" in ui and 'id="nameNote"' in ui
    mp = (ROOT / "web/src/components/MessagePreview.tsx").read_text(encoding="utf-8")
    assert "name_omitted" in mp and 'data-testid="mp-name-omitted"' in mp
    assert "name_omitted?: boolean" in (ROOT / "web/src/api.ts").read_text(encoding="utf-8")
