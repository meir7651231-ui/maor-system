"""מנהל 542 · מבקר 346 GGG: שם לקוח לגיטימי שנתפס במסנן הניסוח («IKEA ישראל», «עו״ד רחל לוי», «משה פרקליט»,
«רחל עקל», «BDI בע"מ») חסם את התזכורת כולה (block_reason=compliance, בלי SMS ובלי מייל) עם סיבה שמפנה לשם העסק.
עכשיו: השם הוא הגורם ⇒ פנייה בלי שם («שלום,»). ההגנה של מבקר 3 נשמרת — השם החסום לא מגיע ללקוח, ונוסח שנחסם
גם בלי השם (שם עסק בעייתי) עדיין נחסם."""
from __future__ import annotations

import dataclasses

import pytest

from tests.conftest import gi_doc

NAMES = ["IKEA ישראל", "NVIDIA Israel", "עו״ד רחל לוי", "משה פרקליט", "רחל עקל", "BDI בע\"מ",
         "דנה תביעות"]


def _pv(svc, fake_gi, names, email=None):
    fake_gi.docs[:] = [gi_doc(i + 1, client_id=f"c{i}", name=n, phone=f"050-12345{i:02d}", **(
        {"email": email} if email else {})) for i, n in enumerate(names)]
    svc.sync()
    svc.plan()
    rows = svc.db.q("SELECT r.id, c.name FROM reminders r JOIN invoices i ON i.id = r.invoice_id "
                    "JOIN customers c ON c.id = i.customer_id ORDER BY r.id")
    return {r["name"]: svc.preview(r["id"]) for r in rows}


@pytest.mark.parametrize("name", NAMES)
def test_blocked_name_gets_nameless_reminder(svc, fake_gi, name):
    pv = next(iter(_pv(svc, fake_gi, [name]).values()))   # שם עם קישור נשמר מנוקה
    assert pv["block_reason"] is None
    sms = [m["body"] for m in pv["messages"] if m["channel"] == "sms"]
    assert sms and ": שלום, " in sms[0]
    for m in pv["messages"]:
        assert name not in m["body"]
        assert "evil.example" not in m["body"] and "תביעות" not in m["body"]


def test_ordinary_name_unchanged(svc, fake_gi):
    pv = _pv(svc, fake_gi, ["דנה כהן"])["דנה כהן"]
    assert pv["block_reason"] is None and "שלום דנה," in pv["messages"][0]["body"]


def test_mixed_batch_only_bad_names_dropped(svc, fake_gi):
    pvs = _pv(svc, fake_gi, ["דנה כהן", "משה פרקליט", "רחל לוי"])
    bodies = {n: pv["messages"][0]["body"] for n, pv in pvs.items()}
    assert "שלום דנה," in bodies["דנה כהן"] and "שלום רחל," in bodies["רחל לוי"]
    assert ": שלום, " in bodies["משה פרקליט"]


def test_bad_business_name_still_blocks(svc, fake_gi):
    """הנוסח בלי השם נבדק במלואו — אם הבעיה לא בשם הלקוח, החסימה נשארת."""
    svc.s = dataclasses.replace(svc.s, business_name="משרד עורכי דין כהן")
    pv = _pv(svc, fake_gi, ["דנה כהן"])["דנה כהן"]
    assert pv["block_reason"] == "business_name_invalid" and not pv["messages"]   # מנהל 734: סיבה משלו
