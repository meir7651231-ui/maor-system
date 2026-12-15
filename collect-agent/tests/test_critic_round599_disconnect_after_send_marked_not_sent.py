"""מבקר סבב 599 · VVVVVVVVVVVVV 🟡 «גבי חיבורים» — תקיפת 004ca509 (588) / 5eea06e2 (572): «ייתכן שנשלח» = רק Timeout.

`app/channels.py` קובע `err.maybe_sent` רק כש-"Timeout" מופיע בשגיאת הספק. אבל ניתוק **אחרי שהבקשה נכתבה** —
`httpx.RemoteProtocolError` («Server disconnected without sending a response») ו-`httpx.ReadError` (איפוס חיבור באמצע
קריאת התשובה) — עמום בדיוק כמו ReadTimeout: 019 אולי קיבל ושלח. מקצה לקצה (אומת): תשובה מאושרת «אפשר לשלם… בקישור»
⇒ הספק מתנתק ⇒ הטיוטה `rejected/system:send_error`, כרטיס «הטיוטה לא נשלחה … 🔁 שלח שוב» ⇒ אישור חוזר ⇒ קריאה שנייה
לספק (קישור התשלום פעמיים). ReadTimeout / WriteTimeout ⇒ send_unknown, בלי קריאה שנייה (התיקון עובד שם).
ביקורת: ConnectError (לא נוצר חיבור ⇒ ודאי לא נשלח) ⇒ «לא נשלחה» + «שלח שוב» הוא הנכון.
(בצד: ConnectTimeout — ודאי לא נשלח — מסומן כן «ייתכן שיצאה» בגלל המחרוזת; זהיר-מדי, לא נבדק כאן.)
רכיב: app/channels.py → `err.maybe_sent` (לפי סוג החריגה/שלב, לא לפי המחרוזת "Timeout") ; גם מסלול התזכורות
(app/service.py → dispatch) שקורא את אותו דגל.
"""
import httpx
import pytest

from tests.test_critic_round588_draft_timeout_marked_not_sent_resend import _setup, _status


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVV: ניתוק אחרי שליחה ⇒ «לא נשלחה» במקום send_unknown")
@pytest.mark.parametrize("exc", [httpx.RemoteProtocolError, httpx.ReadError])
def test_disconnect_after_send_marked_maybe_sent(svc, fake_gi, exc):
    _api, did, calls = _setup(svc, fake_gi, exc)
    assert len(calls) == 1
    assert _status(svc, did)[0] == "send_unknown", _status(svc, did)


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVV: «שלח שוב» אחרי ניתוק ⇒ קריאה שנייה לספק")
def test_disconnect_resend_does_not_call_provider_again(svc, fake_gi):
    api, did, calls = _setup(svc, fake_gi, httpx.RemoteProtocolError)
    api.post(f"/conversation/drafts/{did}/approve")
    assert len(calls) == 1, len(calls)


def test_control_connect_error_is_not_sent_and_resend_sends(svc, fake_gi):
    api, did, calls = _setup(svc, fake_gi, httpx.ConnectError)
    assert _status(svc, did) == ("rejected", "system:send_error")
    api.post(f"/conversation/drafts/{did}/approve")
    assert len(calls) == 2


def test_control_read_timeout_still_maybe_sent(svc, fake_gi):
    _api, did, _calls = _setup(svc, fake_gi, httpx.ReadTimeout)
    assert _status(svc, did)[0] == "send_unknown"
