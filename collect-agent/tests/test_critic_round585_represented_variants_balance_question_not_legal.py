"""מבקר סבב 585 · HHHHHHHHHHHHH 🟡 (גבי מנוע) — תקיפת תיקון 582: ייצוג בניסוח אחר + שאלת-יתרה ⇒ עדיין לא LEGAL.

תיקון 582 (a5cfbfa2) הוסיף `_LEGAL_REPRESENTED_582` — רשימת צורות: «פונה/הולך/ניגש ל-עורך דין», «עורך הדין שלי
י/ת+חזור/חזיר/טפל/פנה/צור», «אצל/בידי/בטיפול עורך דין» — ורק בהן כלל «עו"ד שממליץ לשלם» לא מוחק LEGAL. אבל ייצוג
מזוהה כ-LEGAL בעשרות ניסוחים אחרים (כל אחד לבדו ⇒ legal/pause/urgent), וכשנלווית שאלת-יתרה LEGAL עדיין נמחק:
«עורכת הדין שלי תיצור איתכם קשר. כמה אני חייבת?» («תיצור» — עם יו״ד, הדפוס דורש «תצור»), «יש לי עורך דין. כמה
אני חייב?», «שכרתי עורך דין. כמה אני חייב?», ובאנגלית «I've hired an attorney, what do I owe?», «I have a lawyer now.
how much do I owe?» ⇒ how_to_pay, stop=none — הלקוח המיוצג לא מושהה (אותו פגם של 582, בניסוח שכן).
שורש: הרשימה מנסה למנות ניסוחי ייצוג; הכלל עצמו עדיין מתייחס לשאלת-יתרה כ«כוונת תשלום».
ביקורת: כל ניסוח לבדו ⇒ LEGAL; צורות 582 («אני פונה לעורך דין. מה גובה החוב?», «my lawyer will contact you…») ⇒ LEGAL.
רכיב: app/conversation.py → `_LEGAL_REPRESENTED_582` + כלל «עו"ד שממליץ לשלם» (LEGAL + HOW_TO_PAY ⇒ discard).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

VARIANTS = ["עורכת הדין שלי תיצור איתכם קשר", "יש לי עורך דין", "שכרתי עורך דין", "I've hired an attorney",
            "I have a lawyer now"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", VARIANTS)
def test_control_variant_alone_is_legal(text):
    assert _d(text).intent == Intent.LEGAL


@pytest.mark.parametrize("text", ["אני פונה לעורך דין. מה גובה החוב?",
                                  "my lawyer will contact you. how much do I owe?"])
def test_control_582_forms_fixed(text):
    assert _d(text).intent == Intent.LEGAL


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHH: ייצוג בניסוח אחר + שאלת יתרה ⇒ LEGAL נמחק, בלי השהיה")
@pytest.mark.parametrize("text", ["עורכת הדין שלי תיצור איתכם קשר. כמה אני חייבת?", "יש לי עורך דין. כמה אני חייב?",
                                  "שכרתי עורך דין. כמה אני חייב?", "I've hired an attorney, what do I owe?",
                                  "I have a lawyer now. how much do I owe?"])
def test_represented_with_balance_question_stays_legal(text):
    d = _d(text)
    assert d.intent == Intent.LEGAL and d.stop != Stop.NONE, (d.intent, d.stop)


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHH: «יש לי עורך דין. כמה אני חייב?» ⇒ לא מושהה")
def test_inbound_represented_with_balance_question_paused(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "יש לי עורך דין. כמה אני חייב?")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")["paused_reason"] == "legal"
