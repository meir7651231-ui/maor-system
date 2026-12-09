"""Grok 9.12 · YYYYYYYY 🟠 — הסרה + הבטחת תשלום באותה הודעה: ההסרה גוברת תמיד (הסרה קבועה, בלי promise_date, בלי
תזכורת), וההבטחה נשמרת **כהערה לבעל העסק עם המועד**. לפני: «כתב/ה שמתכוון/ת לשלם» בלי מועד ⇒ בעל העסק לא ידע מתי
לצפות לתשלום."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, State, Stop, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x")

CASES = [("אשלם מחר, הסר", "8.12"), ("הסר, אשלם מחר", "8.12"), ("תסירו אותי אבל אשלם ביום שני", "14.12"),
         ("אשלם עד ה-15 ותפסיקו לשלוח לי הודעות", "15.12"), ("STOP, I will pay friday", "11.12"),
         ("I will pay on the 20th and stop texting me", "20.12")]


@pytest.mark.parametrize(("text", "when"), CASES)
def test_optout_wins_promise_kept_as_note(text, when):
    d = respond(text, CTX)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT and d.next_state is State.OPTED_OUT
    assert d.promise_date is None                       # בלי תזכורת / מעקב הבטחה
    assert "לשלם" in d.owner_summary and when in d.owner_summary and "לא נקבעה תזכורת" in d.owner_summary
    assert "pay.example" not in (d.reply or "")


def test_promise_without_date_still_noted():
    d = respond("הסר, אשלם", CTX)
    assert d.stop is Stop.PERMANENT and "מתכוון/ת לשלם" in d.owner_summary and "הערה" not in d.owner_summary


def test_optout_with_paid_claim_no_pay_note():
    assert "מתכוון/ת לשלם" not in respond("הסר אותי, שילמתי אתמול", CTX).owner_summary
