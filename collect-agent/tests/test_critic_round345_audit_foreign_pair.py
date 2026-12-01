"""מבקר סבב 345: תקיפת 539 (אגורות בנתיב «ל-») ו-540 (תשלום במטבע זר) + יומן ביקורת.

נבדק [מאומת]:
  ✓ 539: «אפשר ל-300.50 לחודש?» ⇒ בקשת פריסה; «עד ה-15 בחודש» ⇒ הבטחה ל-15.11; «ב-15 לחודש» לא נקרא כסכום.
    ℹ️ «ל-300,5 לחודש» / «ב-15 לחודש?» ⇒ לא זוהה.
  ✓ 540: חוב שקלי — «שילמתי 300 דולר»/«750 יורו»/«I paid $300»/«$1,200» ⇒
    תג `paid_foreign_currency`,
    «💱 … טוען/ת ששילם/ה $300 — במטבע שאינו מטבע החוב (1,200 ₪). לא בוצעה המרה».
  🟡 FFF · app/conversation.py → respond/extract_paid_in_debt (540): **שני** מטבעות זרים —
    «שילמתי 300 דולר ו-200 יורו» על חוב שקלי ⇒ אין תג ⇒ «טוען/ת ששילם/ה 1,200 ₪» (מלוא החוב), כשכל אחד מהם לבד מקבל 💱.
  ✓ יומן ביקורת: אחרי שיחה עם שם/טלפון/מייל — 0 שורות audit עם PII; אחרי מחיקת שימור (purge_closed) — אין PII
    בהודעות/audit. פעולות עובד/ת דרך ה-API (mark-paid, ייבוא CSV) נרשמות על `user:N`, לא «owner»/«system».
"""
from __future__ import annotations

import re

import pytest

from app.conversation import respond
from evals.harness import build_ctx

PII = re.compile(r"050-?1234567|0501234567|972501234567|דנה|כהן|dana@")


@pytest.mark.parametrize("text", ["שילמתי 300 דולר", "שילמתי 750 יורו", "I paid $300"])
def test_540_single_foreign_tagged(text):
    r = respond(text, build_ctx({}))
    assert "paid_foreign_currency" in r.tags and "1,200 ₪. התזכורות" not in r.owner_summary


def test_539_plan_with_agorot():
    assert respond("אפשר ל-300.50 לחודש?", build_ctx({"total": 500000})).intent.value == "plan_request"


@pytest.mark.xfail(strict=True, reason="FFF: שני מטבעות זרים ⇒ «שילם/ה 1,200 ₪» בלי 💱")
def test_two_foreign_currencies_flagged():
    r = respond("שילמתי 300 דולר ו-200 יורו", build_ctx({}))
    assert "paid_foreign_currency" in r.tags


def test_audit_has_no_customer_pii(svc):
    svc.sync()
    svc.plan()
    svc.inbound("sms", "050-1234567", "שילמתי 300 דולר, דנה כהן, dana@example.com 0501234567")
    rows = svc.db.q("SELECT detail FROM audit WHERE detail IS NOT NULL")
    assert rows and not [r["detail"] for r in rows if PII.search(r["detail"])]
