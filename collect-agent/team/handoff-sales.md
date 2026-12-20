# מסירה · גבי מכירות (16.12.2026)

סשן «גבי מכירות» קרוב לגבול-הקשר. המסמך הזה מספיק כדי שמי שממשיך יעבוד בלי היסטוריה.

## 🔴 כלל עליון
**שום פנייה לאדם אמיתי בלי ✅ של מאיר — פר-עסק.** אין הרשמה, תשלום, פרסום, main, force-push, עקיפת hooks.
נוסח הסכמה (D8) לא נשלח לפני עו״ד. מאיר **אין לו רשת אישית** (6.12) — כל הפנייה לעסקים זרים.

## החלטות בעלים (סופיות)
- מחיר ₪119/חודש או ₪1,190/שנה «כולל מע״מ ככל שחל», 14 יום ניסיון בלי כרטיס. אין מסלולים נוספים.
- סלוגן: «הכסף שלך חוזר. בלי שתצטרך לרדוף.»
- SMS (019 ראשי, InforU גיבוי) + מייל. **אין WhatsApp.** עד 3 תזכורות ועצירה. 08:00–20:00, לא שישי-אחה״צ/שבת/חג.
- רו״ח: 20% מהתשלום לפני מע״מ, 12 חודש ללקוח; בסיום שותפות הלקוחות נשארים והעמלה ממשיכה עד תום 12. פתוח: S2 (חודשי/רבעוני), S3 (הודעה מוקדמת — טיוטה 30 יום).
- בטא 10: 3 ספרות · 2 מוסכים · 2 קליניקות · 3 לקוחות-רו״ח.

## מפת הקבצים (`sales/`)
| קובץ | מה | שומר |
|---|---|---|
| PACKAGE.md | חבילה: חתימות S1–S7, טיוטות D1–D18, טבלת טענות→בדיקה, «אסור לטעון» | test_sales_package (כל טענה ⇒ בדיקה קיימת ולא skip/xfail) |
| MEIR-5MIN.md | דף-מאיר ≤700 מילה | test_sales_meir_brief |
| (חוצה) | «אל תפנו אליי» לפי legal 15.12 + ניסוחי הבטחה נעולים של השיווק | test_sales_dont_contact |
| (חוצה) | חיבור: מסלול morning, אימות שם שולח, EZcount/ריווחית/iCount (מחקר 17.12) | test_sales_onboarding |
| cold-outreach.md | ערוצים C1–C6 לעסקים זרים, שבוע-0 = 40 עסקים ידנית, מדדים, כללי-עצירה | test_sales_cold_outreach |
| do-not-contact.md | **תבנית בלבד** — הרשימה עצמה אצל מאיר מחוץ לריפו; אסור טלפון/מייל בריפו | test_sales_do_not_call |
| outreach-drafts.md | D1–D18 (D15 ביקור, D16 טלפון ✅משפטי 8.12, D17 מכתב, D18 רו״ח) | test_sales_cold_outreach |
| call-script.md | שיחה 12 דק׳; §1 פתיחה קרה D16; §4 התנגדויות | test_sales_objections |
| demo-script.md | S1–S7 | web/e2e/sales-demo.mjs (DEMO_CLOCK=1, DEMO_TRIAL_START=2026-11-15) |
| beta-channels.md / beta-success.md | 30 ערוצים + מעקב 10 מקומות / מדדים+שאלון | test_beta_* |
| partner-terms-draft.md | תנאי שותפות רו״ח | test_no_unproven_claims |
| print/leave-behind.html | עלון A5, `data-claim` לכל `<li>`, אפס משאבים חיצוניים | test_sales_leave_behind + web/e2e/leave-behind.mjs |

כללי-בידול (market.md §1.6): SMS ושמירת-שבת **אינם** בידול (נודניק ₪29, morning). הבידול: אישור לכל הודעה · תשובות מגיעות לבעל העסק · עצירה אחרי 3 (test_sales_differentiation).

## חסמים אצל מאיר (🧱)
S1–S7 ב-MEIR-5MIN.md (☐) · ✅ פר-עסק לפני כל פנייה · עו״ד: D8 (הסכמה במייל, שאלה 41) · S2/S3.
החלטות משפטיות 12.12 ו-15.12 נוגעות למוצר (בקשות-הסרה של לקוחות-קצה), לא לתהליך המכירה — לא נדרש שינוי ב-`sales/`.

## איך דוחפים
```
cd collect-agent && python3 -m venv .venv && .venv/bin/pip install --require-hashes -r requirements-dev.lock && .venv/bin/pip install --no-deps -e .
.venv/bin/python -m pytest -q tests/test_sales_*.py tests/test_no_unproven_claims.py
```
- pre-push = ruff + pytest מקבילי (~3 דק׳). demo_sh_portable נכשל רק עם rm-guard ב-PATH ⇒ `PATH=/usr/local/bin:/usr/bin:/bin`.
- לולאה: fetch → rebase origin/collect-agent → `git push origin HEAD:collect-agent` → אימות `ls-remote` = HEAD. אחר כך ff של ענף-הסשן `claude/bold-bell-xom3mc`.

## מצב BACKLOG (16.12)
אין פריט פתוח למכירות חוץ מ-🧱 «שליחת חבילת המכירות/בטא (מאיר)». פריט חדש = רק מראש-הצוות.
