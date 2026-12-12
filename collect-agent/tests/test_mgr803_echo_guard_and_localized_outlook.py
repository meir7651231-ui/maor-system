"""מנהל 803 (מבקר 538 · JJJJJJJJJJJ 🔴): Outlook מתורגם + כותרות Gmail נוספות ⇒ חיתוך; וההגנה הכללית —
משפט בגוף המייל שזהה למשפט ש**אנחנו שלחנו** ללקוח אינו דברי הלקוח ⇒ לא מסווג, גם כשכותרת הציטוט לא מוכרת בכלל.

הבאג: רשימת כותרות ציטוט לעולם לא שלמה; ציטוט בלי «>» עם כותרת שלא ברשימה ⇒ שורת ההסרה מהתזכורת שלנו סווגה
ככוונת הלקוח ⇒ «ok thanks» ⇒ הסרה לצמיתות בשקט.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from app.channels import drop_echoed, strip_reply
from app.conversation import Intent, detect

BODY = ("Hi Dana, this is a reminder about invoice 1001. If you already paid, reply PAID. "
        "To stop reminders reply STOP.")

CUT = ["Da: Studio <x@studio.example>",
       "De: Studio <x@studio.example>",
       "Від: Studio <x@studio.example>",
       "-----Ursprüngliche Nachricht-----",
       "-----Messaggio originale-----",
       "----- Пересылаемое сообщение -----",
       "9 лист. 2026 р. о 10:00 Studio <x@studio.example> написав:",
       "Studio <x@studio.example> 於 2026年11月9日 週一 上午10:00寫道：",
       "Dňa 9. 11. 2026 o 10:00 Studio <x@studio.example> napísal:"]

KEEP = ["De: nada, gracias",                       # שורת לקוח בלי כתובת מייל
        "Da: lunedì pago tutto",
        "Mi contador пише:",                         # בלי ספרה/מייל
        "Исходное сообщение я не получил"]           # בלי מפריד «----»


@pytest.mark.parametrize("hdr", CUT)
def test_localized_header_cut(hdr):
    got = strip_reply("ok thanks\n\n" + hdr + "\n" + BODY)
    assert got == "ok thanks"
    assert Intent.OPT_OUT not in detect(got)


@pytest.mark.parametrize("line", KEEP)
def test_customer_line_kept(line):
    assert line in strip_reply("ok thanks\n" + line + "\nSTOP")
    assert Intent.OPT_OUT in detect(strip_reply("ok thanks\n" + line + "\nSTOP"))


# ═══ drop_echoed — יחידה ═══
def test_echo_dropped_with_unknown_header():
    body = "ok thanks\n\nStudio-nak üzenete (ismeretlen fejléc)\n" + BODY
    got = drop_echoed(body, [BODY])
    assert "reply STOP" not in got and "ok thanks" in got
    assert Intent.OPT_OUT not in detect(got)


def test_echo_dropped_when_rewrapped_and_gt_quoted():
    wrapped = ("> Hi Dana, this is a reminder about invoice 1001. If you already\n> paid, reply PAID. "
               "To stop\n> reminders reply STOP.")
    got = drop_echoed("ok thanks\n\n" + wrapped, [BODY])
    assert got == "ok thanks"


def test_echo_ignores_case_spacing_and_bidi():
    got = drop_echoed("ok\n\n" + chr(0x200F) + "TO  STOP reminders   reply stop.", [BODY])
    assert got == "ok"


@pytest.mark.parametrize("own", ["STOP", "stop", "הסר", "Please stop.", "reply STOP", "I paid."])
def test_short_customer_words_never_swallowed(own):
    body = own + "\n\nunknown header\n" + BODY
    got = drop_echoed(body, [BODY, "STOP", "Please stop.", "I paid.", "reply STOP"])
    assert got.split("\n")[0] == own


def test_customer_stop_inside_same_paragraph_kept():
    got = drop_echoed("To stop reminders reply STOP. So: stop, remove me from your list", [BODY])
    assert got == "So: stop, remove me from your list"
    assert Intent.OPT_OUT in detect(got)


def test_no_match_returns_body_byte_identical():
    body = "שלום,\r\n\r\nאשלם ביום ראשון.  תודה\n"
    assert drop_echoed(body, [BODY]) is body
    assert drop_echoed(body, []) is body


# ═══ מקצה לקצה ═══
def _send_first(svc, clock):
    svc.sync()
    clock.now += timedelta(days=3)
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()
    return [m for m in svc.sender.sent if m["to"] == "c1@example.com"][0]


def _row(svc):
    return svc.db.one("SELECT opted_out FROM customers WHERE external_id='cl1'")


def test_e2e_unknown_header_quote_of_real_reminder_not_opt_out(svc, clock):
    sent = _send_first(svc, clock)
    ours = svc.db.one("SELECT body FROM messages WHERE direction='out' AND channel='email' AND customer_id="
                      "(SELECT id FROM customers WHERE external_id='cl1') ORDER BY id DESC")["body"]
    assert ours and sent
    quoted = "תודה, קיבלתי\n\nStudio üzenete, ismeretlen fejléc\n" + ours
    svc.email_webhook("c1@example.com", quoted, "mid-803-a", subject="Re: reminder")
    assert _row(svc)["opted_out"] == 0


def test_e2e_real_stop_above_quote_still_opts_out(svc, clock):
    _send_first(svc, clock)
    ours = svc.db.one("SELECT body FROM messages WHERE direction='out' AND channel='email' AND customer_id="
                      "(SELECT id FROM customers WHERE external_id='cl1') ORDER BY id DESC")["body"]
    svc.email_webhook("c1@example.com", "הסר\n\nismeretlen fejléc\n" + ours, "mid-803-b", subject="Re: reminder")
    assert _row(svc)["opted_out"] == 1


def test_e2e_quote_only_gives_owner_card_not_silence(svc, clock):
    _send_first(svc, clock)
    ours = svc.db.one("SELECT body FROM messages WHERE direction='out' AND channel='email' AND customer_id="
                      "(SELECT id FROM customers WHERE external_id='cl1') ORDER BY id DESC")["body"]
    before = svc.db.one("SELECT COUNT(*) n FROM messages WHERE needs_owner=1")["n"]
    out = svc.email_webhook("c1@example.com", ours, "mid-803-c", subject="")
    assert _row(svc)["opted_out"] == 0
    after = svc.db.one("SELECT COUNT(*) n FROM messages WHERE needs_owner=1")["n"]
    # שאריות קצרות (פנייה / קישור) ⇒ «לא ברור» או «מייל בלי טקסט» — בשני המקרים כרטיס לבעל העסק, לא שקט
    assert out["ok"] and after > before


def test_e2e_unknown_sender_body_untouched(svc, clock):
    _send_first(svc, clock)
    assert svc._drop_own_echo("stranger@nowhere.example", BODY) == BODY
