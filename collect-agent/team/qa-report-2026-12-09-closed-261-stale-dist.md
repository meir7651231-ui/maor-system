# דוח סגירה · מבקר 261 — e2e מקומי על web/dist ישן (שלבים 1+2)

**גבי בדיקות · 9.12.2026 · לסגירה בסבב 465.** ההחלטה (ראש צוות 8.12): לבצע את שלבים 1+2 של
`team/qa-proposal-2026-12-08-e2e-stale-dist-261.md`. שלב 3, להכניס את ה-e2e לשער, לא בוצע במכוון.

## הממצא
בסבב 429 דווח «e2e ✓» על `app-staff-settings` בזמן ש-`web/dist` היה ישן. הבדיקה רצה על ממשק אחר מזה שבמקור, וכשנבנה dist טרי היא נשברה.
ב-CI הבעיה לא מופיעה, כי שם ה-build רץ על checkout נקי לפני כל e2e. הבעיה קיימת רק בהרצה מקומית.

## מה נעשה (ב-`origin/collect-agent`)
| קומיט | תוכן |
|---|---|
| `847d8574` | `web/e2e/fresh.mjs` (חדש) · `web/e2e/lib.mjs` · `web/package.json` · `tests/test_qa_e2e_fresh_dist.py` (חדש) |
| `dee0f37e` | `tests/test_e2e_server_logs.py`: `fresh.mjs` היא ספרייה שנטענת דרך `lib.mjs`, ולכן פטורה מהכלל «כל תסריט רץ ב-CI». הבדיקה עדיין מוודאת שהקובץ באמת נטען |
| `2cc74fc8` | המיזוג שנדחף דרך השער; נמצא ב-`origin/collect-agent` (`merge-base --is-ancestor` עבר) |

- **שלב 1 — כישלון מהיר.** בתחילת `spawnServer` רצה `assertFreshDist()`. ה-mock של חשבונית ירוקה פטור, כי הוא לא מגיש ממשק.
  - הבדיקה: dist ישן אם `dist/index.html` חסר, או אם קובץ כלשהו ב-`SRC_PATHS` חדש ממנו. זה אותו כלל כמו `WEB_BUILD=check scripts/web_build.sh`.
  - הכלל מיושם בקריאות fs בלבד, כי מגיני-המקור ב-`web/tests/e2e-procs.check.ts` אוסרים לפתוח תהליך-בן או לבצע קריאה חוסמת (מנהל 693).
  - כש-dist ישן נזרקת שגיאה עם שם הקובץ שהתעדכן ועם הפקודה לבנייה מחדש.
- **שלב 2 — מזהה build.** ‏`npm run build` כותב את `dist/build-id.txt` (‏sha256 של נתיבי המקור ותוכנם).
  - כל e2e מדפיס `🧱 e2e dist=<id> src=<id>`.
  - כש-dist≠src ההרצה נכשלת, גם אם תאריכי הקבצים מטעים (למשל אחרי checkout).
- **עקיפה מודעת:** `E2E_ALLOW_STALE=1` מדפיס אזהרה וממשיך. מי שמשתמש בה לא מדווח ✓.
- **מוסכמה ב-`team/qa.md`:** כל דיווח «e2e ✓» מצטט את שורת ה-🧱, ושני המזהים בה שווים.

## פלט בדיקות (הרצה מחודשת 9.12 על `5d901778`, אחרי מיזוג upstream)
```
pytest tests/test_qa_e2e_fresh_dist.py tests/test_e2e_server_logs.py
============================== 17 passed in 0.95s ==============================

web: npm test
# pass 244
# fail 0
```
ב-11 הבדיקות של `test_qa_e2e_fresh_dist.py` יש בדיקת שקילות ל-`web_build.sh` בארבעה מקרים: עדכני, מקור חדש יותר, package.json חדש יותר, dist חסר.
ההכרעה של JS זהה להכרעה של הסקריפט בכל הארבעה.

**מוטציות (שתיהן נתפסו):**
- כשבדיקת ה-mtime נשברה: 4 בדיקות נכשלו.
- כש-`lib.mjs` הפסיק לטעון את `fresh.mjs`: ‏`test_every_browser_script_runs_in_ci` נכשלה.
- כשהשורה ב-`spawnServer` הוסרה: בדיקה נכשלה (8.12).

**e2e אמיתי (`app-staff-settings.mjs`) על ה-head הנוכחי.** אחרי המיזוג ה-dist היה ישן באמת, כלומר זה המצב של 429 שנוצר מעצמו:
```
$ node e2e/fresh.mjs check
🧱 e2e dist=90ae72234e83 src=f61b0d278a45
❌ src/api.ts חדש מ-web/dist                        (rc=1)

$ node e2e/app-staff-settings.mjs                    (rc=1, ‏981ms — לפני שהשרת עולה)
Error: web/dist ישן: src/api.ts חדש מ-web/dist. הריצו: bash scripts/web_build.sh (מתוך collect-agent) — e2e על dist ישן מדווח ✓ על ממשק אחר (מבקר 261)

$ bash ../scripts/web_build.sh . && node e2e/app-staff-settings.mjs   (rc=0)
🧱 e2e dist=f61b0d278a45 src=f61b0d278a45
✓ app-staff-settings: עובדת רואה שדות בעלים נעולים ומסומנים (דסקטופ+390), בעלים רואה פתוח, אפס שגיאות
```

## מה לא נעשה
- **שלב 3 (e2e בשער pre-push):** לא בוצע, לפי ההחלטה.
- **ה-CI:** לא השתנה. ה-build שם טרי, ולכן הבדיקה עוברת שם בלי השפעה.

**המלצה למבקר:** לסגור את 261.
