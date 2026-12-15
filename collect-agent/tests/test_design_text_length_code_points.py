"""גבי עיצוב 15.12 (הכרעת Grok, המשך 785): חוזה האורך בין השרת לממשק = code points.

הממשק (`web/src/lib/textLength.ts` + `cpLen` ב-`app/ui.html`) סופר code points כדי להתאים לשרת. היה: הדפדפן ספר
יחידות UTF-16 ⇒ «👍👍👍» = 6 ⇒ הכפתור נפתח ⇒ השרת ספר 3 ⇒ 422. אם השרת יעבור לספור graphemes (או בתים) — הבדיקה
הזו נופלת, וצריך לשנות גם את הממשק (Intl.Segmenter)."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import restore_guard
from app.main import DsrDoneIn, create_app
from app.settings_api import SettingsIn
from tests.conftest import OWNER_TOKEN

E = "👍"
ROOT = Path(__file__).resolve().parents[1]


def test_dsr_done_note_counts_code_points():
    with pytest.raises(ValidationError):
        DsrDoneIn(note=E * 4)
    assert DsrDoneIn(note=E * 5).note == E * 5            # 5 code points (10 ב-UTF-16) — עובר
    assert DsrDoneIn(note=E * 500).note == E * 500        # תקרה 500 code points
    with pytest.raises(ValidationError):
        DsrDoneIn(note=E * 501)
    assert len("👍🏽") == 2                                 # גוון עור = 2 code points (לא grapheme אחד) — כמו cpLen


def test_restore_note_min_counts_code_points():
    assert restore_guard.NOTE_MIN == 5
    src = (ROOT / "app/restore_guard.py").read_text(encoding="utf-8")
    assert 'len((note or "").strip()) < NOTE_MIN' in src


def test_settings_names_count_code_points():
    with pytest.raises(ValidationError):
        SettingsIn(business_name=E)
    assert SettingsIn(business_name=E * 40).business_name == E * 40
    with pytest.raises(ValidationError):
        SettingsIn(business_name=E * 41)
    with pytest.raises(ValidationError):
        SettingsIn(owner_name=E)


def test_dsr_done_end_to_end_five_emoji(svc):
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    h = {"Authorization": f"Bearer {OWNER_TOKEN}"}
    svc.sync()
    rid = c.post("/customers/1/dsr", json={"kind": "access"}, headers=h).json()["id"]
    assert c.post(f"/dsr/{rid}/done", json={"note": E * 3}, headers=h).status_code == 422
    assert c.post(f"/dsr/{rid}/done", json={"note": E * 5}, headers=h).status_code == 200


def test_ui_and_web_use_code_points():
    ui = (ROOT / "app/ui.html").read_text(encoding="utf-8")
    assert "const cpLen=s=>{let n=0;for(const _ of s)n++;return n}" in ui
    assert 'maxlength="500"' not in ui
    lib = (ROOT / "web/src/lib/textLength.ts").read_text(encoding="utf-8")
    assert "for (const _ of s) n++" in lib
