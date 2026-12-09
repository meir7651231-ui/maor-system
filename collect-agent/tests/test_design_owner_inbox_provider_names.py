"""גבי עיצוב 9.12 (Grok, דיווח גבי חיבורים): שמות ספקי ה-SMS לא נשארים בקוד הממשק.

לפני: כרטיס sms_outage שנשמר במאגר לפני 03d3a268 («שני ספקי ה-SMS (019 והגיבוי InforU) נכשלים … כשהספקים יחזרו»)
נוקה בכל לקוח בנפרד — טבלת שמות ב-web/src/lib/smsOutage.ts ועותק מוזרק ב-app/ui.html. אחרי: /owner/inbox מחזיר
גוף נקי (owner_safe_card: הנוסח הישן ⇒ הנוסח של היום + owner_safe), ושני הממשקים מציגים אותו כמו שהוא."""

import re

from fastapi.testclient import TestClient

from app.channels import owner_safe_card
from app.main import create_app
from tests.conftest import OWNER_TOKEN

NAMES = re.compile(r"(?i)\b019\b|inforu")
H = {"Authorization": f"Bearer {OWNER_TOKEN}"}
LEGACY = ("ה-SMS לא יוצאים: שני ספקי ה-SMS (019 והגיבוי InforU) נכשלים מאז 05.12 18:40 (7 ניסיונות). התזכורות "
          "שאישרתם לא נשלחות ב-SMS וממתינות — הן ייצאו לבד כשהספקים יחזרו. מיילים ממשיכים לצאת כרגיל. אם זה נמשך — "
          "בדקו את חשבון ה-SMS (יתרה/הרשאה) או פנו לספק.")


def _card(svc, body, intent="sms_outage", direction="system"):
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,created_at) "
             "VALUES(NULL,?,'owner',?,?,1,?,'2026-12-05T18:40:00+02:00')",
             (direction, body, intent, f"t:{intent}:{body[:9]}"))


def test_legacy_outage_card_reads_like_today(svc):
    _card(svc, LEGACY)
    [row] = TestClient(create_app(svc, owner_token=OWNER_TOKEN)).get("/owner/inbox", headers=H).json()
    assert not NAMES.search(row["body"])
    assert row["body"].startswith("ה-SMS לא יוצאים: ספק ה-SMS וגם ערוץ הגיבוי נכשלים מאז 05.12 18:40 (7 ניסיונות).")
    assert "ייצאו לבד כשהשירות יחזור." in row["body"]
    assert "  " not in row["body"] and "()" not in row["body"]
    # המאגר עצמו לא שוכתב (תיעוד) — רק התצוגה
    assert "InforU" in svc.db.one("SELECT body FROM messages")["body"]


def test_any_system_card_loses_names_but_phone_digits_stay(svc):
    _card(svc, "התשובה לא נשלחה: 019: HTTP 503. הטלפון של הלקוח 050-0190123.", intent="send_error")
    [row] = TestClient(create_app(svc, owner_token=OWNER_TOKEN)).get("/owner/inbox", headers=H).json()
    assert not NAMES.search(row["body"]) and "ספק ה-SMS: HTTP 503" in row["body"] and "050-0190123" in row["body"]


def test_today_wording_unchanged_and_customer_text_untouched(svc):
    today = ("ה-SMS לא יוצאים: ספק ה-SMS וגם ערוץ הגיבוי נכשלים מאז 05.12 18:40 (7 ניסיונות). התזכורות שאישרתם "
             "לא נשלחות ב-SMS וממתינות — הן ייצאו לבד כשהשירות יחזור.")
    assert owner_safe_card(today) == today
    _card(svc, "אני משלם דרך 019 מחר", intent="unknown_sender", direction="in")   # טקסט שלקוח כתב — לא משוכתב
    [row] = TestClient(create_app(svc, owner_token=OWNER_TOKEN)).get("/owner/inbox", headers=H).json()
    assert row["body"] == "אני משלם דרך 019 מחר"


def test_ui_and_web_hold_no_name_table():
    """הגנת-מקור: הניקוי בשרת בלבד — אין טבלת שמות ב-/ui או ב-web/src/lib/smsOutage.ts."""
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    ui = (root / "app/ui.html").read_text(encoding="utf-8")
    assert not NAMES.search(ui) and "smsRewrites" not in ui
    assert not NAMES.search((root / "web/src/lib/smsOutage.ts").read_text(encoding="utf-8"))
    assert not NAMES.search((root / "web/src/components/MessagePreview.tsx").read_text(encoding="utf-8"))
