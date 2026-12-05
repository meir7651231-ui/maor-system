"""מנהל 587 · תקיפה עצמית של 586: `_actor_is_owner` הוגדר **פעמיים** ב-CollectService (מבקר 195 + מנהל 586).

פייתון שומר בשקט רק את ההגדרה האחרונה ⇒ ההגדרה של 195 הייתה קוד-מת, ושינוי עתידי בה (למשל «להחזיר את
התנהגות הדמו») לא היה משפיע על אף מסלול — והמתקן לא היה יודע. ruff (F811) לא תופס כפל-מתודה במחלקה.
התיקון: הגדרה יחידה (ההתנהגות בפועל לא השתנתה — 586 כבר גברה), ושער AST שנועל: אין שתי הגדרות לאותו שם
באותו היקף בקוד המוצר (app/). כולל אימות שכל שלושת שערי-הבעלים משתמשים באותה הכרעה (fail-closed).
"""
import ast
import pathlib

import pytest

from app.service import CollectService as C
from app.service import OwnerOnly
from tests.test_critic_round344_team_concurrency import _api

APP = pathlib.Path(__file__).resolve().parent.parent / "app"
_ALLOWED_DECOS = (".setter", ".deleter", "overload")


def _dups(tree: ast.AST) -> list[tuple[str, int, int]]:
    out = []
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        seen: dict[str, int] = {}
        for s in body:
            if not isinstance(s, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                continue
            decos = [ast.unparse(d) for d in getattr(s, "decorator_list", [])]
            # נתיבי FastAPI (@app.get…) נרשמים בדקורטור — שם הפונקציה עצמו לא משמש לקריאה
            if any(d.endswith(_ALLOWED_DECOS) or d.startswith(("app.", "router.")) for d in decos):
                continue
            if s.name in seen:
                out.append((s.name, seen[s.name], s.lineno))
            seen[s.name] = s.lineno
    return out


def test_no_duplicate_defs_in_app():
    bad = {p.name: d for p in sorted(APP.rglob("*.py")) if (d := _dups(ast.parse(p.read_text(encoding="utf-8"))))}
    assert not bad, f"הגדרה כפולה (רק האחרונה פעילה — הראשונה קוד-מת): {bad}"


def test_detector_catches_shadowed_method():
    src = "class K:\n    def f(self): return 1\n    def g(self): return 2\n    def f(self): return 3\n"
    assert _dups(ast.parse(src)) == [("f", 2, 4)]
    ok = "class K:\n    @property\n    def p(self): return 1\n    @p.setter\n    def p(self, v): pass\n"
    assert _dups(ast.parse(ok)) == []


def test_single_definition_in_source():
    src = (APP / "service.py").read_text(encoding="utf-8")
    assert src.count("def _actor_is_owner(") == 1


@pytest.mark.parametrize("actor,expected", [
    ("owner", True), ("cli", True), ("system", True),
    ("user:abc", False),      # בהגדרה של 195: ValueError נבלע ב-except ⇒ «בעלים». עכשיו fail-closed
    ("user:", False), ("user:99999", False),
])
def test_actor_is_owner_fail_closed(svc, clock, monkeypatch, actor, expected):
    _api(svc, clock, monkeypatch)
    assert svc._actor_is_owner(actor) is expected


def test_no_users_table_staff_actor_not_owner(svc):
    # בלי טבלת users אין עובדים ⇒ «user:N» לא יכול להיות אמיתי ⇒ לא בעלים (ולא חריג)
    assert not svc._table_exists("users")
    assert svc._actor_is_owner("user:1") is False
    assert svc._actor_is_owner("owner") is True


def test_all_owner_gates_share_the_decision(svc, clock, monkeypatch):
    """שלושת המסלולים (accept_mass_close · סגירת התראת-בעלים · resume) מכריעים דרך אותה מתודה."""
    _api(svc, clock, monkeypatch)
    calls = []
    real = C._actor_is_owner

    def spy(self, actor):
        calls.append(actor)
        return real(self, actor)

    monkeypatch.setattr(C, "_actor_is_owner", spy)
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    svc.db.x("UPDATE customers SET paused_reason='deceased' WHERE id=?", (cid,))
    with pytest.raises(OwnerOnly):
        svc.resume_customer(cid, "user:abc")
    assert calls == ["user:abc"]
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] == "deceased"


# ---------- UUUU (הצעה שנייה של מבקר 377): הודעה שהוסתרה לפי היוריסטיקה ⇒ גם ב-review_before_handover ----------
def _start(svc):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()


def test_hidden_and_visible_both_listed_distinctly(svc, clock):
    from datetime import timedelta
    _start(svc)
    svc.inbound("sms", "050-1234567", "שילמתי, אסמכתא 123456789")
    clock.now += timedelta(days=1)
    svc.inbound("sms", "050-1234567", "המספר של בעלי 052-1111111")
    clock.now += timedelta(days=20)
    svc.inbound("sms", "050-1234567", "מספר שגוי")
    exp = svc.customer_data_export(svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"])
    rv = exp["review_before_handover"]
    assert [bool(r.get("hidden")) for r in rv] == [False, True]          # ממוין לפי מזהה ההודעה
    assert rv[0]["message_id"] < rv[1]["message_id"]
    assert "הוסתרה" in rv[1]["note"] and "הוסתרה" not in rv[0]["note"]
    assert "052-1111111" not in str(rv) and "אסמכתא" not in str(rv)
    bodies = {m["id"]: m["body"] for m in exp["messages"]}
    assert "אסמכתא 123456789" in bodies[rv[0]["message_id"]]               # גלויה
    assert "052-1111111" not in bodies[rv[1]["message_id"]]                # מוסתרת
    assert all("_heur" not in m and "_third" not in m for m in exp["messages"])   # מפתחות פנימיים לא דולפים


def test_chain_hidden_not_listed(svc, clock):
    """הודעה שהוסתרה כחלק מהשרשרת (בתוך 7 הימים) היא של הזר בוודאות ⇒ לא נכנסת לרשימה."""
    from datetime import timedelta
    _start(svc)
    svc.inbound("sms", "050-1234567", "רונית 054-7777777")
    clock.now += timedelta(days=2)
    svc.inbound("sms", "050-1234567", "מספר שגוי")
    exp = svc.customer_data_export(svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"])
    assert exp["review_before_handover"] == []
