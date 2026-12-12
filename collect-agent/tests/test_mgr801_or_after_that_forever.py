"""מנהל 801 (מבקר 536 · HHHHHHHHHHH 🔴, תוקף 800): «or / nor / not (any time) after that» = תמידיות בלי קשר להמשך המשפט.

הבאג: 800 בדק היתר («ok», «fine», «you can …») בכל שארית המשפט, גם כש-«after that» מחובר ב-«or» (= גם אחר כך לא) ⇒
«Do not contact me today or anytime after that, okay» איבד את ההסרה (opted_out=0).
התיקון: ההיתר נבדק רק כש-«after that» בא אחרי פסיק / «and» (פותח פסוקית היתר), לא אחרי «or / nor / not».
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["Do not contact me today or anytime after that, okay",
                                  "Do not contact me today nor after that, ok",
                                  "Do not text me this week, not after that either, fine",
                                  "Do not text me today or any time after that, you can email me",
                                  "Do not text me tonight or after that, feel free to call my accountant"])
def test_or_nor_not_after_that_is_forever(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["Do not text me this week, after that you can",
                                  "Do not text me this week and after that you can",
                                  "Do not text me today, after that it's fine",
                                  "Do not text me tonight, any time after that works"])
def test_window_then_permission_stays_window(text):
    assert Intent.OPT_OUT not in detect(text)
