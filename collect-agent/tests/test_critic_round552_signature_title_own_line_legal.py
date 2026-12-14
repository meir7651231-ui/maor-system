"""מבקר סבב 552 (🔴, גבי מנוע): תואר משפטי בשורה נפרדת בחתימת הלקוח ⇒ legal + השהיה + «במחלוקת» + דחוף.

[מאומת] `_SIG_TITLE` (סבבים 124/139/140) חותך שורת חתימה רק כשהתואר צמוד לשם במפריד — «John Smith | Attorney at
Law», «John Smith, Attorney at Law», «דנה לוי, עו"ד», «עו"ד דנה לוי». אבל חתימת המייל הנפוצה ביותר שמה את התואר
**בשורה משלו** מתחת לשם, ושם אין מפריד ⇒ השורה לא נחתכת ⇒ `detect` רואה «attorney» ⇒ LEGAL:
«Received, thanks.\n\nBest regards,\nJohn Smith\nAttorney at Law» ⇒ ['legal'], וכך גם «Attorney-at-Law», «Attorney»,
«Lawyer», «Senior Attorney», «Attorney at Law\nTel: …», «Attorney at Law | Notary», «Adv. John Smith, Attorney at Law»
ובעברית «בברכה,\nדנה לוי\nעורכת דין». גם הודעת-סודיות אנגלית סטנדרטית שאינה ב-`_SIG_DISCLAIMER` נכנסת לסיווג:
«This message may contain attorney-client privileged information.» / «Nothing in this email constitutes legal advice or
creates an attorney-client relationship.» ⇒ LEGAL.
מקצה לקצה במייל: «Received, thanks» עם חתימה כזו ⇒ paused_reason='legal', disputed=1, כרטיס 🔴 urgent «הזכיר/ה עו"ד /
תביעה» — לקוחה שהיא עורכת דין ואישרה קבלה מסומנת כאיום משפטי והתזכורות נעצרות.
מצופה: שורת-תואר בודדת אחרי שורת שם (בלי פועל/בעלות — `_SIG_MINE`) ו-disclaimers של attorney-client/legal advice
= חתימה ⇒ נחתכות כמו הגרסה עם המפריד ⇒ ['thanks'].
✓ נבדק בלי ממצא: «John Smith, Esq.», «John Smith | Attorney at Law», «John Smith, Attorney at Law», «דנה לוי, עו"ד»,
«If you received this email in error…», «…privileged and confidential…» ⇒ נחתך ⇒ thanks.
ℹ️ «Barrister & Solicitor», «Legal Counsel», «Advocate», «Law Offices» לא נחתכים אך גם לא מסווגים legal — לא נרשם.
רכיב: app/channels.py → `_SIG_TITLE` / `_SIG_DISCLAIMER` / `_is_signature_line` (דרך `strip_reply` → `_strip_top`).
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, detect

_BASE = "Received, thanks.\n\nBest regards,\nJohn Smith\n"


@pytest.mark.parametrize("body", ["Received, thanks.\nJohn Smith | Attorney at Law",
                                  "Received, thanks.\nJohn Smith, Attorney at Law",
                                  "Received, thanks.\n\nBest regards,\nJohn Smith, Esq.",
                                  'קיבלתי, תודה.\n\nבברכה,\nדנה לוי, עו"ד',
                                  "Received, thanks.\n\nIf you received this email in error, please delete it."])
def test_control_signature_with_separator_cut(body):
    assert Intent.LEGAL not in detect(strip_reply(body))


def test_control_real_legal_threat_still_legal():
    assert Intent.LEGAL in detect(strip_reply("I will sue you, my attorney will call.\n\nJohn Smith"))


@pytest.mark.parametrize("tail", ["Attorney at Law", "Attorney-at-Law", "Attorney", "Lawyer", "Senior Attorney",
                                  "Attorney at Law\nTel: 03-5551234", "Attorney at Law | Notary",
                                  "This message may contain attorney-client privileged information.",
                                  "Nothing in this email constitutes legal advice or creates an attorney-client "
                                  "relationship."])
def test_signature_title_own_line_not_legal(tail):
    assert Intent.LEGAL not in detect(strip_reply(_BASE + tail))


def test_hebrew_signature_title_own_line_not_legal():
    assert Intent.LEGAL not in detect(strip_reply("קיבלתי, תודה.\n\nבברכה,\nדנה לוי\nעורכת דין"))


def test_control_inbound_email_separator_signature_not_paused(svc):
    svc.sync()
    svc.email_webhook("c1@example.com", "Received, thanks.\n\nBest regards,\nJohn Smith, Attorney at Law", "mid-c",
                      subject="Re: reminder")
    row = svc.db.one("SELECT paused_reason, disputed FROM customers WHERE email='c1@example.com'")
    assert row["paused_reason"] != "legal" and row["disputed"] == 0


def test_inbound_email_title_own_line_not_paused(svc):
    svc.sync()
    svc.email_webhook("c1@example.com", _BASE + "Attorney at Law", "mid-x", subject="Re: reminder")
    row = svc.db.one("SELECT paused_reason, disputed FROM customers WHERE email='c1@example.com'")
    assert row["paused_reason"] != "legal" and row["disputed"] == 0


@pytest.mark.parametrize("body", ["Thanks.\nJohn Smith\nmy lawyer will call you",
                                  "Thanks.\nJohn Smith\nAttorney - I will sue you",
                                  "I will see you in court.\nJohn Smith\nAttorney at Law",
                                  "קיבלתי.\nדנה לוי\nעורך הדין שלי יתקשר"])
def test_control_threat_near_title_still_legal(body):
    """בקרת גבי backend (14.12): שורת-תואר בודדת נחתכת — אבל איום/בעלות נשארים legal."""
    assert Intent.LEGAL in detect(strip_reply(body))
