"""מבקר סבב 449 · IIIIIIII ✓ (גבי עיצוב d4b2d527, נמצא ותוקן באותו סבב) — שער ה-web היה אדום ב-origin (233/235):
03d3a268 (גבי חיבורים) הסיר את שמות ספקי ה-SMS מגוף `check_sms_outage`,
ו-`web/tests/ui-notices.check.ts` → `serverBody()`
חיפש את הנוסח הישן ודרש 019 בגוף. התיקון: הבדיקה מאמתת שהשרת **לא** נוקב בשמות, והנוסח הישן נבדק כמחרוזת LEGACY.
בקרות (נשמרות): הבדיקה כבר לא דורשת שמות ספקים מהשרת, ושהשרת לא נוקב בהם.
בעלים: גבייה עיצוב · `web/tests/ui-notices.check.ts`.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_web_check_no_longer_requires_provider_names_from_server():
    ts = (ROOT / "web/tests/ui-notices.check.ts").read_text(encoding="utf-8")
    assert "function serverBody" not in ts
    assert "השרת חזר לנקוב בשמות ספקים" in ts


def test_control_server_body_has_no_provider_names():
    svc = (ROOT / "app/service.py").read_text(encoding="utf-8")
    i = svc.index("def check_sms_outage")
    assert not re.search(r"019|InforU", svc[i:svc.index("\n    def ", i + 10)])
