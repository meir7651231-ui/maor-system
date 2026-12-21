"""מבקר 728 (UUUUUUUUUUUUUUUUUU 🟠): קרוב/ה מזדהה ומעביר/ה הבטחה בשם החייבת ⇒ נרשם «דנה כהן התחייב/ה לשלם».
מנהל 642 קבע ש«הבטחה מפי צד שלישי לא נרשמת כהבטחת החייבת» (בטלפון של קרוב/ה). אבל כשהכותב/ת מזדהה כקרוב/ה:
«אני הבת של דנה, היא תשלם ביום שישי», «אני הבן של דנה, היא תשלם מחר», «I'm Dana's son, she asked me to tell you she'll
pay Friday», «I'm her husband, she'll pay tomorrow», «her daughter here - she will pay Friday» ⇒ PROMISE רגיל:
בעל העסק מקבל «דנה כהן התחייב/ה לשלם עד…» — בלי לדעת שזה צד שלישי (וגם מקבל אישור הבטחה מאדם שאינו החייבת).
בנוסף 🟡 (לא בבדיקה): «this is Dana's husband» / «אני רואה החשבון של דנה» / «I'm writing on behalf of Dana» ⇒ UNKNOWN.
בקרות: «אשלם מחר» ⇒ PROMISE 9.11; «זה הטלפון של אשתי» ⇒ wrong_person (642).
"""
import pytest

from app.conversation import detect, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUU: הבטחה מפי קרוב/ה נרשמת כהבטחת החייבת")
@pytest.mark.parametrize("text", ["אני הבת של דנה, היא תשלם ביום שישי", "אני הבן של דנה, היא תשלם מחר",
                                  "I'm Dana's son, she asked me to tell you she'll pay Friday",
                                  "I'm her husband, she'll pay tomorrow", "her daughter here - she will pay Friday"])
def test_kin_relayed_promise_not_debtors(text):
    d = _d(text)
    assert "התחייב/ה לשלם" not in (d.owner_summary or "").split("ההודעה:")[0], d.owner_summary


def test_control_own_promise():
    d = _d("אשלם מחר")
    assert d.intent.name == "PROMISE" and str(d.promise_date) == "2026-11-09"


def test_control_kin_phone_wrong_person():
    assert "wrong_person" in [i.value for i in detect("זה הטלפון של אשתי")]


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUU")
def test_end_to_end_kin_relayed(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אני הבת של דנה, היא תשלם ביום שישי")
    assert out.get("intent") != "promise", out


def test_control_end_to_end_own_promise(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם מחר")
    assert out.get("intent") == "promise"
