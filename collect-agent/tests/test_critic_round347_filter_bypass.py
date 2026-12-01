"""מבקר סבב 347: תקיפת 542 (GGG) + מסנן הניסוח מהצד השני — מה עוקף אותו.

נבדק [מאומת]:
  ✓ 542 GGG: «IKEA ישראל», «עו״ד רחל לוי», «משה פרקליט», «BDI בע"מ» ⇒ תזכורת עם «שלום,» (בלי השם) ו«לקוח/ה יקר/ה» במייל.
    ההגנה של מבקר 3 נשמרת: «תביעה נגדכם», «עיקול מיידי», «PAY NOW!!», «דנה 🚨», שם עם www/https/bit.ly ⇒ בלי השם.
  ✓ שם העסק: «משרד תביעות», «תְּבִיעָה» (ניקוד), «ת\\u200bביעה» (רוחב-אפס), «הוצאה  לפועל», «PAYNOW», «עו״ד כהן»,
    «סטודיו www.x.co», «סטודיו!!»/«‼» ⇒ נדחים. שם שולח «PoliceIL», «BITPAY», «Hapoalim», «Misim», «Bank-Leumi» ⇒ נדחים.
  🟠 KKK · app/compliance.py → sender_id_violations (_SENDER_BRANDS): שם שולח SMS שמתחזה לגוף פיננסי/רשות עובר —
    «Isracard», «Visa», «Paypal», «Amex», «IDF», «Gov», «BTL», «Bituach», «TaxIL», «IsraelPost», «Mishtara», «Bit1».
    תזכורת חוב ששולחה «Isracard» / «TaxIL» = התחזות (כמו הבנקים שכבר חסומים, critic 3.6.5).
  🟡 III · app/settings_api.py → _name (compliance.violations):
    עקיפה ברווחים/מקף בתוך המילה — «ת ב י ע ה בע"מ», «ד ח ו ף»,
    «תבי-עה בע"מ» ⇒ מתקבלים כשם העסק (שפותח כל SMS).
  🟡 JJJ · אותו מסלול: דומיין בלי www/http בשם העסק — «סטודיו x.co» ⇒ מתקבל; בטלפון הוא קישור לחיץ שאינו קישור התשלום.
  🟡 HHH · app/service.py → build_messages: טלפון בשם הלקוח — «050-9999999 התקשרו» ⇒ SMS «שלום 050-9999999,» ומייל
    «שלום 050-9999999 התקשרו» (מספר זר + הנחיה מגיעים ללקוח; קיים לפני 542). «רחל לוי 03-5551234» ⇒ המספר במייל.
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _set(svc, **kw):
    try:
        svc.update_settings(kw, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


def _previews(svc, fake_gi, names):
    fake_gi.docs[:] = [gi_doc(i + 1, client_id=f"c{i}", name=n, phone=f"050-12345{i:02d}") for i, n in enumerate(names)]
    svc.sync()
    svc.plan()
    return [svc.preview(r["id"]) for r in svc.db.q("SELECT id FROM reminders ORDER BY id")]


@pytest.mark.parametrize("name", ["IKEA ישראל", "עו״ד רחל לוי", "תביעה נגדכם", "עיקול מיידי", "PAY NOW!!"])
def test_542_name_dropped_not_blocked(svc, fake_gi, name):
    pv = _previews(svc, fake_gi, [name])[0]
    sms = [m["body"] for m in pv["messages"] if m["channel"] == "sms"][0]
    assert pv["block_reason"] is None and ": שלום, חשבונית" in sms


@pytest.mark.parametrize("biz", ["משרד תביעות", "תְּבִיעָה בע\"מ", "ת​ביעה בע\"מ", "PAYNOW", "סטודיו www.x.co", "סטודיו!!"])
def test_business_name_filter_controls(svc, biz):
    assert not _set(svc, business_name=biz)


@pytest.mark.parametrize("sid", ["PoliceIL", "BITPAY", "Hapoalim", "Misim"])
def test_sender_id_controls(svc, sid):
    assert not _set(svc, sms_sender_id=sid)


@pytest.mark.xfail(strict=True, reason="KKK: שם שולח שמתחזה לחברת אשראי/רשות מתקבל")
@pytest.mark.parametrize("sid", ["Isracard", "Visa", "Paypal", "IDF", "TaxIL", "Bituach", "IsraelPost"])
def test_sender_id_impersonation_blocked(svc, sid):
    assert not _set(svc, sms_sender_id=sid)


@pytest.mark.xfail(strict=True, reason="III: מילה אסורה עם רווחים/מקף בשם העסק עוקפת את המסנן")
@pytest.mark.parametrize("biz", ["ת ב י ע ה בע\"מ", "ד ח ו ף", "תבי-עה בע\"מ"])
def test_business_name_spaced_evasion(svc, biz):
    assert not _set(svc, business_name=biz)


@pytest.mark.xfail(strict=True, reason="JJJ: דומיין בלי www בשם העסק מתקבל")
def test_business_name_bare_domain(svc):
    assert not _set(svc, business_name="סטודיו x.co")


@pytest.mark.xfail(strict=True, reason="HHH: טלפון בשם הלקוח מגיע ללקוח")
def test_phone_in_customer_name_not_sent(svc, fake_gi):
    pv = _previews(svc, fake_gi, ["050-9999999 התקשרו"])[0]
    assert not any("9999999" in m["body"] for m in pv["messages"])
