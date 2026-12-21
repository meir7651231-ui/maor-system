"""מקורות החשבוניות בנכסי השיווק = מה שהמוצר תומך בו (גבי שיווק, 15.11).

הבעיה שנמצאה: השאלות הנפוצות ענו «צריך חשבון בחשבונית ירוקה? — כן», אבל מאז נבנו מקורות iCount, רווחית
ו-EZcount (app/integrations), ומסך ההגדרות מציע אותם. המקור היחיד לרשימה: web/src/lib/settings.ts SOURCE_SYSTEMS.
נועל: (1) כל מקור שמוזכר בנכס שיווק קיים ב-SOURCE_SYSTEMS · (2) אף נכס לא מתנה את השימוש בחשבונית ירוקה
· (3) EZcount לא מוצג כ-API נתמך (20.12: לפי `team/market.md` §2.7 — «נשלל סופית»; הניסוח בשיווק = «דרך ייבוא קובץ»,
  נעול ב-test_marketing_onboarding_friction, גם אם התווית במוצר עוד «בבדיקה») · (4) בשאלות הנפוצות מופיעים כל המקורות.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = (ROOT / "web/src/lib/settings.ts").read_text(encoding="utf-8")
BLOCK = SETTINGS.split("SOURCE_SYSTEMS")[1].split("];")[0]
SOURCES = {k: (label, note) for k, label, note in re.findall(r"key: '(\w+)', label: '([^']+)', note: '([^']+)'", BLOCK)}
KNOWN_PRODUCTS = ("חשבשבת", "Priority", "פריוריטי", "SAP", "QuickBooks", "Xero", "Invoice4U", "SUMIT", "סאמיט")
ASSETS = [p for p in [*ROOT.glob("marketing/**/*.md"), *ROOT.glob("marketing/**/*.html"),
                      ROOT / "team/messaging.md", ROOT / "web/src/pages/Landing.tsx"]
          if "compose" not in p.parts and p.name != "transcript.html" and p.parent.name != "out"]


def test_sources_parsed():
    assert {"greeninvoice", "icount", "rivhit", "ezcount", "csv"} <= set(SOURCES)


@pytest.mark.parametrize("p", ASSETS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_asset_mentions_only_supported_sources_and_no_gi_requirement(p):
    t = p.read_text(encoding="utf-8")
    for prod in KNOWN_PRODUCTS:
        assert prod not in t, f"מקור שלא קיים במוצר: {prod}"
    gi_required = r"צריך חשבון ב[^?]*(?:חשבונית ירוקה|morning)[^?]*\?[^<'\"]{0,40}כן"
    assert not re.search(gi_required, t), "מתנה את השימוש בחשבונית ירוקה"
    for m in re.finditer(r"EZcount", t):
        ctx = t[max(0, m.start() - 80): m.end() + 80]
        assert "קובץ" in ctx or "CSV" in ctx or "settings" in p.name, ("EZcount בלי «קובץ» (אין API לקריאה)", ctx)


@pytest.mark.parametrize("p", [ROOT / "marketing/landing/index.html", ROOT / "web/src/pages/Landing.tsx"],
                         ids=lambda p: p.name)
def test_faq_lists_every_source(p):
    t = p.read_text(encoding="utf-8")
    faq = t[t.index("עם אילו מערכות חשבוניות"):][:600]
    for k in ("icount", "rivhit", "ezcount", "csv"):
        assert SOURCES[k][0].split(" ")[0].replace("קובץ", "CSV") in faq or k == "csv" and "CSV" in faq, k
    assert "חשבונית ירוקה" in faq


@pytest.mark.parametrize("p", [ROOT / "marketing/landing/index.html", ROOT / "web/src/pages/Landing.tsx",
                               ROOT / "team/messaging.md"], ids=lambda p: p.name)
def test_main_message_names_supported_sources(p):
    """המסר הראשי לא מצמצם את הקהל לחשבונית ירוקה בלבד, ולא מציג את רווחית/EZcount כחיבור API (משפט 20.12 M-2)."""
    t = p.read_text(encoding="utf-8")
    assert "מתחבר לחשבונית ירוקה," not in t
    m = re.search(r"גבי מתחבר למערכת החשבוניות של(?:ך|כם) \(([^)]+)\)", t)
    assert m, "המסר הראשי לא מזכיר את מערכות החשבוניות"
    # משפט 20.12 §5 M-2: ריווחית ו-EZcount מחוברות דרך קובץ — אומרים את זה כבר במסר הראשי
    assert m.group(1) == "חשבונית ירוקה או iCount, ועם רווחית ו-EZcount דרך קובץ", m.group(1)


# critic סבב 82: ASSETS מחריג את compose/ ואת transcript.html ⇒ כרטיס הסיום של הסרטונים (endcard/overlays),
# והתמליל שמחולל ממנו, הציגו «עובד עם … EZcount» בלי הסתייגות — בדיוק מה שסעיף (3) אוסר. בסרטון אין מקום
# להסתייגות ⇒ EZcount לא מופיע בו כל עוד הוא «בבדיקה».
VIDEO = [ROOT / "marketing/video/compose/endcard.mjs", ROOT / "marketing/video/compose/overlays.mjs",
         ROOT / "marketing/video/transcript.html"]


@pytest.mark.parametrize("p", VIDEO, ids=lambda p: p.name)
def test_video_endcard_does_not_claim_ezcount(p):
    # בסרטון אין מקום להסתייגות «דרך קובץ» ⇒ EZcount לא ברשימת «עובד עם» בכלל (ה-API שלהם לא מאפשר קריאה, §2.7)
    for m in re.finditer(r"עובד עם[^<\n]*", p.read_text(encoding="utf-8")):
        assert "EZcount" not in m.group(0), (p.name, m.group(0))


@pytest.mark.parametrize("p", [ROOT / "marketing/emails-trial.md", ROOT / "team/beta-kit.md"], ids=lambda p: p.name)
def test_onboarding_texts_cover_all_supported_sources(p):
    """מיילי הניסיון וערכת הבטא מדריכים לחבר «את חשבונית ירוקה» בלבד ⇒ עסק עם iCount/רווחית נתקע (15.11)."""
    t = p.read_text(encoding="utf-8")
    assert "iCount" in t and "רווחית" in t
    for narrowing in ("נשאר רק לחבר את חשבונית ירוקה", "עוד לא חיברת את חשבונית ירוקה", "קריאה בלבד מחשבונית ירוקה"):
        assert narrowing not in t, narrowing


NARROWING = ("נסגרת בחשבונית ירוקה", "קורא מחשבונית ירוקה בלבד", "רשום בחשבונית ירוקה", "חיבור לחשבונית ירוקה (",
             "נשאר רק לחבר את חשבונית ירוקה", "עוד לא חיברת את חשבונית ירוקה", "קריאה בלבד מחשבונית ירוקה")


@pytest.mark.parametrize("p", [*ASSETS, ROOT / "marketing/landing/for/build.py"],
                         ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_green_invoice_only_wording_in_generic_contexts(p):
    """הקשר שנכון לכל מערכת חשבוניות (סגירת חשבונית, קריאה, רישום הלקוח) לא נכתב «בחשבונית ירוקה» בלבד."""
    t = p.read_text(encoding="utf-8")
    assert not [n for n in NARROWING if n in t]
