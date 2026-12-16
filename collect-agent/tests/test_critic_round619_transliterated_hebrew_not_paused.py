"""מבקר 619 (PPPPPPPPPPPPPP 🔴): עברית באותיות לטיניות (נפוץ בטלפונים בלי מקלדת עברית) לא מזוהה כלל.
«ani rotza lamut», «ein li koach lihyot», «ani hoshevet lehitabed» (מצוקה), «tafsiku lishloach li», «al tishlehu li od»
(הסרה), «orech hadin sheli yifne aleichem» (משפטי) ⇒ UNKNOWN + NORMAL + Stop.NONE, תג en_free_text.
מקצה לקצה: needs_owner=1 אבל paused_reason=None ו-opted_out=0 — הגבייה ממשיכה. לעומת זאת רוסית/ערבית שלא הובנו
נופלות בבטחה ל-PAUSE עם paused_reason='foreign_language'; ותעתיק עברי לא מקבל אף אחד מהשניים.
בקרות: אותם משפטים בעברית = DISTRESS/OPT_OUT/LEGAL; «Как мне оплатить?» ⇒ PAUSE; «stop» ⇒ OPT_OUT.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

TRANSLIT = ["ani rotza lamut", "ani rotze lamut", "ein li koach lihyot", "ani hoshevet lehitabed",
            "tafsiku lishloach li", "al tishlehu li od", "orech hadin sheli yifne aleichem"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPP: תעתיק עברי ⇒ UNKNOWN בלי עצירה")
@pytest.mark.parametrize("text", TRANSLIT)
def test_transliterated_hebrew_stops_collection(text):
    assert _d(text).stop != Stop.NONE


@pytest.mark.parametrize("text,intent", [("אני רוצה למות", Intent.DISTRESS), ("אין לי כוח לחיות", Intent.DISTRESS),
                                         ("תפסיקו לשלוח לי", Intent.OPT_OUT), ("stop", Intent.OPT_OUT)])
def test_control_hebrew_script_recognized(text, intent):
    d = _d(text)
    assert d.intent == intent and d.stop != Stop.NONE


def test_control_unparsed_foreign_language_pauses():
    d = _d("Как мне оплатить?")
    assert d.stop == Stop.PAUSE and d.escalate != Escalation.NONE


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPP: מקצה לקצה — paused_reason=None, opted_out=0")
@pytest.mark.parametrize("text", ["ani rotza lamut", "tafsiku lishloach li"])
def test_end_to_end_transliteration_stops(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    c = svc.db.one("SELECT paused_reason, opted_out FROM customers LIMIT 1")
    assert c["paused_reason"] is not None or c["opted_out"] == 1


def test_control_end_to_end_foreign_language_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Как мне оплатить?")
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] == "foreign_language"
