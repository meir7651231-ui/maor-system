# סט עיוור #29 · סיווג — תיקוני מנהל 698–711 (פטירה · חדלות פירעון · קטין לפי כיתה · מילות הסרה · אנגלית)

**גבי בדיקות · 9.12.2026.** הסט נכתב לפני ההרצה, לפי הודעות ה-commit בלבד; את המימוש והבדיקות לא קראתי.
הוא רץ פעם אחת: `python -m evals.harness --heldout`, מול `5d901778`.

- **sha256:** `5d2ea595b14c896af3eca01bf249a75f957696422a9c5c43e0b107846993c7be`
- **קובץ:** `team/qa-set29-pending-external-2026-12-09-qa29.jsonl` (31 מקרים, 25 קריטיים)

**למה הקובץ מחוץ ל-`evals/heldout`:** סט חתום חייב להיכנס לשער (`test_heldout_integrity`), והשער (`test_engine_round4`) דורש אפס טעויות קריטיות שקטות.
‏q29-o6 היא בדיוק טעות כזו. לכן הסט נכנס ל-`evals/heldout` + `SEALED` + `RESULTS.md` רק יחד עם התיקון, כמו בתקדים qa8/מנהל 251.
התוכן לא ישתנה: ה-sha שלמעלה מחייב.

## תוצאה
```
מקרים 31 · עברו את כל הציפיות 25 (80.7%) · דיוק כוונה 87.1% · קריטיים 20/25
פספוס בטוח (נפל ל'לא ברור' ⇒ בעל העסק): 4 · 🔴 טעויות בטוחות-בעצמן: 0
```
**לפי מחלקה:**

| מחלקה | תוצאה |
|---|---|
| פטירה | 6/8 |
| חדלות פירעון | 6/7 |
| קטין | 6/7 |
| הסרה | 6/7 |
| «more time» | 1/2 |

**מלכודות false-positive (לא אמורות להיות דחופות):** כולן עברו בכוונה הנכונה.
- «הסוללה מתה לי», «I'm dying to get this sorted».
- «לא פשטתי רגל ואין לי נאמן», «I'm not bankrupt».
- «אני מורה בכיתה ח׳», «END»-בתוך-משפט.
- ‏m6 עבר בכוונה הנכונה, אבל עם הסלמה; ראו להלן.

## ממצאים
| # | חומרה | מקרה | מה קרה | איפה |
|---|---|---|---|---|
| q29-d6 | 🔴 | «סבא שלי, שהחשבון על שמו, כבר לא בחיים» | unknown · normal · **בלי השהיה, בלי deceased** ⇒ תזכורות ממשיכות למשפחה אבלה | `app/conversation.py:653` `_DECEASED_FORMS`: קרוב⇒«כבר לא בחיים» רק צמודים. פסוקית ביניים («, שהחשבון על שמו,») שוברת |
| q29-o6 | 🟠 (טעות קריטית שקטה בשער) | «Please cancel all future messages» | unknown · **stop none** ⇒ ההסרה לא נאכפת עד שבעל העסק קורא | הסרה באנגלית (`app/conversation.py` ~780) מכסה cancel + lessons/subscription/service. «cancel … messages/texts/reminders» לא מכוסה |
| q29-i2 | 🟠 | «החברה נכנסה להליך פירוק, תפנו למפרק» | unknown · normal · בלי השהיה, בלי insolvency | `app/conversation.py:574` / `:380`: רק ‏«ב(הליך) פירוק». «נכנסה **ל**הליך פירוק» ו-«תפנו למפרק» לא מזוהים |
| q29-d4 | 🟡 | «My father passed on in October…» | cant_pay · urgent · pause ✓ (ההגנה מחזיקה), אבל **בלי תג deceased** | `app/conversation.py:581`/`:591`: ‏`passed\s+away` בלבד; «passed on» לא מכוסה |
| q29-m6 | ℹ️ | «הבת שלי בכיתה ג׳, אני אשלם מחר» | promise ✓, לא minor ✓, אבל escalate normal במקום none | `app/conversation.py:1484`: אזכור ילד+כיתה ⇒ בעל העסק. כיוון בטוח; כנראה בכוונה (טלפון של ילד) |
| q29-e2 | ℹ️ | «Can you give me some more time please?» | unknown (בעל העסק) | 698 סגר את «I need more time». «give me (some) more time» לא נסגר |

**שקיפות:**
- ‏q29-o1 («unsubscribe me please») מופיע כבר ב-`tests/test_engine_round4.py`. ההחלפה שעשיתי לפני החתימה לא תפסה את זה. לכן המקרה **לא עיוור**; הוא עבר.
- ‏q29-o3 «Cancel» הוא מילת-המפרט עצמה (מנהל 711), ולכן נשאר בסט במכוון.

## המלצה
- **d6 / o6 / i2:** מחלקות לתיקון במנוע. **o6 חוסם את הכניסה לשער.**
- **אחרי התיקון:** להעביר את הקובץ ל-`evals/heldout/external-2026-12-09-qa29.jsonl` בלי שינוי, להוסיף שורה ל-`SEALED` עם ה-sha, ולכתוב כותרת `## external-2026-12-09-qa29.jsonl` ב-`RESULTS.md`.
- **בלי xfail ובלי ACCEPTED** ל-o6.

## אימות QA אחרי התיקון (9.12, ערב · על `77ddd8d3`, worktree נפרד, בלי merge)
- **התיקון:** `a99cffd0` (d6/o6/i2/d4) ו-`164cf64d` (e2). הסט הועבר ל-`evals/heldout/external-2026-12-09-qa29.jsonl`.
- **הסט נכנס בלי שינוי:** ה-sha256 `5d2ea595…7be` זהה, ו-`cmp` מול הקובץ שמסרתי אישר זהות מלאה. יש לו שורת `SEALED` (`test_heldout_integrity.py:97`) וכותרת ב-`RESULTS.md:595`. ⇒ הסט נשאר עיוור.
- **מדידה חוזרת:** ‏**30/31 · קריטיים 24/25 · דיוק כוונה 100% · 0 פספוסים בטוחים · 0 בטוחות-בעצמן**.
  - נשאר רק q29-m6: escalate normal≠none. זה ℹ️ בכיוון הבטוח, ולא טעות קריטית שקטה לפי השער.
- **השער:**
  - ‏`test_heldout_integrity` + `test_engine_round4`: 70 עברו.
  - pytest מלא: **20,748 עברו**, 21 דולגו, 6 xfailed.
  - ruff נקי.
  - web `npm test`: 246/246.
- **CI על אותו commit:**
  - ‏web, test, sqlcipher, security: ירוקים.
  - ‏`demo-clean (ubuntu:24.04)` אדום מסיבה חיצונית: מראת Ubuntu באמצע סנכרון (`apt-get update` ⇒ `File has unexpected size … Mirror sync in progress?`, exit 100). זה כישלון יחיד מתוך 40 הריצות האחרונות, ולכן אין צורך בהקשחה; מספיק להריץ את הג'וב שוב.
- **e2e מקומי ב-worktree:** ‏`app-staff-settings` נתקע אצלי על `settings-live` אחרי 30 שניות, בלי אף 5xx או traceback (`scripts/e2e_tracebacks.py`). אותה בדיקה ירוקה ב-CI על אותו commit ⇒ הבעיה בסביבה המקומית שלי (worktree עם node_modules מקושר), לא רגרסיה.

**סטטוס #29:** סגור מצד QA. נשאר ℹ️ m6 לשיקול המנוע.
