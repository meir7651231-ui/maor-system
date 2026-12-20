"""גבי בדיקות (12.12, סט #30): errors_has / errors_not במריץ זרימות ה-CSV בודקים באמת את טקסט השגיאה.

סט #30 בודק הודעות ייבוא (786–788: קובץ בלי שורת שמות לא מציג את נתוני הלקוחה). בדיקה שלא נכשלת כשצריך
הייתה מעבירה את הסט «ירוק» בלי לבדוק כלום, ולכן כאן היא נבדקת בשני הכיוונים על שגיאת ייבוא אמיתית (סכום לא מספרי).
"""
from __future__ import annotations

from evals.csv_flows import _CHECKED, run_flow

BAD = ["9001,דנה כהן,050-1234567,,abc,2026-10-01"]   # סכום לא מספרי ⇒ שגיאת שורה עם טקסט


def _fails(expect: dict) -> list[str]:
    fails, _notes = run_flow({"id": "t", "steps": [{"csv": BAD, "expect": {"imported": 0, **expect}}]})
    return fails


def test_keys_are_registered():
    assert {"errors_has", "errors_not"} <= _CHECKED   # אחרת המריץ מסמן «ציפייה שלא נבדקת»


def test_errors_has_fails_when_text_missing():
    assert _fails({"errors_has": ["@@לא-קיים@@"]})
    assert _fails({"errors_has": [""]}) == []          # תת-מחרוזת ריקה תמיד קיימת — שגיאה יש


def test_errors_not_fails_when_text_present():
    assert _fails({"errors_not": ["@@לא-קיים@@"]}) == []
    assert _fails({"errors_not": [""]})                # יש טקסט שגיאה ⇒ «» מופיע ⇒ נכשל


# ── סט #31: {unsub:שם} במריץ — אותו טוקן בכל הצעדים (GET ואחריו POST על אותו דף) ──
def test_unsub_placeholder_is_stable_per_customer(svc):
    from evals.csv_flows import _path
    svc.import_csv(("מספר חשבונית,שם לקוח,טלפון,מייל,סכום,תאריך לתשלום\n"
                    "9001,דנה כהן,050-1234567,,1200,2026-10-01\n").encode())
    a, b = _path(svc, "/u/{unsub:דנה כהן}"), _path(svc, "/u/{unsub:דנה כהן}/done")
    assert a.startswith("/u/") and "{" not in a and b == a + "/done"
    assert svc.has_unsub_token(a[3:])
    assert _path(svc, "/u/{unsub:אין כזה}") == "/u/no-such-customer"


# ── סט #31: email_in עובר במסלול האמיתי (webhook ⇒ strip_reply). respond() ישירות לא חותך ציטוט — לכן שם
#    «ok thanks» מעל «Reply STOP» מצוטט נראה כמו הסרה. כיול: כותרת Gmail אנגלית תקנית ⇒ לא הסרה. ──
_EN = "Studio: a reminder about invoice 1001. Pay here: https://pay.example/x Reply STOP to opt out."
_ROW = ["9001,דנה כהן,050-1234567,dana@example.com,1200,2026-10-01"]


def test_email_in_goes_through_quote_stripping():
    q = f"ok thanks\n\nOn Tue, Dec 10, 2026 at 9:00 AM Studio <b@studio.example> wrote:\n\n{_EN}"
    fails, _ = run_flow({"id": "t", "steps": [{"csv": _ROW, "expect": {"imported": 1}},
                                              {"email_in": {"from": "dana@example.com", "text": q},
                                               "expect": {"intent_not": ["opt_out"],
                                                          "opted_out": {"דנה כהן": False}}}]})
    assert fails == []


def test_email_in_customer_stop_still_removes():
    fails, _ = run_flow({"id": "t", "steps": [{"csv": _ROW, "expect": {"imported": 1}},
                                              {"email_in": {"from": "dana@example.com", "text": "STOP"},
                                               "expect": {"intent": "opt_out", "opted_out": {"דנה כהן": True}}}]})
    assert fails == []


# גבי בדיקות 15.12 (סט #33): contact_stopped = הוסרה או מושהית; נבדק בשני הכיוונים, כדי שלא יעבור «ירוק» בלי לבדוק
_ROW33 = ["4417,רונית לוי,052-3456789,ronit@example.org,850,2026-10-20"]


def _flow(text: str, expect: dict) -> list[str]:
    fails, _notes = run_flow({"id": "t", "steps": [
        {"csv": _ROW33, "expect": {"imported": 1}},
        {"inbound": {"channel": "sms", "from": "052-3456789", "text": text}, "expect": expect}]})
    return fails


def test_contact_stopped_keys_registered():
    assert {"contact_stopped", "contact_not_stopped"} <= _CHECKED


def test_contact_stopped_true_on_opt_out_and_on_promise_pause():
    assert _flow("STOP", {"contact_stopped": ["4417"]}) == []            # הסרה (paused_reason ריק)
    assert _flow("אשלם ביום ראשון", {"contact_stopped": ["4417"]}) == []   # השהיית הבטחה
    assert _flow("STOP", {"contact_not_stopped": ["4417"]})


def test_contact_stopped_false_when_nothing_changed():
    assert _flow("מה שלומכם", {"contact_stopped": ["4417"]})
    assert _flow("מה שלומכם", {"contact_not_stopped": ["4417"]}) == []


# גבי בדיקות 16.12 (סט #33b): צעד sent_out — הודעה יוצאת אמיתית בטבלה, כך שהגנת-ההד (`_drop_own_echo`) נבדקת
_EN33B = ("Avi Plumbing: Hi Ronit, friendly reminder - invoice 4417 for 850 ILS is still open. "
          "Pay online: https://pay.example/r7 Reply STOP to opt out.")


def _echo_flow(with_sent: bool) -> list[str]:
    steps = [{"csv": _ROW33, "expect": {"imported": 1}}]
    if with_sent:
        steps.append({"sent_out": {"customer": "רונית לוי", "body": _EN33B}, "expect": {"ok": True}})
    steps.append({"email_in": {"from": "ronit@example.org", "text": "ok thanks\n\n" + _EN33B},
                  "expect": {"opted_out": {"רונית לוי": False}}})
    fails, _notes = run_flow({"id": "t", "steps": steps})
    return fails


def test_sent_out_feeds_echo_guard():
    assert _echo_flow(with_sent=True) == []   # ההד מזוהה ⇒ «ok thanks» לא מסיר


def test_sent_out_unknown_customer_is_not_ok():
    bad = {"sent_out": {"customer": "אין כזו", "body": "x"}, "expect": {"ok": True}}
    fails, _ = run_flow({"id": "t", "steps": [{"csv": _ROW33, "expect": {"imported": 1}}, bad]})
    assert fails


# גבי בדיקות 20.12 (סט #34): tags_has / tags_not בודקים את out["tags"] — בשני הכיוונים
def test_tags_keys_registered():
    assert {"tags_has", "tags_not"} <= _CHECKED


def test_tags_has_and_not_both_directions():
    amb = "שילמתי היום היתרה 300"   # מנהל 926/934: balance_ambiguous
    assert _flow(amb, {"tags_has": ["balance_ambiguous"]}) == []
    assert _flow(amb, {"tags_not": ["balance_ambiguous"]})
    assert _flow("מה שלומכם", {"tags_has": ["balance_ambiguous"]})
    assert _flow("מה שלומכם", {"tags_not": ["balance_ambiguous"]}) == []
