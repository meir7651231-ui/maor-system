"""מבקר סבב 549 (🟡, גבי מנוע): התשובות בשיחה פונות ללקוח בתואר / במילה הראשונה של שם ארגון — «ד"ר, בשמחה».

[מאומת] `app/conversation.py` → `Context.first_name` = `customer_name.split()[0]` (גולמי), בעוד התזכורות משתמשות
ב-`app/templates.py` → `first_name` (הפעלה 115 + מנהל 767: תואר מוביל ⇒ השם הפרטי, ארגון/קבוצה ⇒ השם המלא, פיסוק
נגרר מוסר). כך אותה לקוחה מקבלת תזכורת «שלום משה» ואז, כשהיא מבקשת פריסה, «ד"ר, בשמחה. הצעה לפריסת…»:
«ד"ר משה כהן» ⇒ «ד"ר,» · «מר דוד כהן» ⇒ «מר,» · «Mr. John Smith» / «Dr. Sarah Lee» ⇒ «Mr.,» / «Dr.,» ·
«סטודיו גל בע"מ» ⇒ «סטודיו,» · «משפחת לוי» ⇒ «משפחת,» · «הורי איתי» ⇒ «הורי,» · «כהן, דנה» ⇒ «כהן,,».
גם `app/service.py` (הודעת הכרעת-בעלים על דחיית מועד, ~6839) בונה את הפנייה ב-`split()[0]` גולמי.
מצופה: פנייה בשיחה = `templates.first_name` (אותו כלל כמו בתזכורת) — לא תואר, לא מילה ראשונה של ארגון.
✓ נבדק בלי ממצא: שם ריק / רווחים ⇒ «סטודיו מאיר: בשמחה…» (בלי פנייה); «דנה כהן» ⇒ «דנה,».
רכיב: app/conversation.py → `Context.first_name` (ו-`_hi`) ; app/service.py → `split()[0]` בהודעת ההכרעה.
"""
from __future__ import annotations

import pytest

from app.conversation import respond
from app.templates import first_name
from evals.harness import build_ctx

ASK = "אפשר 4 תשלומים?"


def _reply(name):
    return respond(ASK, build_ctx({"name": name})).reply or ""


def test_control_plain_name():
    assert "סטודיו מאיר: דנה, בשמחה" in _reply("דנה כהן")


def test_control_template_rule():
    assert first_name('ד"ר משה כהן') == "משה" and first_name('סטודיו גל בע"מ') == 'סטודיו גל בע"מ'


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYY: conversation addresses customer by title/org word (549)")
@pytest.mark.parametrize("name,bad", [
    ('ד"ר משה כהן', 'ד"ר, '), ("מר דוד כהן", "מר, "), ("Mr. John Smith", "Mr., "), ("Dr. Sarah Lee", "Dr., "),
    ('סטודיו גל בע"מ', "מאיר: סטודיו, "), ("משפחת לוי", "משפחת, "), ("הורי איתי", "הורי, "), ("כהן, דנה", "כהן,, "),
])
def test_no_title_or_org_word_greeting(name, bad):
    assert bad not in _reply(name), _reply(name)[:60]
