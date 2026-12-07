"""מבקר סבב 436 · בסיס `650dc96b`.

✓ אימות: RRRRRRR ✓ (backend, `e1b51327` — «האחרון» לפי id + julianday) · TTTTTTT ✓ (גבי מנוע, `b49870ab` + טבלת
בקרות) · UUUUUUU ✓ (`leave-behind.mjs` דרך `launchChromium`; web `npm test` 214/214). אין ממצאים פתוחים.
✓ תקיפת e1b51327: «שלח שוב» (מנהל 664) עדיין משווה `created_at` כמחרוזת — בלילה של המעבר הודעה שיוצרת טיוטה חוסמת
(id חדש יותר); רק «תודה» (בלי טיוטה) לא חוסמת ⇒ קישור התשלום יוצא אחרי «תודה». נזק זניח — לא נפתח ממצא.
✓ תקיפת b49870ab: «זו טעות שלכם» / «טעות של המשרד» / «לא נכון לחייב אותי פעמיים» ⇒ מחלוקת; «טעות שלי, אשלם מחר»
⇒ הבטחה (בקרה).
✓ דומיין · ריבוי עסקים: שלב 1 = עסק יחיד (`app/db.py`); הנכס היחיד עם `business_id` = `business_secrets`. צופן של
עסק 1 שהועתק לעסק 2, או לשדה אחר באותו עסק ⇒ `SecretError` (ההקשר `biz:{id}:{field}` חותם ב-AES-GCM). נקי.
"""
from __future__ import annotations

import pytest

from app.business_secrets import BusinessSecrets
from app.conversation import detect
from app.db import DB
from app.secretbox import SecretBox, SecretError, generate_key


@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו, זו טעות שלכם",
                                  "אני לא חייבת אותה עכשיו, טעות של המשרד",
                                  "אני לא חייבת אותה עכשיו, זה לא נכון לחייב אותי פעמיים"])
def test_your_mistake_is_dispute_control(text):
    assert "dispute" in [i.value for i in detect(text)]


def test_my_mistake_is_promise_control():
    got = [i.value for i in detect("אני לא חייבת אותה עכשיו, טעות שלי, אשלם מחר")]
    assert "promise" in got and "dispute" not in got


@pytest.mark.parametrize("biz,field", [(2, "sms_token"), (1, "smtp_password")])
def test_secret_ciphertext_bound_to_business_and_field_control(biz, field):
    db = DB(":memory:")
    bs = BusinessSecrets(db, SecretBox.from_spec(f"k1:{generate_key()}"))
    bs.put(1, "sms_token", "tok-ONE", at="2026-12-07")
    ct = db.one("SELECT ciphertext FROM business_secrets WHERE business_id=1")["ciphertext"]
    db.x("INSERT INTO business_secrets VALUES(?,?,?,?)", (biz, field, ct, "2026-12-07"))
    with pytest.raises(SecretError):
        bs.get(biz, field)
