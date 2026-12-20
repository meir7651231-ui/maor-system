"""טבלת ההתנגדויות (`team/marketing.md` §1.8) — כל תשובה מול הקוד, ושלוש הבטחות שאסור לתת.

20.12, handoff H12 של המחקר: נוספה ההתנגדות «אני פשוט אשאל את ChatGPT מי לא שילם». התשובה נשענת רק על מה
שבקוד (גבי *שולח* בשם העסק, SMS ומייל עם תשלום והסרה, חלון שעות, בדיקה חוזרת לפני שליחה, אישור פרטני, תשובות
אליך, עצירה אחרי 3). המחקר אסר לטעון «ה-AI לא יכול לשלוח» (לא נבדק) ולהזכיר את המתחרה בשם.
באותו מעבר נמצאו בטבלה שתי הבטחות שקריות: «אפשר גם לבחור טון חם» — **אין בחירת טון במוצר** (גם בערכת הבטא,
בעמודי היסוד ובתוכנית האתר); «אם גבי מביא חשבונית אחת מוקדם יותר, הוא כבר החזיר את עצמו» — הבטחת תשואה,
בניגוד להכרעה (מחשבון ההחזר הוחלף ב«שווי הזמן»). נועל: כל שורה ממופה לבדיקה, והשלוש לא חוזרות.
"""
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MD = (ROOT / "team/marketing.md").read_text(encoding="utf-8")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L = _load("test_landing_claims")
P = _load("test_posts_claims")


def _rows():
    sec = MD[MD.index("### 1.8 התנגדויות ותשובות"):MD.index("## 2. דף נחיתה")]
    return re.findall(r'^\| "([^"]+)" \| "([^"]+)" \|$', sec, re.M)


def _key_encrypted():
    from app import business_secrets
    return "self.box.encrypt(" in Path(business_secrets.__file__).read_text("utf-8")


def _min_gap_three_days():
    from datetime import timedelta

    from app import policy
    return policy.MIN_GAP >= timedelta(days=3)


def _drafts_need_approval():
    """הודעה חופשית שה-AI מנסח = טיוטה: בברירת המחדל (approval_mode="all") אף תשובה לא יוצאת לבד."""
    from app.conversation import OwnerPolicy
    return OwnerPolicy().approval_mode == "all" and L._respond("מתי צריך לשלם?").auto_send is False


def _needs_owner_board():
    from app import morning
    return "needs_owner" in Path(morning.__file__).read_text("utf-8")


def _refresh_before_send():
    from app import service
    return "def _refresh_before_send" in Path(service.__file__).read_text("utf-8")


def _replies_reach_owner():
    from app.main import landing_done
    return "העברנו לבעל העסק" in landing_done("paid", {})


CLAIMS = {
    # «הלקוחות שלי ייעלבו»
    "ההודעה עובדתית ומנומסת": P._no_threats_no_marketing, "נשלחת בשמך": L._business_name,
    "ואתה מאשר אותה לפני שהיא יוצאת": L._approve_each,
    # «morning כבר שולחת»
    "גבי מוסיף תור אישור": L._approve_each, "מענה כשהלקוח עונה": _drafts_need_approval,
    "הצעת תשלומים": L._plan, "ולוח של מה דורש אותך": _needs_owner_board,
    # גישה
    "גבי רק קורא חשבוניות פתוחות": L._read_only, "המפתח נשמר מוצפן": _key_encrypted,
    # AI
    "כל הודעה חופשית שהוא מנסח מגיעה אליך לאישור כטיוטה": _drafts_need_approval,
    # «יציק»
    "עד 3 תזכורות לחשבונית": L._max_three, "לפחות 3 ימים בין הודעות": _min_gap_three_days,
    "רק 8:00–20:00": L._hours, "'הסר' עוצר מיד": L._opt_out,
    # מחיר
    "כולל מע״מ ככל שחל": L._price, "בלי אחוז מהכסף שנכנס": L._no_percent,
    # H12
    "ב-SMS ובמייל, בשם העסק שלך, עם קישור לתשלום ואפשרות הסרה": L._channels_link_unsub,
    "רק בין 08:00 ל-20:00": L._hours, "ובודק שוב את החשבונית לפני כל שליחה": _refresh_before_send,
    "ואתה מאשר כל הודעה": L._approve_each, "תשובות הלקוח מגיעות אליך": _replies_reach_owner,
    "ואחרי 3 תזכורות גבי עוצר": L._max_three,
}


def test_table_parsed_and_h12_present():
    rows = dict(_rows())
    assert len(rows) >= 7
    assert "אני פשוט אשאל את ChatGPT מי לא שילם." in rows


@pytest.mark.parametrize("objection,answer", _rows(), ids=[o[:30] for o, _ in _rows()])
def test_every_answer_is_mapped_and_true_in_code(objection, answer):
    hits = [k for k in CLAIMS if k in answer]
    assert hits, f"«{objection}»: תשובה בלי בדיקה מול הקוד — «{answer}»"
    for k in hits:
        assert CLAIMS[k](), f"«{objection}»: «{k}» כבר לא נכון בקוד"


DOCS = [ROOT / "team/marketing.md", ROOT / "team/beta-kit.md", ROOT / "team/messaging.md",
        *(ROOT / "marketing").glob("*.md"), *(ROOT / "marketing/seo").glob("*.md"),
        ROOT / "marketing/landing/index.html", ROOT / "web/src/pages/Landing.tsx", ROOT / "marketing/faq/build.py",
        ROOT / "marketing/landing/for/build.py", ROOT / "marketing/library/build.py"]
FORBIDDEN = {
    "בחירת טון (לא קיימת במוצר)": r"לבחור טון|לבחירה[^|\n]{0,5}$|טון רשמי או חם|לבחור \"חם\"|\[רשמי\] \[חם\]",
    "הבטחת תשואה": r"החזיר את עצמו|מחזיר את עצמו|יחזיר את עצמו|משתלם תוך|ROI",
    "«ה-AI לא יכול לשלוח» (H12, לא נבדק)": r"(?:AI|ChatGPT|Claude|Gemini)[^.\n|]{0,25}לא\s+(?:יכול|מסוגל)\s+לשלוח",
    "MCP כהשוואה (H12)": r"\bMCP\b",
}


@pytest.mark.parametrize("p", DOCS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_tone_choice_roi_or_ai_cant_send(p):
    bad = []
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if "לא קיים" in line or "עוד לא" in line:   # תכנון/רעיון שמסומן במפורש כלא קיים
            continue
        bad += [f"{n}: {k}" for k, rx in FORBIDDEN.items() if re.search(rx, line)]
    assert not bad, f"{p.relative_to(ROOT)}: {bad}"
