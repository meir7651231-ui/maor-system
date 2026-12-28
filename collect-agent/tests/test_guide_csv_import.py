"""H5 (מחקר → חיבורים): מדריך ה-CSV (`team/guide-csv-import.md`) נשאר נאמן לקוד. קובץ הדוגמה במדריך נקלט בדיוק כפי
שהמדריך מבטיח, כל שם עמודה שהמדריך מציג מזוהה ע״י `csv_import`, והגבולות (גודל/שורות/ימי אשראי) זהים לקבועים."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from app import csv_import
from app.greeninvoice import DEFAULT_TERMS_DAYS

GUIDE = (Path(__file__).resolve().parents[1] / "team" / "guide-csv-import.md").read_text(encoding="utf-8")
TODAY = date(2026, 11, 20)


def _sample() -> str:
    return re.search(r"```csv\n(.*?)```", GUIDE, re.S).group(1)


def test_sample_imports_as_promised(svc):
    r = svc.import_csv(_sample().encode("utf-8"))
    assert r["errors"] == [] and r["imported"] == 3, r
    assert r["contacts"] == {"invoices": 3, "sms": 1, "email_only": 2, "none": 0, "sms_waiting": 0}, r["contacts"]
    due = {x["number"]: x["due"] for x in svc.db.q("SELECT number, due FROM invoices")}
    assert due["1003"].startswith("2026-12-10")                  # 10/11 + 30 יום, כמו שכתוב
    assert due["1001"].startswith("2026-12-01")
    amt = svc.db.one("SELECT amount_agorot FROM invoices WHERE number='1002'")["amount_agorot"]
    assert amt == 245050


def _guide_headers() -> set[str]:
    """כל השמות בתוך `...` בטבלאות סעיפים 2–3 של המדריך."""
    sec = GUIDE.split("## 2.", 1)[1].split("## 4.", 1)[0]
    return {h for row in sec.splitlines() if row.startswith("|") for h in re.findall(r"`([^`]+)`", row)
            if h not in ("שולם", "סגור", "מבוטל")}


def test_every_header_in_guide_is_recognized():
    known = {csv_import._hnorm(n) for names in csv_import.COLUMNS.values() for n in names}
    missing = sorted(h for h in _guide_headers() if csv_import._hnorm(h) not in known)
    assert not missing, missing
    assert len(_guide_headers()) >= 15


def test_status_words_in_guide_close():
    for w in ("שולם", "סגור", "מבוטל"):
        assert w in csv_import.CLOSED_STATUSES


def test_limits_match_code():
    assert f"{csv_import.MAX_BYTES // 1_000_000}MB" in GUIDE
    assert f"{csv_import.MAX_ROWS:,}" in GUIDE
    assert f"{DEFAULT_TERMS_DAYS} יום" in GUIDE


def test_row_without_contact_message_matches():
    res = csv_import.parse("מספר חשבונית,שם לקוח,יתרה לתשלום\n1,א,100\n", today=TODAY)
    assert res.errors and "אין טלפון ואין מייל" in res.errors[0]["error"]
    assert "«אין טלפון ואין מייל»" in GUIDE


def test_dot_thousands_rejected_as_guide_says():
    res = csv_import.parse("מספר חשבונית,שם לקוח,נייד,יתרה לתשלום\n1,א,0501234567,1.200\n", today=TODAY)
    assert res.errors and "לא חד-משמעי" in res.errors[0]["error"]
