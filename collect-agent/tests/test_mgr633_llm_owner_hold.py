"""מנהל 633 (מבקר 410 · תחום LLM שלא נבדק): הודעה מלקוח מסומן ר-6 (קטין/ה · נפטר/ה · חדלות פירעון) לא נשלחת לסיווג
LLM. לפני 633: הודעה שהכללים לא זיהו (UNKNOWN) מקטין/ה מסומן/ת נשלחה — מטושטשת חלקית בלבד (שם הלקוח/טלפון/מייל/
חשבונית; לא שמות בני משפחה, בית ספר, פרטי מצב) — לספק בחו״ל (ר-9). עכשיו: אין קריאה; ההודעה נשארת UNKNOWN ⇒ כרטיס.
בלי סימון ⇒ ביט-זהה (ה-LLM נקרא כרגיל)."""
from dataclasses import replace
from datetime import timedelta

import pytest

TEXT = "הדודה רחל מבית ספר אורט אמרה לי לכתוב לכם בקשר לזה"


class SpyLLM:
    def __init__(self):
        self.seen: list[str] = []

    def classify(self, text: str) -> str:
        self.seen.append(text)
        return "how_to_pay"


def _setup(svc):
    assert svc.inbox is not None
    svc.sync()
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    spy = SpyLLM()
    svc.inbox.llm = spy
    return spy


@pytest.mark.parametrize("hold", ["minor", "deceased", "insolvency"])
def test_held_customer_text_not_sent_to_llm(svc, fake_gi, hold):
    spy = _setup(svc)
    svc.set_hold(1, hold)
    r = svc.inbound("sms", "050-1234567", TEXT)
    assert spy.seen == []
    assert r["escalate"]
    assert not svc.db.q("SELECT id FROM messages WHERE customer_id=1 AND direction='out'")


def test_unflagged_customer_llm_still_called(svc, fake_gi):
    spy = _setup(svc)
    svc.inbound("sms", "050-1234567", TEXT)
    assert len(spy.seen) == 1
    assert "רחל" in spy.seen[0]      # (הטשטוש עצמו ללא שינוי — מחוץ להיקף)


def test_resume_restores_llm(svc, fake_gi):
    spy = _setup(svc)
    svc.set_hold(1, "minor")
    svc.resume_customer(1)
    svc.inbound("sms", "050-1234567", TEXT)
    assert len(spy.seen) == 1


def test_source_guard():
    import inspect

    from app.inbox import ConversationInbox
    src = inspect.getsource(ConversationInbox.handle_customer)
    assert "_owner_hold_of" in src and "llm=llm" in src and "llm=self.llm" not in src
