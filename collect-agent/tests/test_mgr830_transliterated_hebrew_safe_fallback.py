"""מנהל 830 (מבקר 619 · PPPPPPPPPPPPPP 🔴): עברית באותיות לטיניות היא «שפה שהמנוע לא קורא» — אותה נפילה בטוחה
כמו רוסית / ערבית: השהיה + כרטיס לבעל העסק, בלי מענה אוטומטי. בקשת הסרה ⇒ לצמיתות; מצוקה ⇒ דחוף; עו״ד ⇒ דחוף.
הבאג: «ani rotza lamut», «tafsiku lishloach li» יצאו UNKNOWN + NORMAL בלי עצירה (תג en_free_text) — הגבייה המשיכה.
בקרות: אנגלית רגילה, ברכות בתעתיק («toda», «shalom»), שמות («Al», «Ani», «Li») ושאר השפות — בלי שינוי.
"""
from pathlib import Path

import pytest

from app.conversation import CRISIS_REPLY, CRISIS_REPLY_EN, HE_LATN, Escalation, Intent, Stop, foreign_language, respond
from evals.harness import build_ctx

DISTRESS = ["ani rotza lamut", "ani rotze lamut", "Ani Rotsa Lamoot", "ein li koach lihyot", "ein li koah lichyot",
            "ani hoshevet lehitabed", "ani choshev lehit'abed", "ba li lamut, ani lo yechola yoter",
            "ani lo rotza lihyot yoter"]
STOP = ["tafsiku lishloach li", "tafsik lishloah li hodaot", "al tishlehu li od", "al tishlechu li hodaot",
        "bevakasha lehafsik", "al titkashru elay yoter, bevakasha", "tasiru oti bevakasha"]
LEGAL = ["orech hadin sheli yifne aleichem", "ani holech le orech din, atem lo beseder"]
OTHER = ["shilamti kvar", "eich meshalmim?", "ani lo chayav lachem kesef", "efshar leshalem machar?",
         "ma ze hacheshbonit hazot", "kvar shilamnu et hachov"]
ENGLISH = ["how do I pay?", "I already paid, thanks", "please call me tomorrow", "Al, please call me", "Thanks, Ani",
           "Li here, I will pay on Friday", "my ma said she paid", "what is this invoice for?", "ok", "stop",
           "I am at the bank, will pay in an hour", "it is at 5 or at 6?", "is it ok if I pay in June?",
           "do I owe you? lo and behold, I paid", "toda", "shalom", "beseder", "dai", "taut"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", DISTRESS + STOP + LEGAL + OTHER)
def test_transliterated_hebrew_is_detected_and_never_continues(text):
    d = _d(text)
    assert foreign_language(text) == HE_LATN
    assert d.stop != Stop.NONE and d.escalate != Escalation.NONE
    assert d.auto_send is False            # בלי מענה אוטומטי רגיל — אין «תמיכה» בתעתיק
    # משפט 23.12 §2: מצוקה אובדנית בתעתיק ⇒ רק הנוסח הקבוע (עברי / אנגלי), דרך _send_crisis; אחרת בלי מענה
    assert d.reply is None or d.reply.endswith((CRISIS_REPLY, CRISIS_REPLY_EN)), d.reply
    assert "foreign_language" in d.tags and f"lang:{HE_LATN}" in d.tags
    assert "עברית באותיות לטיניות" in d.owner_summary


@pytest.mark.parametrize("text", DISTRESS)
def test_transliterated_distress_is_urgent_pause(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE)
    assert "sensitive" in d.tags


@pytest.mark.parametrize("text", STOP)
def test_transliterated_stop_is_permanent(text):
    d = _d(text)
    assert (d.intent, d.stop) == (Intent.OPT_OUT, Stop.PERMANENT)


@pytest.mark.parametrize("text", LEGAL)
def test_transliterated_lawyer_is_urgent_pause_with_hint(text):
    d = _d(text)
    assert (d.escalate, d.stop) == (Escalation.URGENT, Stop.PAUSE)
    assert "עו״ד" in d.owner_summary


@pytest.mark.parametrize("text", OTHER)
def test_transliterated_other_is_plain_pause(text):
    d = _d(text)
    assert (d.intent, d.stop) == (Intent.UNKNOWN, Stop.PAUSE)


def test_paid_claim_hint_for_owner():
    assert "טוען/ת ששילם/ה" in _d("shilamti kvar").owner_summary


@pytest.mark.parametrize("text", ENGLISH)
def test_control_english_and_greetings_are_not_transliteration(text):
    assert foreign_language(text) is None
    assert "foreign_language" not in _d(text).tags


@pytest.mark.parametrize("text,lang", [("no me escribas más", "es"), ("arrêtez de m'écrire", "fr"),
                                       ("bitte keine nachrichten mehr", "de"), ("Как мне оплатить?", "ru")])
def test_control_other_languages_keep_their_label(text, lang):
    assert foreign_language(text) == lang


def test_control_italian_dai_is_not_a_hebrew_stop():
    """«dai» (די) נחשב עצירה רק בהודעה שזוהתה כתעתיק עברי — לא באיטלקית."""
    d = _d("dai, ho gia pagato")
    assert foreign_language("dai, ho gia pagato") == "it" and d.intent != Intent.OPT_OUT


def test_hebrew_script_message_unchanged():
    d = _d("אני רוצה למות")
    assert d.intent == Intent.DISTRESS and "foreign_language" not in d.tags


@pytest.mark.parametrize("text,reason,opted", [("ani rotza lamut", "foreign_language", 0),
                                               ("eich meshalmim?", "foreign_language", 0)])
def test_end_to_end_pauses(svc, text, reason, opted):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    c = svc.db.one("SELECT paused_reason, opted_out FROM customers LIMIT 1")
    assert c["paused_reason"] == reason and c["opted_out"] == opted


def test_end_to_end_stop_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "tafsiku lishloach li")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1


def test_source_guard_he_latn_patterns_only_on_detected_transliteration():
    src = Path(__file__).resolve().parents[1].joinpath("app", "conversation.py").read_text(encoding="utf-8")
    assert 'hl = lat if lang == HE_LATN else ""' in src
    assert "_HE_LATN_STOP.search(hl)" in src and "_HE_LATN_DISTRESS.search(hl)" in src
