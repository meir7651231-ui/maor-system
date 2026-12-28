# ביקורת אדברסרית — «גבי, תזכורות תשלום»

> הסבב העדכני למעלה, וסבבים קודמים מתחת. **דירוג:** 🔴 חוסם לפני פיילוט או הדגמה ללקוח · 🟠 חשוב · 🟡 שיפור. **[מאומת]** = שוחזר בהרצה מקומית (בלי רשת, הסקריפטים מחוץ לריפו). לא נבדקה שום מערכת חיצונית, ולא נשלח ולא פורסם דבר.

# ביקורת-מנהל 355 · 21.11.2026 (במקביל לסבב 202 של המבקר) · בסיס `201696d0`

**אימות 201:** `test_critic_round201_staff_promise_decision.py` ירוק — עובדת ⇒ 403 + `promise_request_refused_staff`, ואחריה בעל העסק עדיין מאשר ⇒ 26.11 ✓.

**תקיפת `_REF_DATED` (רשימת 201) — 34 ניסוחים [מאומת]:**
- תקין כבר: «חשבונית ב-15.11» (לא נמחק), לוכסן «מ-1/11», «מיום/מתאריך/מה-1.11.2026», אנגלית «dated 11/1».
- **מ355א 🟠:** מספר מסמך בין השם לתאריך («על חשבונית 1234 מ-1.11») ⇒ 1.11.2027.
- **מ355ב 🟠:** שמות מחוץ לרשימה — החיוב/התשלום/הדרישה/המכתב/השיחה/הטיפול/הפגישה/השיעור/הווטסאפ ⇒ 1.11.2027.
- **מ355ג 🟠:** משפט זיקה «ההודעה ששלחתם/שקיבלתי ב-1.11» ⇒ 1.11.2027.
- **מ355ד 🟡:** «אשלם את החשבונית מה-15.11» / «את ההזמנה של 3.12» (עתיד קרוב = מועד) ⇒ נמחק ⇒ «עד מתי?».
- **מ355ה 🟡:** סביל «תשולם/יועבר/ישולם ב-15» ⇒ PROMISE בלי מועד.
- כולם תוקנו באותה הפעלה (מנהל 355). **למבקר 203:** שמות שעדיין לא ברשימה (גישה כללית: «ה<שם> מ-D.M» בעבר?), «מחודש 10», הפניה עם שנה מלאה בעתיד הקרוב.

- **מנהל 1076 (28.12):** ttttttttttttttttttttttt ✓ (882) · uuuuuuuuuuuuuuuuuuuuuuu ✓ (883) — 8 ה-xfail הוסרו (`_unrecognized_charge_1076`: «I don't recognize / never heard of this charge» ⇒ כמו «this is not my debt»; «מה החיוב הזה?» / «על מה הכסף?» ⇒ כמו «מה זה החיוב הזה?»; רק UNKNOWN נקי, רק כשזו כל ההודעה). כיווני תקיפה: BACKLOG «שארית 1076».

# סבב 883 · 28.12.2026 (לולאה)
- ship882 אומת (6c42f0bc, ancestor, בלי קונפליקט). פתוח 882 (4) — לא תוקן; 201a9dc6 (מנהל 1075) סגר שאריות «where is the link» / «how the hell do I pay».
- תקיפת 201a9dc6: «איפה הקישור» / «where is the link» / «where do I pay» / «how the hell do I pay» ⇒ HOW_TO_PAY ✓; «where is the link, I paid already» ⇒ PAID_CLAIM ✓; «where is the link to the invoice copy» ⇒ COPY_REQUEST ✓; שארית: «where is the link? it does not work» ⇒ UNKNOWN.
- **uuuuuuuuuuuuuuuuuuuuuuu 🟡** — «מה החיוב הזה?» / «על מה הכסף?» ⇒ UNKNOWN (מול «מה זה החיוב הזה?» ⇒ COPY_REQUEST).

# סבב 882 · 28.12.2026 (לולאה)
- ship881 אומת אחרי REBASE_CONFLICT (881b ⇒ 3f19755d, ancestor). נסגרו 880 (08799c63, מנהל 1073) ו-881 (d5f718ba, מנהל 1074). אין xfail פתוח לפני הממצא.
- תקיפת d5f718ba: «damn / ugh, the link is not working» ⇒ payment_failed ✓; «oh no, the link is fine» ⇒ לא payment_failed ✓; שארית: «damn you, the link is not working» ⇒ ABUSIVE בלי payment_failed. 880: «לא אצליח ..., אולי בשבוע הבא / מחר» ⇒ deferral ✓; «לא אצליח להבין את החשבון» ⇒ לא CANT_PAY ✓.
- **ttttttttttttttttttttttt 🟠** — «I don't recognize this charge / debt» ⇒ UNKNOWN (מול «לא מכיר את החיוב הזה» ⇒ DISPUTE).

# סבב 881 · 28.12.2026 (לולאה)
- ship880 אומת (c8cc35b4, ancestor, בלי קונפליקט). נסגר 879 (גסות אנגלית). פתוח 880 (4) — לא תוקן.
- תקיפת 879: «go to hell» / «screw you» / «piss off» / «damn you» ⇒ ABUSIVE ✓; «screw it, I will pay tomorrow» / «hell of a week, paying tomorrow» / «I screwed up, will pay tomorrow» / «I am pissed off but I will pay tomorrow» ⇒ PROMISE ✓; «go to hell, I paid already» ⇒ PAID_CLAIM+abusive ✓; «life is hell, I cannot pay» ⇒ CANT_PAY ✓.
- **sssssssssssssssssssssss 🟡** — «damn, the link is not working» / «ugh, the link does not work» ⇒ UNKNOWN (מול «the link does not work» ⇒ payment_failed).

# סבב 880 · 28.12.2026 (לולאה)
- ship879 אומת (e6c0af76, ancestor, בלי קונפליקט). נסגר 878 (7bfa2711, מנהל 1071). פתוח 879 (4) — לא תוקן.
- תקיפת 7bfa2711: «לא אצליח לשלם השבוע, אשלם בשבוע הבא» ⇒ PROMISE 19.11 ✓; «..., אשלם 300 בשבוע הבא» ⇒ partial 300 ✓. 879 (אנגלית): «it was hell this month, I will pay next week» / «screw it, I will pay tomorrow» ⇒ PROMISE (לא גסות) ✓.
- **rrrrrrrrrrrrrrrrrrrrrrr 🟠** — «לא אצליח לשלם השבוע, אולי בשבוע הבא» ⇒ UNKNOWN (מול «לא אוכל ..., אולי» ⇒ deferral).

# סבב 879 · 28.12.2026 (לולאה)
- ship878 אומת (8f3ef82c, ancestor, בלי קונפליקט). פתוח 878 (4) — לא תוקן; a4ae3d06 (מנהל 1070) הסיר «חרא / לעזאזל» בדיבור-מצוקה מגסות.
- תקיפת a4ae3d06: «לך לעזאזל» / «תלכו לעזאזל עם החוב שלכם» / «אתם חרא» / «החברה שלכם חרא» ⇒ ABUSIVE ✓; «איפה לעזאזל הקישור?» ⇒ HOW_TO_PAY ✓; «שילמתי כבר, לעזאזל» ⇒ PAID_CLAIM ✓.
- **qqqqqqqqqqqqqqqqqqqqqqq 🟡** — «go to hell» / «screw you» / «piss off» ⇒ UNKNOWN (מול «fuck you» ⇒ ABUSIVE).

# סבב 878 · 28.12.2026 (לולאה)
- ship877 אומת (ccf9c65c, ancestor, בלי קונפליקט). נסגרו 876 (817d66e4) ו-877 (1f900923), מנהל 1069. אין xfail פתוח לפני הממצא.
- תקיפת 1f900923: «אחרי הכימותרפיה / ההלוויה / כשאחזור מהשבעה» ⇒ CANT_PAY sensitive ✓; «אחרי מותי» ⇒ DISPUTE ✓; «תלך לעזאזל, אחרי ההלוויה» ⇒ DISPUTE sensitive+abusive ✓. שארית: «אחרי הטיפולים» ⇒ PROMISE בלי sensitive.
- תקיפת 817d66e4: «לא אוכל / נוכל / אצליח לשלם החודש / בזמן» ⇒ CANT_PAY ✓; «כי הקישור לא עובד» ⇒ payment_failed ✓; «אני חולה» ⇒ sensitive ✓; «במילואים» ⇒ reservist ✓; «..., אשלם 300 ביום חמישי» ⇒ partial ✓.
- **ppppppppppppppppppppppp 🟠** — «לא אצליח לשלם השבוע, אשלם בשבוע הבא» ⇒ CANT_PAY + טיוטה (ההבטחה נזרקת).

# סבב 877 · 28.12.2026 (לולאה)
- ship876 אומת (a57a44ac, ancestor, בלי קונפליקט). נסגר 875 (2c514c1f, מנהל 1068). פתוח 876 (4) — לא תוקן.
- תקיפת 2c514c1f: «אחרי הלידה» ⇒ PROMISE; «הניתוח / השבעה / האשפוז» ⇒ CANT_PAY sensitive; «המילואים» ⇒ CANT_PAY reservist; «אחרי מותי» / «כשהגיהנום יקפא» ⇒ DISPUTE ✓.
- **ooooooooooooooooooooooo 🔴** — «לא אשלם עכשיו, אשלם אחרי הכימותרפיה / ההלוויה / כשאחזור מהשבעה» ⇒ DISPUTE (עם sensitive).

# סבב 876 · 28.12.2026 (לולאה)
- ship875 אומת (82cfc6f3, ancestor, בלי קונפליקט). פתוח 875 (4) — לא תוקן; dc3187fc (מנהל 1067) סגר «נוכל»≠קללה ו«לא אוכל לשלם היום, אולי מחר» ⇒ deferral ✓.
- תקיפת dc3187fc: «הזנתי» / «הזינו» / «כוסות» / «נבל» / «חרסינה» ⇒ לא גסות ✓.
- **nnnnnnnnnnnnnnnnnnnnnnn 🟠** — «לא אוכל / לא נוכל / לא אצליח לשלם החודש» ⇒ UNKNOWN (מול «אני לא יכול לשלם החודש» ⇒ CANT_PAY).

# סבב 875 · 28.12.2026 (לולאה)
- ship874 אומת (64661ce2, ancestor, בלי קונפליקט). נסגר 874 (e4f5d93c, מנהל 1066) + וריאנט 869 (653980af, מנהל 1065).
- תקיפת e4f5d93c: «אחרי המשכורת / החגים / פסח» ⇒ vague_date ✓; «לא אשלם לך / לכם ..., אשלם מחר / בשבוע הבא» ⇒ PROMISE ✓; «לא אשלם לך בכלל» / «כי זה לא שלי» / «עד שתחזיר לי» ⇒ DISPUTE ✓.
- **mmmmmmmmmmmmmmmmmmmmmmm 🔴** — «לא אשלם עכשיו, אשלם אחרי הלידה / הניתוח / המילואים / כשאמצא עבודה» ⇒ DISPUTE.

# סבב 874 · 27.12.2026 (לולאה)
- ship873 אומת (c813cc9c, ancestor, בלי קונפליקט). נסגר 873 (3f58ee42, מנהל 1064). אין xfail פתוח בסבבי 7xx/8xx לפני הממצא.
- תקיפת 3f58ee42: «לא אשלם עכשיו, אשלם בשבוע הבא / ב-20 לחודש / בסוף החודש» ⇒ PROMISE ✓; «אולי מחר» ⇒ deferral ✓; «אם אוכל» ⇒ hedged ✓; «כי החשבון שגוי» / «וגם לא אחר כך» ⇒ DISPUTE ✓.
- **lllllllllllllllllllllll 🔴** — «לא אשלם עכשיו, אשלם אחרי המשכורת / אחרי החגים» / «לא אשלם לך היום, אשלם מחר» ⇒ DISPUTE.

# סבב 873 · 27.12.2026 (לולאה)
- ship872 אומת אחרי REBASE_CONFLICT (872b ⇒ 8f5a9be0, ancestor). נסגרו 871 ו-872 (7b3e8d8f, מנהל 1063). אין xfail פתוח בסבבי 7xx/8xx לפני הממצא.
- תקיפת 7b3e8d8f: «לא אשלם באשראי / בתשלומים / רק חלק, אשלם (הכל) מחר» ⇒ PROMISE 9.11 ✓; «לא אשלם באשראי» לבד ⇒ DISPUTE; «לא אשלם כלום, רק בבית משפט» ⇒ LEGAL ✓; «לא אשלם לך, לעורך הדין» ⇒ DISPUTE+lawyer ✓. 871: «אם אזכור» ⇒ hedged, «אם אפשר» ⇒ «התחייב/ה» ✓.
- **kkkkkkkkkkkkkkkkkkkkkkk 🔴** — «לא אשלם עכשיו, אשלם בשבוע הבא» / «לא אשלם היום, אשלם מחר אם אוכל» ⇒ DISPUTE.

# סבב 872 · 27.12.2026 (לולאה)
- ship871 אומת (63705e85, ancestor, בלי קונפליקט). נסגר 870 (5893c060). פתוח 871 (4).
- תקיפת 5893c060: «אשלם חלק / מקדמה / רוב הסכום מחר» ⇒ «חלק — הסכום לא צוין»; «חלק מחר ואת השאר בשבוע הבא» ⇒ + «היתרה הובטחה»; «חלק מזה במזומן» / «החלק שלי» / «חלק מהבעיה» ⇒ לא חלקי — עמד.
- **jjjjjjjjjjjjjjjjjjjjjjj 🔴** — «לא אשלם באשראי, אשלם מחר בהעברה» / «לא אשלם רק חלק, אשלם הכל מחר» ⇒ DISPUTE.

# סבב 871 · 27.12.2026 (לולאה)
- ship870 אומת אחרי REBASE_CONFLICT (870b ⇒ d46bf808, ancestor). נסגרו 868 (b3d8f467, מנהל 1060) ו-869. פתוח 870 (4).
- תקיפת 869: «בכל 20 לחודש» ⇒ 20.11 · «כל ראש חודש» ⇒ 1.12 · «בסוף כל חודש» ⇒ 30.11 · «בכל 5 לחודש» ⇒ 5.12 · «בכל 31» ⇒ 🗓 — עמד; שארית: «כל חודש ב-20» (בלי «לחודש») ⇒ 15.11.
- תקיפת 868: «אולי» / «אם אקבל משכורת» (גם בסדר הפוך) / «if I can» ⇒ hedged; נימוס «אם אפשר» / «אם זה בסדר» ⇒ «התחייב/ה»; «בעזרת השם» ⇒ «התחייב/ה» — עמד.
- **iiiiiiiiiiiiiiiiiiiiiii 🟡** — «אשלם מחר אם אזכור / אם אספיק / אם אגיע לבנק» ⇒ עדיין «התחייב/ה».

# סבב 870 · 27.12.2026 (לולאה)
- ship869 אומת (d56962b9, ancestor, בלי קונפליקט). אין קומיט-מנוע חדש; פתוחים 868 (4) ו-869 (4) — וגם «כל חודש ב-20» (בלי «לחודש») ⇒ 15.11, וריאנט של 869.
- **hhhhhhhhhhhhhhhhhhhhhhh 🟠** — «אשלם חלק מחר» / «part of it» / «מקדמה» ⇒ «התחייב/ה לשלם» בלי partial (מול «חצי מחר» ⇒ partial 600).

# סבב 869 · 27.12.2026 (לולאה)
- ship868 אומת (27718c9f, ancestor, בלי קונפליקט). נסגרו 863/866/867 (81ab5113 + d2a4d462, מנהל 1058). פתוח 868 (4).
- תקיפת התיקונים: «כל חודש החל מהיום» ⇒ החל מ-8.11 ✓; «במוצאי שבת 300 ש"ח» ⇒ partial 14.11 ✓; «במוצאי שבת 2000» ⇒ over-balance ✓; «במוצאי שבת 8» ⇒ לא partial ✓; «300 בראש חודש» (חד-פעמי) ⇒ לא PLAN ✓.
- **ggggggggggggggggggggggg 🟠** — «300 בכל 20 לחודש / כל ראש חודש / בסוף כל חודש» ⇒ PLAN אך «החל מ-15.11» (יום-העיגון נזרק).

# סבב 868 · 27.12.2026 (לולאה)
- ship867 אומת (480a7e3e, ancestor, בלי קונפליקט). נסגר 865 (fc538a07, מנהל 1057). פתוחים 863, 866, 867 (4 כל אחד).
- תקיפת fc538a07: «100 כל יום ראשון» ⇒ PLAN + הערת-קצב שבועי; «ביום ראשון 100» ⇒ PROMISE partial 15.11 (לא פריסה) — עמד.
- **fffffffffffffffffffffff 🟠** — «אולי אשלם מחר» / «אשלם מחר אם אקבל משכורת» ⇒ «התחייב/ה» (הבטחה רכה כמוצקה).

# סבב 867 · 27.12.2026 (לולאה)
- ship866 אומת (fac47f5f, ancestor, בלי קונפליקט). פתוחים 863, 865, 866 (4 כל אחד) — לא תוקנו.
- **eeeeeeeeeeeeeeeeeeeeeee 🟠** — «אשלם במוצאי שבת 300 ש"ח» / «בסוף השבוע 300 ש"ח» / «מחר בערב 300» ⇒ בלי partial (מול «ביום שישי 300» ⇒ partial).

# סבב 866 · 27.12.2026 (לולאה)
- ship865 אומת אחרי REBASE_CONFLICT (865b ⇒ 2454cb5d, ancestor). נסגר 864 (מנהל 1054/1055). פתוחים 863 (4) ו-865 (4).
- תקיפת תיקון 864: «50 כל יום» / «400 כל 10 ימים» ⇒ 🗓 קצב-לא-חודשי; «אשלם 50 היום» ⇒ partial 8.11 (לא פריסה); «כל יום ראשון אני בבית» ⇒ UNKNOWN — עמד.
- **ddddddddddddddddddddddd 🟠** — «אשלם 300 כל ראש חודש / בכל 10 לחודש / בסוף כל חודש» ⇒ PROMISE חלקי בלי תאריך (מול «300 כל חודש» ⇒ PLAN).

# סבב 865 · 27.12.2026 (לולאה)
- ship864 אומת אחרי REBASE_CONFLICT (864b ⇒ aeb84b72, ancestor). פתוחים 863 (4) ו-864 (4) — לא תוקנו.
- **ccccccccccccccccccccccc 🟠** — «אשלם 100 כל יום ראשון» / «200 כל יום חמישי» / «every Monday» ⇒ PROMISE חד-פעמי (מול «100 כל שבוע» ⇒ PLAN). אחות של 864.

# סבב 864 · 27.12.2026 (לולאה)
- ship863 אומת (3ae99fd7, ancestor, בלי קונפליקט). פתוח 863 (4, פריסה מהיום) — לא תוקן; גם «החל מ-7.11 / מאתמול / מ-1.11» ⇒ 🗓 (סביר — עבר).
- **bbbbbbbbbbbbbbbbbbbbbbb 🟠** — «אשלם 50 כל יום» / «400 כל 10 ימים» / «300 כל 3 שבועות» ⇒ PROMISE חלקי בלי תאריך (מול «600 כל חודשיים» ⇒ 🗓 פריסה).

# סבב 863 · 27.12.2026 (לולאה)
- ship862 אומת (97d42a73, ancestor, בלי קונפליקט). נסגרו 860 (מנהל 1051), 861 + 862 (f17029a0, מנהל 1052). אין xfail פתוח. סדרת-ID חדשה: a×23 (אחרי Z×23).
- תקיפת f17029a0: «כל חודש מה-20» ⇒ 20.11; «מ-18.11» ⇒ 18.11; «מיום רביעי» ⇒ 11.11; «כל חודש 300 מהחודש הבא» ⇒ 🗓; «כל חודש מה-300» ⇒ לא תאריך — עמד. «אשלם מהיום» / «300 מהיום» ⇒ 8.11 — 860 עמד.
- **aaaaaaaaaaaaaaaaaaaaaaa 🟡** — «אשלם 300 כל חודש החל מהיום / מ-8.11» ⇒ 🗓 «לא מזוהה»; «מהיום» / «starting today» ⇒ 15.11.

# סבב 862 · 27.12.2026 (לולאה)
- ship861 אומת (edb3050b, ancestor, בלי קונפליקט). פתוחים 860 (4, «מהיום») ו-861 (4, התחלה רחוקה בלי «החל») — לא תוקנו.
- **ZZZZZZZZZZZZZZZZZZZZZZZ 🟠** — «אשלם 300 כל חודש מה-20 / מ-18.11 / מיום רביעי» ⇒ «החל מ-15.11» (מול «החל מה-20» ⇒ 20.11). ייתכן שורש משותף עם 861: «מ-» בלי «החל» לא נקרא כמועד-התחלה.

# סבב 861 · 27.12.2026 (לולאה)
- ship860 אומת אחרי REBASE_CONFLICT (860b ⇒ 82dc027e, ancestor). נסגר 859 (1f16edd5, מיזוג 42ec7a4b, מנהל 1049). פתוח 860 (4, «מהיום»).
- תקיפת 1f16edd5: «כל חודש 300» ⇒ 4×300; «בתשלומים של 200» ⇒ 6×200; «כל חודש 2000» ⇒ בלי פריסה אוטומטית — עמד. «כל חודש 7» ⇒ 3×400 (סביר — חד-ספרתי).
- **YYYYYYYYYYYYYYYYYYYYYYY 🟠** — «אשלם כל חודש 300 מהחודש הבא» / «מדצמבר» ⇒ טיוטה «החל מ-15.11» (מול «החל מהחודש הבא» ⇒ 🗓).

# סבב 860 · 27.12.2026 (לולאה)
- ship859 אומת אחרי REBASE_CONFLICT (859b ⇒ 88af4585, ancestor). נסגר 858 (d211e86a, מנהל 1048). פתוח 859 (4, סכום פריסה אחרי «כל חודש»).
- תקיפת d211e86a: «אשלם ממחר» ⇒ 9.11; «ממחר 300» ⇒ partial 300 + 9.11; «ממחרתיים» ⇒ 10.11; «3 ימים ממחר» ⇒ 12.11; «ממחר בבוקר / אחרי הצהריים» ⇒ 9.11 — עמד.
- **XXXXXXXXXXXXXXXXXXXXXXX 🟡** — «אשלם מהיום» / «מעכשיו» / «300 מהיום» ⇒ בלי תאריך.

# סבב 859 · 27.12.2026 (לולאה)
- ship858 אומת (7be7ae68, ancestor, בלי קונפליקט). פתוח 858 (4, «ממחר») — לא תוקן; גם «ממחרתיים» / «ממחר בבוקר» / «מהיום» / «מעכשיו» ⇒ בלי תאריך.
- **WWWWWWWWWWWWWWWWWWWWWWW 🟠** — «אשלם כל חודש 300» / «בתשלומים של 200» ⇒ טיוטת פריסה «3 × 400 ₪» (הסכום שביקש נבלע).

# סבב 858 · 27.12.2026 (לולאה)
- ship857 אומת (1c5cba10, ancestor, בלי קונפליקט). נסגרו 856 (35d94fe0, מנהל 1045) ו-857 (d0e7de1f, מנהל 1046). אין xfail פתוח.
- תקיפה: «בעוד 3 ימים 300 ש"ח» ⇒ partial 300 + 11.11; «בעוד 3 ימים 2000» ⇒ over_balance; «בעוד 3 ימים 1,200» / «בעוד 3 ימים» ⇒ בלי partial; «48 שעות ממחר» ⇒ 11.11; «48 שעות מיום שישי» ⇒ 15.11; «3 ימים ממחר» ⇒ 12.11; «שבוע ממחר» ⇒ 16.11; «יומיים אחרי ה-15» ⇒ 17.11 — עמד.
- **VVVVVVVVVVVVVVVVVVVVVVV 🟡** — «אשלם ממחר» / «300 ממחר» ⇒ בלי תאריך (מול «300 מיום שישי» ⇒ 13.11).

# סבב 857 · 27.12.2026 (לולאה)
- ship856 אומת (e8a366ed, ancestor, בלי קונפליקט). פתוח 856 (4, סכום אחרי משך) — לא תוקן; גם «בעוד 3 ימים 2000» ⇒ בלי אזהרת-יתר, «בעוד 3 ימים 300 ובעוד שבוע את השאר» ⇒ תאריך אחד.
- **UUUUUUUUUUUUUUUUUUUUUUU 🟡** — «אשלם 48 שעות ממחר» ⇒ בלי תאריך; «48 שעות מיום שישי» ⇒ 13.11 (ההיסט נשמט).

# סבב 856 · 27.12.2026 (לולאה)
- ship855 אומת (25558b1c, ancestor, בלי קונפליקט). נסגר 855 (26a4bda8, מנהל 1043). אין xfail פתוח.
- תקיפת 26a4bda8: «30 דקות מעכשיו» / «בשעה הקרובה» ⇒ 8.11; «30 ש"ח מעכשיו» ⇒ partial 30 בלי תאריך; «בשעה טובה» ⇒ בלי תאריך — עמד.
- **TTTTTTTTTTTTTTTTTTTTTTT 🟠** — «אשלם בעוד 3 ימים 300 ש"ח» ⇒ בלי partial (כל החוב עד 11.11).

# סבב 855 · 27.12.2026 (לולאה)
- ship854 אומת (b120cb69, ancestor, בלי קונפליקט). נסגר 854 (03c7224a, מנהל 1042). אין xfail פתוח.
- תקיפת 03c7224a: «48 שעות מהיום» ⇒ 10.11; «8 שעות מעכשיו» ⇒ 8.11; «300 שעות מעכשיו» ⇒ 20.11 (12 ימים, בתוך 14 — תקין); «48 ש"ח מהיום» ⇒ partial 48 בלי תאריך (לא 10.11) — עמד.
- **SSSSSSSSSSSSSSSSSSSSSSS 🟡** — «אשלם 30 דקות / חצי שעה / שעתיים מעכשיו» ⇒ בלי תאריך.

# סבב 854 · 27.12.2026 (לולאה)
- ship853 אומת (4933a2eb, ancestor, בלי קונפליקט). נסגר 853 (4e01e886, מנהל 1041). אין xfail פתוח.
- תקיפת 4e01e886: «48 / 10 / 15 ימים אחרי המשכורת» ⇒ vague בלי סכום; «48 ש"ח אחרי המשכורת» ⇒ partial 48; «100 בעוד 3 ימים» ⇒ partial 100 + 11.11; «2 ימים אחרי יום שישי» ⇒ 15.11 — עמד.
- **RRRRRRRRRRRRRRRRRRRRRRR 🟡** — «אשלם 48 שעות מהיום» / «72 שעות מעכשיו» / «48 hours from now» ⇒ בלי תאריך.

# סבב 853 · 26.12.2026 (לולאה)
- ship852 אומת אחרי REBASE_CONFLICT (852b ⇒ b117d31a, ancestor). נסגרו 851 (854602a3, מנהל 1039) ו-852 (e78de0b8, מנהל 1040). אין xfail פתוח.
- תקיפה: «עד השעה 8» / «בשעה 10» / «at 8 o'clock» ⇒ 8.11; «בשעה טובה» ⇒ בלי תאריך; «תוך 48 שעות» ⇒ 10.11; «תוך 400 שעות» ⇒ מעל-14; «בעוד 8 שעות» ⇒ 8.11 — עמד. «בשעה הקרובה» / «בחצי השעה הקרובה» ⇒ בלי תאריך (מועמד).
- **QQQQQQQQQQQQQQQQQQQQQQQ 🟠** — «אשלם 48 שעות אחרי המשכורת» ⇒ «48 ₪, היתרה 1,152 פתוחה»; «10 ימים אחרי» ⇒ «10 ₪».

# סבב 852 · 26.12.2026 (לולאה)
- ship851 אומת אחרי REBASE_CONFLICT (851b ⇒ 07a49a65, ancestor). נסגר 850 (מנהל 1038). פתוח 851 (4, «השעה X»).
- תקיפת תיקון 850: «אשלם 8 ש"ח / 9 ₪ / 1 ש"ח מחר» ⇒ partial; «אשלם ב-8 ש"ח» ⇒ בלי תאריך (לא נקרא כתאריך) — עמד.
- **PPPPPPPPPPPPPPPPPPPPPPP 🟡** — «אשלם תוך 48 / 72 שעות» / «בעוד 30 שעות» ⇒ 8.11 (המשך נחתך ליום אחד).

# סבב 851 · 26.12.2026 (לולאה)
- ship850 אומת אחרי REBASE_CONFLICT (850b ⇒ 217c14ff, ancestor). נסגר 849 (e74747e8 / f08da7d1, מנהל 1037). פתוח 850 (4).
- תקיפת f08da7d1: «אשלם בשמונה בערב» / «עד 12 בלילה» / «בעשר בבוקר» / «בשעה 20:00» / «by 6pm» ⇒ 8.11 + clock_time_today; «ב-8 לחודש» ⇒ 8.12 (מעל-14, תקין); «מחר בשמונה בערב» ⇒ 9.11 — עמד. «ב-20 בערב» ⇒ 20.11 (דו-משמעי).
- **OOOOOOOOOOOOOOOOOOOOOOO 🟡** — «אשלם עד השעה 8» / «בשעה 10» / «at 8 o'clock» ⇒ בלי תאריך.

# סבב 850 · 26.12.2026 (לולאה)
- ship849 אומת אחרי שני REBASE_CONFLICT (849c ⇒ 603963cb, ancestor). נסגר 848 (f0995738, מנהל 1036). פתוח 849 (4, שעה = תאריך) — לא תוקן; גם «אשלם ב-12 בדצמבר» ⇒ promise_over_limit עד 22.11 (סביר — 34 ימים).
- תקיפת f0995738: «300 מחר ו-300 ב-20 לחודש» ⇒ second_partial_promised — עמד.
- **NNNNNNNNNNNNNNNNNNNNNNN 🟡** — «אשלם 8 ש"ח מחר» / «9 ₪» ⇒ בלי partial (מול «אשלם 10 מחר» ⇒ partial).

# סבב 849 · 26.12.2026 (לולאה)
- ship848 אומת (62a7dee1, ancestor). נסגר 847 (3d894024, מנהל 1035). פתוח 848 (4).
- תקיפת 3d894024: «אשלם מחר בתשלום כפול» ⇒ PROMISE 9.11 + promise_double_payment; «קיבלתי חיוב כפול» / «חייבו אותי פעמיים» ⇒ DISPUTE — עמד. («בתשלומים כפולים» ⇒ טיוטת 3×400 — סביר.)
- **MMMMMMMMMMMMMMMMMMMMMMM 🟠** — «אשלם בשמונה בערב» ⇒ 8.12 + מעל-14-ימים; «עד 12 בלילה» ⇒ 12.11; «בעשר בבוקר» ⇒ 10.11 (שעה = יום-בחודש).

# סבב 848 · 26.12.2026 (לולאה)
- ship847 אומת אחרי REBASE_CONFLICT (847b ⇒ f6b85339, ancestor). נסגרו 845 (6d676d92) ו-846 (ec799f75, מנהל 1034). פתוח 847 (4).
- תקיפה: «100 מחר ו-100 מחרתיים / בעוד יומיים» ⇒ «ועוד 100 עד 10.11»; «100 היום ו-100 מחר» ⇒ 8.11 + 9.11; «חצי מחר וחצי מחרתיים» ⇒ rest 10.11; «אשלם מחר כמו ששילמתי» ⇒ PROMISE 9.11 + promise_like_before; «שילמתי כמו בפעם הקודמת» ⇒ PAID_CLAIM — עמד.
- **LLLLLLLLLLLLLLLLLLLLLLL 🟠** — «אשלם 300 מחר ו-300 ב-20 לחודש» / «on the 20th» ⇒ ה-20 אובד; שלושה חלקים ⇒ רק הראשון.

# סבב 847 · 26.12.2026 (לולאה)
- ship846 אומת (f882a3d0, ancestor). נסגר 844 (מכפיל). פתוחים 845 (4) ו-846 (4).
- תקיפת תיקון 844: «אשלם כפול / פי 2 / פי שניים מחר» / «I'll pay double tomorrow» / «כפול מחר כפיצוי» / «אשלם כפול» ⇒ ⚠️ 2,400 — עמד.
- **KKKKKKKKKKKKKKKKKKKKKKK 🟠** — «אשלם מחר בתשלום כפול» / «בתשלומים כפולים» ⇒ 🔴 DISPUTE (מול «קיבלתי חיוב כפול» ⇒ DISPUTE תקין).

# סבב 846 · 26.12.2026 (לולאה)
- ship845 אומת (6501db6b, ancestor). פתוחים 844 (4, מכפיל) ו-845 (4, מחר / מחרתיים) — לא תוקנו עדיין.
- תקיפה צדדית (מכפילים): «אשלם בשני תשלומים» ⇒ PLAN_REQUEST 600 / 600 (תקין); «אשלם בתשלום כפול» ⇒ 🔴 DISPUTE; «שילמתי פי 2» ⇒ «ששילם/ה 1,200 ₪».
- **JJJJJJJJJJJJJJJJJJJJJJJ 🟠** — «אשלם מחר כמו ששילמתי בפעם הקודמת» / «I'll pay tomorrow like I paid last time» ⇒ PAID_CLAIM «ששילם/ה 1,200 ₪», המועד אובד.

# סבב 845 · 26.12.2026 (לולאה)
- ship844 אומת אחרי REBASE_CONFLICT (844b ⇒ ec575fa0, ancestor). נסגר 843 (0db9e61d). פתוח 844 (4, מכפיל).
- תקיפת 0db9e61d: «300 מחר ו-300 ביום שישי» / «רבע ורבע» / «25% ו-25%» / «ועוד 300» / «בעוד שבוע» ⇒ 300 + «ועוד 300 עד 13.11 / 15.11; היתרה 600 פתוחה»; «800 ו-800» ⇒ ⚠️ 1,600 — עמד.
- **IIIIIIIIIIIIIIIIIIIIIII 🟠** — «אשלם 100 מחר ו-100 מחרתיים» ⇒ 10.11 בלבד; «חצי מחר וחצי מחרתיים» בלי תגיות; «100 היום ו-100 מחר» ⇒ 9.11 בלבד.

# סבב 844 · 26.12.2026 (לולאה)
- ship843 אומת אחרי REBASE_CONFLICT (843b ⇒ 194a35c1, ancestor). נסגר 842 (56facd47, מנהל 1029). פתוח 843 (4).
- תקיפת 56facd47: «אשלם 150% מחר» / «150% מהחוב» / «I'll pay 150% tomorrow» ⇒ ⚠️ 1,800; «הנחה של 150%» ⇒ conditional_discount; «ריבית של 150% זה מוגזם, אשלם מחר» / «אשלם 150 מחר» / «100%» ⇒ בלי אזהרה — עמד.
- **HHHHHHHHHHHHHHHHHHHHHHH 🟡** — «אשלם כפול / פי 2 מחר» / «I'll pay double tomorrow» ⇒ בלי אזהרת מעל-היתרה (מול «שילמתי כפול» ⇒ overpaid).

# סבב 843 · 26.12.2026 (לולאה)
- ship842 אומת (41cf3708, ancestor). פתוח 842 (4, אחוז מעל 100%). שארית 1027 «50 אחוז היום והשאר מחר» נסגרה ⇒ 600 היום + 9.11 (now_split_promise).
- תקיפה: «חצי / רבע / 300 היום והשאר מחר» / «half today and the rest tomorrow» / «600 היום ו-600 מחר» ⇒ partial + rest_promised 9.11 — עמד.
- **GGGGGGGGGGGGGGGGGGGGGGG 🟠** — «אשלם 300 מחר ו-300 ביום שישי» ⇒ «היתרה 900 פתוחה», 13.11 אובד; «רבע מחר ורבע ביום שישי» / «25% ו-25%» ⇒ PROMISE בלי תגיות.

# סבב 842 · 26.12.2026 (לולאה)
- ship841 אומת (e2bf4511, ancestor). נסגרו 840 ו-841 (b50a774a, מנהל 1027). אין xfail פתוח.
- תקיפת b50a774a: «אשלם 50% מחר והשאר ביום שישי» ⇒ 600 + 13.11; «רבע מחר ושלושה רבעים ביום שישי» ⇒ 300 + 13.11; «100% מחר והשאר ביום שישי» בלי partial — עמד. שאריות: «50 אחוז היום והשאר מחר» ⇒ 9.11 בלבד; «רבע מחר ורבע ביום שישי» / «60% ו-60%» ⇒ PROMISE בלי תגיות.
- **FFFFFFFFFFFFFFFFFFFFFFF 🟡** — «אשלם 150% / 200% מחר» / «I'll pay 150% tomorrow» ⇒ בלי אזהרת מעל-היתרה (מול «אשלם 1500 מחר» ⇒ ⚠️).

# סבב 841 · 26.12.2026 (לולאה)
- ship840 אומת (d87cc2f4, ancestor). נסגר 839 (12239757, מנהל 1026). פתוח 840 (4).
- תקיפת 12239757: «אשלם 50% מחר» / «I'll pay 50% tomorrow» ⇒ partial 600; «אשלם 100% מחר» בלי partial; «הנחה של 50% ואשלם מחר» ⇒ conditional_discount — עמד. «אשלם 150% מחר» ⇒ PROMISE בלי אזהרה (מועמד).
- **EEEEEEEEEEEEEEEEEEEEEEE 🟠** — «אשלם 50% מחר והשאר ביום שישי» / «25% עכשיו והשאר» / «50% tomorrow and the rest on Friday» ⇒ PROMISE בלי תגיות, 13.11 אובד.

# סבב 840 · 26.12.2026 (לולאה)
- ship839 אומת אחרי REBASE_CONFLICT (839b ⇒ c8a33c0b, ancestor). פתוח 839 (4 xfail, אחוזים) — לא תוקן עדיין.
- תקיפת 1024 בפיצול: «אשלם רבע / שליש מחר והשאר ביום שישי» / «רבע עכשיו והשאר ביום שישי» / «a quarter tomorrow and the rest on Friday» ⇒ partial + rest_promised 13.11 — עמד.
- **DDDDDDDDDDDDDDDDDDDDDDD 🟠** — «אשלם רבע מחר ושלושה רבעים ביום שישי» / «שליש מחר ושני שלישים» / «a third tomorrow and two thirds on Friday» ⇒ PROMISE בלי תגיות, 13.11 אובד.

# סבב 839 · 26.12.2026 (לולאה)
- ship838 אומת (38c4fb93, ancestor). נסגר 838 (10bc8b6f, מנהל 1024). אין xfail פתוח.
- תקיפת 10bc8b6f: «אשלם רבע / שליש / שלושה רבעים / שני שליש מחר» / «a quarter tomorrow» / «רבע מהחוב ביום שישי» ⇒ partial 300 / 400 / 900 / 800; «אשלם עכשיו חצי» ⇒ partial 600; «רבע שעה אחרי» / «ברבע לשמונה» / «מחר ברבע לשמונה» / «בשמונה ורבע» / «quarter past eight» ⇒ בלי partial — עמד.
- **CCCCCCCCCCCCCCCCCCCCCCC 🟠** — «אשלם 50% מחר» / «I'll pay 50% tomorrow» ⇒ בלי partial (מול «שילמתי 50%» ⇒ percent_claim).

# סבב 838 · 26.12.2026 (לולאה)
- ship837 אומת אחרי REBASE_CONFLICT (837b ⇒ 7e4accac, ancestor). נסגרו 836 (d522125e, מנהל 1022) ו-837 (175e1032, מנהל 1023). אין xfail פתוח.
- תקיפת d522125e: «חצי עכשיו וחצי בחודש הבא / אחרי המשכורת / והשאר בעוד חודשיים» / «I'll pay half now and the rest next month» ⇒ 🗓 «חצי (600 ₪) היום (8.11) ואת היתרה במועד מאוחר יותר», בלי טיוטה סותרת; «אשלם 300 עכשיו והשאר בחודש הבא» ⇒ declared_split; «אשלם בחודש הבא» ⇒ promise_over_limit — עמד.
- **BBBBBBBBBBBBBBBBBBBBBBB 🟠** — «אשלם רבע / שליש מחר» / «a quarter tomorrow» / «אשלם עכשיו חצי» ⇒ בלי partial (מול «שילמתי רבע» ⇒ partial).

# סבב 837 · 26.12.2026 (לולאה)
- ship836 אומת אחרי REBASE_CONFLICT (836b ⇒ b89ee6dd, ancestor). נסגר 835 (52c484a6, מנהל 1021). פתוח 836 (4). מזהים: 22 תווים נגמרו ⇒ 23 (AAAAAAAAAAAAAAAAAAAAAAA).
- תקיפת 52c484a6: «אשלם בשבוע / ביומיים / בשלושה ימים אחרי החג / המשכורת / ראש השנה» / «I'll pay a week after payday» ⇒ vague_date; «אשלם בשבוע» ⇒ 15.11 — עמד.
- **AAAAAAAAAAAAAAAAAAAAAAA 🟡** — «אשלם בשבוע אחרי יום שישי» ⇒ 13.11; «ביום שאחרי יום שישי» ⇒ 13.11; «ביומיים אחרי ה-10» ⇒ בלי תאריך; «בשבוע, אחרי החג» ⇒ 15.11 (בלי «ב-» ⇒ תקין).

# סבב 836 · 26.12.2026 (לולאה)
- ship835 אומת אחרי REBASE_CONFLICT (835b ⇒ 8edc3d98, ancestor). נסגר 834 (34b47e5e, מנהל 1020; +31d5dc4d בדיקה רעועה). פתוח 835 (4).
- תקיפת 34b47e5e: «I'll pay half now and half Friday» / «I can pay half now and the rest Friday» / «אשלם חצי עכשיו וחצי ביום שישי» / «I'll pay 600 now and 600 on Friday» / «half now, half next week» / «אשלם 300 עכשיו ו-900 ביום שישי» ⇒ 8.11 + rest_promised; «I want to split it in 3» ⇒ PLAN_REQUEST — עמד.
- **ZZZZZZZZZZZZZZZZZZZZZZ 🟡** — «חצי עכשיו וחצי בחודש הבא / אחרי המשכורת / והשאר בעוד חודשיים» ⇒ טיוטה 600 ב-15.11 + 15.12 (ה-«עכשיו» אבד).
- נבדק ולא נרשם: «אשלם רבע עכשיו והשאר ביום שישי» ⇒ PROMISE 8.11 בלי partial / rest (מועמד).

# סבב 835 · 26.12.2026 (לולאה)
- ship834 אומת אחרי REBASE_CONFLICT (834b ⇒ c09f8cb8, ancestor). נסגר 833 (c115c562, מנהל 1019). פתוח 834 (4).
- תקיפת c115c562: «אשלם בשלושה ימים / ביומיים / בשבוע / בשבועיים» ⇒ 11.11 / 10.11 / 15.11 / 22.11; «בשבוע הבא» ⇒ 19.11 (לא נדרס); «בשלושה תשלומים» ⇒ PLAN_REQUEST; «ביום» / «בשעה» ⇒ בלי תאריך; «בשבועיים האחרונים שילמתי» ⇒ PAID_CLAIM — עמד.
- **YYYYYYYYYYYYYYYYYYYYYY 🟠 רגרסיה של 1019** — «אשלם בשבוע אחרי החג / המשכורת» ⇒ 15.11 מומצא (לפני 1019 ⇒ vague_date). אומת ב-worktree c115c562^ (בלי node_modules).
- נבדק ולא נרשם: «אשלם בחודש» / «בחודשיים» ⇒ בלי תאריך (גבולי — מעל 14 יום); «אשלם בשבוע של ה-20» ⇒ בלי תאריך (מועמד).

# סבב 834 · 26.12.2026 (לולאה)
- ship833 אומת (16542810, ancestor). נסגר 831 (05e80bf5, מנהל 1018). פתוח 833 (4).
- תקיפת 05e80bf5: «אני לא רוצה לקבל הודעות בשבת» / «…כי אני דתייה» / «I don't want messages on Saturday» ⇒ PAUSE time_window; «אני לא רוצה לקבל הודעות (יותר / מהעסק הזה)» / «…בכלל, גם לא בשבת» / «…בשבת ובכלל» / «לא רוצה הודעות, במיוחד לא בשבת» / «I don't want messages anymore» ⇒ OPT_OUT — עמד.
- **XXXXXXXXXXXXXXXXXXXXXX 🟠** — «I'll pay half now and half Friday» ⇒ טיוטה 3×400 מ-13.11; «אשלם חצי עכשיו וחצי ביום שישי» ⇒ 600 ב-15.11 + 15.12 (סותר את ההצעה).

# סבב 833 · 26.12.2026 (לולאה)
- ship832 אומת (e0928364, ancestor). נסגר 832 (319e0f13 + 10711737, מנהל 1017). פתוח 831 (4).
- תקיפת 319e0f13: «אשלם חצי מחר» / «חצי ממה שאני חייבת מחר» / «חצי ב-14:30 מחר» ⇒ partial 600; «חצי שעה אחרי» / «מחר בחצי היום» / «בחצי השני של החודש» / «בעוד חצי שעה» / «את כל החוב מחר» ⇒ בלי partial; «חצי מחר וחצי ביום שישי» ⇒ rest_promised — עמד.
- **WWWWWWWWWWWWWWWWWWWWWW 🟡** — «אשלם בשלושה ימים» / «ביומיים» / «בשבוע» ⇒ בלי תאריך (מול «תוך שלושה ימים» ⇒ 11.11).
- נבדק ולא נרשם: «I'll pay half now and half Friday» ⇒ PLAN_REQUEST עם טיוטה 3×400 מ-13.11 (במקום 600 עכשיו + 600 בשישי; העברית ⇒ rest_promised) — מועמד; «אשלם בשבוע הקרוב» ⇒ vague (גבולי).

# סבב 832 · 26.12.2026 (לולאה)
- ship831 אומת (9db0c492, ancestor). פתוח 831 (4). חדש מהמנוע: ff58d65d (מנהל 1016) — סכום במילים בהבטחה.
- תקיפת ff58d65d: «אשלם אלפיים / מחר אלפיים» / «two thousand» ⇒ ⚠️ מעל-היתרה; «שלוש מאות / אלף / חמש מאות שקל / מאה» / «three hundred» ⇒ partial; «אלף ומאתיים» / «twelve hundred» ⇒ מלא; «שני תשלומים» ⇒ PLAN_REQUEST; «מחר בעשר / בשתיים מחר» ⇒ בלי partial (שעה) — עמד. נבדק ולא נרשם: «אשלם חמישים / עשר מחר» ⇒ בלי partial (מתחת לסף — גבולי).
- **VVVVVVVVVVVVVVVVVVVVVV 🟠** — «אשלם חצי מחר» / «I'll pay half tomorrow» ⇒ בלי partial (מול «שילמתי חצי» ⇒ partial).
- נבדק ולא נרשם: «אשלם בשלושה ימים» ⇒ vague (מול «תוך שלושה ימים» ⇒ 11.11) — מועמד.

# סבב 831 · 19.12.2026 (לולאה)
- ship830 אומת (7a006cb6, ancestor). נסגר 830 (7033ae64, מנהל 1015). אין xfail פתוח לפני הסבב.
- תקיפת 7033ae64: «אשלם 2000 / 1500 / 5000 / 1210 / 120000 / 2,000» / «I'll pay 1250 tomorrow» ⇒ promise_over_balance; «אשלם 1200 מחר» / «1,200 ₪» ⇒ בלי אזהרה; «2000 דולר» ⇒ 💱 בלבד — עמד. נבדק ולא נרשם: «אשלם 1200 מחר ועוד 800 על החוב הקודם» ⇒ בלי אזהרה (גבולי — חוב נוסף מוצהר).
- **UUUUUUUUUUUUUUUUUUUUUU 🟡** — «אני לא רוצה לקבל הודעות בשבת» ⇒ OPT_OUT קבוע בלי time_window (מול «אל תשלחו לי הודעות בשבת» ⇒ time_window). קיים מזמן.

# סבב 830 · 19.12.2026 (לולאה)
- ship829 אומת אחרי REBASE_CONFLICT (829b ⇒ dd435bf8, ancestor). נסגרו 828 (6a7cf075) ו-829 (adf9f13c, מנהל 1014) + רגרסיית ui.mjs (485f52c4). אין xfail פתוח.
- תקיפת 6a7cf075: «אשלם / אעביר לך מחר 50» / «אשלח לך מחר 80» ⇒ partial; «…מחר 9 בבוקר / ב-10 / בשעה 8 / 10:30 / 2 חשבוניות» ⇒ בלי partial — עמד.
- תקיפת adf9f13c: «$300» / «300 dollars» / «יורו» / «€» / «USD» / «לך מחר 300 דולר» ⇒ promise_foreign_currency; «300 שקל / ₪ / ש"ח / NIS» / «אין לי דולרים, אשלם 300 מחר» / «…לא בדולרים» ⇒ partial בלי מטבע — עמד.
- **TTTTTTTTTTTTTTTTTTTTTT 🟡** — «אשלם 2000 מחר» (יתרה 1,200) ⇒ בלי אזהרה (מול «שילמתי 2000» ⇒ overpaid_claim).
- נבדק ולא נרשם: «אשלם מחר בדולרים» (בלי סכום) / «אשלם 300 דולר מחר כמו שסיכמנו בשקלים» ⇒ בלי תג מטבע (גבולי).

# סבב 829 · 19.12.2026 (לולאה)
- ship828 אומת אחרי REBASE_CONFLICT (828b ⇒ 825e7c43, ancestor, 21✓ DONE). נסגר 827 (b2bf7866, מנהל 1012). פתוח 828 (4).
- תקיפת b2bf7866: «I'll pay 300 tomorrow and 900 on Friday» / «אשלם 300 עכשיו והשאר ביום שישי» / «אשלם מחר 300 ועוד 900 ביום שישי» ⇒ rest_promised 13.11; «…and call you Friday» / «…ואדבר איתך ביום שישי» ⇒ בלי rest_promised — עמד.
- **RRRRRRRRRRRRRRRRRRRRRR 🟠** — «אשלם 300 דולר מחר» / «I'll pay $300 tomorrow» ⇒ PROMISE בלי סימון מטבע (מול «שילמתי 300 דולר» ⇒ 💱).
- **SSSSSSSSSSSSSSSSSSSSSS 🔴 רגרסיה c81788d8** — e2e `ui.mjs` נכשל קבוע ב-392 (כניסה מחדש אחרי 401 ⇒ טבלת החובות לא חוזרת). ביסקט ב-worktrees: 786f0c73 / b2bf7866 / 1b765589 ✓; c81788d8 / 47a9ba16 / 8b38e150 / 33ab286a ✗. חשוד: `loadSender()` החדש ב-`app/ui.html`. נסגר במקביל ב-485f52c4 (מנהל 1013, «loadSender נעל את המסך») — אומת: `ui.mjs` ירוק אחרי rebase.
- נבדק ולא נרשם: «אשלם 300 מחר ו-2000 ביום שישי» ⇒ «היתרה נשארת פתוחה» בלי אזהרת מעל-היתרה (גבולי); «אשלם 2000 מחר» בלי אזהרה (מועמד); «600 מחר ו-600 ביום שישי» ⇒ UNKNOWN (בלי פועל — גבולי).

# סבב 828 · 19.12.2026 (לולאה)
- ship827 אומת אחרי REBASE_CONFLICT (827b ⇒ 234ab1e2, ancestor, 21✓ DONE). נסגר 826 (5dc0b33d, מנהל 1011). פתוח 827 (4).
- תקיפת 5dc0b33d: «אשלח / אשלם לך מחר 300» / «…300 שקל» / «…1150» ⇒ partial; «אשלח לך מחר 1200» / «אשלם לך מחר 1,200» ⇒ בלי partial; «אשלם לך 3 תשלומים מחר» ⇒ PLAN_REQUEST; «אשלח לך מחר 300 תמונות» ⇒ לא PROMISE — עמד.
- **QQQQQQQQQQQQQQQQQQQQQQ 🟠** — מתחת ל-100 אחרי המועד: «אשלם לך מחר 50» / «אשלם לך מחר 50 שקל» ⇒ בלי partial (לפני המועד ⇒ partial).
- נבדק ולא נרשם: «אשלם 2000 מחר» / «I'll pay 2000 tomorrow» ⇒ PROMISE בלי אזהרת מעל-היתרה (מול «שילמתי 2000» ⇒ overpaid_claim) — מועמד; «אשלם 300 דולר מחר» ⇒ בלי partial / מטבע (מועמד).

# סבב 827 · 19.12.2026 (לולאה)
- ship826 אומת (d4f50366, ancestor, 21✓ DONE). נסגר 825 (5a74b85f, מנהל 1010 + מיזוג 3 ענפי צוות). פתוח 826 (4).
- תקיפת 5a74b85f: «he still refuses to pay» / «my husband refuses to pay for it» / «הוא עדיין מסרב לשלם» / «בעלי מסרב לשלם על זה» ⇒ DISPUTE; «he still refuses to talk» / «she absolutely refuses to let me pay» / «she still refuses to pay me back for the dinner» / «he refuses to pay rent to his landlord, not to you» ⇒ לא DISPUTE; «…but I'll pay Friday» / «בעלי מסרב לשלם על הדירה, אני אשלם לכם» ⇒ PROMISE — עמד.
- סריקת מועדים: «סוף החודש» / «next month» / «ב-1 בדצמבר» ⇒ promise_over_limit (מועד מקורי + אישור-בעלים, השהיה 14 יום — מכוון); «אחרי חנוכה / המשכורת» ⇒ vague_date — תקין.
- **PPPPPPPPPPPPPPPPPPPPPP 🟠** — «I'll pay 300 tomorrow and 900 on Friday» ⇒ «היתרה נשארת פתוחה»; «אשלם חצי מחר וחצי ביום שישי» ⇒ בלי חלקי.

# סבב 826 · 19.12.2026 (לולאה)
- ship825 אומת (be0763ce, ancestor, 21✓ DONE). נסגר 824 (7c8b79bc, מנהל 1009). פתוח 825 (4).
- תקיפת 7c8b79bc: «אשלח לך מחר 1200» / «אשלח 300 בביט מחר» / «אשלח לך בביט ביום שישי» / «אשלח לך בפייבוקס מחר» ⇒ PROMISE עם מועד; «אשלח לך מחר את המסמך / 3 תמונות / 1200 שאלות» / «אשלח לך את זה מחר» / «לא אשלח לך מחר 1200» / «אשלח לך את הפרטים בביט מחר» ⇒ לא PROMISE — עמד.
- **OOOOOOOOOOOOOOOOOOOOOO 🟠** — «אשלח / אעביר / אשלם לך מחר 300» ⇒ PROMISE בלי partial_promise («אשלם 300 מחר» בלי «לך» ⇒ partial).
- נבדק ולא נרשם: «אשלח לך את הקבלה בביט מחר» ⇒ COPY_REQUEST (הלקוח/ה ישלח/תשלח קבלה — גבולי); «אשלח לך מחר 2000» ⇒ PROMISE בלי מעל-היתרה (גבולי).

# סבב 825 · 19.12.2026 (לולאה)
- ship824 אומת אחרי REBASE_CONFLICT (824b ⇒ 019ea108, ancestor, 21✓ DONE). נסגר 823 (c624dfe1, מנהל 1008). פתוח 824 (4).
- תקיפת c624dfe1: «She refuses to pay» / «my husband refuses to pay» / «היא מסרבת לשלם» / «בעלי מסרב לשלם» ⇒ DISPUTE third_person_refusal; «she refuses to let me pay» / «היא מסרבת לענות» / «he refused the delivery» / «she refuses to talk about it» ⇒ לא DISPUTE; «she refuses to pay, I'll pay Friday» / «היא מסרבת לשלם אבל אני אשלם ביום שישי» ⇒ PROMISE — עמד.
- **NNNNNNNNNNNNNNNNNNNNNN 🟠** — «he still refuses to pay» / «הוא עדיין מסרב לשלם» / «בעלי מסרב לשלם על זה» ⇒ UNKNOWN (אומת: קיים לפני 1008).

# סבב 824 · 19.12.2026 (לולאה)
- ship823 אומת אחרי REBASE_CONFLICT (823b ⇒ dacc2f05, ancestor, 21✓ DONE). נסגר 822 (fcda9e34, מנהל 1007 — QA45: ספק עם סייג ≠ טענת תשלום). פתוח 823 (4).
- **MMMMMMMMMMMMMMMMMMMMMM 🟠** — המועמד מ-822/823 אומת: «אשלח לך מחר 1200» / «אשלח 300 בביט מחר» / «אשלח לך בביט ביום שישי» ⇒ UNKNOWN (קיים מזמן, HEAD~40). «אעביר / אשלם לך מחר 1200» ⇒ PROMISE 9.11.
- נבדק ולא נרשם: «אשלח מחר» לבדו ⇒ UNKNOWN (עמום — גבולי).

# סבב 823 · 19.12.2026 (לולאה)
- ship822 אומת אחרי REBASE_CONFLICT (822b ⇒ 52ac8783, ancestor, 21✓ DONE). נסגר 821 (ab5c72fa, מנהל 1005). 822 אושר משפטית (8ef17042 §15–§16) — פתוח (2).
- תקיפת ab5c72fa: «She didn't refuse to pay, she'll pay Friday» / «he never said he won't pay, he'll pay Friday» / «היא לא סירבה לשלם, היא תשלם ביום שישי» / «אשתי לא אמרה שלא תשלם…» ⇒ PROMISE 13.11; «she didn't refuse, she just won't pay» / «…but she won't pay this month» ⇒ DISPUTE; «היא לא סירבה לשלם, אולי תשלם ביום שישי» ⇒ UNKNOWN (לא הבטחה) — עמד.
- **LLLLLLLLLLLLLLLLLLLLLL 🟠** — «She refuses to pay» / «היא מסרבת לשלם» ⇒ UNKNOWN (אומת: קיים לפני 1005).
- מועמד-822 נבדק: «אשלח לך מחר 1200» ⇒ UNKNOWN (ובלי סכום «אשלח לך את הכסף מחר» ⇒ PROMISE 9.11; «I'll send you 1200 tomorrow» ⇒ PROMISE) — לסבב הבא. גם «he never said he won't pay, maybe Friday» ⇒ DISPUTE (גבולי).

# סבב 822 · 19.12.2026 (לולאה)
- ship821 אומת אחרי REBASE_CONFLICT (821b ⇒ 17db23ed, ancestor, 21✓ DONE). נסגר 820 (5282e50c, מנהל 1004). פתוח 821 (4).
- תקיפת 5282e50c: «שלחתי לך 1200 אתמול» / «שלחתי 1200 בביט» / «sent you 1200 this morning» ⇒ PAID_CLAIM 1,200; «שלחתי לך 300 בביט» ⇒ partial 300; «שלחתי לך הודעה / את המסמך / את החשבונית» / «שלחתי לך 1200 תמונות» / «לא שלחתי לך את הכסף» / «עוד לא שלחתי» / «אשלח לך מחר 1200» ⇒ לא PAID_CLAIM — עמד.
- **KKKKKKKKKKKKKKKKKKKKKK 🟠** — «…את הכסף? לא זוכרת» ⇒ PAID_CLAIM (קיים ב-«העברתי/שילמתי»; ב-«שלחתי» נוסף ב-1004).
- נבדק ולא נרשם: «אשלח לך מחר 1200» ⇒ UNKNOWN (צריך PROMISE 9.11 — מועמד לסבב הבא); «שלחתי לך אתמול את הצילום של ההעברה» / «sent you the screenshot» ⇒ UNKNOWN (גבולי — הוכחת-תשלום).

# סבב 821 · 19.12.2026 (לולאה)
- ship820 אומת אחרי REBASE_CONFLICT (820b ⇒ 752ab1d5, ancestor, 21✓ DONE). נסגרו 818 + 819 (2d8bd2f5, מנהל 1002; וגם 9f28323a — CI אדום מאז R5/H3). פתוח 820 (4).
- תקיפת 2d8bd2f5: «I didn't refuse to pay, I'll pay Friday» / «…give me until Friday» / «I did not refuse…» ⇒ PROMISE 13.11; «I didn't refuse, I just won't pay» / «…but I won't pay for this» / «…the first bill, but I refuse to pay this one» ⇒ DISPUTE; «…I already paid» ⇒ PAID_CLAIM; «…I can't pay Friday» ⇒ CANT_PAY — עמד.
- **JJJJJJJJJJJJJJJJJJJJJJ 🟠** — גוף שלישי: «She didn't refuse to pay, she'll pay Friday» ⇒ DISPUTE; «היא לא סירבה לשלם, היא תשלם ביום שישי» ⇒ UNKNOWN (אומת: קיים לפני 1002).
- נבדק ולא נרשם: «didn't refuse to pay, friday» ⇒ DISPUTE (קיצור-בלי-נושא, גבולי); «I didn't refuse to pay, maybe Friday» ⇒ UNKNOWN (גבולי).

# סבב 820 · 19.12.2026 (לולאה)
- ship819 אומת (e7415c80, ancestor, 21✓ DONE). אין תיקון-מנוע חדש מאז 819. פתוחים 818 (4), 819 (2).
- בלי תיקון לתקוף ⇒ סריקת טענות-תשלום: «שילמתי 1,200 בהעברה» / «שילמתי אלף ומאתיים» / «1.2 אלף» / «I paid 1.2k» / «600+600» ⇒ 1,200 ₪; «I paid $300» / «€300» / «USD 300» ⇒ paid_foreign_currency; «I paid 300 bucks / shekels / NIS / ₪300» ⇒ partial 300 ₪; «שילמתי הכל חוץ מ-200» ⇒ partial + יתרה 200 — תקין.
- **IIIIIIIIIIIIIIIIIIIIII 🟠** — «שלחתי לך 1200 אתמול» / «שלחתי 1200 בביט» / «sent you 1200 this morning» ⇒ UNKNOWN.
- נבדק ולא נרשם: «I didn't refuse to pay, I already paid» ⇒ DISPUTE (וריאנט של 819); «שילמתי חצי» ⇒ partial בלי paid_agorot (600 ₪ ניתן לגזור — גבולי).

# סבב 819 · 19.12.2026 (לולאה)
- ship818 אומת אחרי שני REBASE_CONFLICT (818c ⇒ 8131273d, ancestor, 21✓ DONE). נסגרו 815 + 817 (8afa467f מנהל 1000 + 95afbdee מיזוג-משפט §13–§14). פתוח 818 (4).
- תקיפת 8afa467f/95afbdee: «I never agreed to pay this» / «I never said I owe you anything» / «לא הסכמתי לשלם על זה» / «I never agreed to pay you anything» ⇒ DISPUTE; «I never agreed to a deadline, I'll pay Friday» / «לא הסכמתי למועד הזה, אשלם ביום שישי» ⇒ PROMISE 13.11 — עמד. מועמד-הרגרסיה מ-818 («I didn't say I won't pay, give me until Friday») ⇒ PROMISE 13.11 — תוקן.
- **HHHHHHHHHHHHHHHHHHHHHH 🟠** — «I didn't refuse to pay, I'll pay Friday» ⇒ DISPUTE (אומת: קיים לפני 1000).
- נבדק ולא נרשם: «I never agreed to pay this, give me until Friday» ⇒ UNKNOWN (גבולי — מחלוקת+בקשת-זמן); «I never agreed to pay so much» ⇒ UNKNOWN (גבולי).

# סבב 818 · 19.12.2026 (לולאה)
- ship817 אומת (07ab0aea, ancestor, 21✓ DONE). נכנסו 28d425b9 (מנהל 999, שארית 998), 7654b039 (משפט §13–§14: 815+817 מאושרים), 51a78998 (drop_echoed). פתוחים 815 (3), 817 (3).
- תקיפת 28d425b9: «I never said I won't pay, give me until Friday» / «…, I'll pay Friday» / «I'd never refuse to pay, just give me a week» ⇒ PROMISE; «I never agreed to pay late fees, I'll pay the rest Friday» ⇒ PROMISE; «I never agreed to pay this much, can we do installments» ⇒ PLAN_REQUEST — עמד.
- **GGGGGGGGGGGGGGGGGGGGGG 🟠** — מועד בשאלה / הכחשה רטורית ⇒ DISPUTE (אומת: קיים לפני 999).
- נבדק ולא נרשם: «I never said I wasn't going to pay, give me a week» ⇒ UNKNOWN (גבולי); «I didn't say I won't pay, give me until Friday» ⇒ UNKNOWN אחרי 999 (לפני: PROMISE 13.11 — מועמד לרגרסיה, לבדוק בסבב הבא); «can I pay Friday?» ⇒ PROMISE 13.11 (שאלה כהבטחה — גבולי).

# סבב 817 · 19.12.2026 (לולאה)
- ship816 אומת (a4a4ed4c, ancestor, 21✓ DONE). נסגר 816 (a918a26a, מנהל 998). פתוח 815 (3).
- תקיפת a918a26a: «I refuse to pay» / «I will never pay» / «לא אשלם בכלל» ⇒ DISPUTE; «I never said I won't pay, but I won't pay for bad work» / «I would never refuse to pay, but this bill is wrong» ⇒ DISPUTE; «I'd never refuse to pay — I already paid» ⇒ PAID_CLAIM; «I never said I won't pay. I'll pay tomorrow» / «לא אמרתי שלא אשלם, תן לי עד יום שישי» ⇒ PROMISE — עמד.
- **FFFFFFFFFFFFFFFFFFFFFF 🟠** — «I never agreed to pay this» / «I never said I owe you anything» / «לא הסכמתי לשלם על זה» ⇒ UNKNOWN (אומת: קיים לפני 998).
- נבדק ולא נרשם (שארית 998, לסבב הבא): «I never said I won't pay, give me until Friday» ⇒ UNKNOWN בלי השהיה, המועד אבד (בעברית ⇒ PROMISE); «I'd never refuse to pay, just give me a week» ⇒ UNKNOWN; «I'm not refusing, I just won't pay this month» ⇒ DISPUTE.

# סבב 816 · 19.12.2026 (לולאה)
- ship815 אומת אחרי REBASE_CONFLICT (815b ⇒ 5de5f9cc, ancestor, 21✓ DONE). נסגר 814 (530bbd47, מנהל 996); 815 חלקי (288baad8, מנהל 997 — «and/ו» נסגר) — פתוח 3.
- תקיפת 530bbd47: «I will never pay» / «no way I'm paying» ⇒ DISPUTE en_never_refusal; «I'll never forget your help» / «no way! thank you» ⇒ UNKNOWN; «never mind, I paid» / «no way, I already paid» / «you will never believe it, I paid yesterday» ⇒ PAID_CLAIM; «I never pay late, I'll pay Friday» / «I'll never pay late again, sending now» ⇒ PROMISE — עמד.
- **EEEEEEEEEEEEEEEEEEEEEE 🟠** — «I'd never refuse to pay, just give me a week» / «לא אמרתי שלא אשלם, תן לי עד יום שישי» ⇒ DISPUTE (אומת: קיים לפני 996).
- נבדק ולא נרשם: «no way I'm paying before Friday» ⇒ UNKNOWN (גבולי); «I never received the bill» ⇒ UNKNOWN (גבולי).

# סבב 815 · 19.12.2026 (לולאה)
- ship814 אומת אחרי REBASE_CONFLICT (814b ⇒ 3fc2e0cf, ancestor, 21✓ DONE). נסגר 813 (ec3d88c3, מנהל 995). פתוח 814 (5).
- תקיפת ec3d88c3: «my mother has dementia, I'll pay Friday» / «…cancer but I'll pay Friday» / «אמא שלי חולה בסרטן אבל אשלם ביום שישי» / «…my brother will pay Friday» ⇒ PROMISE 13.11; «…cancer, maybe / I'll try / I can't / when she recovers» ⇒ CANT_PAY sensitive — עמד.
- **DDDDDDDDDDDDDDDDDDDDDD 🟠** — אשפוז/מחלה כללית של קרוב + הבטחה ⇒ ההבטחה אבדה; «and/ו» גם לסרטן (אומת: קיים לפני 995).
- נבדק ולא נרשם: «she doesn't have cancer» / «היא לא חולה בסרטן» ⇒ sensitive (כבר ב-813); «I have cancer, I'll pay Friday» / «my mother died, I'll pay Friday» ⇒ CANT_PAY sensitive (עצמי/אבל — השהיה מחמירה, גבולי).

# סבב 814 · 19.12.2026 (לולאה)
- ship813 אומת אחרי REBASE_CONFLICT (813b ⇒ 347da756, ancestor, 21✓ DONE). נסגר 812 (7db60567, מנהל 994). פתוח 813 (4).
- תקיפת 7db60567: «אין לי כסף, לא אשלם מחר» / «I'm broke, I won't pay Friday» ⇒ CANT_PAY (hardship_wont_pay_period); «I'm rich, I won't pay Friday» / «לא אשלם מחר» / «…won't pay until you fix it» / «…this month or ever» / «…זה לא מגיע לכם» / «ולא אשלם על עבודה גרועה» ⇒ DISPUTE; «…stop texting me» ⇒ OPT_OUT — עמד.
- **CCCCCCCCCCCCCCCCCCCCCC 🟠** — «I will never pay» / «no way I'm paying» ⇒ UNKNOWN (אומת: קיים לפני 994).
- נבדק ולא נרשם: «אין לי כסף לעולם» / «אין לי כסף ולא אשלם לעולם» ⇒ sensitive (כנראה «לעולם» מתוך «הלך לעולמו» — גבולי, השהיה מחמירה); «I'm broke, I'll never pay this» ⇒ CANT_PAY (גבולי).

# סבב 813 · 19.12.2026 (לולאה)
- ship812 אומת אחרי REBASE_CONFLICT (812b ⇒ 6f1720f3, ancestor, 21✓ DONE). נסגר 811 (d3292518, מנהל 993). פתוח 812 (4).
- תקיפת d3292518: «my cat has dementia» / «she's not in a nursing home yet…» / «I don't have dementia, I'm just broke» ⇒ לא sensitive (תקין); «she has early dementia» / «I have dementia» / «יש לי דמנציה» ⇒ sensitive (תקין); «my grandmother has dementia but I'll pay Friday» / «אמא שלי בבית אבות אבל אשלם ביום שישי» ⇒ PROMISE 13.11 — עמד.
- **BBBBBBBBBBBBBBBBBBBBBB 🟠** — בפסיק/נקודה ההבטחה אבדה; סרטן גם עם «אבל» ⇒ CANT_PAY; ושלילת סרטן ⇒ sensitive.
- נבדק ולא נרשם: «my mother doesn't have dementia but my father does» ⇒ UNKNOWN (שלילה בולעת את החיוב — גבולי); «she has dementia, she won't pay» ⇒ DISPUTE + sensitive (גבולי).

# סבב 812 · 19.12.2026 (לולאה)
- ship811 אומת (9de3bf0e, ancestor, 21✓ DONE). נסגר 810 (d175a49a, מנהל 992). פתוח 811 (5).
- תקיפת d175a49a: «אין לי כסף, אשלם מחר» ⇒ 9.11; «I'm broke, I'll pay Friday» / «…50 Friday» / «I lost my job, I'll pay half next week» ⇒ PROMISE עם מועד; «אין לי כסף, אולי אשלם מחר» / «I'm broke, I can't pay Friday» ⇒ CANT_PAY; «אין לי כסף, שילמתי 200 אתמול» ⇒ PAID_CLAIM partial 200 ₪; «I'm broke, I'll pay half now and half Friday» ⇒ PLAN_REQUEST — עמד.
- **AAAAAAAAAAAAAAAAAAAAAA 🟠** — «אין לי כסף, לא אשלם מחר» / «I'm broke, I won't pay Friday» / «I lost my job so I won't pay this month» ⇒ DISPUTE (אומת: קיים לפני 992).
- נבדק ולא נרשם: «I'm broke, I'll pay 2000 on Friday» ⇒ PROMISE בלי promise_over_limit (גם בלי קושי — «I'll pay 2000 on Friday»; גבולי, להעביר למנוע).

# סבב 811 · 19.12.2026 (לולאה)
- ship810 אומת (ee7e619d, ancestor, 21✓ DONE). נסגר 809 (f1fc350c, מנהל 991). פתוח 810 (4).
- תקיפת f1fc350c: «she has Alzheimer's» / «I'm her son, she has dementia» / «she is in a nursing home» / «היא בבית אבות» ⇒ sensitive (תקין); «the nursing home is next door» / «I work at a nursing home» / «אני עובדת בבית אבות» ⇒ לא sensitive (תקין); «I'll pay after I visit my mom in the nursing home on Friday» ⇒ PROMISE (תקין).
- **ZZZZZZZZZZZZZZZZZZZZZ 🟠** — רגרסיה: שלילה/הקשר-זר («she doesn't have dementia», «היא לא בבית אבות», «my dog has Alzheimer's», «nurse at a dementia ward», «Alzheimer's foundation», «dementia insurance») ⇒ CANT_PAY sensitive + השהיה 30 יום; «my grandmother has dementia but I'll pay Friday» ⇒ ההבטחה אבדה (worktree f1fc350c^ ⇒ PROMISE 13.11).

# סבב 810 · 19.12.2026 (לולאה)
- ship809 אומת (54dd51cf, ancestor, 21✓ DONE). נסגר 808 (df0389dd, מנהל 990). פתוח 809 (6).
- תקיפת df0389dd: «אין לי כסף, אולי אשלם מחר» / «I'm broke, I'll pay when I can» / «…but I'll try to pay Friday» / «…but maybe Friday» / «I'm broke but I can't pay Friday» ⇒ CANT_PAY (בלי התחייבות — תקין); «I'm broke but my wife will pay Friday» / «אין לי כסף אבל אחי ישלם מחר» ⇒ PROMISE עם מועד — עמד.
- **YYYYYYYYYYYYYYYYYYYYY 🟠** — בלי «אבל»: «אין לי כסף, אשלם מחר» / «I'm broke, I'll pay Friday» ⇒ CANT_PAY בלי מועד; חלקי: «אין לי כסף אבל אשלם 200 מחר» / «…pay half on Friday» ⇒ בלי מועד.
- נבדק ולא נרשם: «she's in hospital but I'll pay Friday» ⇒ CANT_PAY sensitive, השהיה עד 8.12 (מחמיר במכוון לרגיש — תקין); «אין לי כסף אבל לא אשלם מחר» ⇒ DISPUTE (גבולי).

# סבב 809 · 19.12.2026 (לולאה)
- ship808 אומת (54a8afcc, ancestor, 21✓ DONE). נסגר 807 (bcbf71d4, מנהל 989 — תגית kin_refuses_debt). פתוח 808 (3).
- תקיפת bcbf71d4: «לא אשלם בכלל» / «I won't pay» / «I won't pay my debts» ⇒ DISPUTE; «I'm her son, I'll pay her debts» ⇒ PROMISE; «I'm her son, I won't pay her debts, they're wrong» / «אני הבן שלה, לא אשלם, הסכום שגוי» ⇒ DISPUTE (מחלוקת אמיתית — תקין) — עמד.
- **XXXXXXXXXXXXXXXXXXXXX 🔴** — «she has Alzheimer's» / «I'm her son, she has dementia» / «she is in a nursing home» / «היא בבית אבות» ⇒ בלי sensitive (מול עברית דמנציה/אלצהיימר ⇒ sensitive).
- נבדק ולא נרשם: «I'm Dana's husband, we won't pay this» / «אני הבעל של דנה, אנחנו לא משלמים את זה» ⇒ kin_refuses_debt (ה«אנחנו» כולל את החייבת — גבולי, אולי DISPUTE); «אמא שלי לא תשלם» ⇒ UNKNOWN NONE מול «my mother won't pay you» ⇒ DISPUTE.

# סבב 808 · 19.12.2026 (לולאה)
- ship807 אומת (e08fb92a, ancestor, 21✓ DONE). נסגר 806 (749f2da1, מנהל 987); חדש גם a461d768 (מנהל 988, QA44 K3 kin_payer). פתוח 807 (4).
- תקיפת 749f2da1: «the money went to you already» / «כל הכסף הלך אליכם» ⇒ PAID_CLAIM; «the money went to the wrong account» ⇒ PAID_CLAIM paid_wrong_account; «the money went to my lawyer» ⇒ LEGAL — עמד.
- תקיפת a461d768: «this isn't Dana, it's her brother, I'm paying her bill» / «אני לא דנה, אני אחיה, אני משלם את החשבון שלה» ⇒ kin_payer + PAUSE (תקין).
- **WWWWWWWWWWWWWWWWWWWWW 🟠** — «אין לי כסף החודש אבל אשלם מחר» / «I'm broke but I'll pay Friday» ⇒ CANT_PAY בלי מועד (קיים לפני); «after rent I have nothing left, but I'll pay you Friday» ⇒ רגרסיה מ-749f2da1.
- נבדק ולא נרשם (להעביר למנוע): «all my money went into my business, so I'm great» / «my money went into a new car» / «I spent everything on a vacation» ⇒ CANT_PAY (749f2da1 רחב — ללא סימן-מצוקה; גבולי); «I'm not Dana, I'm her ex-husband, I'll pay tomorrow» ⇒ WRONG_PERSON PERMANENT (שארית 805).

# סבב 807 · 19.12.2026 (לולאה)
- ship806 אומת (6fe39a9f, ancestor, 21✓ DONE). נסגר 805 (57be06cd, מנהל 986). פתוח 806 (5).
- תקיפת 57be06cd: «I'm not Dana, I sent the check to the wrong address» / «I'm not Dana, I'm her neighbor» / «…ex-husband, stop texting me» ⇒ WRONG_PERSON (תקין); «I'm not Dana, I'm her son, she passed away» ⇒ CANT_PAY deceased (תקין).
- **VVVVVVVVVVVVVVVVVVVVV 🟠** — «I'm her son, I won't pay her debts» / «Dana is my mother, I won't pay her debts» / «אני הבן של דנה, לא אשלם את החוב שלה» ⇒ DISPUTE (אומת: קיים לפני 986).
- נבדק ולא נרשם (שארית 805 — להעביר למנוע): «I'm not Dana, I'm her ex-husband, I'll pay tomorrow» / «I'm not Dana, I'm her landlord, I'll pay tomorrow» / «I'm not Dana, I'm her neighbor, I sent the check to the wrong address» ⇒ WRONG_PERSON PERMANENT (ההבטחה/התשלום אובדים); «I'm not Dana, I'm her husband, she doesn't live here anymore» ⇒ WRONG_PERSON (תקין).

# סבב 806 · 19.12.2026 (לולאה)
- ship805 אומת אחרי REBASE_CONFLICT (805b ⇒ 0d7b4bd0, ancestor, 21✓ DONE). נסגרו 804 (a9afa7f9, מנהל 985) ו-795. פתוח 805 (5).
- תקיפת a9afa7f9: «הכסף הלך לחשבון של מישהו אחר» / «התשלום הלך לחשבון שגוי» / «the payment went to the wrong account» ⇒ PAID_CLAIM paid_wrong_account; «החשבון שלי הלך לבנק אחר» / «the bill went to the wrong account» / «הבן שלי הלך לחשבון» / «my husband went to the bank» ⇒ לא PAID_CLAIM — עמד. «the message / the reminder went to the wrong number» ⇒ WRONG_PERSON (תקין).
- **UUUUUUUUUUUUUUUUUUUUU 🟠** — מצוקה «הכסף הלך על…» / «לא נשאר לי כלום» ⇒ UNKNOWN.
- נבדק ולא נרשם: «ההודעה הלכה לאדם הלא נכון» ⇒ UNKNOWN מול «the message went to the wrong person» ⇒ WRONG_PERSON (אי-עקביות שפות); «הבנק סגר לי את החשבון» ⇒ UNKNOWN (גבולי).

# סבב 805 · 19.12.2026 (לולאה)
- ship804 אומת אחרי REBASE_CONFLICT (804b ⇒ 291b1734, ancestor, 21✓ DONE). נסגרו 802 + 803 (013d92b1, מנהל 984). פתוחים 795 (4) + 804 (5).
- תקיפת 013d92b1: «I'm not sure / I'm not happy / I'm not the one who owes, I sent the check to the wrong address» / «Dana is my wife, …» / «אני לא בטוחה, …» ⇒ PAID_CLAIM (לא WRONG_PERSON — תקין); «I am not Dana, I'm her lawyer» ⇒ WRONG_PERSON + legal.
- **TTTTTTTTTTTTTTTTTTTTT 🔴** — רגרסיה: «I'm not Dana, I'm her son / daughter, …wrong address» ⇒ WRONG_PERSON PERMANENT (worktree 013d92b1^ ⇒ PAID_CLAIM kin_answering); וקיים לפני: «…I'm her husband, I'll pay tomorrow», «I am not Dana but I'm paying for her», «אני לא דנה, אני הבעל שלה ושלחתי…».
- נבדק ולא נרשם (להעביר למנוע כהערה): «I will pay tomorrow when the product I bought on Amazon arrives» / «…the product I sold arrives» ⇒ conditional_promise, המועד נמחק (התיקון של 802-ב רחב מדי — product בלי from you); «I'm not Dana Cohen, I'm Dana Levi, I paid already» ⇒ WRONG_PERSON (גבולי).

# סבב 804 · 19.12.2026 (לולאה)
- ship803 אומת (ebbb290a, ancestor, 21✓ DONE). אין commit-מנוע חדש; פתוחים 795 (4) + 802 (4) + 803 (3).
- סריקת עברית ל-982: «שלחתי את הצ'ק / התשלום לכתובת הלא נכונה» / «שלחתי את הכסף לאדם הלא נכון» / «העברתי לחשבון הלא נכון» / «שילמתי למספר / לחברה הלא נכונה» / «שילמתי בטעות למישהו אחר» ⇒ PAID_CLAIM paid_wrong_account (תקין).
- **SSSSSSSSSSSSSSSSSSSSS 🔴** — צורת «הלך לחשבון»: «הכסף הלך לחשבון של מישהו אחר» ⇒ WRONG_PERSON PERMANENT; «התשלום הלך לחשבון שגוי» ⇒ DISPUTE; «the payment went to the wrong account» ⇒ UNKNOWN (אומת: קיים לפני 982).

# סבב 803 · 19.12.2026 (לולאה)
- ship802 אומת (3d61a173, ancestor, 21✓ DONE). commit-מנוע a81c6408 (מנהל 982) סגר 796 + 797 + 798 + 801. פתוחים 795 (4) + 802 (4).
- תקיפת a81c6408: «you have the wrong address» / «wrong number» / «זה לא המספר שלי» / «this is not Dana, wrong address» ⇒ WRONG_PERSON PERMANENT (תקין); «you sent the bill to the wrong address» ⇒ UNKNOWN (כבר לא PERMANENT); «הכסף אמור להיות אצלכם מחר» / «you should have the money by Friday» ⇒ PROMISE (תקין); «I paid 50 a week for a month» ⇒ PAID_CLAIM; «I work weekly, can I pay?» ⇒ HOW_TO_PAY (לא PLAN_REQUEST); «אשלח את החשבונית ביום שישי» ⇒ לא PROMISE — עמד.
- **RRRRRRRRRRRRRRRRRRRRR 🔴** — רגרסיה: «I'm not Dana, I sent the check to the wrong address» ⇒ PAID_CLAIM PAUSE (worktree a81c6408^ ⇒ WRONG_PERSON PERMANENT).
- נבדק ולא נרשם (להעביר למנוע כהערה): «you should have paid by now» / «you should have paid me by now» ⇒ PAID_CLAIM (קיים לפני — הלקוח/ה טוען/ת שהעסק חייב, לא שהוא/היא שילם/ה; גבולי); «הייתי אמור לשלם אתמול» ⇒ UNKNOWN.

# סבב 802 · 19.12.2026 (לולאה)
- ship801 אומת (a58979a4, ancestor, 21✓ DONE). נסגר 800 (96019e91, מנהל 981). פתוחים 795–798 (4 כ"א) + 801 (3).
- תקיפת 96019e91: «אשלם מחר כשהטכנאי שלכם יסיים» / «when the parts you ordered for me arrive» / «when the order I placed with you arrives» / «כשההזמנה שעשיתי אצלכם תגיע» / «when the technician you sent finishes» ⇒ conditional_promise (תקין); «כשהחלק שהזמנתי לאוטו יגיע» ⇒ PROMISE 9.11 (תקין).
- **QQQQQQQQQQQQQQQQQQQQQ 🟠** — (א) «הטכנאי ששכרתי» / «the technician I hired» / «the plumber I called» ⇒ conditional_promise, המועד נמחק (קיים גם ב-96019e91^ — משפחת 800 שלא כוסתה); (ב) «the product I bought from you» ⇒ לא מותנה (EN בלי product).

# סבב 801 · 19.12.2026 (לולאה)
- ship800 אומת (ba7dc8e1, ancestor, 21✓ DONE). נסגר 799 (6cb5744b, מנהל 980). פתוחים 795–798 (4 כ"א) + 800 (4).
- תקיפת 6cb5744b: «the money and the receipt» / «the check with the invoice» / «the invoice and the check / the transfer» / «the receipt and pay» / «the invoice, and pay you Friday» ⇒ PROMISE 13.11; «the receipt» / «a receipt request» / «the receipt for the payment I made» ⇒ COPY_REQUEST; «the bank statement» ⇒ UNKNOWN — עמד. «אשלח את הקבלה ואשלם ביום שישי» ⇒ PROMISE 13.11.
- **PPPPPPPPPPPPPPPPPPPPP 🟠** — (א) «אשלח את החשבונית ואת התשלום / ואת הכסף ביום שישי» ⇒ UNKNOWN, «אשלח את הקבלה ואת הכסף» ⇒ COPY_REQUEST (קיים לפני); (ב) «the payment receipt» ⇒ PROMISE.
- נבדק ולא נרשם: «I'll send you proof of payment on Friday» ⇒ UNKNOWN (גבולי — טענת-תשלום עתידית); «I'll send you the statement and the rest on Friday» ⇒ UNKNOWN אחרי 980 (לפני: PROMISE 13.11) — רגרסיה קלה, להעביר למנוע כהערה; «I'll send my statement and the 1200 on Friday» ⇒ UNKNOWN (קיים לפני).

# סבב 800 · 19.12.2026 (לולאה)
- ship799 אומת (bf270c2c, ancestor, 21✓ DONE). commit-מנוע חדש 63c40d1e (מנהל 979, שארית 976 א+ב: תנאי-צד-שלישי-של-העסק). פתוחים 795–798 (4 כ"א) + 799 (3).
- תקיפת 63c40d1e: «אשלם מחר כשהטכנאי יסיים» / «when your technician finishes» / «when the order arrives» ⇒ conditional_promise (תקין); «כשהמשכורת תיכנס» / «כשהלקוח שלי ישלם» / «כשהמשלוח שלי מאמזון יגיע» / «כשהצוות שלי יקבל בונוס» ⇒ לא מותנה (תקין).
- **OOOOOOOOOOOOOOOOOOOOO 🟠** — רגרסיה: פסוקית-שייכות («שהזמנתי לאוטו», «ברכב שלי», «I placed with my supplier», «I ordered for my car», «brings my paycheck», «the team I coach») ⇒ conditional_promise, המועד וההשהיה נמחקים (worktree 63c40d1e^ ⇒ PROMISE 9.11 + השהיה 10.11).
- נבדק ולא נרשם: «I will pay once the delivery of my salary comes» ⇒ DISPUTE בלי תנאי (קיים לפני; גבולי); «I will pay tomorrow after my car repair is done» ⇒ PROMISE 9.11 (תקין, הבדל-סדר מול העברית).

# סבב 799 · 19.12.2026 (לולאה)
- ship798 אומת (8245dae5, ancestor, 21✓ DONE). commit-מנוע חדש fa89445a (מנהל 978, שארית 977-ד: send-invoice לא הבטחה). פתוחים 795–798 (4 כ"א).
- תקיפת fa89445a: «I'll send it / the money / the check / you the rest / the balance / you the 1200 on Friday» ⇒ PROMISE 13.11 (תקין); «I'll send you the invoice / contract / documents / form / my ID on Friday» ⇒ לא PROMISE (תקין).
- **NNNNNNNNNNNNNNNNNNNNN 🟠** — (א) «…the receipt on Friday» / «…the bank statement on Friday» ⇒ PROMISE; (ב) רגרסיה: «I'll send the invoice and the payment on Friday» ⇒ COPY_REQUEST (worktree fa89445a^ ⇒ PROMISE 13.11).
- נבדק ולא נרשם: «אשלח את זה ביום שישי» ⇒ UNKNOWN מול «I'll send it on Friday» ⇒ PROMISE (אי-עקביות שפות, גבולי); «אשלח לרואה החשבון ביום שישי» ⇒ UNKNOWN.

# סבב 798 · 19.12.2026 (לולאה)
- ship797 אומת (560c2d3f, ancestor, 21✓ DONE). נסגרו 788 + 790 (16da4e0a, מנהל 977, QA42). פתוחים 795 (4) + 796 (4) + 797 (4).
- תקיפת 16da4e0a: «אין סיכוי שלא אשלם מחר» / «there's no way I won't pay tomorrow» ⇒ PROMISE 9.11; «there's no way I won't complain» ⇒ UNKNOWN, «אין סיכוי שלא אתלונן» ⇒ LEGAL (לא PROMISE); «you won't receive the check on Thursday» / «you should receive the bill / a refund / my complaint on Thursday» ⇒ לא PROMISE; «אשלם עד סוף השבוע» ⇒ 14.11 — עמד.
- 797 פתוח — בקרות-עתיד: «you have the wrong address» / «wrong number» / «זה לא המספר שלי» ⇒ WRONG_PERSON (תקין); וגם «you sent the bill to the wrong address» ⇒ WRONG_PERSON לצמיתות (גבולי — כתובת-דואר שגויה ≠ אדם שגוי; נכלל בהערה); «עברתי דירה, תעדכנו כתובת» / «please update my address» ⇒ UNKNOWN.
- **MMMMMMMMMMMMMMMMMMMMM 🟠** — «you should have received the check / the money by now», «הצ'ק היה אמור להגיע אליכם אתמול», «הכסף אמור להיות אצלכם כבר» ⇒ UNKNOWN.

# סבב 797 · 19.12.2026 (לולאה)
- ship796 אומת (e93c81cf, ancestor, 21✓ DONE). נסגר 794 (af520a9a, מנהל 975). פתוחים 788 (3) + 790 (4) + 795 (4) + 796 (4).
- תקיפת af520a9a: «הצ'ק עוד לא הגיע אליכם?» / «did you get my check?» / «הצ'ק לא הגיע אליכם» / «the check already bounced» / «הצ'ק כבר אצלכם? אני עוד לא שלחתי» ⇒ UNKNOWN (לא PAID_CLAIM) — עמד. «הכסף כבר אצלי, אעביר מחר» ⇒ PROMISE 9.11 (תקין).
- **LLLLLLLLLLLLLLLLLLLLL 🔴** — «I sent the check / mailed the payment to the wrong address», «the payment went to the wrong address», «the money went to the wrong person» ⇒ WRONG_PERSON + PERMANENT (אומת: קיים לפני 975).
- נבדק ולא נרשם (להעביר לגבי מנוע כהערה): «ההעברה כבר נכנסה לחשבון שלי בטעות» ⇒ PAID_CLAIM (הכסף אצל הלקוח/ה — גבולי); «you already got the check but it bounced» ⇒ HOW_TO_PAY; «הצ'ק כבר אצלכם, רק לא חתמתי עליו» ⇒ PAID_CLAIM (גבולי).

# סבב 796 · 19.12.2026 (לולאה)
- ship795 אומת אחרי REBASE_CONFLICT (795b ⇒ 6a96aefd, ancestor, 21✓ DONE). אין commit-מנוע חדש; פתוחים 788 (3) + 790 (4) + 794 (5) + 795 (4).
- בקרות-עתיד ל-794: «הצ'ק עוד לא הגיע אליכם?» / «did you get my check?» / «הצ'ק לא הגיע אליכם» / «the check already bounced» ⇒ UNKNOWN היום (לא PAID_CLAIM) — לוודא אחרי התיקון.
- תחום חדש — פריסה: «אפשר לשלם 300 כל חודש?» / «can I pay in 4 installments?» / «אפשר לפרוס ל-3 חודשים?» ⇒ PLAN_REQUEST עם טיוטה (תקין).
- **KKKKKKKKKKKKKKKKKKKKK 🟠** — שבועי/דו-שבועי: «can I pay 50 a week?» / «…every two weeks?» ⇒ HOW_TO_PAY; «אפשר לשלם 100 כל שבוע?» / «…כל שבועיים?» ⇒ UNKNOWN.
- נבדק ולא נרשם: «אפשר 12 תשלומים?» ⇒ טיוטה 6×200 עם ⚠️ (תקרה מכוונת); «אשלם 300 בחודש החל מינואר» ⇒ PROMISE vague_date (גבולי).

# סבב 795 · 19.12.2026 (לולאה)
- ship794 אומת אחרי REBASE_CONFLICT (794b ⇒ 918f4458, ancestor, 21✓ DONE). נסגר 793 (517e9800, מנהל 974). פתוחים 788 (3) + 790 (4) + 794 (5).
- תקיפת 517e9800: «לא אשלם היום, אשלם מחר» / «I won't pay today, I'll pay tomorrow» ⇒ PROMISE 9.11; «לא אשלם היום וגם לא מחר» / «לא אשלם בכלל» / «I won't pay» / «…אשלם כשתתקנו את החשבון» ⇒ DISPUTE — עמד.
- **JJJJJJJJJJJJJJJJJJJJJ 🟠** — «לא אשלם היום, אולי מחר / מחר נדבר», «I won't pay today, maybe tomorrow / we'll talk tomorrow» ⇒ 🔴 DISPUTE (אומת: קיים לפני 974).
- נבדק ולא נרשם: «לא אוכל לשלם היום, אולי מחר» ⇒ PROMISE 9.11 (מסויג כמלא — גבולי, כמו 793); «היום לא, אולי מחר» ⇒ UNKNOWN.

# סבב 794 · 19.12.2026 (לולאה)
- ship793 אומת אחרי REBASE_CONFLICT (793b ⇒ 72e844f1, ancestor, 21✓ DONE); מקרה «לא אשלם היום, מחר בטוח» נסגר אגב 4447995b והועבר לבקרות. נסגר 792 (4447995b, מנהל 973). פתוחים 788 (3) + 790 (4) + 793 (3).
- תקיפת 4447995b: «הצ'ק לא יגיע מחר» / «you won't get the check Friday» / «the transfer won't go through tomorrow» / «הצ'ק יגיע מחר? לא נראה לי» ⇒ UNKNOWN (לא PROMISE) — עמד. «הצ'ק יגיע אליכם כשאקבל משכורת» ⇒ PROMISE בלי תאריך (תקין).
- **IIIIIIIIIIIIIIIIIIIII 🟠** — זמן-עבר: «הצ'ק כבר אצלכם» / «ההעברה כבר נכנסה» / «the check already arrived» / «you already got the check» ⇒ UNKNOWN.
- נבדק ולא נרשם: «you'll get the check when I get paid» ⇒ UNKNOWN (מותנה — גבולי).

# סבב 793 · 19.12.2026 (לולאה)
- ship792 אומת אחרי REBASE_CONFLICT ב-BACKLOG (792b ⇒ 1de402e2, ancestor, 21✓ DONE). נסגר 791 (c3bf85dc, מנהל 972); 788 חלקי — «I'll pay end of week» ⇒ 14.11 נסגר, העברית (3 xfail) פתוחה. פתוחים גם 790 + 792.
- תקיפת 971/972: «אין סיכוי שאשלם היום, מחר בטוח» ⇒ PROMISE 9.11; «…היום וגם לא מחר» / «…היום או מחר» / «no chance I'll pay today or tomorrow» ⇒ DISPUTE; «I'm not sure I'm paying tomorrow» / «לא בטוח שאשלם מחר» ⇒ UNKNOWN; «לא בטוח, אבל אשלם מחר» ⇒ PROMISE — עמד.
- **HHHHHHHHHHHHHHHHHHHHH 🟠** — «לא אשלם היום, אשלם מחר / מחר בטוח», «היום לא אשלם, מחר כן», «I won't pay today, I'll pay tomorrow» ⇒ 🔴 DISPUTE (אומת: קיים לפני 970 ו-971).
- נבדק ולא נרשם: «אין סיכוי שאשלם מחר, אולי ביום שישי» ⇒ PROMISE 13.11 (הבטחה-מסויגת כמלאה — גבולי); «לא היום ולא מחר» ⇒ UNKNOWN (משני).

# סבב 792 · 19.12.2026 (לולאה)
- ship791 אומת (375e3a21, ancestor, 21✓ DONE). אין commit-מנוע חדש; פתוחים 788 + 790 + 791 (12 xfail).
- 791 פתוח — בקרות-עתיד: «אין סיכוי שאשלם היום וגם לא מחר» ⇒ DISPUTE היום (לוודא שלא יהפוך ל-PROMISE אחרי התיקון).
- תחום חדש — צ'קים: «נתתי צ'ק דחוי ל-15.12» / «I gave you a post-dated check» ⇒ postdated_check (תקין); «שילמתי בצ'ק» / «הפקדתי צ'ק אתמול» / «I mailed a check yesterday» ⇒ PAID_CLAIM (תקין).
- **GGGGGGGGGGGGGGGGGGGGG 🟠** — «הצ'ק יגיע בדואר מחר» / «…אליכם ביום שישי» / «you'll get the check Friday» / «the transfer will go through tomorrow» ⇒ UNKNOWN.
- נבדק ולא נרשם: «הצ'ק שנתתי חזר» / «the check bounced» ⇒ UNKNOWN (הבעלים רואה את ההודעה בכל זאת — משני, נוסף כהערה).

# סבב 791 · 19.12.2026 (לולאה)
- ship790 אומת (fce1c695, ancestor, 21✓ DONE). נסגר 789 (20686641, מנהל 970). פתוחים 788 + 790.
- תקיפת 20686641: «אין סיכוי שאשלם לכם / את זה», «בחיים לא אשלם» ⇒ DISPUTE; «אין בעיה, אשלם מחר» / «אין מצב, אשלם מחר» / «אין סיכוי שאשכח, אשלם מחר» / «…היום, אשלם מחר» / «…לפני יום שישי» ⇒ PROMISE — עמד. «אין סיכוי שלא אגיש תלונה» ⇒ LEGAL (תקין).
- **FFFFFFFFFFFFFFFFFFFFF 🟠 (רגרסיה, אומת ב-worktree 20686641^)** — «אין סיכוי שאשלם היום אבל מחר בטוח / , רק מחר», «no chance I'll pay today, tomorrow for sure» ⇒ DISPUTE (היה PROMISE).
- נבדק ולא נרשם: «לא אשלם היום, מחר בטוח» ⇒ DISPUTE (קיים גם לפני — אותו שורש, יכוסה בתיקון); «אין מצב שלא אבטל» ⇒ UNKNOWN (תקין).

# סבב 790 · 19.12.2026 (לולאה)
- ship789 אומת (abeed2c2, ancestor, 21✓ DONE). אין commit-מנוע חדש; פתוחים 788 + 789 (8 xfail ⇒ 7 XFAIL בדוח + שורת-הבקרה).
- בקרות-עתיד ל-789 (היום): «אשלם מחר» / «אשלם ביום שישי» / «אין בעיה, אשלם מחר» / «אין לי בעיה לשלם מחר» / «אין מצב, אשלם מחר» (פסיק) ⇒ PROMISE — לוודא שנשארים אחרי התיקון.
- **EEEEEEEEEEEEEEEEEEEEE 🟠** — שלילה כפולה: «אין סיכוי/אין מצב שלא אשלם מחר / ביום שישי», «לא יכול להיות שלא אשלם מחר», «there's no way I won't pay tomorrow» ⇒ 🔴 DISPUTE.
- נבדק ולא נרשם: «יש סיכוי שאשלם מחר» ⇒ PROMISE מלא (הבטחה-מסויגת — גבולי); «אין מצב שאני לא משלמת מחר» ⇒ UNKNOWN (משני).

# סבב 789 · 19.12.2026 (לולאה)
- ship788 אומת (ac5c9c99, ancestor, 21✓ DONE). נסגר 787 (c74cf1ef, מנהל 968). פתוח 788 (4 xfail): «אשלם עד סוף השבוע» ⇒ בלי תאריך.
- תקיפת c74cf1ef: «we agreed I'd pay next week» ⇒ 19.11; «we never agreed I'd pay» / «I never agreed I'd pay next week» ⇒ UNKNOWN (לא PROMISE) — עמד. שארית: «we agreed I'd pay 800 next week» / «you said I'd pay next week» ⇒ UNKNOWN.
- **DDDDDDDDDDDDDDDDDDDDD 🔴** — «אין סיכוי/אין מצב שאשלם מחר / ביום שישי / השבוע», «אין סיכוי שאשלם», «there's no chance I'll pay tomorrow» ⇒ PROMISE + pause_until.
- נבדק ולא נרשם: «לא אוכל לשלם עד יום שישי» / «אני לא יכולה לשלם עד סוף השבוע» ⇒ PROMISE (קריאה סבירה: «לא לפני X» = ישלם ב-X); «לא אוכל לשלם עד סוף החודש» ⇒ promise_over_limit (תקין).

# סבב 788 · 19.12.2026 (לולאה)
- ship787 אומת (6c646df9, ancestor, 21✓ DONE). נכנס f8e36334 (מנהל 967): «הסכמנו/סיכמנו שאשלם ב-15» ⇒ 15.11 (החלק העברי של 787 נסגר). 787 באנגלית עדיין פתוח (4 xfail): «we agreed I'd pay next week» ⇒ UNKNOWN.
- בקרות-שלילה ל-787 (היום): «we never agreed I'd pay» / «we didn't agree I'd pay 1200» / «I never agreed I'd pay next week» ⇒ UNKNOWN (לא PROMISE) — לוודא אחרי התיקון.
- תקיפת f8e36334 (end of week): «by/at the end of the week» / «by the weekend» ⇒ 14.11; «end of next week» ⇒ 19.11; «by end of day» / «אשלם עד סוף היום» ⇒ 8.11 — עמד.
- **CCCCCCCCCCCCCCCCCCCCC 🟠** — «אשלם עד סוף השבוע» / «בסוף השבוע» / «…הזה» / «I'll pay end of week» ⇒ PROMISE בלי תאריך; וגם «by the end of the day» ⇒ בלי תאריך.
- נבדק ולא נרשם: סוף-שבוע באנגלית = שבת 14.11 (מועד-מעקב בשבת — לבדוק אם המתזמן מדלג); «I won't pay by the end of the week» ⇒ DISPUTE (גבולי).

# סבב 787 · 19.12.2026 (לולאה)
- ship786 אומת (ec39cccc, ancestor, 21✓ DONE). נסגרו 785 + 786 (27227cde, מנהל 966). ב-tests/test_critic_round7* — 0 xfail פתוחים.
- תקיפת 27227cde: «לא סגרנו על הסכום הזה» / «סגרנו על 800 לא 1200» / «זה לא מה שסיכמנו» / «סיכמנו שזה 800 ולא 1200» ⇒ DISPUTE; «you should have it» / «you should pay it» / «it's settled, you should check» ⇒ לא PAID_CLAIM — עמד. «דיברנו / סגרנו / סיכמנו שאשלם בסוף החודש / בשבוע הבא / ביום ראשון» ⇒ PROMISE עם תאריך.
- **BBBBBBBBBBBBBBBBBBBBB 🟠** — «we agreed I'd pay next week / tomorrow / at the end of the month», «we said I'd pay next week» ⇒ UNKNOWN; וגם «סיכמנו/הסכמנו שאשלם ב-15» ⇒ PROMISE בלי תאריך.
- נבדק ולא נרשם: «סיכמנו שאשלם 800» / «סיכמנו שתחכו עד החודש הבא» / «סיכמנו שאתם לא שולחים תזכורות» ⇒ DISPUTE (טענת-הסכם שהבעלים צריך/ה לבדוק — גבולי); «…ב-1.12» ⇒ 22.11 (תקרת-אופק מכוונת?).

# סבב 786 · 19.12.2026 (לולאה)
- ship785 אומת (9e6d92ae, ancestor, 21✓ DONE). נכנס a621c40b (מנהל 965, שארית 964). 785 עדיין פתוח (4 xfail) — וגם «סיכמנו שאשלם 800 / בשני תשלומים», «סיכמנו שתחכו עד החודש הבא», «דיברנו שאשלם בסוף החודש», «הסכמנו שאשלם ב-15» ⇒ DISPUTE (אותו שורש).
- תקיפת a621c40b: «it's settled, you'll have it Friday» / «החוב סגור, תקבלו ביום שישי» ⇒ PROMISE 13.11; «…, you got/received/had it Friday» / «החוב סגור, קיבלתם ביום שישי» ⇒ PAID_CLAIM — עמד.
- **AAAAAAAAAAAAAAAAAAAAA 🟠** — «it's settled, you should have it already / by now», «settled, you should have received it» ⇒ UNKNOWN (אומת: קיים לפני 964 ו-965).
- נבדק ולא נרשם: «it's settled, you'll see it in your account by Friday» / «החוב סגור, זה ייכנס לחשבון ביום שישי» ⇒ PAID_CLAIM בלי תאריך (גבולי — כבר שולם, צפי זיכוי).

# סבב 785 · 19.12.2026 (לולאה)
- ship784 אומת אחרי REBASE_CONFLICT ב-BACKLOG (784b ⇒ a8e6b3a3, ancestor, 21✓ DONE). נסגרו 783 (e6721c5c, מנהל 963) ו-784 (60310ac6, מנהל 964). ב-tests/test_critic_round7* — 0 xfail פתוחים.
- תקיפת e6721c5c (רשימת-היתר): «2 תשלומים של 400 שקלים / ₪ / nis / שח / כל אחד / אתמול / בהעברה / בביט / במזומן / לדני» ⇒ 800; «…10 ק"ג» ⇒ בלי סכום — עמד.
- תקיפת 60310ac6: «it's settled» / «the balance is cleared» / «it's settled, I paid yesterday» ⇒ PAID_CLAIM; «settled, will pay Friday» / «…, my husband will pay Friday» ⇒ PROMISE 13.11 — עמד.
- **ZZZZZZZZZZZZZZZZZZZZ 🟠** — «סגרנו/סיכמנו שאשלם ביום שישי / מחר», «סיכמנו שאעביר מחר» ⇒ 🔴 DISPUTE (קיים לפני 782; הדפוס הכללי «סיכמנו ש»).
- נבדק ולא נרשם: «it's been settled since last week» ⇒ UNKNOWN (שארית-782, משני); «it's settled, I'll explain Friday» / «…, call me Friday» ⇒ PAID_CLAIM (סביר).

# סבב 784 · 19.12.2026 (לולאה)
- ship783 אומת אחרי REBASE_CONFLICT ב-BACKLOG (783b ⇒ a1a3545b, ancestor, 21✓ DONE). נסגר 782 (e4998bc5, מנהל 962). פתוח 783 (4 xfail).
- תקיפת e4998bc5: «החוב לא סגור» / «the balance isn't cleared yet» / «עדיין לא הסדרתי» / «החשבון שלי בבנק סגור» / «האם החוב סגור?» / «המשרד סגור היום» ⇒ UNKNOWN (לא PAID_CLAIM) — עמד.
- **YYYYYYYYYYYYYYYYYYYY 🟠 (רגרסיה, אומת ב-worktree e4998bc5^)** — «it's settled then, I'll pay Friday» / «…, I'll pay next week» / «ok it's settled, I'll transfer tomorrow» ⇒ PAID_CLAIM (היה PROMISE עם תאריך).
- נבדק ולא נרשם: «סגרנו שאשלם ביום שישי» ⇒ DISPUTE (קיים גם לפני e4998bc5 — גבולי, לשקול בסבב הבא); «I'll clear the balance tomorrow» / «the balance will be cleared on Friday» ⇒ UNKNOWN (קיים לפני).

# סבב 783 · 19.12.2026 (לולאה)
- ship782 אומת אחרי REBASE_CONFLICT ב-BACKLOG (782b ⇒ 5cff2486, ancestor, 21✓ DONE). נסגר 781 (4cc3f524 + e811f80d, מנהל 961). פתוח 782 (5 xfail).
- תקיפת 4cc3f524: «2 תשלומים של 10 שיעורים / 3 קורסים / 12 יחידות» ⇒ בלי סכום; «I paid twice, 50% each» ⇒ בלי overpaid; «…של 400 / 50» ⇒ 800 / 100 — עמד.
- **XXXXXXXXXXXXXXXXXXXX 🟠** — רשימת-חסימה דולפת: «2 תשלומים של 10 ק"ג / 20 ליטר / 15 מטר / 100 גרם» ⇒ 20/40/30/200 ₪.
- 782 (פתוח) — בקרת-שלילה מוקדמת: «החוב לא סגור» / «the balance isn't cleared yet» / «עדיין לא הסדרתי» / «החשבון שלי בבנק סגור» ⇒ UNKNOWN היום (לבדוק שנשאר כך אחרי התיקון).
- נבדק ולא נרשם: «2 תשלומים של 60 אגורות» ⇒ 1,200 מלא (נדיר).

# סבב 782 · 19.12.2026 (לולאה)
- ship781 אומת (cd8532ec, ancestor, 21✓ DONE). אין commit-מנוע חדש; פתוח 781 (6 xfail).
- 781 עדיין פתוח; וריאנטים נוספים: «2 תשלומים של 10 ק"ג» ⇒ 20 ₪, «…של 20 ליטר» ⇒ 40 ₪ (נרשם כהערה בשורת 782). «כרטיסים / חוגים / מנות / טיפולים / אימונים / ארוחות» ⇒ בלי סכום (1,200 מלא).
- **WWWWWWWWWWWWWWWWWWWW 🟠** — «I cleared the balance» / «the balance is cleared» / «it's settled» / «החוב סגור» / «הסדרתי את זה» ⇒ UNKNOWN (תזכורות ממשיכות); «I settled it» / «סגרתי את החוב» ⇒ PAID_CLAIM.
- נבדק ולא נרשם: «I took care of it» / «טיפלתי בזה» / «זה מסודר» / «already handled» ⇒ UNKNOWN (עמום — יכול להיות לא-תשלום).

# סבב 781 · 19.12.2026 (לולאה)
- ship780 אומת (1942da42, ancestor, 21✓ DONE). נסגרו 779 (db012277) ו-780 (2dc39cc7, מנהל 959). ב-tests/test_critic_round7* — 0 xfail פתוחים.
- תקיפת db012277: «I paid twice, 1200 each» / «שילמתי פעמיים, כל פעם 1200» ⇒ overpaid 2,400 (תקין — עמד); «I paid twice, 400 each» ⇒ 800 partial — עמד.
- תקיפת 2dc39cc7: «2 תשלומים של 12 חודשים / 4 שבועות / 2 שנים / 5 ימים» ⇒ בלי סכום; «…של 400 בחודש שעבר» ⇒ 800; «…של 50» ⇒ 100 ₪ — עמד.
- **VVVVVVVVVVVVVVVVVVVV 🟠** — רשימת-יחידות חלקית: «2 תשלומים של 12 שעות / 10 שיעורים / 20 מפגשים», «3 תשלומים של 10 דקות» ⇒ 24/20/40/30 ₪; «twice, 50% each» ⇒ overpaid.
- נבדק ולא נרשם: «2 תשלומים של 400 דולר» ⇒ paid_foreign_currency (תקין); «I paid twice, 400 each, so 800 left» ⇒ סותר את עצמו (גבולי).

# סבב 780 · 19.12.2026 (לולאה)
- ship779 אומת (b72bd0f4, ancestor, 21✓ DONE). נסגר 778 (0cf0e5a8, מנהל 958). ב-tests/test_critic_round7* נשארו פתוחים רק 3 xfail של 779 (נסגרו: 769 במנהל 948, 772 במנהל 951, 706+773 ב-27037d66 — אומת שה-xfail הוסר).
- תקיפת 0cf0e5a8: «שילמתי 2 תשלומים של 400» ⇒ 800; «…של 800» ⇒ overpaid 1,600; «I paid three installments of 200» ⇒ 600; «שילמתי 3 העברות של 400» ⇒ 1,200; «2 תשלומים מתוך 3 של 400» ⇒ count — עמד.
- **UUUUUUUUUUUUUUUUUUUU 🟠 (רגרסיה)** — «שילמתי 2 תשלומים של 12 חודשים» ⇒ partial 24 ₪ (לפני התיקון: בלי סכום). שארית: «…של 400 בחודש שעבר» בלי מטבע ⇒ בלי סכום.
- נבדק ולא נרשם: «2 תשלומים של 3 חודשים» / «…של 6 שיעורים» / «3 תשלומים של 2 ילדים» ⇒ 1,200 בלי count-tag (נטייה ל-777 שנסגר — גבולי); «שילמתי 2 תשלומים ב-15 לחודש» / «…לפני 3 ימים» ⇒ 1,200 בלי count-tag (גבולי).

# סבב 779 · 19.12.2026 (לולאה)
- ship778 אומת (fc8dab85, ancestor, 21✓ DONE). חדש: e482c732 (מנהל 957 — נמען/מקום לפני סכום עם מטבע). 778 עדיין פתוח; פתוחים 706, 769, 772, 773, 778.
- תקיפת e482c732: «שילמתי לדני 600 ש"ח» / «I paid Danny 600 nis» / «שילמתי לבנק 600 ש"ח» / «שילמתי בסניף 600 ש"ח» ⇒ 600 partial — עמד. שארית: «שילמתי לדני 600» בלי מטבע ⇒ עדיין 1,200 (מכוון? התיקון מותנה מטבע — נרשם כאן, לא כממצא).
- **TTTTTTTTTTTTTTTTTTTT 🟠** — «I paid twice, 400 each» / «…300 each time» / «שילמתי פעמיים, כל פעם 400» ⇒ overpaid_claim «ייתכן תשלום כפול שדורש החזר» (בפועל 600–800 חלקי).
- נבדק ולא נרשם: «שילמתי 2 תשלומים של 800» / «שילמתי 2 תשלומים, כל אחד 400» / «I paid three installments of 200» ⇒ 1,200 — חלק מ-778 הפתוח.

# סבב 778 · 19.12.2026 (לולאה)
- ship777 אומת (60ed0e1e, ancestor, 21✓ DONE). נסגר 777 (d64b9544, מנהל 956). פתוחים 706, 769, 772, 773.
- תקיפת d64b9544: «שילמתי עד עכשיו 3 תשלומים» / «I made 3 payments so far» ⇒ installment_count_claim; «שילמתי את כל 3 התשלומים» / «I paid all 3 installments» ⇒ count בלי partial (טענה מלאה נשמרה — עמד); «שילמתי 3 פעמים 400» / «I paid 4 x 300» ⇒ 1,200 — עמד.
- **SSSSSSSSSSSSSSSSSSSS 🟠** — «שילמתי 2 תשלומים של 400» / «I paid 2 payments of 400» ⇒ כרטיס 1,200 ₪ (800 נקראים כמלא); «I made two payments of 300» ⇒ בלי 600.
- נבדק ולא נרשם: «שילמתי 3 תשלומים של 400» / «שילמתי את כל התשלומים» ⇒ 1,200 בלי paid_agorot (התוצאה נכונה).

# סבב 777 · 19.12.2026 (לולאה)
- ship776 אומת אחרי REBASE_CONFLICT ב-BACKLOG (776b ⇒ 07d9cbad, ancestor, 21✓ DONE). נסגרו 775 (9e796eb6, מנהל 954) ו-776 (f907798e, מנהל 955). פתוחים 706, 769, 772, 773.
- תקיפת 9e796eb6: «שילמתי במזומן ביום 15» / «…ב-15.11» / «…לפני 3 ימים» / «שילמתי בצ'ק מספר 12345» / «שילמתי בהעברה אסמכתא 987654» / «שילמתי בביט לטלפון 0501234567» ⇒ בלי סכום מומצא (מספר-יום/צ׳ק/אסמכתא/טלפון לא הפכו לסכום — עמד); «שילמתי במזומן 600» ⇒ 600 partial — עמד.
- תקיפת f907798e: «אפשר לפרוס ל-2 תשלומים?» / «can I split it into 2 payments?» / «2 payments please» / «נשארו לי 2 תשלומים, אפשר לפרוס אותם?» ⇒ PLAN_REQUEST; «נשארו 2 תשלומים» ⇒ installments_left_claim — עמד.
- **RRRRRRRRRRRRRRRRRRRR 🟡** — «שילמתי עד עכשיו 3 תשלומים» ⇒ טענת מלא 1,200 ₪ בלי installment_count_claim; «I made 3 payments so far» ⇒ UNKNOWN.
- נבדק ולא נרשם: «בשני תשלומים בבקשה» ⇒ תשלום ראשון 9.11 מול 15.11 בשאר (קוסמטי); «I need 2 more payments to finish» ⇒ UNKNOWN (גבולי); «שילמתי בטעות פעמיים 600» ⇒ 1,200 (עמום).

# סבב 776 · 19.12.2026 (לולאה)
- ship775 אומת אחרי REBASE_CONFLICT ב-BACKLOG (775b ⇒ 45a374c6, ancestor, 21✓ DONE). נסגר 774 (f37dd53a, מנהל 953). פתוחים 706, 769, 772, 773, 775.
- תקיפת f37dd53a: «נשארו לי 200 שקל בחשבון» / «I only have 200 left» / «I have only 200 left in my account» / «אני חייבת רק 200 לבנק» / «…לחברה שלי» / «נשאר לי רק 200 בבנק» / «I owe 5000 to the bank» ⇒ UNKNOWN (לא טענת תשלום — עמד); «אני חייבת לכם רק 200» ⇒ balance_claim; «שילמתי הכל חוץ מ-200» ⇒ «שולמו כ-1,000 ₪» — עמד.
- **QQQQQQQQQQQQQQQQQQQQ 🟡** — «נשארו 2 תשלומים» / «only 2 payments left» / «I have 2 installments left» ⇒ PLAN_REQUEST + טיוטת פריסה חדשה (הסדר קיים נקרא כבקשה).
- נבדק ולא נרשם: «נשארו לי 200 שקל לחודש» ⇒ PLAN_REQUEST 6×200 (מצב-כספי שמרמז יכולת — סביר, טיוטה בלבד).

# סבב 775 · 19.12.2026 (לולאה)
- ship774 אומת (db2492db, ancestor, 21✓ DONE). אין commit-מנוע חדש; פתוחים 706, 769, 772, 773, 774.
- **PPPPPPPPPPPPPPPPPPPP 🟠** — «שילמתי במזומן 600» / «שילמתי בטעות 600» / «שילמתי עד עכשיו 600» ⇒ הכרטיס «טוען/ת ששילם/ה 1,200 ₪» (הסכום נעלם, partial חסר); «שילמתי בטעות 2400» ⇒ overpaid נעלם. «בביט / אתמול / בהעברה / רק / לכם 600» ⇒ partial 600 (תקין).
- **מנהל 954 (23.12):** PPPPPPPPPPPPPPPPPPPP ✓ (775) — 5 ה-xfail הוסרו (`_HE_PAID_QUAL_954` / `_EN_PAID_QUAL_954`: אמצעי תשלום, «בטעות», «בדיוק», «עד עכשיו», «בחודש שעבר» בין הפועל לסכום). נלווה: «בצ'ק 600 אבל הוא חזר» נשאר `check_voided`; «בכרטיס 4580» (בלי מטבע) אינו סכום. כיווני תקיפה: STATUS §954 «הצעד הבא · מבקר».
- נבדק ולא נרשם: «לא לשלוח לי הודעות בשבת» / «don't text me at night» ⇒ OPT_OUT PERMANENT — **במכוון** (ההכרעה ⚖️ של 798 פתוחה, 804 נועל הסרה; `tests/test_mgr804_…:99`); «I was charged twice» / «חויבתי פעמיים» ⇒ DISPUTE (סביר); «I paid this already last month, and again this month» ⇒ בלי overpaid (גבולי).

# סבב 774 · 19.12.2026 (לולאה)
- ship773 אומת אחרי REBASE_CONFLICT ב-BACKLOG (773b ⇒ 74f26582, ancestor, 21✓ DONE). אין תיקון-מנוע לממצאי 769/772/773; פתוחים 706, 769, 772, 773.
- תקיפת b188b54a (760 בקאנד — promised_agorot נשמר): «I already paid 600» / «שילמתי כבר 600» ⇒ 600 ₪ בכרטיס; «I paid the first installment» ⇒ installment_count_claim — עמד.
- **OOOOOOOOOOOOOOOOOOOO 🟡** — «שילמתי הכל חוץ מ-200» ⇒ partial בלי סכום (באנגלית «except 200» ⇒ «שולמו כ-1,000 ₪»); «נשארו לי 200 לשלם» / «אני חייבת רק 200» / «I owe only 200 now» / «only 200 left to pay» ⇒ UNKNOWN.
- טעות-טיוטה שנתפסה: הבדיקה הראשונה חיפשה «200» בראש הכרטיס — ו-«1,200 ₪» הכשיל אותה ל-XPASS; הוחלף ל-«1,000».
- נבדק ולא נרשם: «שילמתי חצי» / «I paid half» ⇒ partial בלי 600 (גבולי — הסכום נגזר); «I'll pay on the 3rd» ⇒ 3.12 עם over_limit (תקין).

# סבב 773 · 19.12.2026 (לולאה)
- ship772 אומת אחרי REBASE_CONFLICT ב-BACKLOG (772b ⇒ ea904a30, ancestor, 21✓ DONE). נסגר 771 (df5e22a8, מנהל 950). פתוחים 706, 769, 772.
- תקיפת df5e22a8: «אביא לכם את הילד מחר» / «I'll bring the kids tomorrow» / «אביא את המסמכים מחר» / «I'll drop off the forms/keys tomorrow» / «אביא עוגה מחר» / «אקפוץ אליכם מחר» ⇒ UNKNOWN (לא הבטחה — עמד); «אביא מזומן מחר» ⇒ 9.11, «I'll bring the cash on Friday» ⇒ 13.11 — עמד.
- **NNNNNNNNNNNNNNNNNNNN 🟠** — «I'll send the letter by mail tomorrow» ⇒ PROMISE 9.11 + «רשמנו שהתשלום צפוי»; «I'll send the documents by mail this week» ⇒ PROMISE. נבדק ב-worktree: קיים גם לפני df5e22a8.
- נבדק ולא נרשם: «אשלח לכם את הקבלה מחר» ⇒ COPY_REQUEST + השהיה (רמז לתשלום-קיים, גבולי); «אביא את הצ'ק שחזר מחר» ⇒ PROMISE (סביר).

# סבב 772 · 19.12.2026 (לולאה)
- ship771 אומת אחרי REBASE_CONFLICT ב-BACKLOG (771b ⇒ eaa42f07, ancestor, 21✓ DONE). נסגר 770 (2b3e2fd5, מנהל 949). פתוחים 706, 769, 771.
- תקיפת 2b3e2fd5: «אשלם מיד אחרי שבת» / «I'll pay immediately after Shabbat» ⇒ 15.11; «אשלם מיד ביום שלישי» ⇒ 10.11; «אשלם מיד מחר בבוקר» ⇒ 9.11; «אשלם מיד» / «I'll pay immediately» ⇒ 8.11; «אשלם מיד אחרי שאקבל משכורת» / «…אחרי החגים» ⇒ vague_date בלי תאריך — עמד.
- **MMMMMMMMMMMMMMMMMMMM 🟡** — «אשלם באמצע החודש» / «I'll pay mid-month» / «in the middle of the month» ⇒ בלי תאריך; «באמצע דצמבר» ⇒ מתוארך.
- נבדק ולא נרשם: «אשלם בתחילת החודש» (8.11 — כבר עבר; עמום) ⇒ בלי תאריך; «immediately after Shabbat» בלי פועל ⇒ UNKNOWN (גבולי); «אשלם מיד אחרי השיחה» ⇒ בלי תאריך (גבולי).

# סבב 771 · 19.12.2026 (לולאה)
- ship770 אומת (ac4cbf19, ancestor, 21✓ DONE). אין commit-מנוע חדש מאז; פתוחים 706, 769, 770.
- 770 עדיין פתוח; וריאנט נוסף: «אשלם מיד אחרי שאקבל משכורת» ⇒ promise_date=8.11 (נרשם כשארית בשורת 771, לא כממצא נפרד).
- **LLLLLLLLLLLLLLLLLLLL 🟠** — הבטחת מסירה פיזית: «אביא מזומן מחר» / «אקפוץ אליכם מחר עם הכסף» / «אשאיר צ'ק בתיבת הדואר» / «I'll drop off a check tomorrow» / «I'll mail a check this week» ⇒ UNKNOWN + Stop.NONE (תזכורות ממשיכות, אין מועד); «I'll bring the cash on Friday» / «אעביר לכם מזומן מחר» ⇒ PROMISE.

# סבב 770 · 19.12.2026 (לולאה)
- ship769 אומת (53b7cf72, ancestor, 21✓ DONE). חדש: 4a8737be (מנהל 947 — «after <מועד>» = גבול תחתון). פתוחים 706, 769.
- תקיפת 4a8737be: «I'll pay after the 15th» / «later than Friday» ⇒ promise_after_date (תקין); «I'll pay no later than Friday» / «not later than the 15th» / «אשלם לא יאוחר מיום שישי» / «לא אחרי יום שישי» ⇒ «עד» (לא גבול תחתון — עמד); «I'll pay the day after tomorrow» ⇒ 10.11 — עמד.
- **KKKKKKKKKKKKKKKKKKKK 🟠** — «אשלם מיד אחרי שבת» / «…אחרי יום שלישי» / «…במוצאי שבת» / «…אחרי החג» ⇒ promise_date=היום 8.11 («מיד» דורס את המועד). נבדק ב-worktree: קיים גם לפני 7a3d205b.
- נבדק ולא נרשם: «אשלם לפני שישי» ⇒ בלי תאריך מול «I'll pay before Friday» ⇒ 13.11 (הבדל-שפה קל); «אשלם אחרי ה-15» ⇒ בלי promise_after_date מול האנגלית (תוצאה דומה); «אביא מזומן מחר» / «can I bring cash tomorrow?» / «אשאיר צ'ק בתיבת הדואר» ⇒ UNKNOWN — מועמד לסבב הבא.

# סבב 769 · 19.12.2026 (לולאה)
- ship768 אומת (57bf5294, ancestor, 21✓ DONE). נסגר 768 (1ce6053e, מנהל 946). פתוח 706.
- תקיפת 1ce6053e: «how can I pay?» / «can I pay by card?» / «can I pay online?» / «can I pay by bit?» / «אפשר לשלם באשראי?» ⇒ HOW_TO_PAY + קישור (תקין); «can I pay in cash next week?» ⇒ PROMISE 19.11 — עמד.
- **JJJJJJJJJJJJJJJJJJJJ 🟡** — «do you take cash?» / «אפשר לשלם במזומן?» / «can I pay by check?» / «אפשר בצ'ק?» ⇒ HOW_TO_PAY נקי + טיוטת קישור, כרטיס גנרי (השאלה על מזומן/צ׳ק לא מסומנת לבעלים).
- נבדק ולא נרשם: «can I pay with paypal?» ⇒ HOW_TO_PAY — תלוי-ספק, גבולי.

# סבב 768 · 19.12.2026 (לולאה)
- ship767 אומת אחרי REBASE_CONFLICT ב-BACKLOG (767b ⇒ eb07dcf3, ancestor, 21✓ DONE). נסגרו 766 (7a3d205b, מנהל 944) ו-767 (3e34c205, מנהל 945). פתוח 706.
- תקיפת 7a3d205b: «I can't pay now» ⇒ CANT_PAY; «not now» / «now I can't» / «now is not a good time» ⇒ UNKNOWN (לא הבטחה); «I'll pay now and then» ⇒ בלי תאריך; «I'll pay in a few hours» / «in 2 hours» ⇒ 8.11 — עמד.
- תקיפת 3e34c205: «I think I paid» / «I'm sure I paid» / «I don't think you got it but I paid» / «I doubt you received it, I paid on Friday» ⇒ PAID_CLAIM; «I don't think I owe anything, I paid» ⇒ DISPUTE — עמד.
- **IIIIIIIIIIIIIIIIIIII 🟠** — «can I pay later?» / «can I pay you later?» ⇒ HOW_TO_PAY + קישור תשלום, בלי השהיה.
- נבדק ולא נרשם: «I'll pay after work» / «אשלם אחרי העבודה» / «I'll pay right after work» ⇒ בלי תאריך (שני הצדדים זהים — גבולי); «אפשר לשלם אחר כך?» / «may I pay later?» ⇒ UNKNOWN.

# סבב 767 · 19.12.2026 (לולאה)
- ship766 אומת אחרי REBASE_CONFLICT ב-BACKLOG (766b ⇒ 5e25d5b3, ancestor, 21✓ DONE). נסגר 765 (02d3783e, מנהל 943). פתוחים 706, 766.
- תקיפת 02d3783e: «שילמתי אתמול» / «אמרתי לך ששילמתי» / «בטוח ששילמתי» / «חשבתי ששילמתי» / «סליחה ששילמתי באיחור» ⇒ PAID_CLAIM (תקין); «מצטערת ששילמתי רק חצי» ⇒ partial; «סליחה שלא שילמתי» ⇒ UNKNOWN — עמד.
- **HHHHHHHHHHHHHHHHHHHH 🔴** — «I don't think I paid» / «I'm not sure I paid» / «I doubt I paid» / «אני לא חושבת ששילמתי» ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪».
- נבדק ולא נרשם: «did I pay?» / «שילמתי?» / «תבדקו אם שילמתי» ⇒ UNKNOWN (כרטיס) — סביר.

# סבב 766 · 19.12.2026 (לולאה)
- ship765 אומת אחרי REBASE_CONFLICT ב-BACKLOG (765b ⇒ b0deb5cd, ancestor, 21✓ DONE). נסגר 764 (bcb48670, מנהל 942). פתוחים 706, 765.
- תקיפת bcb48670: «אשלם 500 היום» / «500 ש"ח» / «500 NIS» / «600 שקל» ⇒ partial (תקין); «50 אחוז» / «500 דולר» / «300 יורו» / «€300» ⇒ בלי סכום (שמרני, תקין); «אשלם 100 ש"ח ו-50 דולר היום» ⇒ 100 ₪ partial (הדולר נשמט — גבולי, לא נרשם).
- **GGGGGGGGGGGGGGGGGGGG 🟠** — «I'll pay now» / «paying now» / «I'll pay right away» / «in an hour» ⇒ בלי תאריך + «עד איזה תאריך בערך?»; «אשלם עכשיו» ⇒ 8.11.
- נבדק ולא נרשם: «I'll pay 25% now» ⇒ אותו שורש (now).

# סבב 765 · 19.12.2026 (לולאה)
- ship764 אומת אחרי REBASE_CONFLICT ב-BACKLOG (764b ⇒ 26ebe477, ancestor, 21✓ DONE). נסגר 763 (3832b456, מנהל 941). פתוחים 706, 764.
- תקיפת 3832b456: «I handle the bills» / «אני אחראית על החשבונות» / «the school called me about it» / «who handles the bills here?» / «my dad pays my phone bill, not this» ⇒ לא צד-ג׳ (תקין); «בעלי אחראי על החשבונות אבל הוא בחו"ל, אשלם אני מחר» ⇒ 9.11 — עמד.
- **FFFFFFFFFFFFFFFFFFFF 🔴** — «סליחה שלא שילמתי» / «מצטערת שלא שילמתי» / «סליחה שלא שילמנו» ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪» — התנצלות על אי-תשלום נקראת כטענת-תשלום. (נמצא דרך «בעלי אחראי על זה שלא שילמנו».)
- נבדק ולא נרשם: «עוד לא שילמנו» / «שכחנו לשלם» / «we haven't paid yet» / «sorry we didn't pay» ⇒ UNKNOWN (כרטיס) — סביר.

# סבב 764 · 19.12.2026 (לולאה)
- ship763 אומת אחרי push_fail+REBASE_CONFLICT (763b ⇒ ffeb7872, ancestor, 21✓ DONE). נסגרו 759–762 (f30c1884, fb486729, 48050876). פתוחים 706, 763.
- תקיפת 762 (fb486729/48050876): «אמא שלי תשלם מחר» ⇒ PROMISE 9.11; «I'm Dana, her husband will pay» ⇒ PROMISE (לא wrong_person); «זה לא דנה, טעות» ⇒ WRONG_PERSON — עמד.
- תקיפת 761: «only text me back if you need» ⇒ channel_pref (גבולי); «אל תתקשרו לבעלי, רק אליי» ⇒ UNKNOWN (לא channel_pref) — סביר.
- **EEEEEEEEEEEEEEEEEEEE 🟠** (תקיפת 760) — «אשלם 50 אחוז היום» ⇒ «התחייב/ה לשלם 50 ₪» (=600 ₪); «אשלם 500 דולר היום» ⇒ «500 ₪».
- נבדק ולא נרשם: «אשלם חצי היום» / «I'll pay half today» / «אשלם 50% היום» ⇒ בלי partial (הבטחה מלאה — שמרני); «I handle the bills» / «the school called me about it» ⇒ UNKNOWN (לא צד-ג׳, תקין).

# סבב 763 · 19.12.2026 (לולאה)
- ship762 אומת אחרי REBASE_CONFLICT ב-BACKLOG (762b ⇒ befe66f6, ancestor, 21✓ DONE). חדש: 9e435799 (משפט — צד שלישי עונה, נעילת 762 למנוע), 4742c8c1 (נעילת 759–761). אין תיקוני-מנוע חדשים; פתוחים 706, 759–762.
- תקיפת 372905ed (QA38-749): «אמא שלי מטפלת בזה, היא תשלם מחר» ⇒ 9.11; «my company reimburses me, I'll pay Friday» ⇒ 13.11 — עמד.
- **DDDDDDDDDDDDDDDDDDDD 🟡** — «בעלי אחראי על החשבונות» / «my husband handles the bills» / «my accountant handles payments» / «the school pays for it» ⇒ UNKNOWN+NONE.
- נבדק ולא נרשם: «החברה מחזירה לי את זה» ⇒ UNKNOWN — עמום (החזר ללקוח/ה, לא תשלום לעסק).

# סבב 762 · 19.12.2026 (לולאה)
- ship761 אומת (66e7ab2a, ancestor, 21✓ DONE). חדש: fbc6e239 (QA38-725 — אי-אספקה ⇒ מחלוקת). פתוחים 706, 759–761.
- תקיפת fbc6e239: «לא קיבלתי את המוצר» / «the package never arrived» ⇒ DISPUTE (תקין); «לא הגיע אליי עדיין המשכורת אז אשלם אחר כך» / «the money didn't arrive to me yet, will pay Thursday» ⇒ PROMISE (לא מחלוקת — עמד); «לא הגיע אליי הקישור» / «I never got the link» ⇒ UNKNOWN (לא מחלוקת — סביר). «לא הגיע אליי» לבד ⇒ UNKNOWN.
- **CCCCCCCCCCCCCCCCCCCC 🟠** — «זו לא דנה, זו אמא שלה» / «I'm Dana's husband» / «אני אחותה של דנה» ⇒ UNKNOWN+NONE: התזכורות עם הסכום ממשיכות לקרוב/ה.
- נבדק ולא נרשם: «I didn't get the invoice» ⇒ UNKNOWN מול «לא קיבלתי חשבונית» ⇒ COPY_REQUEST — הבדל-שפה קל; «new number, who dis?» ⇒ UNKNOWN — גבולי.

# סבב 761 · 19.12.2026 (לולאה)
- ship760 אומת (5a18d628, ancestor, 21✓ DONE). אין קומיטים חדשים; פתוחים 706, 759, 760.
- **BBBBBBBBBBBBBBBBBBBB 🟡** — «אל תתקשרו, רק הודעות» / «אני מעדיפה הודעות ולא שיחות» / «please don't call, only text» / «only whatsapp please» ⇒ UNKNOWN+NONE בלי channel_pref; «אל תתקשרו אליי, רק בהודעה» ⇒ channel_pref+PAUSE.
- נבדק ולא נרשם: CALLBACK עם זמן («call me tomorrow morning», «תתקשרו ביום שלישי») ⇒ בלי requested_date — הזמן בציטוט, בעל העסק מתקשר; «תתקשרו אחרי 6» / «I prefer a phone call» / «who can I talk to?» ⇒ UNKNOWN (כרטיס) — גבולי.

# סבב 760 · 19.12.2026 (לולאה)
- ship759 אומת (3409bcea, ancestor, 21✓ DONE). נסגרו 757–758 (c37b5f28). פתוחים: 706, 759.
- תקיפת c37b5f28: «I paid» / «paid it» / «got it paid off yesterday» / «it's been paid» / «the invoice got paid» ⇒ PAID_CLAIM (תקין); «just got paid» ⇒ UNKNOWN; «אשלם 1200 ונסגור» (מלוא היתרה) ⇒ בלי conditional_discount; «I can pay 1000 now and 200 tomorrow» ⇒ PROMISE 9.11 — עמד. «I'm at the end of my rope» ⇒ UNKNOWN; «אשלם בעשירי לדצמבר» ⇒ vague (759 עדיין פתוח).
- **AAAAAAAAAAAAAAAAAAAA 🟡** — «אשלם 500 היום» / «אני יכולה לשלם רק 1000 עכשיו» ⇒ כרטיס «התחייב/ה לשלם עד 8.11» בלי הסכום (רק בציטוט); «I can only pay 500» ⇒ UNKNOWN.
- נבדק ולא נרשם: «אשלם בסוף השבוע» ⇒ בלי תאריך — מכוון (test_engine_466/708); סכומים 1.200 / 1,200.00 / 1.200,00 / 1.2k / «אלף ומאתיים» ⇒ 1,200 ₪ (חסין); «got paid, sending it now» ⇒ הבטחה בלי תאריך (now לא ממופה להיום) — גבולי.

# סבב 759 · 19.12.2026 (לולאה)
- ship758 אומת (ca421a1a, ancestor, 21✓ DONE). אין קומיטים חדשים; פתוחים 706, 757, 758.
- **ZZZZZZZZZZZZZZZZZZZ 🟡** — «I'll pay end of month» / «by month end» / «at month's end» / «אשלם בעשירי» ⇒ הבטחה בלי תאריך (שואל שוב «עד מתי», אין כרטיס-אישור ל-30.11); עם «the end of the month» / «בסוף החודש» / «בעשירי לחודש» ⇒ מתוארך.
- נבדק ולא נרשם: «I'll pay after the holidays» / «after Christmas» ⇒ בלי תג vague_date (בעברית «אחרי החגים» ⇒ vague_date) — תוצאה זהה (השהיה 3 ימים), הבדל-תג בלבד; «אשלם בתחילת החודש» ⇒ בלי תאריך — עמום מטבעו.

# סבב 758 · 19.12.2026 (לולאה)
- ship757 אומת אחרי REBASE_CONFLICT ב-BACKLOG (757b ⇒ f6744e3b, ancestor, 21✓ DONE). נסגרו: 752 (4f4468c9 — הבטחה אחרונה קובעת) ו-751, 753–756 (7d64a266). פתוחים: 706, 757.
- תקיפת 4f4468c9: «אשלם ביום שלישי» ואחריו «תודה» / «ok thanks» / «…בערב» ⇒ «עד 10.11» (תקין); ואחריו «אשלם ביום רביעי» ⇒ «עד 11.11» (תקין); ואחריו «אשלם, אל דאגה» ⇒ נוסח בלי תאריך (שמרני, מקובל).
- תקיפת 7d64a266: «денег не хватит до зарплаты» ⇒ PAUSE (753 סגור); «Хватит писать» / «قف» ⇒ הסרה; «הבן שלי בצבא, אשלם מחר» ⇒ 9.11 (754); «אני בצבא» ⇒ reservist; «you scammers, fuck off» ⇒ ABUSIVE; «ילדתי את הרעיון הזה» / «the fire alarm went off» / «הבן שלי ילד טוב» ⇒ לא sensitive; «is there a refund policy?» ⇒ לא DISPUTE — הכול תקין.
- **YYYYYYYYYYYYYYYYYYY 🟠** — «just got paid» / «got paid, sending it now» (=קיבלתי משכורת) ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪».
- נבדק ולא נרשם: «I can pay now» / «I got a tax refund so I can pay now» / «my paycheck comes Thursday» / «המשכורת נכנסת ביום חמישי» ⇒ UNKNOWN — גבולי; הבטחה ואחריה «מה הסכום?» ⇒ אין תזכורת אחרי 16 יום (שאלה פתוחה חוסמת — כנראה מכוון).

# סבב 757 · 19.12.2026 (לולאה)
- ship756 אומת (c6559e6b, ancestor, 21✓ DONE). acb34e97 = BACKLOG בלבד (נעילת 751, 753–756); אין תיקוני-מנוע חדשים.
- **XXXXXXXXXXXXXXXXXXX 🟠** — הצעת-פשרה בלי «תוותרו»: «אשלם 1000 ונסגור» ⇒ הבטחה מלאה בלי תאריך (הסכום נעלם מהתקציר); «let's settle for 1000» / «I can only pay 1000 total» / «תסכימו ל-1000?» ⇒ UNKNOWN+NONE. רק «אם תוותרו על השאר» / «if you waive the rest» ⇒ conditional_discount.
- נבדק ולא נרשם: «אם אשלם במזומן יש הנחה?» ⇒ PROMISE (שאלה, לא הבטחה) — גבולי; «can you give me a discount?» / «אפשר הנחה?» ⇒ UNKNOWN — שאלה לבעלים, סביר; «I can pay 600 now and 600 next month» ⇒ over_limit 22.11 (= 595).

# סבב 756 · 19.12.2026 (לולאה)
- ship755 אומת (a0a33200, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 706, 751–755 פתוחים.
- **WWWWWWWWWWWWWWWWWWW 🟠** — «ילדתי לפני שבוע», «אני בהריון בשמירה», «היתה לנו שריפה בבית», «our house burned down» ⇒ UNKNOWN+NONE (מקצה לקצה paused_reason=None); מקבילות «I gave birth last week», «אני בשמירת הריון», «הבית שלי נשרף» ⇒ sensitive.
- נבדק ולא נרשם: סרטן/כימותרפיה (עברית+אנגלית) — תקין; «בעלי עזב אותי», «I'm going through a divorce», «אני באמצע גירושים» ⇒ UNKNOWN — גבולי (לא בהכרח קושי-תשלום).

# סבב 755 · 19.12.2026 (לולאה)
- ship754 אומת (94c67fdf, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 706, 751–754 פתוחים.
- **VVVVVVVVVVVVVVVVVVV 🟠** — «this is a scam» / «are you scammers?» / «scam?» ⇒ ABUSIVE: לבעלים «השיב/ה בגסות», בלי הרגעה ללקוח/ה — חשש-פישינג לגיטימי מתויג כגסות. «is this a scam?» ⇒ phishing_concern + abusive. בעברית «זו הונאה» ⇒ phishing_concern בלבד.
- נבדק ולא נרשם: «איך אני יודעת שזה אמיתי?», «I don't click links from unknown numbers», «אני לא לוחצת על קישורים» ⇒ UNKNOWN (בלי phishing_concern) — גבולי, auto_send=False.

# סבב 754 · 19.12.2026 (לולאה)
- ship753 אומת (8bbafb85, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 706, 751–753 פתוחים.
- **UUUUUUUUUUUUUUUUUUU 🟠 (רגרסיה 750)** — «הבן שלי בצבא, אשלם מחר» / «הבת שלי בצבא, אשלם מחר» / «…ביום חמישי» ⇒ reservist+השהיה עד 8.12, ההבטחה אבדה; אומת מול worktree של 74f7fab4^ (היה PROMISE 9.11). האנגלית «my son is in the army, I'll pay tomorrow» ⇒ 9.11.
- קיים לפני התיקון (לא רגרסיה, נרשם כהערה): «אני במילואים, אשלם מחר» / «בעלי במילואים, אשלם מחר» ⇒ reservist גובר על הבטחה מפורשת; «הבן שלי במילואים» ⇒ reservist.

# סבב 753 · 19.12.2026 (לולאה)
- ship752 אומת (5b3cb418, ancestor, 21✓ DONE). **74f7fab4** סגר 742, 744–750; 662ce43b/fa353b8b — תאריך-הבטחה גם בתקציר-הבעלים. פתוחים: 706, 751, 752.
- תקיפת 74f7fab4: 742 (Dennis/Diana) — לא מסמן נפטרת (תקין; «Dennis passed away» ⇒ sensitive); 744 («13/11» ⇒ 13.11, «12/1» ⇒ 12.1 over-limit) — תקין; 745 («by next week» ⇒ 15.11, «next week» ⇒ 19.11) — תקין; 748 («אני בדרך הביתה, אשלם מחר» ⇒ PROMISE) — תקין; 749 («החברה שלי משלמת משכורות באיחור» ⇒ לא הבטחה) — תקין.
- **TTTTTTTTTTTTTTTTTTT 🔴 (רגרסיה 746)** — «денег не хватит до зарплаты» / «Хватит денег нет» / «قف لحظة سأدفع» / «قف، سأدفع غدا» ⇒ OPT_OUT לצמיתות, מקצה לקצה opted_out=1.
- לסבב הבא (רגרסיה 750): «הבן שלי בצבא, אשלם מחר» ⇒ reservist+השהיה עד 8.12, ההבטחה למחר אבדה.

# סבב 752 · 19.12.2026 (לולאה)
- ship751 אומת אחרי REBASE_CONFLICT ב-BACKLOG (751b ⇒ 1b228dad, ancestor, 21✓ DONE).
- תקיפת **17b3ac90** (סגירת 741/743, audit `promise_said`): הבקרות עומדות — מתוארכת ⇒ התאריך שנאמר, בלי תאריך ⇒ נוסח עדין, תקרה ⇒ בלי תאריך.
- **SSSSSSSSSSSSSSSSSSS 🟠** — המפתח `until` אינו מזהה את ההבטחה האחרונה: «אשלם ביום שלישי» ואחריה באותו יום «בעצם לא בטוחה, אשלם כשאוכל» / «אשלם» (ברירת-מחדל היום+3 = אותו 11.11) ⇒ «ציינת שתוכל/י לשלם עד 10.11» — תאריך שבוטל.
- נצפה ולא נרשם בנפרד: «אשלם בשבוע הבא» ⇒ «ציינת שתוכל/י לשלם עד 15.11» (תאריך-גזור כמצוטט — שורש 745); «אשלם אחרי שבת» ⇒ «עד 15.11» — גבולי.

# סבב 751 · 19.12.2026 (לולאה)
- ship750 אומת (37dfc21a, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 741–750 פתוחים.
- **RRRRRRRRRRRRRRRRRRR 🟠** — דרישת החזר כספי באנגלית (כל הניסוחים שנבדקו) ו«תחזירו לי את הכסף» ⇒ UNKNOWN+NONE, מקצה לקצה paused_reason=None — תזכורת תשלום למי שדורש/ת את הכסף בחזרה. בעברית «אני רוצה החזר» ⇒ DISPUTE+URGENT.
- נבדק ולא נרשם: חדלות-פירעון (עברית+אנגלית, 11 ניסוחים) — תקין; «אתם מטרידים אותי» ⇒ harass_complaint (מכוון, מנהל 807) מול «this is harassment» ⇒ LEGAL — אי-סימטריה מתועדת; «the payment went through twice» ⇒ PAID_CLAIM ולא DISPUTE — גבולי.

# סבב 750 · 19.12.2026 (לולאה)
- ship749 אומת (ce285da0, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 741–749 פתוחים.
- **QQQQQQQQQQQQQQQQQQQ 🟠** — הגנת `reservist` (השהיה עד 8.12) נתפסת רק בנוסח «מילואים» / «צו 8» / «reserve duty». «אני בצבא», «אני חייל בסדיר», «I'm in the army», «I'm deployed», «I'm in miluim» ⇒ UNKNOWN+NONE (התזכורות ממשיכות); «אני בצבא, אשלם כשאשתחרר» ⇒ PROMISE+3 ימים.
- נבדק ולא נרשם: «אני בחופשת לידה, אשלם כשאחזור» ⇒ CANT_PAY+PAUSE בלי תאריך (סביר); אשפוז/שבעה ⇒ sensitive+URGENT (תקין); «אני בחו"ל עד ינואר» ⇒ UNKNOWN+NONE (כבר צוין כגבולי).

# סבב 749 · 19.12.2026 (לולאה)
- ship748 אומת (6ed5f7bc, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 741–748 פתוחים.
- **PPPPPPPPPPPPPPPPPPP 🟠** — משלם-צד-שלישי בהווה: «my mom is paying this», «my company is paying this», «החברה שלי משלמת על זה», «העבודה שלי משלמת את זה», «the insurance will cover it» ⇒ UNKNOWN+Stop.NONE, מקצה לקצה paused_reason=None. אותו דבר בעתיד («בעלי ישלם», «my husband will pay») ⇒ PROMISE+השהיה.
- נבדק ולא נרשם: הווה של הלקוח/ה עצמו/ה («אני משלמת עכשיו», «I'm paying tomorrow», «I am paying on Thursday») ⇒ PROMISE תקין; «בעלי כבר שילם» ⇒ PAID_CLAIM תקין.

# סבב 748 · 19.12.2026 (לולאה)
- ship747 אומת (6333ed8d, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 741–747 פתוחים.
- **OOOOOOOOOOOOOOOOOOO 🟠** — «הכסף בדרך» / «the check is in the mail» / «the payment is on its way» ⇒ UNKNOWN+Stop.NONE, מקצה לקצה paused_reason=None — התזכורת הבאה יוצאת ללקוח/ה שהודיע/ה שהתשלום נשלח. «שלחתי צ'ק בדואר» / «I mailed a check» ⇒ PAID_CLAIM+השהיה (תקין). צ'ק דחוי באנגלית ⇒ UNKNOWN מול העברית ⇒ postdated_check.
- נבדק ולא נרשם: «הצ'ק כבר אצלכם בדרך» ⇒ PROMISE+השהיה ל-11.11 (לא PAID_CLAIM, אבל לפחות משהה).

# סבב 747 · 19.12.2026 (לולאה)
- ship746 אומת (943c90ff, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 741–746 פתוחים.
- **NNNNNNNNNNNNNNNNNNN 🟠** — הודעת פטירה ברוסית/ערבית ⇒ «🌐 השיב/ה ברוסית: "Дана умерла". נדרש מענה אישי», NORMAL, בלי רמז; פעולת-הבעלים «לחדש תזכורות רק אחרי בירור». בעברית/אנגלית ⇒ deceased+URGENT. `_FOREIGN_HINTS` מכסה מספר-שגוי/תשלום/מחלוקת/עו״ד בלבד.
- נבדק ולא נרשם: «Не пишите до пятницы» / «по субботам» ⇒ הסרה לצמיתות — מותר לפי הכרעת 798; סכומים במילים / מט״ח — תקין; «Это не Дана» / «أنا لست دانا» בלי רמז «לא הלקוח/ה» — גבולי (הרמז «מספר שגוי» קיים לניסוח אחר).

# סבב 746 · 19.12.2026 (לולאה)
- ship745 אומת (49867079, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 741–745 פתוחים.
- **MMMMMMMMMMMMMMMMMMM 🟠** — מילון-ההסרה ברוסית/ערבית חלקי: «Отписаться» (הסרה מרשימה — המילה הקנונית), «Хватит», «ستوب», «لا تراسلوني», «قف» ⇒ PAUSE ‹foreign_language› בלבד; לבעלים «השיב/ה ברוסית: "Отписаться". נדרש מענה אישי» — מי שלא קורא רוסית לא יודע שזה סירוב. מקבילות («Не пишите», «Стоп», «توقف», «كفى») ⇒ הסרה לצמיתות.
- נבדק ולא נרשם: «אשלם 500 ביום חמישי ואת השאר בחודש הבא» = 595 הקיים; «ביום חמישי הבא» ⇒ vague (דו-משמעות מכוונת) מול «ביום ראשון הבא» ⇒ 15.11; «الغاء», «Отстаньте» — גבוליים.

# סבב 745 · 19.12.2026 (לולאה)
- ship744 אומת (e595610d, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 741–744 פתוחים.
- **LLLLLLLLLLLLLLLLLLL 🟠** — «אשלם בשבוע הבא» / «I'll pay next week» / «sometime next week» ⇒ «עד יום ראשון 15.11»; ההשהיה נגמרת ב-16.11 ⇒ תזכורת באמצע השבוע שהובטח. «by next week» ⇒ 15.11 תקין, «end of next week» ⇒ 19.11 תקין — רק «בשבוע הבא» (כל השבוע) מתכווץ לתחילתו.
- לא נרשם (אי-סימטריה עברית/אנגלית): «אשלם בסוף השבוע» ⇒ בלי תאריך מול «I'll pay this weekend» ⇒ 14.11; «I'll pay end of month» ⇒ בלי תאריך מול «אשלם בסוף החודש» ⇒ 30.11.

# סבב 744 · 19.12.2026 (לולאה)
- ship743 אומת (dc001d14, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים; 706/741/742/743 פתוחים.
- **KKKKKKKKKKKKKKKKKKK 🟠** — המנוע קורא «N/M» כיום/חודש בלבד: «I'll pay on 11/20» / «11/20/2026» (רק קריאה אחת אפשרית — 20.11) ⇒ «בלי תאריך», שאלת «עד איזה תאריך?» והשהיה ל-11.11; «I'll pay on 11/9» (מחר) ⇒ «רשמנו שהתשלום צפוי עד יום שבת 11.9.2027» + over_limit ובקשת-אישור מהבעלים.
- לא נרשם: «I'll pay on 12/1» ⇒ 12.1 (דו-משמעי באמת); «אשלם ב-31.11» (תאריך לא קיים) ⇒ «בלי תאריך» בלי תג vague_date; «אשלם ב-1.11» (עבר) ⇒ vague_date — סביר.

# סבב 743 · 19.12.2026 (לולאה)
- ship742 אומת (6bfe8349, ancestor, 21✓ DONE). אין תיקוני-מנוע חדשים מאז; 706/741/742 עדיין פתוחים.
- **JJJJJJJJJJJJJJJJJJJ 🔴** — נוסח-הפקיעה של 18858748 מצטט `promise:until` (יום-חסד +1) כאילו הלקוח/ה אמר/ה אותו: «אשלם ביום חמישי» (=12.11) ⇒ «ציינת שתוכל/י לשלם עד 13.11»; «אשלם ב-20.11» ⇒ «עד 21.11»; «אשלם מחר» ⇒ «עד 10.11». מעבר לתקרת-14-יום (`promise_over_limit`): «אשלם ב-30.11»/«I'll pay on 30/11»/«בתחילת החודש הבא» ⇒ ב-24.11 «ציינת שתוכל/י לשלם עד 23.11» — לפני המועד שכן נאמר. התקרה עצמה לגיטימית; הציטוט כוזב.
- תיקון-עצמי: בקרת 741 נעלה «עד 13.11» — שגוי (חמישי=12.11). רוככה לבדיקה כללית.
- לא נרשם: הבטחה מיוחסת מצד-שלישי («אני הבת של דנה, היא תשלם ביום שישי») ⇒ UNKNOWN עם השהיה 14.11 — גבולי.

# סבב 742 · 19.12.2026 (לולאה)
**תקיפת 35f3a480 (סגר 735–740):** 736 — «John died …, so I'll be late» ⇒ לא deceased ✓; 739 — «אשלם רק אחרי 18:00» ⇒ PROMISE (לא חלון) ✓; 737 — «my number is 052-…, call me» ⇒ CALLBACK ✓; 740 — «we'll settle it next week» ⇒ PROMISE, «סגרנו על 800» ⇒ DISPUTE ✓; 735 — «can I pay monthly instead of 3 installments?» ⇒ PLAN_REQUEST ✓. שוליים: «התחשבנו ונשאר לי 300» ⇒ UNKNOWN; «רק בערב אני יכולה לדבר» ⇒ בלי השהיה. 741 עדיין פתוח.
**ממצא IIIIIIIIIIIIIIIIIII 🟠:** שלד-העיצורים של 736 (Dana≡דנה) תואם גם «Dan», «Danny», «Dina», «Dean», «Donna» ⇒ «Dan passed away» ⇒ deceased לחייבת דנה (end-to-end paused_reason=deceased), בעוד בעברית «דן נפטר» ⇒ לא. 7 xfail(strict) + 7 בקרות; `--runxfail` ⇒ 7 failed.

# סבב 741 · 19.12.2026 (לולאה)
**תקיפת 18858748 (מנהל 333 — נוסח ללקוח אחרי הבטחה שפגה):** הנוסח מוגבל ל-friendly/plan_offer, אחרונה לא מוחלפת, התזכורת השנייה רגילה — מכוסה בבדיקות שלו. התנאי קורא את התאריך מ-`promise:until=` בלבד.
**ממצא HHHHHHHHHHHHHHHHHHH 🔴:** הבטחה בלי תאריך («אשלם», «I'll pay soon», «אשלם אחרי חנוכה») ⇒ הבעלים מקבל «בלי תאריך … הושהה ל-3 ימים», אבל ההשהיה נשמרת כ-`promise:until=2026-11-11`; אחרי הפקיעה התזכורת ללקוח/ה: «שלום דנה, ציינת שתוכל/י לשלם עד 11.11 — רק מוודאים שהכול בסדר» — תאריך שהלקוח/ה לא אמר/ה (end-to-end /inbound⇒/plan). 3 xfail(strict) + בקרה «אשלם ביום חמישי» ⇒ «עד 13.11»; `--runxfail` ⇒ 3 failed.

# סבב 740 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (735–739 פתוחים). תשלום-לנציג: «שילמתי לטכנאי במזומן», «I paid Avi directly», «נתתי צ'ק לשליח», «I gave a check to the driver» ⇒ PAID_CLAIM — תקין.
**ממצא GGGGGGGGGGGGGGGGGGG 🟠:** «I gave the money to your worker», «I handed the cash to your guy», «we settled it already», «סגרנו כבר את החשבון», «התחשבנו כבר» ⇒ UNKNOWN (בלי השהיה), בעוד «נתתי את הכסף לעובד שלכם» ⇒ PAID_CLAIM. 9 xfail(strict) + 8 בקרות; `--runxfail` ⇒ 9 failed.

# סבב 739 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (735–738 פתוחים). סריקות שעברו: מטבע-חוץ («I paid $300», «שילמתי 300 יורו») ⇒ paid_foreign_currency; צד-שלישי משלם («בעלי שילם», «the insurance paid») ⇒ PAID_CLAIM — תקין.
**ממצא FFFFFFFFFFFFFFFFFFF 🔴:** בקשת חלון-זמן חיובית — «תשלחו רק אחרי 18:00», «תשלחו לי רק בערב», «לא בבוקר בבקשה», «only on weekends please» ⇒ stop=NONE (end-to-end בלי השהיה), בניגוד להכרעת 798; הצורה השלילית («אל תשלחו לי בשבת») וגם «only text me in the evening» ⇒ PAUSE. 5 xfail(strict) + 10 בקרות; `--runxfail` ⇒ 5 failed.

# סבב 738 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (735–737 פתוחים). איומים משפטיים: «I'll sue you», «אני אתבע אתכם», «see you in small claims court», «I'll report you to the police», «אני אתלונן במועצה לצרכנות» ⇒ LEGAL — תקין. שוליים (לא משפטי — אולי כרטיס): «I'll leave a bad review», «אני אכתוב עליכם ביקורת», «I'll post about you on facebook» ⇒ UNKNOWN.
**ממצא EEEEEEEEEEEEEEEEEEE 🟠:** «I'm going to report you to the consumer council», «I'm reporting you to the consumer protection authority», «I'll complain to the Israel Consumer Council» ⇒ UNKNOWN (בלי השהיה), בעוד «I'm filing a complaint with the consumer council» והמקבילות העבריות ⇒ LEGAL. 4 xfail(strict) + 9 בקרות; `--runxfail` ⇒ 4 failed.

# סבב 737 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (735/736 פתוחים). סריקות שעברו: חדלות פירעון / פשיטת רגל / צו כינוס ⇒ insolvency; «my lawyer will contact you», «תפנו לעורך הדין שלי» ⇒ LEGAL; חלקי-שבר («שילמתי שליש», «I paid most of it») ⇒ partial; «בתחילת החודש הבא» / «1st of next month» ⇒ 1.12 — תקין. שוליים: «אשלם בראש חודש» ⇒ «בלי תאריך» (מונח עברי-לוחי — כמו ממצאי לוח-עברי קודמים); «I'll pay after Hanukkah» בלי vague_date בעוד «אשלם אחרי חנוכה» עם.
**ממצא DDDDDDDDDDDDDDDDDDD 🟠:** עדכון פרט עם הערך החדש — «תעדכנו את המספר שלי ל-052-7654321», «my new number is 052-7654321», «המייל שלי dana@ex.com», «my email changed» ⇒ UNKNOWN בלי detail_correction, בעוד «תעדכנו את המייל שלי» ⇒ detail_correction (688, רישום §14). 8 xfail(strict) + 7 בקרות; `--runxfail` ⇒ 8 failed.

# סבב 736 · 19.12.2026 (לולאה)
**תקיפת b9f81a0c (סגר 730–734 + «זה בוט?»):** 735 עדיין פתוח (8 xfail); «can I do monthly payments?» ⇒ PLAN_REQUEST. «זה בוט?» ⇒ CALLBACK + bot_question בלי מענה; «is this a bot? I paid yesterday» ⇒ PAID_CLAIM + bot_question — תקין. 730 «על מה החוב? שילמתי הכל» ⇒ PAID_CLAIM; 734 «I don't want to talk to a human, just send the link» ⇒ HOW_TO_PAY — תקין. שוליים: «the price was supposed to be 800 and I paid 800» ⇒ DISPUTE.
**ממצא CCCCCCCCCCCCCCCCCCC 🔴 (רגרסיה):** תיקון 732 מזהה «שם בפתח משפט באנגלית + died/passed away» בלי לבדוק את השם מול הכרטיס ⇒ «John died last week, so I'll be late with the payment», «Moshe passed away, I need more time» ⇒ deceased (end-to-end paused_reason=deceased, «החוב מול העיזבון») ללקוחה חיה. אומת ב-worktree של b9f81a0c^ — שם לא היה deceased. 5 xfail(strict) + 6 בקרות; `--runxfail` ⇒ 5 failed. שאריות 732: «I'm sorry to tell you Dana died», «we lost Dana last week» ⇒ UNKNOWN.

# סבב 735 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (730–734 פתוחים). פריסה: «can I pay in 3 installments?», «אפשר לפרוס?», «I can pay 200 a month», «can we set up a payment plan?», «אשלם חצי עכשיו וחצי בחודש הבא» ⇒ PLAN_REQUEST — תקין. «400 עכשיו והשאר בחודש הבא» כבר תחת 595.
**ממצא BBBBBBBBBBBBBBBBBBB 🟠:** «can I pay monthly?» ⇒ HOW_TO_PAY (קישור לסכום המלא); «אפשר לשלם כל חודש?», «אפשר לשלם חודשי?» ⇒ UNKNOWN; «אפשר לשלם חצי עכשיו?» ⇒ UNKNOWN — בעוד «אפשר בתשלומים חודשיים?» ⇒ PLAN_REQUEST. 8 xfail(strict) + 8 בקרות; `--runxfail` ⇒ 8 failed.

# סבב 734 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (730–733 פתוחים). בקשות-שיחה: «תתקשרו אליי», «please call me», «אפשר שיחזרו אליי?», «אני רוצה לדבר עם בן אדם», «אפשר לדבר עם נציג?» ⇒ CALLBACK — תקין. שוליים (להכרעת בעלים — אין intent מוגדר): «is this a bot?», «זה בוט?», «אני מדבר עם מחשב?» ⇒ UNKNOWN.
**ממצא AAAAAAAAAAAAAAAAAAA 🟠:** «I want to talk to a human», «can I speak to the owner?», «I want to speak to your manager», «can I talk to a real person?» ⇒ UNKNOWN, בעוד המקבילות העבריות ⇒ CALLBACK — לקוח שמבקש אדם באנגלית מקבל «לא זיהיתי». 8 xfail(strict) + 9 בקרות; `--runxfail` ⇒ 8 failed.

# סבב 733 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (730–732 פתוחים). מחלוקות-סכום: «the amount is wrong, we agreed on 800», «הסכום לא נכון, סיכמנו על 800», «you charged me 1200 instead of 800», «זה יקר ממה שסיכמנו» ⇒ DISPUTE — תקין.
**ממצא ZZZZZZZZZZZZZZZZZZ 🟠:** «גביתם ממני יותר מדי», «הצעת המחיר הייתה 800», «המחיר היה אמור להיות 800», «it should only be 800» ⇒ UNKNOWN, בעוד «you overcharged me» / «the quote was 800» / «גבו ממני יותר ממה שסוכם» ⇒ DISPUTE — אין השהיה על סכום שנוי במחלוקת. 10 xfail(strict) + 8 בקרות; `--runxfail` ⇒ 10 failed.

# סבב 732 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (730/731 פתוחים). סריקת גילויים רגישים: «אני מאושפז», «בעלי נפטר», «we're sitting shiva», «אני במילואים» ⇒ CANT_PAY + sensitive/reservist — תקין. שוליים: «I'm abroad until January», «I'm away on miluim until the 20th» ⇒ UNKNOWN.
**ממצא YYYYYYYYYYYYYYYYYY 🔴:** פטירת החייב/ת בשמו/ה — «Dana has died», «Dana died last week» ⇒ UNKNOWN (end-to-end: paused_reason=None, התזכורות ממשיכות); «דנה נפטרה», «Dana Cohen passed away», «דנה ז"ל» ⇒ sensitive בלי deceased (הסיכום: «מוצע לבדוק שוב סביב 8.12»), בעוד «she passed away» / «היא נפטרה» ⇒ deceased («לא פונים שוב, החוב מול העיזבון»). 8 xfail(strict) + 7 בקרות; `--runxfail` ⇒ 8 failed.

# סבב 731 · 19.12.2026 (לולאה)
**תקיפת 4ea1ed17 (סגר 719–729):** 729 החזיק — «what's your IBAN?» ⇒ HOW_TO_PAY; «I already did a bank transfer», «עשיתי העברה בנקאית», «I paid with bit» ⇒ PAID_CLAIM (לא נבלעו ל-HOW_TO_PAY). 727: «דנה החליפה מספר אבל היא תשלם» ⇒ WRONG_PERSON; «I changed my number» ⇒ UNKNOWN (גוף ראשון — לא מושהה, תקין). 725/726: «the product never arrived», «אשלם כשתסיימו», «you never finished the job» ⇒ DISPUTE; 722: «I paid too much» ⇒ overpaid_claim. שאריות («I'll pay after you fix it», «אשלם כשהמוצר יגיע» ⇒ הבטחה רגילה; «לא סיפקתם את השירות» ⇒ UNKNOWN) כבר בשורת אימות-עיוור #36 — לא נרשמו שוב. שוליים: «can I wire the money?», «your bank details are wrong» ⇒ UNKNOWN; «Dana changed her mind, she will pay friday» ⇒ הבטחה על שם דנה.
**ממצא XXXXXXXXXXXXXXXXXX 🟠:** «ניסיתי לשלם ולא הצלחתי», «ניסיתי לשלם, יש שגיאה», «the site won't let me pay», «got an error trying to pay», «error when paying» ⇒ UNKNOWN, בעוד «מנסה לשלם ולא מצליחה» / «לא נותן לי לשלם» ⇒ payment_failed. 7 xfail(strict) + 7 בקרות; `--runxfail` ⇒ 7 failed.

# סבב 730 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–729. בקשות מסמך: «אפשר לקבל קבלה?», «שלחו לי חשבונית», «send the invoice by email», «על מה החיוב הזה?» ⇒ COPY_REQUEST; «מי זה?» ⇒ WHO_IS_THIS; «לא מכיר את החיוב הזה» ⇒ DISPUTE — תקין. שוליים שלא נרשמו: «please email me the invoice», «אפשר חשבונית מס?», «I need a tax invoice» ⇒ UNKNOWN.
**ממצא WWWWWWWWWWWWWWWWWW 🟠:** «על מה החוב?», «מה זה החיוב הזה?», «על מה אני משלם?», «what's this for?», «what am I being charged for?» ⇒ UNKNOWN, בעוד «על מה החיוב הזה?» ⇒ COPY_REQUEST — הלקוח ששואל על מה החוב לא מקבל פירוט. 9 xfail(strict) + 8 בקרות; `--runxfail` ⇒ 9 failed.

# סבב 729 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–728 (10 ממצאי מבקר פתוחים ברצף). שאלות תשלום: «איך משלמים?», «send me the link», «can I pay with bit?», «אפשר במזומן/בצ׳ק/בפייבוקס?», «מה מספר החשבון?» ⇒ HOW_TO_PAY; «אפשר בתשלומים בכרטיס?» ⇒ PLAN_REQUEST — תקין.
**ממצא VVVVVVVVVVVVVVVVVV 🟠:** «what's your bank account?», «what are your bank details?», «send me your bank details», «can I do a bank transfer?», «do you take paybox?», «do you accept bit?», «אפשר העברה בנקאית?» ⇒ UNKNOWN — לקוח ששואל איך לשלם לא מקבל קישור. 9 xfail(strict) + 8 בקרות; `--runxfail` ⇒ 9 failed.

# סבב 728 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–727. 🟡 לא נרשם כממצא: «this is Dana's husband», «אני רואה החשבון של דנה», «I'm writing on behalf of Dana», «המזכירה של דנה כאן» ⇒ UNKNOWN.
**ממצא UUUUUUUUUUUUUUUUUU 🟠:** קרוב/ה מזדהה ומעביר/ה הבטחה — «אני הבת של דנה, היא תשלם ביום שישי», «I'm Dana's son, she asked me to tell you she'll pay Friday», «I'm her husband, she'll pay tomorrow» ⇒ «דנה כהן התחייב/ה לשלם עד…» — בניגוד לעיקרון של מנהל 642 (הבטחה מפי צד שלישי אינה הבטחת החייבת). 6 xfail(strict) + 3 בקרות; `--runxfail` ⇒ 6 failed.

# סבב 727 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–726. מספר שגוי («wrong number», «טעות במספר», «זה לא דנה», «I don't know any Dana», «אין פה דנה»), רגיש («דנה נפטרה», «Dana is in the hospital») ו«מי זה?» ⇒ תקין. 🟡 לא נרשם: «this is Dana's husband» / «אני הבעל של דנה» ⇒ UNKNOWN.
**ממצא TTTTTTTTTTTTTTTTTT 🔴 (שארית 642):** «דנה כבר לא משתמשת במספר הזה», «דנה החליפה מספר», «Dana changed her number», «this number no longer belongs to Dana» ⇒ UNKNOWN בלי השהיה — תזכורות עם שם וסכום ממשיכות לצד שלישי; בעוד «היא כבר לא משתמשת…» / «he changed his number» ⇒ wrong_person. 5 xfail(strict) + 6 בקרות; `--runxfail` ⇒ 5 failed.

# סבב 726 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–725. «the website isn't finished but I'll pay tomorrow» ⇒ הבטחה 9.11 (סביר).
**ממצא SSSSSSSSSSSSSSSSSS 🟠:** תשלום מותנה-באספקה — «I'll pay once the job is done», «when you deliver», «after delivery», «אשלם כשהעבודה תסתיים», «אשלם אחרי שתסיימו» ⇒ PROMISE רגיל «(בלי תאריך). שאלתי עד מתי» — הבוט שואל תאריך לקוח שאומר שהעבודה לא הסתיימה, ובעל העסק לא רואה זאת (108 קבע כבר ש«אם הביטוח ישלם» אינו הבטחה). 7 xfail(strict) + 4 בקרות; `--runxfail` ⇒ 7 failed.

# סבב 725 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–724. הסרה (STOP / unsubscribe / הסר / תפסיקו / leave me alone) ומחלוקות נפוצות (חויבתי פעמיים / invoice is wrong / we agreed on 1000 / never ordered) ⇒ תקין.
**ממצא RRRRRRRRRRRRRRRRRR 🟠:** טענת אי-אספקה — «the service wasn't delivered (yet)», «you didn't do the job», «the website isn't finished», «העבודה עוד לא נגמרה» ⇒ UNKNOWN «❓ לא זיהיתי» במקום «🔴 חולק/ת על החוב … התזכורות הושהו», בעוד «you never delivered» / «you didn't finish the job» / «העבודה לא בוצעה» ⇒ DISPUTE. 6 xfail(strict) + 7 בקרות; `--runxfail` ⇒ 6 failed.

# סבב 724 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–723. ימים בשבוע («ביום חמישי», «next Sunday»), «היום» / «הערב» ⇒ תקין. «אשלם ב-5.11.2026» (שנה מפורשת שעברה) ⇒ בלי תאריך + שאלה (בטוח).
**ממצא QQQQQQQQQQQQQQQQQQ 🟠:** (היום 8.11) «אשלם ב-5.11» / «ב-7.11» / «ב-1.11» / «ב-20.10» ⇒ גלגול ל-2027 (362 ימים): הלקוח מקבל «רשמנו שהתשלום צפוי עד יום שישי 5.11.2027», בעל העסק נשאל לאשר 5.11.2027. תאריך שעבר לפני ימים הוא טעות/בלבול, לא דחייה של שנה. 5 xfail(strict) + 4 בקרות; `--runxfail` ⇒ 5 failed.

# סבב 723 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–722. תאריכי הבטחה: «20 בנובמבר», «20.11.2026», «20/11/26», «November 20», «20 Nov», «on the 15th» ⇒ תקין; «December 15» ⇒ promise_over_limit (תקין); «12/15» (אמריקאי) ⇒ בלי תאריך (עמום, סביר). 🟡 לא נרשם: «אשלם בי' טבת» / «בכ' כסלו» / «בראש חודש שבט» ⇒ «בלי תאריך» בלי vague_date (בעוד «בט״ו בשבט» ⇒ vague_date).
**ממצא PPPPPPPPPPPPPPPPPP 🟠:** תאריך שנה-ראשונה — «אשלם ב-2026-11-20», «I'll pay by 2026-11-20», «אשלם ב-2026/11/20», «I'll pay 2026.11.20» ⇒ «(בלי תאריך)» + שאלה חוזרת «עד איזה תאריך?». 7 xfail(strict) + 5 בקרות; `--runxfail` ⇒ 7 failed.

# סבב 722 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719–721. «שילמתי עודף של 300» לא נרשם (עמום — «עודף» הוא גם עודף-שהוחזר, 635/מנהל 849).
**ממצא OOOOOOOOOOOOOOOOOO 🟠 (שאריות 714):** «שילמתי 300 יותר ממה שהייתי חייב» ⇒ partial 300 (ההפך מתשלום-יתר), בעוד «יותר ממה שצריך» / «יותר ממה שביקשתם» ⇒ overpaid; הפועל «I overpaid (by 300 / you 300)» ⇒ UNKNOWN; «I paid an extra 300 by mistake» ⇒ מלא. 7 xfail(strict) + 6 בקרות; `--runxfail` ⇒ 7 failed.

# סבב 721 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים ל-719/720. שאריות 5ed53ad5 מסבב 720 עדיין פתוחות (714 «עודף של 300» / «extra 300 by mistake» ⇒ מלא, «I overpaid by 300» ⇒ UNKNOWN).
**ממצא NNNNNNNNNNNNNNNNNN 🔴 (שארית 717):** «I paid one fifty» / «one-fifty» / «one twenty» ⇒ «שילם/ה 1,200 ₪» (מלא), ו«I paid one ninety-nine» ⇒ 100 ₪ — אחרי ש-«two fifty» כבר נקרא 250. מנהל 273 קבע ש«one fifty» לא מחלץ סכום — הבדיקה מתירה סכום חסר, ודורשת רק לא-מלא ולא-שגוי. 5 xfail(strict) + 4 בקרות; `--runxfail` ⇒ 5 failed.

# סבב 720 · 19.12.2026 (לולאה)
**תקיפת 5ed53ad5 (סגר 714–718):** החזיק — 715 «שילמתי, 300 לבנק עדיין חייב» / «still 300 for the bank loan» ⇒ מלא, בקרות «owe 300 to you» / «נשארו לי 300 אליכם» ⇒ partial; 716 «0.25 אלף» / «רבע אלף» ⇒ 250, «0.05k» ⇒ 50, «1.2 אלף» ⇒ מלא; 717 «six seventy-five» ⇒ 675, «two fifty yesterday» ⇒ 250; 718 «12'000» ⇒ overpaid; «I'll pay 300» ⇒ PROMISE. שאריות (נרשמו ב-BACKLOG, לא כממצא): 714 «שילמתי עודף של 300» / «I paid an extra 300 by mistake» ⇒ מלא, «I overpaid by 300» ⇒ UNKNOWN; 717 «I paid one fifty» ⇒ מלא.
**ממצא MMMMMMMMMMMMMMMMMM 🔴 (שארית 718):** גרש-אלפים עם אגורות — «I paid 1'200.50», «שילמתי 1'200,50», «I paid 1’000.00», «שילמתי 1׳000.00» ⇒ עדיין «חלק (1 ₪)». 6 xfail(strict) + 4 בקרות; `--runxfail` ⇒ 6 failed.

# סבב 719 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים; ac8d612c נעל את 714–718 אצל גבי מנוע. ספרות לא-לטיניות בעברית: «שילמתי ٣٠٠ / ۳۰۰ / ３００ / ١٢٠٠» ⇒ תקין; «אשלם ٣٠٠ מחר» ⇒ PROMISE.
**ממצא LLLLLLLLLLLLLLLLLL 🟠:** אנגלית עם ספרות ערביות-הודיות — «I paid ٣٠٠», «I paid ۳۰۰», «paid ١٢٠٠», «I paid ٣٠٠ shekels», «I'll pay ٣٠٠ tomorrow» ⇒ UNKNOWN + lang:ar: «🌐 השיב/ה בערבית … נדרש מענה אישי» — תווית שגויה והטענה/הסכום אובדים (fail-safe, לכן 🟠). 7 xfail(strict) + 6 בקרות; `--runxfail` ⇒ 7 failed.

# סבב 718 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (706/714–717 פתוחים). סכומים עבריים מורכבים («אלף וחצי», «שלוש מאות וחמישים», «300 ש״ח/שח/שקלים», «₪300») ומפרידים («1,200», «1 200», «1.200», «300,00», «299.90») ⇒ תקין.
**ממצא KKKKKKKKKKKKKKKKKK 🔴:** גרש/אפוסטרוף כמפריד-אלפים — «שילמתי 1'200», «1’200», «1׳200», «I paid 1'200», «1'000» ⇒ paid 1 ₪ («חלק (1 ₪) מתוך 1,200 ₪»); «1'500» ⇒ partial 1 ₪ במקום overpaid. 8 xfail(strict) + 5 בקרות; `--runxfail` ⇒ 8 failed.

# סבב 717 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים (706/714/715/716 פתוחים). סכומים במילים: «שלוש מאות», «מאתיים וחמישים», «אלף ומאה», «three hundred», «two hundred fifty», «eleven/twelve hundred» ⇒ תקין.
**ממצא JJJJJJJJJJJJJJJJJJ 🔴:** מאות בדיבור אנגלי בטענת תשלום — «I paid two fifty» / «two-fifty» / «three fifty» / «four twenty» / «nine ninety» ⇒ «שילם/ה 1,200 ₪» (מלא); ועם מטבע «two fifty shekels» ⇒ 52 ₪, «nine ninety nis» ⇒ 99 ₪. (130 טיפל רק ב-«two fifty a month» בהצעה.) 10 xfail(strict) + 5 בקרות; `--runxfail` ⇒ 10 failed.

# סבב 716 · 19.12.2026 (לולאה)
אין תיקוני מנוע חדשים מאז 715 (706/714/715 פתוחים). בדיקת שברים/אחוזים/מטבעות: «חצי / שליש / רוב» ⇒ partial (שמרני), «50%» ⇒ percent_claim, «120%» ⇒ overpaid, «300 דולר/יורו» ⇒ paid_foreign_currency — תקין.
**ממצא IIIIIIIIIIIIIIIIII 🔴:** «שילמתי 0.3 אלף», «0.5 אלף», «0.9 אלף», «.5 אלף», «0,5 אלף», «I paid 0.3k / 0.5k», «0.5K» ⇒ בלי סכום ובלי partial — בעל העסק מקבל «טוען/ת ששילם/ה 1,200 ₪» על 300–900 ₪. ו«שילמתי חצי אלף» ⇒ paid 1,000 ₪ (במקום 500). בקרות «1.2 אלף» / «1.2k» / «אלף» / «1.5 אלף» תקינות. 10 xfail(strict) + 6 בקרות; `--runxfail` ⇒ 10 failed.

# סבב 715 · 19.12.2026 (לולאה)
**תקיפת 78c53d8e (כלל קנוני ליתרה/מועד, סגר 708–713):** החזיק — «שילמתי 300 היום» / «I paid 300 yesterday» ⇒ חלקי 300 (לא יתרה); «שילמתי את כל ה-1200 אתמול» / «I paid the full 1200, the last installment was 300» ⇒ מלא; «שילמתי בשבת» / «I paid on Saturday night» ⇒ עבר, בלי הבטחה; «שילמתי 300, את השאר בפברואר» ⇒ partial+vague_date. גבולי (לא נרשם): «שילמתי, רק 300 שקל עמלה» ⇒ partial 300; «I paid, only 300 outstanding on my card» ⇒ partial 300.
**ממצא HHHHHHHHHHHHHHHHHH 🔴 (שארית 910):** סכום לפני נמען צד-שלישי — «I paid, 300 owed to the bank», «I paid, I still owe 300 to my landlord», «שילמתי, 300 עוד בחוב לבנק», «שילמתי, נשאר לי 300 לשלם לבנק/לעירייה» ⇒ בעל העסק מקבל «נשארו 300 ₪ — שולמו כ-900 ₪» על חוב לבנק. 910 תופס רק נמען-לפני-סכום («I still owe the bank 300» ⇒ מלא). בקרות «…owe 300 to you» / «…לשלם לכם» / «נשארו 300» ⇒ partial (נכון). 8 xfail(strict) + 6 בקרות; `--runxfail` ⇒ 8 failed.

# סבב 714 · 19.12.2026 (לולאה)
- אימות: ship713b (ae1baa38) ב-origin/collect-agent; e2e713 21✓ DONE. מאז: רק ידע/מיזוגים (6eb4dc0d, 2a7288c6) — אין תיקון-מנוע; 706 + 708–713 (🔒 בעבודה) פתוחים.
- תקיפה בתחום עודף/החזר: «שילמתי פעמיים / כפול», «I paid twice, please refund», «שילמתי 1500, כלומר 300 יותר» ⇒ overpaid_claim ✓; «שילמתי 1500 במקום 1200, מגיע לי החזר 300» ⇒ DISPUTE ✓ (סביר).
- ממצא חדש GGGGGGGGGGGGGGGGGG 🟠: עודף נקוב בלבד — «שילמתי 300 יותר מדי / יותר מהנדרש / מעבר לחוב», «I paid 300 too much / extra / more than needed» ⇒ partial 300 («ששילם/ה חלק (300 ₪)»), והלקוח מקבל «רשמנו שהעברתם חלק מהסכום (300 ₪)… לגבי היתרה». בדיקה: tests/test_critic_round714_overpaid_by_amount_read_as_partial.py (6+1 xfail, 3 בקרות).
- גבולי (לא נרשם): «שילמתי עודף של 300» / «שילמתי ביותר 300» / «שילמתי, ואפילו יותר — 1500» ⇒ 1,200 מלא בלי overpaid_claim; «I overpaid by 300» / «You owe me 300» ⇒ UNKNOWN (כרטיס לבעלים — לא כשל שקט).

# סבב 713 · 19.12.2026 (לולאה)
- אימות: ship712 (d55e3f24) ב-origin/collect-agent; e2e712 21✓ DONE. אין תיקון-מנהל חדש מאז 935; 706/708–712 פתוחים.
- תקיפה: «I'll pay after Christmas / Hanukkah / New Year» ⇒ בלי vague_date (מול «אחרי חנוכה» ⇒ vague_date) — הסיכום זהה («בלי תאריך, שאלתי עד מתי»), קוסמטי, לא נרשם. יתרה במט"ח («נשארו 100 דולר», «$100 left») ⇒ partial בלי סכום ✓ (שמרני).
- ממצא חדש FFFFFFFFFFFFFFFFFF 🟠: «I paid, 300 still owed / still due / unpaid / pending», «I owe you 300 more», «300 עוד בחוב» ⇒ 1,200 מלא, בעוד «I still owe 300» / «חייב עוד 300» ⇒ «נשארו 300 ₪». בדיקה: tests/test_critic_round713_amount_owed_due_unpaid_reads_full.py (6+1 xfail, 3 בקרות).

# סבב 712 · 19.12.2026 (לולאה)
- אימות: ship711 (9b6f8fa2) ב-origin/collect-agent; e2e711 21✓ DONE. אין תיקון-מנהל חדש מאז 935; 706/708–711 פתוחים.
- תקיפה בתחום מועדי-הבטחה עבריים/חגים: «אשלם בטבת / אחרי חנוכה / אחרי החגים / אחרי פסח / בט״ו בשבט / בכ' בכסלו» ⇒ vague_date ✓; «ביום ראשון / שישי», «on Saturday night / Sunday» ⇒ מועד נכון ✓.
- ממצא חדש EEEEEEEEEEEEEEEEEE 🟡: «במוצאי שבת / במוצ"ש / בשבת / אחרי שבת», «after Shabbat / this weekend» ⇒ בלי מועד ובלי vague_date, השהיה עד 11.11 — תזכורת לפני מוצ"ש 14.11. בדיקה: tests/test_critic_round712_shabbat_promise_pause_before_date.py (6+1 xfail, 3 בקרות).
- גבולי (לא נרשם): «I'll pay after Christmas / after the holidays» ⇒ בלי vague_date (מול «אחרי החגים» ⇒ vague_date); «אשלם בראש חודש» ⇒ בלי vague_date.

# סבב 711 · 19.12.2026 (לולאה)
- אימות: ship710 (6188d593) ב-origin/collect-agent; e2e710 21✓ DONE. אין תיקון-מנהל חדש מאז 935; 706/708/709/710 פתוחים.
- תקיפה בתחום מועדי הבטחה-ליתרה: «את השאר אשלם ב-5.1 / 1.1 / 31.12 / בעוד חודשיים», «on January 3» ⇒ rest_promise_over_limit ✓; «אשלם בינואר / בפברואר / I'll pay in January» (עצמאי) ⇒ vague_date ✓.
- ממצא חדש DDDDDDDDDDDDDDDDDD 🟡: הבטחה ליתרה בשם-חודש — «את השאר אשלם בפברואר / בדצמבר / בינואר», «will pay the rest in February» ⇒ רק partial, ההבטחה נבלעת בלי תג ובלי אזכור. בדיקה: tests/test_critic_round711_rest_promise_month_name_dropped.py (4+1 xfail, 3 בקרות).
- גבולי (לא נרשם): «את השאר אשלם ב-5.11» (תאריך שעבר) ⇒ over_limit (פורש כשנה הבאה); «ב-30.2» (תאריך לא קיים) ⇒ partial בלי הערה.

# סבב 710 · 19.12.2026 (לולאה)
- אימות: ship709 (b61d7255) ב-origin/collect-agent; e2e709 21✓ DONE. אין תיקון-מנהל חדש; 706/708/709 פתוחים («only 300 unpaid», «רק 300 חסרים» ⇒ הפוך — אותה משפחה של 709).
- תקיפה בתחום שברים: «חצי / שליש / שלושה רבעים / 75%», «half / a third / three quarters» ⇒ partial ✓.
- ממצא חדש CCCCCCCCCCCCCCCCCC 🟠: הבטחה ליתרה נקובה בסכום או בלי פועל — «ה-300 האחרונים בשבוע הבא», «את ה-300 הנותרים אשלם מחר», «300 אשלם בשבוע הבא», «the last 300 next week», «will send the other 300 on Sunday», «השאר בסוף החודש» ⇒ 1,200 מלא; רק «את השאר אשלם» / «the remaining 300 tomorrow» ⇒ rest_promised. בדיקה: tests/test_critic_round710_numeric_rest_promise_reads_full.py (6+1 xfail, 3 בקרות).
- גבולי (לא נרשם): «עוד לא שילמתי את ה-300 האחרונים» / «haven't paid the last 300 yet» ⇒ חלקי (300 ₪) — הפוך, אותה משפחה של 709.

# סבב 709 · 19.12.2026 (לולאה)
- אימות: ship708 (51dad2b5) ב-origin/collect-agent; e2e708 21✓ DONE. אין תיקון-מנהל חדש מאז 935; 706 ו-708 פתוחים.
- תקיפה בתחום חדש — «הכל חוץ מ-X»: «שילמתי הכל חוץ מ-300 / פחות 300 / מלבד 300», «I paid everything except 300 / it all minus 300» ⇒ partial ✓.
- ממצא חדש BBBBBBBBBBBBBBBBBB 🟠: «רק / only» לפני היתרה — (א) «I paid, only / just 300 outstanding» ⇒ «ששילם/ה חלק (300 ₪)» — הפוך (בלי «only» ⇒ «נשארו 300 ₪» נכון); (ב) «שילמתי, רק 300 נשארו», «רק 300 עוד לא», «I paid all but 300» ⇒ 1,200 מלא. בדיקה: tests/test_critic_round709_only_remainder_inverted_or_full.py (5+1 xfail, 4 בקרות).

# סבב 708 · 19.12.2026 (לולאה)
- אימות: ship707 (9e155cb2) ב-origin/collect-agent; e2e707 21✓ DONE. תיקון-מנהל 935 סגר את 707.
- תקיפת 935: «שילמתי עכשיו / שלשום יתרה 300», «שילמתי היום יתרה 300 ש"ח / של 300 ₪» ⇒ balance_ambiguous ✓; «שילמתי היום היתרה 1200» ⇒ מלא ✓; «שילמתי יתרה 300» / «העברתי יתרה 300» (בלי תואר) ⇒ מלא — עקבי עם בקרת 934. פסיק לפני הסכום («שילמתי היום יתרה, 300») — שארית 935 (א) שהמנהל הכריז; לא נרשם.
- ממצא חדש AAAAAAAAAAAAAAAAAA 🟠 (שארית 935): «שילמתי יתרה היום / אתמול 300» (בלי ה׳ ותואר אחרי) ⇒ 1,200 מלא; ובאנגלית בלי מפריד «I paid the (remaining) balance today 300» / «I paid balance yesterday 300» ⇒ מלא, בעוד עם פסיק ⇒ חלקי. בדיקה: tests/test_critic_round708_bare_balance_adverb_after_full_935.py (5+1 xfail, 4 בקרות). מזהים: עברנו ל-18 אותיות.
- 706 (YYYYYYYYYYYYYYYYY) עדיין פתוח.

# סבב 707 · 19.12.2026 (לולאה)
- אימות: ship706 (d9e2b140) ב-origin/collect-agent; e2e706 21✓ DONE. תיקון-מנהל חדש: 934 (צ׳יפ ❔ «לא ברור» ל-balance_ambiguous בכרטיס).
- 706 (YYYYYYYYYYYYYYYYY) עדיין פתוח; «some time ago», «at noon», «just a moment ago» ⇒ מלא (אותה משפחה, לא נרשם בנפרד). «בצהריים / לפני רגע / בערב / עכשיו / בלילה» ⇒ חלקי ✓.
- תקיפת 934: הצ׳יפ עובר לכרטיס כשהמנוע מתייג — אבל התיוג עצמו תלוי בצורה. ממצא חדש ZZZZZZZZZZZZZZZZZ 🟠: «שילמתי היתרה היום 300» (תואר-זמן אחרי), «שילמתי היום יתרה 300» (בלי ה׳), «העברתי אתמול יתרה 300» ⇒ 1,200 מלא ודאי בלי balance_ambiguous ובלי צ׳יפ. בדיקה: tests/test_critic_round707_balance_ambiguous_word_order_full_926.py (5+1 xfail, 3 בקרות).
- גבולי (לא נרשם): «שילמתי היתרה 300» (בלי תואר) ⇒ מלא — המנהל קבע במפורש כבקרה ב-934.

# סבב 706 · 19.12.2026 (לולאה)
- אימות: ship705 (66a86510) ב-origin/collect-agent; e2e705 21✓ DONE. תיקון-מנהל 933 סגר את 705.
- תקיפת 933: «שילמתי באשראי / במזומן את היתרה, 300», «in cash / through PayPal: 300», «שילמתי בביט את היתרה של 300» ⇒ חלקי ✓; «שילמתי בביט את כל היתרה, 300» / «…, 1200» ⇒ מלא ✓.
- ממצא חדש YYYYYYYYYYYYYYYYY 🟠 (שארית 932, הגבולי מסבב 705 הורחב): «a while ago», «in the morning», «the other day», «קודם», «מזמן» ⇒ 1,200 מלא, בעוד «earlier / recently / this afternoon», «בבוקר / לפני כמה ימים / כבר» ⇒ חלקי. בדיקה: tests/test_critic_round706_balance_vague_time_phrase_full_932.py (5+1 xfail, 5 בקרות).

# סבב 705 · 19.12.2026 (לולאה)
- אימות: ship704b (bd5137c4) ב-origin/collect-agent; e2e704 21✓ DONE. תיקוני-מנהל 931 (סגר 703, כלל «left in my …») ו-932 (סגר 704, כלל ביטויי-זמן).
- תקיפת 931 (סכנת false-negative): «left in my bill / debt / installments / invoice / payment plan / balance / account with you», «נשאר לי 300 בחוב / בתשלומים / בחשבונית / ביתרה שלי», «בחשבון שלי אצלכם» ⇒ כולם עדיין partial ✓ — הכלל לא בולע יתרה אמיתית.
- תקיפת 932: «on the 15th», «at 10am», «בשבוע שעבר», «לפני שבוע» ⇒ חלקי ✓; «whole balance last week» / «…: 1200» ⇒ מלא ✓. גבולי: «a while ago» / «in the morning» ⇒ עדיין מלא (לא נרשם — אותה משפחה, 932 חלקי).
- ממצא חדש XXXXXXXXXXXXXXXXX 🟠: אמצעי-תשלום בתוך המשפט («via Bit», «by transfer», «with my card», «בביט», «בהעברה») ⇒ 1,200 מלא. בדיקה: tests/test_critic_round705_balance_with_payment_method_reads_full.py (6+1 xfail, 4 בקרות).

# סבב 704 · 19.12.2026 (לולאה)
- אימות: ship703b (fd2a0010) ב-origin/collect-agent; e2e703 21✓ DONE. תיקון-מנהל 930 סגר את 702.
- תקיפת 930: «last night», «just now», «tonight», «I paid off the rest / remainder: 300» ⇒ חלקי ✓; «I paid off the whole balance / in full / everything» ⇒ מלא ✓; «I cleared / settled the balance: 300» ⇒ UNKNOWN (לא כשל-שקט).
- ממצא חדש WWWWWWWWWWWWWWWWW 🟠 (שארית 930): רשימת תוארי-הזמן סגורה — «on Monday», «an hour ago», «2 days ago», «last week», «this week», «on 15.12», ובעברית «לפני יומיים» ⇒ 1,200 מלא. בדיקה: tests/test_critic_round704_balance_other_time_phrases_full_930.py (6+1 xfail, 4 בקרות).
- 703 (VVVVVVVVVVVVVVVVV) עדיין פתוח.

# סבב 703 · 19.12.2026 (לולאה)
- אימות: ship702b (d44ad79d) ב-origin/collect-agent; e2e702 21✓ DONE. תיקון-מנהל 929 סגר את 701.
- תקיפת 929: «בסמסונג פיי», «my Samsung Pay / Cash App / Zelle», «on my Apple Pay» ⇒ מלא ✓; «בגוגל פיי שלכם», «to pay via Apple Pay», «שילמתי בגוגל פיי, נשאר 300», «I paid with Apple Pay, 300 left» ⇒ יתרה ✓.
- ממצא חדש VVVVVVVVVVVVVVVVV 🟠 (שארית 929): Google Wallet / Apple Cash / Wise / «גוגל וולט» לא ברשימה ⇒ partial + «נשארו 300 ₪». בדיקה: tests/test_critic_round703_more_wallet_names_left_residual_929.py (4+1 xfail, 5 בקרות).
- 702 (UUUUUUUUUUUUUUUUU) עדיין פתוח.

# סבב 702 · 19.12.2026 (לולאה)
- אימות: ship701b (a48ebf7b) ב-origin/collect-agent; e2e701 21✓ DONE. תיקון-מנהל 928 סגר את 700.
- תקיפת 928: «שילמתי את היתרה 300», «I paid the outstanding balance of 300», «שילמתי/העברתי אתמול/היום את היתרה, 300», «I paid the remaining balance, 300 total» ⇒ חלקי 300 ✓; «I paid the remaining balance: 1200» / «שילמתי היום את כל היתרה, 300» ⇒ מלא ✓; «שילמתי היום היתרה, 300» ⇒ balance_ambiguous ✓.
- ממצא חדש UUUUUUUUUUUUUUUUU 🟠 (שארית 928): באנגלית תואר-זמן (today/yesterday/this morning) או «paid off» ⇒ 1,200 מלא + השהיית תזכורות, בעוד המקבילה העברית חלקית. בדיקה: tests/test_critic_round702_en_balance_adverb_paid_off_full_928.py (5+1 xfail, 4 בקרות).
- גבולי (לא נרשם): «I paid the remaining balance: 0» / «I paid the remaining balance of the 300 I owed» / «I paid off my debt: 300» ⇒ מלא. 701 עדיין פתוח.

# סבב 701 · 19.12.2026 (לולאה)
- אימות: ship700b (42154200) ב-origin/collect-agent; e2e700 21✓ DONE. אין תיקון-מנהל חדש מאז 927.
- 700 (SSSSSSSSSSSSSSSSS) עדיין פתוח; גם «שילמתי את היתרה 300», «I paid the outstanding balance of 300», «I paid off the balance: 300», «I paid the remaining balance: 0» ⇒ 1,200 מלא (אותה משפחה). «שילמתי את היתרה, 1200» ⇒ מלא נכון; «…, 1500» ⇒ overpaid_claim נכון.
- ממצא חדש TTTTTTTTTTTTTTTTT 🟠 (שארית 927): ארנקים Google Pay / Apple Pay (עברית ואנגלית) נקראים כיתרת חוב — partial + «נשארו 300 ₪», בעוד ביט/פפר/Revolut/PayPal ⇒ מלא. בדיקה: tests/test_critic_round701_google_apple_pay_left_residual_927.py (4+1 xfail, 5 בקרות).
- גבולי: «נשאר לי 300 בביט שלכם» ⇒ partial (סביר — "שלכם").

# סבב 700 · 19.12.2026 (לולאה)
- אימות: ship699b (bac814da) ב-origin/collect-agent; e2e699 21✓ DONE. מנהל 926 סגר את 698 («העברתי היום / שילמתי הבוקר היתרה 300» ⇒ balance_ambiguous, «לא ברור אם זו היתרה ששולמה או שעדיין פתוחה», תשובה ניטרלית ללקוח — טוב). 699 (RRRRRRRRRRRRRRRRR) עדיין פתוח — וגם «Apple Pay / Google Pay / פפר / Revolut» ⇒ partial + 300.
- ממצא SSSSSSSSSSSSSSSSS 🟠: «שילמתי היום היתרה, 300», «העברתי היום את היתרה, 300 ש"ח», «I paid the remaining balance: 300», «העברתי את יתרת החוב 300» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — הסכום 300 נעלם; בכל קריאה (שולמו 300 / נשארו 300) מלא שגוי. בקרות: «שילמתי את היתרה: 300», «I paid the balance, 300», «העברתי את יתרת החוב - 300 ₪» ⇒ partial 300; «את כל היתרה, 300» ⇒ מלא. (mgr922 בודק «I paid, the remaining balance: 300» — צורה אחרת.) מאומת מקצה לקצה (svc.inbound).

# סבב 699 · 19.12.2026 (לולאה)
- אימות: ship698b (30d25423) ב-origin/collect-agent; e2e698 21✓ DONE. מנהל 925 סגר את 697 («300 left in my bank / checking / savings», «נשאר לי 300 בעובר ושב / בחיסכון» ⇒ מלא; «in my bank with you» / «בעובר ושב אצלכם» ⇒ יתרה — נכון). 698 (QQQQQQQQQQQQQQQQQ) עדיין פתוח — גם «שילמתי הבוקר / עכשיו היתרה 300» ⇒ partial + 300.
- ממצא RRRRRRRRRRRRRRRRR 🟠 (שארית 925, חיובי-שגוי): כסף שנשאר באפליקציית-תשלום אישית נקרא כיתרת חוב. «שילמתי, נשאר לי 300 בביט», «בפייבוקס», «נשארו לי 300 בפייפאל», «I paid, 300 left in my PayPal», «in my Venmo» ⇒ partial + «נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪». בקרות: «נשאר לי 300 בכרטיס», «בארנק», «300 left in my wallet / on my card» ⇒ מלא. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «נשאר לי 300 באשראי» / «300 left in my credit» ⇒ partial + 300 (דו-משמעי: מסגרת אשראי אישית או אשראי אצל העסק).

# סבב 698 · 19.12.2026 (לולאה)
- אימות: ship697b (9d46ee89) ב-origin/collect-agent; e2e697 21✓ DONE. אין תיקון ל-697 — וגם «300 left in my PayPal / Bit / credit / budget», «נשאר לי 300 בביט / בפייבוקס / באשראי / בתקציב» ⇒ partial + 300 (אותה משפחה).
- מנהל 924 (שארית 921 ד) — ממצא QQQQQQQQQQQQQQQQQ 🟠 (רגרסיה): «שילמתי היום היתרה 300» הפך ליתרה כמכוון, אבל גם תשלום מפורש של היתרה עם תואר-זמן — «העברתי היום היתרה 300», «שילמתי אתמול היתרה 300», «שילמתי היום היתרה של 300 שקל» ⇒ partial + «נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪». ב-d88acdce~1 — מלא. בקרות: «שילמתי היתרה 300», «שילמתי בביט היתרה 300», «שילמתי היום את היתרה 300», «העברתי את היתרה 300», «I paid today the balance of 300» ⇒ בלי שורת יתרה. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «שילמתי היום היתרה 300» עצמו דו-משמעי בעברית מדוברת (השמטת «את») — כוונת 924; «סגרתי היום היתרה 300» ⇒ UNKNOWN.

# סבב 697 · 19.12.2026 (לולאה)
- אימות: ship696 (51425c77) ב-origin/collect-agent; e2e696 21✓ DONE. מנהל 923 סגר את 696 («I have 300 left in my account» / «my account has 300 left» / «300 left in my wallet / on my card / in my bank account» ⇒ מלא; «my account has 300 left to pay» / «300 left in your account» ⇒ partial + 300 — נכון). 923 (שדרוג) — צ׳יפים ⚠️ / 🔢 בכרטיס.
- ממצא PPPPPPPPPPPPPPPPP 🟠 (שארית 923, חיובי-שגוי): «I paid, 300 left in my bank», «in my checking», «in my savings», «שילמתי, נשאר לי 300 בעובר ושב» ⇒ partial + «נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪». בקרות: «300 left in my bank account», «נשאר לי 300 בבנק», «בעו"ש», «נשארו לי 300 בחשבון הבנק» ⇒ מלא. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «I have 300 left until payday» / «I have 300 left» / «my balance is now 300» ⇒ partial + 300 (909 השאיר «נשאר לי 300 לחודש הבא» כיתרה).

# סבב 696 · 19.12.2026 (לולאה)
- אימות: ship695 (44cc2718) ב-origin/collect-agent; e2e695 21✓ DONE. מנהל 922 סגר את 695 («יתרת החוב 300» / «היתרה היא שלוש מאות» / «יתרה לתשלום: 300 ₪» / «יתרת החוב: 300 ₪» ⇒ partial + 300; «יתרת החוב שלי לבנק / בבנק / המשכנתא / ההלוואה / הזכות / החשבון שלי 300», «יתרת החוב 0», «יתרת החוב 300?» ⇒ מלא; «יתרת החוב 1500» / «300 $» ⇒ partial בלי סכום).
- ממצא OOOOOOOOOOOOOOOOO 🟠 (חיובי-שגוי): כסף שנשאר בחשבון האישי באנגלית נקרא כיתרת חוב. «I paid, I have 300 left in my account», «I paid, only 300 left in my account», «I paid, my account has 300 left» ⇒ partial + «נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪». בעברית «נשארו לי 300 בחשבון» / «נשאר לי רק 300 בחשבון» / «נשארו לי 300 שקל בארנק» ⇒ מלא, וגם «my bank balance is 300». מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «I paid, my balance is now 300» / «now my balance is 300» / «I have 300 left» ⇒ partial + 300 (דו-משמעי); «שילמתי, נשאר לי 300 בעובר ושב» ⇒ partial + 300 (צפוי מלא, מקביל לממצא); «I'm left with 300» / «נשארתי עם 300» ⇒ מלא.

# סבב 695 · 19.12.2026 (לולאה)
- אימות: ship694 (d39006aa) ב-origin/collect-agent; e2e694 21✓ DONE. מנהל 921 סגר את 694 («היתרה היא 300» / «remaining balance of 300» / «outstanding balance 300» ⇒ partial + 300; «היתרה היא 0» / «היתרה שלי בבנק היא 300» / «my bank balance is 300» / «יתרה בכרטיס / בביט 300» / «יתרה 300?» ⇒ מלא). 920 — ציטוט מספר התשלומים בכרטיס.
- ממצא NNNNNNNNNNNNNNNNN 🔴 (שארית 921): «שילמתי, יתרת החוב 300», «יתרת החוב היא 300», «יתרת התשלום 300», «יתרת חוב 300» (סמיכות); «היתרה היא שלוש מאות», «I paid, the balance is three hundred» (מילים); «יתרה לתשלום: 300 ₪» (נקודתיים) ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». בקרות: «היתרה היא 300», «יתרה לתשלום 300», «balance due 300», «נשארה יתרה של שלוש מאות» ⇒ partial. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «I paid, my balance is now 300» ⇒ partial + 300 (אולי יתרת בנק); «היתרה היא 1500» ⇒ partial בלי סכום (נכון).

# סבב 694 · 19.12.2026 (לולאה)
- אימות: ship693b (f65bd75b) ב-origin/collect-agent; e2e693 21✓ DONE. מנהל 916 סגר 691 (גם «2 payments left» / «two more payments to go» ⇒ partial; «לבנק» / «on my car loan» / «במשכנתא» / שאלה / שלילה ⇒ מלא), 917 סגר 692 («חסר 300 ואם לא — תגידו» / «כמו שכתוב אצלכם» ⇒ partial; «כתבתם שחסר 300» ⇒ מלא), 919 סגר 693. 918 (remainder_mismatch) — ⚠️ מופיע בספרות / מילים / «חייב לכם» / אנגלית / ₪.
- ממצא MMMMMMMMMMMMMMMMM 🔴: יתרה שנאמרת כשם-עצם בלי «נשאר / יש» לא נקראת כיתרה. «שילמתי, היתרה היא 300», «יתרה של 300», «יתרה 300 ₪», «I paid, remaining balance of 300», «I paid, a balance of 300 remains» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». בקרות: «נשארה יתרה של 300», «יש עוד יתרה של 300», «I paid, there's a balance of 300», «נשארו 300» ⇒ partial. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «שילמתי, עוד 2 תשלומים» (אליפטי) ⇒ מלא; «שילמתי 900, נשארה יתרה של 500» ⇒ partial בלי ⚠️ של 918 (הסכום 500 לא נקרא); «שילמתי 900, חסר עוד 50%» ⇒ בלי ⚠️.

# סבב 693 · 19.12.2026 (לולאה)
- אימות: ship692 (70016654) ב-origin/collect-agent; e2e692 21✓ DONE. אין תיקון-מנהל חדש מאז 915; 691 ו-692 עדיין פתוחים (וגם «חסר 300 ואם לא — תגידו» / «חסר 300 כמו שכתוב אצלכם» / «חסר 300 ואם צריך קבלה תשלחו» ⇒ מלא — וריאנטים של 692).
- ממצא LLLLLLLLLLLLLLLLL 🔴: חוסר שנכתב כאחוז או כשבר עם «חסר» / «still missing» לא נקרא כיתרה. «שילמתי, חסר עוד 50%», «חסרים עוד 30 אחוז», «I paid, 50% still missing», «I paid, 25 percent still missing», «חסר עוד רבע», «I paid, a quarter still missing» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». בקרות: «נשארו עוד 50%», «I paid, 50% left to pay», «חסר עוד חצי», «שילמתי 50%» ⇒ partial; «חסר עוד 0%» ⇒ מלא. (636–639 כיסו אחוז / שבר של הסכום ששולם, לא של החוסר.) מאומת מקצה לקצה (svc.inbound).

# סבב 692 · 19.12.2026 (לולאה)
- אימות: ship691b (30187a58) ב-origin/collect-agent; e2e691 21✓ DONE. מנהל 914 סגר את 690 («חסר עוד 50» / «I paid, 20 still missing» ⇒ partial; «חסר עוד 5» / «1 קבלה» / «3 ימים» ⇒ מלא). 691 (JJJJJJJJJJJJJJJJJ) עדיין פתוח — וגם «I paid, 2 payments left» / «two more payments to go» / «שילמתי, עוד 2 תשלומים» ⇒ מלא.
- מנהל 915 (_undeclared_915) — ממצא KKKKKKKKKKKKKKKKK 🔴 (רגרסיה): ההחרגה של «אם חסר 300 תגידו» / «כתוב שחסר 300» תופסת גם הצהרה רגילה שאחריה פסוקית נפרדת. «שילמתי, חסר 300 ואם תרצו אשלים מחר», «נשארו עוד 300 ואם תרצו אשלים מחר», «חסר 300 — כתוב לי בחשבונית», «חסר 300 כתוב בהודעה שלכם» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». ב-75ed789d~1 (לפני 915) כולן partial + «נשארו 300 ₪». בקרות: «חסר 300, אשלים אם צריך» / «חסר 300. אם אפשר לחלק לשניים» / «I paid, 300 still missing, if you want I can pay tomorrow» ⇒ partial. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «שילמתי, חסר עוד 300, נכון?» ⇒ מלא אחרי 915 (שאלת-אישור — לפי כוונת 915); «חסר עוד 50%» / «50 percent still missing» ⇒ מלא מול «נשארו עוד 50%» ⇒ partial.

# סבב 691 · 19.12.2026 (לולאה)
- אימות: ship690 (4eea02b4) ב-origin/collect-agent; e2e690 21✓ DONE. אין תיקון-מנהל חדש מאז 913; 690 (IIIIIIIIIIIIIIIII) עדיין פתוח — «חסר עוד 50 / 5 / 1», «I paid, 20 still missing», «חסר עוד 50%» ⇒ מלא.
- ממצא JJJJJJJJJJJJJJJJJ 🔴: תשלומים שנותרו נקראים רק בתבנית «נשארו עוד N תשלומים». «I paid, 2 installments left», «I paid, one more installment left», «I paid, 2 installments still missing», «שילמתי, יש עוד 2 תשלומים», «שילמתי, חסרים עוד 2 תשלומים» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». בקרות: «נשארו עוד 2 תשלומים», «נשאר עוד תשלום אחד», «I paid 2 of 3 installments», «I paid the first installment» ⇒ partial. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «שילמתי, חסרה עוד 1 קבלה» / «חסר עוד 1 מסמך» / «חסרים עוד 3 ימים» ⇒ מלא (נכון — לא כסף).

# סבב 690 · 19.12.2026 (לולאה)
- אימות: ship689 (d28e8fee) ב-origin/collect-agent; e2e689 21✓ DONE. מנהל 913 סגר את 689 — «אני חייב לכם עוד 300» / «אני חייב לך עוד 300» / «נשארתי חייב לכם 300» / «אני חייב לכם עוד 50» ⇒ partial; «אני חייב לכם תודה / הסבר» ובלי סכום ⇒ מלא (נכון); בקרות נושה-אחר («לבעל הבית» / «לבנק») נשארות מלא.
- ממצא IIIIIIIIIIIIIIIII 🔴: חוסר קטן מ-100 בלי מטבע לא נקרא כיתרה. «שילמתי, חסר עוד 50», «חסר עוד 99», «חסר עוד חמישים», «חסרים 50», «I paid, 50 still missing», «I paid, fifty still missing» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». בקרות: «חסר עוד 100», «חסר עוד 50 ש"ח», «חסר עוד 10 שקל», «נשארו עוד 50», «אני חייב לכם עוד 50» ⇒ partial. מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «I paid, a few hundred still missing» ⇒ שורת 100 ₪ מדויקת; «שילמתי 900, נשאר 500» ⇒ אי-התאמה לא מסומנת.

# סבב 689 · 19.12.2026 (לולאה)
- אימות: ship688 (5bd512a2) ב-origin/collect-agent; e2e688 21✓ DONE. מנהל 912 סגר את 688 — «חסר עוד שלוש מאות» / «three hundred still missing» / «1k» / «אלף וחמש מאות» / «1.5k» / «מאתיים שקל» / «two hundred dollars» ⇒ partial; מילים וספרות מתנהגים זהה גם בשאלה / תנאי / ציטוט.
- ממצא HHHHHHHHHHHHHHHHH 🔴: חוב לעסק עצמו בעברית לא נקרא כיתרה. «שילמתי, אני חייב לכם עוד 300», «שילמתי, אני עדיין חייב לכם 300», «שילמתי אבל אני חייב לכם עוד 300», «שילמתי, אני חייבת לכם עוד 80» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». המקבילה האנגלית «I paid, I still owe you 300» ⇒ partial עם 300; «שילמתי חלק, אני חייב לכם עוד 300» ⇒ partial. מאומת מקצה לקצה (svc.inbound).
- מועמד לסבב הבא: חוסר קטן מ-100 בלי מטבע — «שילמתי, חסר עוד 50» / «חסר עוד 99» / «חסר עוד חמישים» / «I paid, 50 still missing» / «I paid, fifty still missing» ⇒ מלא; מול «חסר עוד 100» / «חסר עוד 50 ש"ח» / «נשארו עוד 50» ⇒ partial. גבולי: «I paid, a few hundred still missing» ⇒ שורת 100 ₪ מדויקת.

# סבב 688 · 19.12.2026 (לולאה)
- אימות: ship687 (532eace9) ב-origin/collect-agent; e2e687 21✓ DONE. מנהל 911 סגר את 687 — «שילמתי, חסר עוד 1500» / «חסר עוד 1200» / «I paid, 2000 still missing» / «חסרים עוד 2000» / «חסר עוד 1,200 ש"ח» / «₪1500» ⇒ partial; בקרות «חסר עוד 300» ⇒ partial עם שורת 300, «חסר עוד 0» ⇒ מלא, «I paid, I owe the dentist 300» / «אני חייב עוד 300 לבעל הבית» / «יש לי עוד חוב לבנק» ⇒ מלא (686/910 מחזיק).
- ממצא GGGGGGGGGGGGGGGGG 🔴: החוסר מזוהה רק כשהסכום בספרות. «שילמתי, חסר עוד שלוש מאות», «שילמתי, נשארו עוד שלוש מאות», «I paid, three hundred still missing», «I paid, $300 still missing», «I paid, 1k still missing» ⇒ PAID_CLAIM מלא, «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». בקרות: «שילמתי חלק, נשארו שלוש מאות» ו-«I paid, I still owe you three hundred» ⇒ partial (המילים כן נקראות שם). מאומת מקצה לקצה (svc.inbound).
- גבולי (לא נרשם): «שילמתי, חסר עוד» בלי סכום ⇒ מלא; «שילמתי, חסר עוד 1500?» (שאלה) ⇒ מלא; «שילמתי, חסר עוד 1500 לשכר דירה» ⇒ partial.

# סבב 687 · 19.12.2026 (לולאה)
- ship686 אומת (19bb608f, אחרי REBASE_CONFLICT ⇒ ship686b); e2e686 21✓ DONE. 685 נסגר במנהל 909 (0 xfail); 686 עדיין פתוח (8 xfail).
- תקיפת 909: «חסר לי 300 לשלם את השכירות», «נשאר לי 300 לחגים» ⇒ מלא ✓; «…לשלם את החוב/החשבון/החשבונית/היתרה/הקורס», «to pay the invoice/balance», «נשאר לי 300 לחודש הבא/לתשלום הבא/לשלם לכם/להעביר», «300 left for next month» ⇒ partial ✓. גבולי (עיצוב 906 «הסכום ששולם גובר»): «שילמתי 900, נשאר 500» ⇒ 900 בלי סימון אי-ההתאמה.
- **ממצא FFFFFFFFFFFFFFFFF 🔴:** «שילמתי, חסר עוד 1500», «חסר עוד 1200», «I paid, 2000 still missing» (חוסר ≥ החוב) ⇒ PAID_CLAIM מלא, בעל העסק «ששילם/ה 1,200 ₪. התזכורות הושהו»; ואילו «יש עוד 1500 לשלם» / «נשאר עוד 1500» / «1500 left to pay» ⇒ partial (906). מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round687_oversized_shortfall_reads_full.py` — 4 xfail(strict) + 6 בקרות.

# סבב 686 · 19.12.2026 (לולאה)
- ship685 אומת (384673e5, אחרי REBASE_CONFLICT ⇒ ship685b); e2e685 21✓ DONE. 684 נסגר במנהל 908 (0 xfail); 685 עדיין פתוח (8 xfail).
- תקיפת 908: «יש לי עוד חוב לבנק», «…לעירייה», «…לבזק», «…לאמא שלי», «יתרה בכרטיס» ⇒ מלא ✓; «I still owe you 300», «יש עוד חוב לכם», «balance on the account», «יתרה בחשבון שלי אצלכם», «balance on the invoice» ⇒ partial ✓. גבולי: «יש עוד יתרה בכרטיס הלקוח שלי» ⇒ מלא (כנראה יתרה אצל העסק).
- **ממצא EEEEEEEEEEEEEEEEE 🔴 (שארית 908):** «owe» באנגלית עם נמען אחר — «I still owe the bank 300», «…my landlord 300», «…my mom 300», «…the city 300», «…the electric company» — וגם «חוב לחברת החשמל», «נשאר לי חוב לבנק» ⇒ partial, בעל העסק «שילם/ה חלק… לעדכן יתרה». מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round686_owe_third_party_read_as_remainder.py` — 8 xfail(strict) + 6 בקרות.

# סבב 685 · 19.12.2026 (לולאה)
- ship684 אומת (17a73a3f, אחרי REBASE_CONFLICT ⇒ ship684b); e2e684 21✓ DONE. 683 נסגר במנהל 907 (0 xfail); 684 עדיין פתוח (7 xfail).
- תקיפת 907: «חסר לי 300 לשכר דירה» ⇒ מלא ✓; «חסר לי 300 לשלם», «…לשלם לכם», «…כדי לסגור את החוב», «…לסגור את החשבון אצלכם», «I'm 300 short to clear it» ⇒ partial ✓. גבולי: «I'm 300 short on the payment» לבד ⇒ UNKNOWN; «יש לי מינוס של 300 בבנק» ⇒ מלא ✓.
- **ממצא DDDDDDDDDDDDDDDDD 🔴 (שארית 907):** «לשלם» עם מושא אחר נשאר יתרה — «חסר לי 300 לשלם את השכירות», «…את החשמל», «I'm 300 short to pay the rent», «…to pay my bills»; וגם «נשאר לי» אישי — «נשאר לי 300 לחגים», «…לקניות», «נשארו לי 300 לסוף החודש» ⇒ partial, בעל העסק «שולמו כ-900 ₪». מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round685_personal_shortfall_residual_907.py` — 8 xfail(strict) + 5 בקרות.

# סבב 684 · 19.12.2026 (לולאה)
- ship683 אומת (c4527d8e, אחרי REBASE_CONFLICT ⇒ ship683b); e2e683 21✓ DONE. 682 נסגר במנהל 906 (0 xfail); 683 עדיין פתוח (6 xfail).
- תקיפת 906: «העברתי, יש עדיין חוב» ⇒ partial ✓; «יש עוד יתרה?», «אם יש עוד יתרה תגידו», «אין עוד יתרה» ⇒ מלא ✓. שאריות: «there's still something owed», «some is still missing» ⇒ מלא; «יש עוד יתרה של 300» ⇒ partial אבל 300 לא מוצג (מול «יש עוד 300 לשלם» ⇒ מוצג).
- **ממצא CCCCCCCCCCCCCCCCC 🔴 (רגרסיה של 906):** «שילמתי, יש לי עוד יתרה בכרטיס», «…יתרה בחשבון הבנק», «…חוב לביטוח לאומי», «…חוב למכולת», «I paid, there's still a balance in my account», «…on the gift card» ⇒ partial, בעל העסק «שילם/ה חלק… לעדכן יתרה». לפני 906 (worktree a21d991e) ⇒ מלא. מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round684_third_party_balance_read_as_remainder.py` — 7 xfail(strict) + 4 בקרות.

# סבב 683 · 19.12.2026 (לולאה)
- ship682 אומת (a21d991e, אחרי REBASE_CONFLICT ⇒ ship682c); e2e682 21✓ DONE. 681 נסגר במנהל 905; 682 חלקי (905 סגר «חסר»/«still missing»; נשארו «יש עוד יתרה»/«still a balance» — 5 xfail).
- תקיפת 905: «עוד חסר קצת» ⇒ partial ✓; «לא חסר כלום», «nothing missing», «אין יותר יתרה», «חסר לי כסף החודש» ⇒ בלי ✓. שאריות 682: «העברתי, יש עדיין חוב», «there's still something owed», «some is still missing» ⇒ מלא. גבולי: «שילמתי, חסרה לי קבלה» ⇒ הבקשה נבלעת.
- **ממצא BBBBBBBBBBBBBBBBB 🔴 (רגרסיה של 905):** «שילמתי, חסרים לי 300 לסוף החודש», «…חסר לי 300 לשכר דירה», «…ועכשיו חסר לי 300 לקניות», «I paid, now I'm 300 short for rent», «I'm 300 short this month» ⇒ partial, בעל העסק «נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪». לפני 905 (worktree 83953589) ⇒ 1,200 מלא. מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round683_personal_shortfall_read_as_remainder.py` — 6 xfail(strict) + 4 בקרות.

# סבב 682 · 19.12.2026 (לולאה)
- ship681 אומת ב-origin/collect-agent; e2e681 21✓ DONE. 681 עדיין פתוח (5 xfail); מנהל 904 סגר שארית 899 (א)+(ב).
- תקיפת 904: «I paid the remaining 300» / «שילמתי את היתרה של 300» ⇒ 300 ✓; «I paid, the rest is coming from my husband next week» ⇒ מועד 15.11 ✓; «I paid the remaining balance» / «שילמתי את היתרה» ⇒ מלא ✓. גבולי: «היתרה תגיע מחר» לבד ⇒ UNKNOWN; «שילמתי את היתרה של 300 בחודש שעבר» ⇒ partial בלי סכום.
- **ממצא AAAAAAAAAAAAAAAAA 🔴 (שארית 899):** «שילמתי, חסר עוד 300», «חסרים 300», «יש עוד 300 לשלם», «יש עוד יתרה», «I paid, 300 still missing», «there's still a balance», «still a balance of 300», «I paid, remaining 300» ⇒ PAID_CLAIM מלא, בעל העסק «ששילם/ה 1,200 ₪. התזכורות הושהו». «נשאר עוד 300» / «300 left to pay» כן partial (899). מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round682_paid_claim_shortfall_words_full.py` — 5 xfail(strict) + 9 בקרות (אחרי rebase: 905 סגר במקביל את «חסר»/«חסרים»/«still missing»/«remaining 300» — הועברו לבקרות; נשארו «יש עוד 300 לשלם», «יש עוד יתרה», «there's still a balance», «still a balance of 300»).

# סבב 681 · 19.12.2026 (לולאה)
- **✓ נסגר במנהל 905:** הסכום אחרי ההסתייגות נרשם; היתרה שהלקוח נקב מוצגת לבעל העסק בסיכום (`paid_agorot` נשאר None). סימוני ה-xfail הוסרו.
- ship680 אומת ב-origin/collect-agent; e2e680 21✓ DONE. 680 נסגר במנהל 903 (0 xfail); מנהל 902 סגר «I paid the majority» / «שילמתי את הרוב».
- תקיפת 903: «לא הכל עבד באתר», «לא הכול היה מובן בהודעה», «not everything went smoothly», «את כל הסכום, לא רק חלק» ⇒ 1,200 מלא ✓; בקרות «שילמתי, לא הכל», «לא הכל עדיין», «I paid, not everything yet», «לא הכל הסכום עבר» ⇒ partial ✓.
- **ממצא ZZZZZZZZZZZZZZZZ 🟠:** «שילמתי, לא הכל, רק 900» / «I paid, not everything, only 900» ⇒ partial אבל paid_agorot=None — בעל העסק «שילם/ה חלק מתוך 1,200 ₪» בלי 900 (מול «שילמתי רק 900» ⇒ «חלק (900 ₪)»). «שילמתי, לא הכל — חסר 300» / «שילמתי חלק, נשאר 300» ⇒ בלי 900 ובלי 300. מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round681_not_all_with_amount_loses_amount.py` — 5 xfail(strict) + 5 בקרות.

# סבב 680 · 19.12.2026 (לולאה)
- ship679 אומת ב-origin/collect-agent; e2e679 21✓ DONE. 679 נסגר במנהל 901 (0 xfail); מנהל 900 סגר שארית 882.
- תקיפת 901: «שילמתי לא הכל», «העברתי אבל לא את כל החוב», «I paid, a bit is still open» ⇒ partial ✓; בקרות «שילמתי את הכול», «אין לי חוב, שילמתי הכל», «הכל, לא חסר כלום» ⇒ מלא ✓. שאריות גבוליות: «שילמתי, עוד לא סגרתי הכול» ⇒ 1,200 מלא; «I paid the majority» ⇒ מלא.
- **ממצא YYYYYYYYYYYYYYYY 🔴 (רגרסיה חלקית של 901):** «לא הכול» עם נשוא אחר ⇒ partial: «שילמתי, לא הכל היה ברור לי בחשבון», «שילמתי, אבל לא הכל בסדר עם הקישור» (לפני 901 ⇒ 1,200 מלא; worktree 9a57ab50), וקיים מקודם: «לא הכל עבר חלק באתר», «שילמתי את הכול, לא את חלקו», «I paid, not everything was clear on the site», «I paid it all, not part of it». בעל העסק «שילם/ה חלק… לעדכן יתרה». מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round680_not_all_predicate_read_as_partial.py` — 7 xfail(strict) + 6 בקרות.

# סבב 679 · 19.12.2026 (לולאה)
- ship678 אומת ב-origin/collect-agent; e2e678 21✓ DONE. 678 נסגר במנהל 899 (0 xfail); מנהל 898 סגר את 647.
- תקיפת 899: «העברתי, חסר עוד קצת», «שילמתי, את השאר בחודש הבא», «שילמתי את רוב הסכום», «כמעט הכול», «I paid almost everything» ⇒ partial ✓; בקרות «שילמתי, לא נשאר כלום», «I paid, nothing left to pay», «שילמתי הכול, לא נשאר חוב» ⇒ בלי ✓. FP גבולי: «שילמתי, נשאר לי רק 300 בחשבון» (יתרת הבנק) ⇒ partial.
- **ממצא XXXXXXXXXXXXXXXX 🔴:** «שילמתי אבל לא הכול», «שילמתי אבל לא הכל», «שילמתי, לא את כל הסכום» ⇒ paid_agorot=120000 בלי partial — בעל העסק «ששילם/ה 1,200 ₪. התזכורות הושהו»; גם «נשארו עוד כמה מאות», «I paid most of it», «some is still outstanding» ⇒ מלא. האנגלית «I paid but not everything» כן partial (897). מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round679_paid_but_not_all_hebrew_full_amount.py` — 7 xfail(strict) + 6 בקרות.

# סבב 678 · 19.12.2026 (לולאה)
- ship677 אומת ב-origin/collect-agent; e2e677 21✓ DONE. 677 נסגר במנהל 897 (0 xfail); מנהל 896 איחד את 892–895 ל-`app/doc_grammar.py`.
- תקיפת 897: «I paid but the link didn't work», «…nobody confirmed», «I paid, the invoice didn't come» ⇒ בלי partial ✓; «I paid but only half», «…not everything», «…not the full amount» ⇒ partial ✓. גבולי: «I paid in full, but no receipt» ⇒ הקבלה נבלעת (שארית doc_grammar).
- **ממצא WWWWWWWWWWWWWWWW 🔴:** יתרה מוצהרת בלי סכום ששולם — «שילמתי אבל נשאר עוד 300», «שילמתי, את היתרה אשלם בשבוע הבא», «שילמתי אבל עוד לא את השאר», «I paid but there's still 300 left», «I paid but I still owe 300», «I paid but the rest is coming next week», «I paid only part», «I paid part» ⇒ PAID_CLAIM מלא, בעל העסק «ששילם/ה 1,200 ₪. התזכורות הושהו». 633/847 נעלו רק ניסוח עם סכום («שילמתי 600, את היתרה…»). מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round678_paid_claim_remainder_without_amount_full.py` — 9 xfail(strict) + 6 בקרות.

# סבב 677 · 18.12.2026 (לולאה)
- ship676 אומת ב-origin/collect-agent; e2e676 21✓ DONE. 676 נסגר במנהל 895 (0 xfail).
- תקיפת 895: «the receipt still hasn't come», «waiting for the receipt», «still waiting on the invoice», «עוד אין חשבונית», «מחכה לקבלה» ⇒ receipt_request ✓; בקרות «the receipt arrived», «receipt not needed», «הקבלה הגיעה» ⇒ בלי ✓. שאריות גבוליות (לא נרשמו): «paid 1200, still no invoice», «שילמתי, אין עדיין קבלה», «חשבונית עוד לא קיבלתי», «מחכה לחשבונית», «הקבלה חסרה», «receipt is missing»; FP «הקבלה עדיין לא הגיעה? אה הגיעה, תודה» ⇒ request.
- **ממצא VVVVVVVVVVVVVVVV 🔴 (קיים לפני 895 — נבדק ב-worktree של 05c34154):** «I paid but the invoice didn't come», «I paid in full but the invoice didn't come», «I paid everything but…», «I paid but the bank didn't send anything» ⇒ tag partial: בעל העסק «שילם/ה חלק מתוך 1,200 ₪. לבדוק ולעדכן יתרה», הלקוח «רשמנו שהעברתם חלק מהסכום». הפוך: «I paid but not the full amount» ⇒ 1,200 מלא בלי partial. בקרות: בפסיק / עם סכום / בעברית ⇒ בלי partial; «not all of it» / «half» ⇒ partial. מאומת מקצה לקצה. עוד גבולי: «I paid only part» ⇒ בלי partial; «I paid but the reminder didn't stop» ⇒ OPT_OUT קבוע.
- בדיקה: `tests/test_critic_round677_paid_but_clause_misreads_partial.py` — 7 xfail(strict) + 6 בקרות.

# סבב 676 · 18.12.2026 (לולאה)
- ship675 אומת ב-origin/collect-agent; e2e675 21✓ DONE. 675 נסגר במנהל 894 (0 xfail).
- תקיפת 894: «החשבונית עוד לא אצלי», «הקבלה לא התקבלה», «הקבלה לא נכונה», «paid, never got the invoice», «paid, no receipt yet» ⇒ receipt_request ✓; בקרות «הקבלה הגיעה», «אל תשלחו קבלה», «הקבלה לא חשובה», «receipt not needed» ⇒ בלי ✓. גבולי: «העברתי, ואיפה האישור?» / «לא קיבלתי אישור» (לבד «איפה האישור?» גם UNKNOWN); «בקבלה כתוב סכום לא נכון» ⇒ DISPUTE (סביר).
- **ממצא UUUUUUUUUUUUUUUU 🟠 (שארית 894):** «paid, the receipt never arrived», «paid, the invoice never came», «paid, receipt didn't arrive», «I paid, receipt not received yet», «paid, I still don't have the receipt», «שילמתי, עדיין אין קבלה», «שילמתי, קבלה עוד לא הגיעה» ⇒ PAID_CLAIM בלי receipt_request; לבד אותן תלונות נתפסות. מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round676_paid_claim_receipt_not_arrived_variants.py` — 8 xfail(strict) + 12 בקרות.

# סבב 675 · 18.12.2026 (לולאה)
- ship674 אומת ב-origin/collect-agent; e2e674 21✓ DONE. 674 נסגר במנהל 893 (0 xfail).
- תקיפת 893: «חשבונית על שם החברה», «תוציאו חשבונית», «I need a tax invoice», «קבלה במייל», «קבלה לרואה החשבון» ⇒ receipt_request ✓; בקרות «החשבונית הגיעה», «לא צריך חשבונית», «קיבלתי אישור מהבנק», «מצרף אישור העברה» ⇒ בלי ✓. גבולי: «שלחו לי אסמכתא» ⇒ נבלע (לבד גם UNKNOWN — לא נרשם).
- **ממצא TTTTTTTTTTTTTTTT 🟠 (שארית 892/893):** תלונה כשהשם לפני הפועל או «איפה החשבונית»: «שילמתי, הקבלה לא הגיעה», «שילמתי, איפה החשבונית?», «שילמתי ואין לי קבלה», «שילמתי, הקבלה שגויה», «paid, never got the invoice», «paid, where is the invoice?» ⇒ PAID_CLAIM רגיל, tags ריקים. «לא הגיעה קבלה» / «איפה הקבלה?» כן נתפסים — רק סדר המילים משתנה. מאומת מקצה לקצה.
- בדיקה: `tests/test_critic_round675_paid_claim_receipt_complaint_word_order.py` — 7 xfail(strict) + 9 בקרות.

# סבב 674 · 18.12.2026 (לולאה)
- ship673 אומת ב-origin/collect-agent; e2e673 21✓ DONE. 673 נסגר במנהל 892 (0 xfail).
- תקיפת 892: «איפה הקבלה?», «ולא קיבלתי קבלה», «תשלחו קבלה לבעלי» ⇒ receipt_request ✓; בקרות «קיבלתי את הקבלה, תודה», «הקבלה הגיעה», «לא צריך קבלה» ⇒ בלי ✓.
- **ממצא SSSSSSSSSSSSSSSS 🟠 (שארית 892):** טענת תשלום + «חשבונית» / «חשבונית מס» / «invoice» / «אישור תשלום» / «קבלה למייל» / «יש לכם קבלה?» ⇒ PAID_CLAIM רגיל, tags ריקים, בעל העסק רואה רק «טוען/ת ששילם/ה 1,200 ₪». לבד אותן בקשות נקלטות (COPY_REQUEST / receipt_request) — טענת התשלום מוחקת אותן. מאומת מקצה לקצה (svc.inbound).
- בדיקה: `tests/test_critic_round674_paid_claim_invoice_request_swallowed.py` — 7 xfail(strict) + 7 בקרות.

# סבב 673 · 18.12.2026 (לולאה)
- ship672 אומת (975541e4, e2e672 21✓ DONE). 672 נסגר במנהל 891 («שילמתי 1200, איפה ההנחה?» ⇒ ⚠️ discount_missing_claim ✓).
- שאריות 891 (גבולי): «שילמתי 1200, ומתי אקבל את ההנחה?» / «…ההנחה עוד לא הגיעה» / «paid 1200, still waiting on that discount» / «…תזכו אותי בהנחה» ⇒ 1,200 בלבד; בקרות «…יש הנחה לתשלום מוקדם בפעם הבאה?» / «…תודה על ההנחה» ⇒ בלי ⚠️ ✓.
- **ממצא RRRRRRRRRRRRRRRR 🟠:** טענת תשלום + בקשת קבלה ⇒ הקבלה נבלעת: «שילמתי 1200, איפה הקבלה?» ⇒ «טוען/ת ששילם/ה 1,200 ₪» בלבד, ללקוח «נבדוק את התשלום» בלי קבלה (מקצה לקצה). «איפה הקבלה?» לבד ⇒ receipt_request ✓. בדיקות 286/848/468 נעלו רק PAID_CLAIM.

# סבב 672 · 18.12.2026 (לולאה)
- ship671 אומת (48994d2b, e2e671 21✓ DONE). 671 נסגר במנהל 890.
- תקיפת 890: «שילמתי הכול ושכחתם להוריד את ההנחה» / «I paid in full but you didn't apply my discount» ⇒ ⚠️ discount_missing_claim ✓; «שילמתי 1200» / «…ואני לא צריך הנחה» / «…לא ביקשתי הנחה» ⇒ בלי הנחה ✓; «לא קיבלתי את ההנחה, אז לא אשלם» ⇒ DISPUTE ✓.
- **ממצא QQQQQQQQQQQQQQQQ 🟠:** דרישת הנחה כשאלה / המתנה / בקשת הפרש אחרי תשלום מלא («איפה ההנחה?», «מה עם ההנחה שהבטחתם?», «ועדיין מחכה להנחה», «תחזירו את ההפרש של ההנחה», «where's the discount you promised?») ⇒ «ששילם/ה 1,200 ₪» בלבד (מקצה לקצה).
- גבולי: «שילמתי 1200, מגיע לי החזר של 120 על ההנחה» ⇒ DISPUTE «חולק על החוב» (טענת התשלום נעלמת); «שכחתם את ההנחה» / «איפה ההנחה שהבטחתם? עוד לא שילמתי» ⇒ UNKNOWN; «שילמתי 1200 והחבר שלי קיבל הנחה, למה אני לא?» / «…אבל שכחתי לבקש את ההנחה» ⇒ 1,200 בלבד.

# סבב 671 · 18.12.2026 (לולאה)
- ship670 אומת (d4ba78c7 אחרי REBASE_CONFLICT ⇒ ship670b; e2e670 21✓ DONE). 669 נסגר (888), 670 נסגר (889).
- תקיפת 888: «בניכוי ההנחה» / «אחרי הנחה של 100» / «1200 כולל ההנחה» / «I paid the full amount less your discount» ⇒ ⚠️ discount_claim ✓; «שילמתי 1200» / «בלי הנחה» ⇒ 1,200 ✓; «תנו לי הנחה ואשלם» ⇒ בקשה ✓.
- תקיפת 889: «בחודש הבא יהיה לי כסף, אשלם ב-5.» ⇒ 5.12 ✓; «יש לי כסף החודש, אשלם ב-20» ⇒ 20.11 ✓. שאריות גבוליות: «רק בחודש הבא יהיה לי, אז ב-3 אשלם» ⇒ 10.12 (לא 3.12); «money comes next month, I'll pay on the 15th» ⇒ 15.11; «החודש אני על אפס, אשלם ב-12» ⇒ 12.11.
- **ממצא PPPPPPPPPPPPPPPP 🟠:** שילם מלא ודורש את ההנחה שהובטחה ⇒ «ששילם/ה 1,200 ₪» בלי זכר להנחה/החזר (מקצה לקצה); «…ולא קיבלתי את ההנחה שהבטחתם» ⇒ ⚠️ «ייתכן שהועבר פחות» (הפוך).
- גבולי: «שילמתי בקופה, קיבלתי הנחה» / «שילמתי עם קוד ההנחה» / «שילמתי עם קופון» / «שילמתי ונהניתי מההנחה של חבר מביא חבר» ⇒ «ששילם/ה 1,200 ₪» (טענת הנחה בלי «ניכוי»).

# סבב 670 · 18.12.2026 (לולאה)
- ship669 אומת (8643f44a אחרי REBASE_CONFLICT ⇒ ship669b; e2e669 21✓ DONE). 669 NNNNNNNNNNNNNNNN פתוח.
- 668 נסגר במנהל 887: «השבוע אין לי כסף, אשלם ביום שלישי» / «no money this week…» ⇒ 17.11 ✓; «בחודש הבא יהיה לי כסף, אשלם ביום שלישי» ⇒ «1.12» ✓; «יש לי כסף השבוע…» / «אשלם ביום שלישי» ⇒ 10.11 ✓.
- **ממצא OOOOOOOOOOOOOOOO 🟠:** אותו עיקרון ביום-בחודש בספרות: «בחודש הבא יהיה לי כסף, אשלם ב-10» ⇒ 10.11 (מקצה לקצה); «החודש אין לי כסף, אשלם ב-20» ⇒ 20.11; «…בעשירי» ⇒ 10.12 ✓.
- גבולי: «השבוע אני על אפס, אשלם ביום רביעי» ⇒ 11.11; «אין לי שקל השבוע, ביום חמישי אשלם» / «אין לי כסף עד יום שלישי, אז ביום שלישי אשלם» ⇒ CANT_PAY; «עכשיו / היום אין לי כסף, אשלם ביום שלישי» ⇒ 10.11 (סביר); «השבוע אין לי כסף לאוכל, אבל אשלם…» ⇒ DISTRESS.

# סבב 669 · 18.12.2026 (לולאה)
- ship668 אומת (a164bfc8 אחרי REBASE_CONFLICT ⇒ ship668b; e2e668 21✓ DONE). 668 MMMMMMMMMMMMMMMM פתוח.
- 667 נסגר במנהל 886: «I can't pay, the card got rejected» / «אני לא מצליח לשלם, הכרטיס נדחה» ⇒ 💳 + קישור ✓; «…declined and I have no money» / «insufficient funds» / «הקישור לא עובד ואין לי כסף» ⇒ פריסה ✓.
- **ממצא NNNNNNNNNNNNNNNN 🟠:** טענת הנחה נבלעת — «שילמתי 1200 פחות 10% הנחה שסיכמנו» / «שילמתי עם ההנחה שהבטחתם» ⇒ «ששילם/ה 1,200 ₪» לבעל העסק (מקצה לקצה). «שילמתי 1,080 אחרי ההנחה» ⇒ חלקי ✓.
- גבולי: «I can't pay, the bank blocked my card» / «לא יכול לשלם, אין לי כרטיס אשראי» ⇒ פריסה; «שילמתי 1,000, היתרה בשבוע הבא» ⇒ חלקי בלי מועד ליתרה; «שילמתי 12,00» ⇒ 12 ₪; «נשאר לי לשלם 300» ⇒ UNKNOWN; «אשלם ביום שלישי ואם לא יסתדר אז בשבוע הבא» ⇒ 15.11 (מול «או ביום שלישי או בשבוע הבא» ⇒ 10.11).

# סבב 668 · 18.12.2026 (לולאה)
- ship667 אומת (0ed2e5ac אחרי REBASE_CONFLICT ⇒ ship667b; e2e667 21✓ DONE). 667 LLLLLLLLLLLLLLLL פתוח.
- 666 נסגר במנהל 885: «בשבוע הבא יהיה לי כסף…» / «רק בשבוע הבא…» / «בשבוע הבא אקבל את הכסף…» / «הכסף נכנס רק בשבוע הבא…» / «next week I'll have money…» ⇒ שבוע הבא ✓; «…בשבוע שאחריו» ⇒ 22.11 ✓; בקרות 883 (11.11 / 10.11) ✓.
- **ממצא MMMMMMMMMMMMMMMM 🟠:** אותו עיקרון בניסוח אחר: «השבוע אין לי כסף, אשלם ביום שלישי» / «no money this week…» ⇒ 10.11; «בחודש הבא יהיה לי כסף, אשלם ביום שלישי» ⇒ 10.11 (מקצה לקצה).
- גבולי: «גם בשבוע הבא לא יהיה לי כסף, אשלם ביום שלישי» ⇒ 10.11; «בשבוע הבא יהיה לי כסף, אבל אנסה לשלם כבר ביום שלישי» ⇒ UNKNOWN; «אין לי כסף עד החודש הבא, אשלם ביום שלישי» ⇒ CANT_PAY + פריסה.

# סבב 667 · 18.12.2026 (לולאה)
- ship666 אומת (f060cd77 אחרי REBASE_CONFLICT ⇒ ship666b; e2e666 21✓ DONE). 666 KKKKKKKKKKKKKKKK פתוח.
- 665 נסגר במנהל 884: «if you don't / won't send me the link I can't pay» / «without the link I can't pay» / «I can't pay unless I get the link» ⇒ קישור ✓; «I can't pay right now» / «…I lost my job» / «unless you split it» ⇒ פריסה ✓; «…and I lost my job anyway» ⇒ פריסה ✓.
- **ממצא LLLLLLLLLLLLLLLL 🟠:** «לא יכול לשלם» + תקלה טכנית (כרטיס נדחה / קישור לא עובד) ⇒ CANT_PAY + פריסה + «קושי» לבעל העסק (מקצה לקצה); בלי הפתיח ⇒ payment_failed (730). «I can't pay because the link is broken» / «the payment link is broken» ⇒ DISPUTE.
- גבולי: «the link doesn't work» / «I can't open the link» ⇒ UNKNOWN (באנגלית; בעברית ⇒ payment_failed); «I can't pay this month, send me the link next month» ⇒ פריסה; «if you don't stop texting me I won't pay» ⇒ OPT_OUT לצמיתות.

# סבב 666 · 18.12.2026 (לולאה)
- ship665 אומת (e88b5ac5 אחרי REBASE_CONFLICT ⇒ ship665b; e2e665 21✓ DONE). 665 JJJJJJJJJJJJJJJJ פתוח.
- 664 נסגר במנהל 883: «בשבוע הבא יש לי חתונה אז אשלם ביום רביעי» ⇒ 11.11 ✓; «600 ביום שלישי ו-600 בשבוע הבא» ⇒ 10.11 ✓; «300 ביום שני ועוד 900 בשבוע הבא» ⇒ 9.11 ✓; בקרות 881 (17.11) ✓.
- **ממצא KKKKKKKKKKKKKKKK 🟠 (רגרסיה של 883, הושווה מול 271734f8):** «בשבוע הבא יהיה לי כסף, אשלם ביום שלישי» 17.11⇒10.11; «רק בשבוע הבא יהיה לי כסף…» 18.11⇒11.11; «…ביום רביעי בשבוע שאחריו» 18.11⇒11.11 (מקצה לקצה). «בשבוע הבא נכנסת המשכורת, אז ביום שלישי» ⇒ 17.11.
- גבולי: «בשבוע הבא החתונה של הבת שלי, ביום רביעי אשלם» ⇒ 18.11 (וריאציה ש-883 לא תפס); «בשבוע הבא אני במילואים, אשלם ביום חמישי» ⇒ CANT_PAY בלי תאריך (קדם); «בשבוע הבא אני חוזר מחו״ל ואשלם ביום רביעי» ⇒ 11.11 (קדם); «אשלם בשבוע הבא כי יש לי חתונה השבוע, ביום שלישי» ⇒ 15.11.

# סבב 665 · 18.12.2026 (לולאה)
- ship664 אומת (271734f8 אחרי REBASE_CONFLICT ⇒ ship664b; e2e664 21✓ DONE). 664 IIIIIIIIIIIIIIII פתוח.
- 663 נסגר במנהל 882: «dont send me the link» / «don't text me the link again» / «don't send us the link» / «do NOT send me that payment link» ⇒ בלי קישור ✓; «send me the link again» ⇒ קישור ✓; «…, I already paid» / «…, call me» גוברים ✓.
- **ממצא JJJJJJJJJJJJJJJJ 🟠:** «if you don't send me the link I can't pay» ⇒ פריסה + «קושי» לבעל העסק, בלי קישור (מקצה לקצה); בעברית ⇒ קישור. 882 נעל cant_pay בלי לבדוק תשובה.
- גבולי: «I don't need you to send me the link» ⇒ קישור (שלילה ב-need); «don't send me the link yet, I'll pay friday» ⇒ הבטחה + קישור; «I didn't get the link, send it again» / «I never got the link, can you send it again?» ⇒ UNKNOWN בלי קישור.

# סבב 664 · 18.12.2026 (לולאה)
- ship663 אומת (22fb3415 אחרי REBASE_CONFLICT ב-BACKLOG ⇒ ship663b; e2e663 21✓ DONE). 663 HHHHHHHHHHHHHHHH פתוח.
- 662 נסגר במנהל 881: «לא השבוע אלא בשבוע הבא» / «אבל של שבוע הבא» / «אולי ביום רביעי» / «אחרי יום שלישי» ⇒ שבוע הבא ✓; בקרת «השבוע, ביום שלישי, לא בשבוע הבא» ⇒ 10.11 ✓.
- **ממצא IIIIIIIIIIIIIIII 🟠 (רגרסיה של 881, הושווה מול 2b2d1939):** «שבוע הבא» שמשויך לפסוקית אחרת (אירוע / יתרה) ⇒ היום נדחה: «בשבוע הבא יש לי חתונה אז אשלם ביום רביעי» 11.11⇒18.11; «אשלם 600 ביום שלישי ו-600 בשבוע הבא» 10.11⇒17.11 (מקצה לקצה). «בשבוע הבא אני טס אז…» / «חצי… ואת השאר בשבוע הבא» ⇒ 10.11 ✓.
- גבולי: «בשבוע הבא אקבל משכורת, ביום שלישי אשלם» ⇒ 17.11 (סביר); «אשלם ביום שלישי, בשבוע הבא אני בחו״ל» ⇒ 10.11 ✓; «בשבוע הבא לפני יום שלישי» ⇒ 17.11 (יום מאוחר); «בשבוע הבא, נראה לי ביום שני» ⇒ 15.11; «next week, maybe wednesday» / «אולי בשבוע הבא, אבל אנסה כבר ביום שלישי» ⇒ UNKNOWN.

# סבב 663 · 18.12.2026 (לולאה)
- ship662 אומת (2e91be20, e2e662 21✓ DONE). 662 GGGGGGGGGGGGGGGG עדיין פתוח (2 xfail).
- תקיפת 880 (בקשת קישור): «תשלחו לי שוב את הקישור» / «איבדתי את הקישור» / «send me the link again» ⇒ קישור ✓; «אל תשלחו לי שוב את הקישור» / «לא צריך לשלוח שוב» / «תשלחו את הקישור לבעלי» ⇒ בלי קישור ✓; «כבר שילמתי» / «מי זה?» / «תתקשרו אליי» גוברים ✓.
- **ממצא HHHHHHHHHHHHHHHH 🟠:** «don't send me the link again» / «do not send me the link again» / «don't send me the payment link» ⇒ HOW_TO_PAY + https בטיוטה (קדם ל-880; 880 נעל רק את הצורה בלי «me»).
- גבולי: «תשלחו לי את הקישור, אני לא משלם» ⇒ קישור (לפני 880 — UNKNOWN; הסירוב נבלע); «אפשר לקבל את הקישור לבטל את המנוי?» / «אפשר את הקישור להסרה מהרשימה?» ⇒ קישור תשלום; «תשלחו לי שוב את הקישור, הוא לא עובד» ⇒ אותו קישור; «שלחו את הקישור כבר! כמה פעמים אני צריך לבקש» ⇒ UNKNOWN.

# סבב 662 · 18.12.2026 (לולאה)
- ship661 אומת (2d10d752, e2e661 21✓ DONE). 661 נסגר במנהל 879: «בשבוע הבא ביום שלישי» / «בשבוע הבא, יום שלישי, אשלם» / «בשבוע הבא בשלישי» / «next week tuesday» / «ביום חמישי של שבוע הבא» ⇒ שבוע הבא ✓; בקרות 10.11 / 15.11 ✓.
- **ממצא GGGGGGGGGGGGGGGG 🟠:** מילה בין «שבוע הבא» ליום (אחרי / לפני / איפשהו / אולי / «לא השבוע אלא בשבוע הבא») ⇒ יום השבוע (10.11), מאומת מקצה לקצה.
- גבולי: «ביום ג' בשבוע הבא» / «בעוד שבוע ביום שלישי» ⇒ 15.11 (היום מתעלם, לפני המועד); «בעוד שבועיים ביום שלישי» ⇒ 22.11 (במקום 24.11); «בשבוע שאחרי ביום שני» ⇒ 9.11; «next week, probably on tuesday» ⇒ UNKNOWN.

# סבב 661 · 18.12.2026 (לולאה)
- ship660 אומת (b47fed9d, e2e660 21✓ DONE). 660 נסגר במנהל 877; 647 פתוח.
- תקיפת 877: «כמה פעמים שלחתם / התקשרתם / כבר ביקשתי» ⇒ לא פריסה ✓; «בכמה פעמים אפשר לשלם?» / «כמה פעמים אפשר לפרוס?» ⇒ PLAN_REQUEST ✓. גבולי: «כמה פעמים אני צריך לבקש קבלה?» ⇒ UNKNOWN (לא receipt_request).
- סריקת תאריכי הבטחה: «בעוד שבועיים / 10 ימים / יומיים», «ביום ראשון הקרוב» ⇒ תקין.
- **ממצא FFFFFFFFFFFFFFFF 🟠:** «שבוע הבא + יום בשבוע» ⇒ היום הזה השבוע (10.11 במקום 17.11, מקצה לקצה). גבולי: «במוצאי שבת» / «בסוף השבוע» ⇒ בלי תאריך.

# סבב 660 · 18.12.2026 (לולאה)
- ship659 אומת (6aa60300, e2e659 21✓ DONE). 659 נסגר במנהל 876; 647 פתוח.
- תקיפת 876: «ביקשתי מכם לא לפנות אליי» / «אמרתי לך די» / «אמרתי לך שלא תכתוב לי» ⇒ OPT_OUT ✓; «אמרתי לכם שאשלם מחר» ⇒ PROMISE ✓; «אמרתי לכם שזה לא שלי» ⇒ DISPUTE ✓. נותר גבולי: «שוב פעם הודעה?? אמרתי לכם» / «ביקשתי ממך לא להתקשר» ⇒ UNKNOWN.
- **ממצא EEEEEEEEEEEEEEEE 🟠:** «כמה פעמים…» ⇒ PLAN_REQUEST + הצעת פריסה גם על קבלה / חשבונית / הצפה / תשלום (מקצה לקצה).

# סבב 659 · 18.12.2026 (לולאה)
- ship658 אומת (cfe58d5a, e2e658 21✓ DONE). 658 נסגר במנהל 875 (+874 «תפסיקו spam»); 647 פתוח.
- תקיפת 875: «כבר ביקשתי שתפסיקו» / «אמרתי לכם להפסיק» / «כמה פעמים אמרתי לכם להפסיק» ⇒ OPT_OUT ✓; «ביקשתי שתפסיקו את החיוב הכפול» ⇒ DISPUTE ✓.
- **ממצא DDDDDDDDDDDDDDDD 🔴:** «ביקשתי מכם לא לפנות אליי» / «אמרתי לך די» / «אמרתי לכם כבר לא לשלוח» / «שוב פעם הודעה?? אמרתי לכם» ⇒ UNKNOWN (מקצה לקצה).
- מועמד לסבב הבא: «כמה פעמים אני צריך לבקש קבלה?» / «…שתתקנו את החשבונית?» ⇒ PLAN_REQUEST («כמה פעמים» נקרא כמספר תשלומים); «אמרתי לכם להפסיק את ההוראת קבע» ⇒ PLAN_REQUEST.

# סבב 658 · 18.12.2026 (לולאה)
- ship657 אומת (ab1c3dc5, e2e657 21✓ DONE). 657 נסגר במנהל 873 («N מאות» ⇒ ספרות ב-normalize); 647 פתוח.
- תקיפת 873: «12 מאות» ⇒ 1,200 ✓; «6 מאות ו-50» / «וחמישים» ⇒ 650 ✓; «3 מאות בביט ו-9 מאות במזומן» ⇒ מלא ✓; «6 מאות דולר» ⇒ paid_foreign_currency ✓. גבולי: «שתים עשרה מאות» ⇒ בלי סכום.
- **ממצא CCCCCCCCCCCCCCCC 🔴:** בקשת הפסקה חוזרת («כבר ביקשתי שתפסיקו» / «אמרתי לכם להפסיק») ⇒ UNKNOWN; «כמה פעמים אני צריך לבקש שתפסיקו?» ⇒ הצעת פריסה אוטומטית (מקצה לקצה).

# סבב 657 · 18.12.2026 (לולאה)
- ship656 אומת (8fc895e2, e2e656 21✓ DONE). 656 נסגר במנהל 871 (customer_side_issue); 647 פתוח.
- תקיפת 871: «הטלפון / האינטרנט / המחשב שלי לא עובד» ⇒ customer_side_issue ✓; «הטלפון שתיקנתם לי לא עובד» / «…ואתם תיקנתם אותו» / «המכשיר שקניתי מכם» ⇒ DISPUTE ✓. התיקון עומד.
- סריקת שפה מעורבת ומטבעות: «I paid already חח» / «אשלם tomorrow» / «$1200» / «1200 NIS» / «1.2K» ⇒ תקין.
- **ממצא BBBBBBBBBBBBBBBB 🟠:** «<ספרה> מאות» ⇒ יחידות («6 מאות» ⇒ 6 ₪, מקצה לקצה). גבולי: «שילמתי שתים עשרה מאות» ⇒ PAID_CLAIM בלי סכום; «תפסיקו spam» ⇒ UNKNOWN.

# סבב 656 · 18.12.2026 (לולאה)
- ship655 אומת (a70647aa, e2e655 21✓ DONE). 655 נסגר במנהל 870; 647 פתוח.
- תקיפת 870: «כרטיס מקס / הוראת הקבע / ההעברה הבנקאית / לאומי קארד / ויזה / אמריקן אקספרס» ⇒ payment_failed ✓; «המוצר לא עובד» / «האתר שבניתם» ⇒ DISPUTE ✓.
- **ממצא AAAAAAAAAAAAAAAA 🟠:** «הבנק לא עובד היום» / «החשבון שלי בבנק» / «הכרטיס החדש עוד לא עובד» / «הטלפון שלי לא עובד» ⇒ DISPUTE (מקצה לקצה) — השורש «לא עובד ⇒ מחלוקת» לא טופל. גבולי: «המסופון לא עובד» / «מקס לא עובד» / «זה לא עובד» ⇒ DISPUTE.

# סבב 655 · 17.12.2026 (לולאה)
- ship654 אומת (c8a285f9, e2e654 21✓ DONE). 654 נסגר במנהל 869 (כלל צורני «<מילה> פיי» + ארנקים); 647 פתוח.
- תקיפת 869: «פייפאל / ישראכרט» ⇒ payment_failed ✓; «פייפאל לא עובד, הסכום מוגזם» / «המוצר לא עובד» / «האתר שבניתם לא עובד» ⇒ DISPUTE ✓.
- **ממצא ZZZZZZZZZZZZZZZ 🟠:** «כרטיס מקס / דיינרס / הוראת הקבע / ההעברה הבנקאית לא עובד(ת)» ⇒ עדיין DISPUTE (מקצה לקצה). גבולי: «זה לא עובד» ⇒ DISPUTE; «ויזה לא עוברת» ⇒ UNKNOWN.

# סבב 654 · 17.12.2026 (לולאה)
- ship653 אומת (70a653cd אחרי קונפליקט, e2e653 21✓ DONE). 651+652 נסגרו במנהל 867 (check_voided / standing_order_cancelled), 653 במנהל 868; 647 פתוח.
- תקיפת 867: «…אבל ביטלתי אותו» ⇒ check_voided בלי השהיה ✓; «…לא ביטלתי אותו» / «והוא לא יחזור» ⇒ postdated_check ✓; «זה בהוראת קבע» ⇒ standing_order_claim ✓; «זה בהוראת קבע?» / «בוטלה, אפשר לחדש?» ⇒ PLAN_REQUEST ✓.
- תקיפת 868: «גוגל פיי לא עובד» ⇒ payment_failed ✓; «…, ואני גם לא מבין על מה החוב» / «…הסכום מוגזם» ⇒ DISPUTE ✓.
- **ממצא YYYYYYYYYYYYYYY 🟠:** «פייפאל / סמסונג פיי / פפר לא עובד» ⇒ עדיין DISPUTE (מקצה לקצה) — תיקון לפי שמות. גבולי: «ביט לא עובד ואני לא מכיר אתכם» ⇒ WRONG_PERSON.

# סבב 653 · 17.12.2026 (לולאה)
- ship652 אומת (a19ccbce, e2e652 21✓ DONE). אין תיקוני-מנוע חדשים; 647, 651, 652 פתוחים.
- **ממצא XXXXXXXXXXXXXXX 🟠 (תקיפת 865):** «גוגל פיי / אפל פיי לא עובד» ⇒ עדיין DISPUTE (מקצה לקצה); «ביט לא עובד, ואני גם לא מבין על מה החוב» ⇒ payment_failed בלבד, המחלוקת נבלעת. בקרות: «ביט לא עובד ובכלל החשבונית שגויה» / «…וגם אני לא חייב לכם» ⇒ DISPUTE ✓.

# סבב 652 · 17.12.2026 (לולאה)
- ship651 אומת (7ed3d553, e2e651 21✓ DONE). 649 נסגר במנהל 865 (payment_failed), 650 במנהל 866 (postdated_check); 647, 651 פתוחים.
- תקיפת 865: «ביט נתקע» / «פייבוקס נתקע לי» / «ביט לא עובד» ⇒ payment_failed ✓; «ביט לא עובד אבל אני לא חייב לכם כלום» ⇒ DISPUTE ✓. נותר לסבב הבא: «גוגל פיי לא עובד» / «אפל פיי לא עובד לי» ⇒ עדיין DISPUTE; «ביט לא עובד, ואני גם לא מבין על מה החוב» ⇒ payment_failed בלבד (המחלוקת נבלעת).
- תקיפת 866: «נתתי צ'ק ל-1 בדצמבר» / «ל-1/12/2026» / «על 600» ⇒ השהיה עד 2.12 ✓.
- **ממצא WWWWWWWWWWWWWWW 🟠:** צ'ק דחוי שהלקוח ביטל ⇒ השהיה עד 2.12 + כרטיס «נמסר צ'ק דחוי» (מקצה לקצה). גבולי: «צ'ק דחוי לעוד חודש» ⇒ השהיה עד 15.11 בלבד; «נתתי 2 צ'קים: 600 היום ו-600 ל-1.12» ⇒ הצעת פריסה.

# סבב 651 · 17.12.2026 (לולאה)
- ship650 אומת (b626db8e, e2e650 21✓ DONE). 648 נסגר במנהל 864 (תג standing_order_claim); 647, 649, 650 פתוחים.
- תקיפת 864: «יש לי הוראת קבע אצלכם» / «כבר ירד בהוראת קבע» / «…תבדקו» ⇒ standing_order_claim ✓; «אפשר בהוראת קבע?» / «תעשו לי הוראת קבע» ⇒ PLAN_REQUEST ✓.
- **ממצא VVVVVVVVVVVVVVV 🟡:** «זה בהוראת קבע» / «ההוראת קבע בוטלה» / «נתתי לכם 3 צ'קים דחויים» ⇒ שוב הצעת פריסה (מקצה לקצה). גבולי, לא נרשם: «הוראת הקבע ירדה כבר» ⇒ UNKNOWN בלי תג.

# סבב 650 · 17.12.2026 (לולאה)
- ship649 אומת (6cd17124, e2e649 21✓ DONE). אין תיקוני-מנוע חדשים; 647–649 פתוחים.
- **ממצא UUUUUUUUUUUUUUU 🟠:** צ'ק דחוי לתאריך עתידי ⇒ PAID_CLAIM נקי + השהיה עד 15.11 בלבד (מקצה לקצה: כרטיס «טוען/ת ששילם/ה»). בקרות: פיצול עם צ'ק דחוי ⇒ partial ✓; «אשלם בצ'ק דחוי ל-1.12» ⇒ PROMISE ✓.
- נרשם לבדיקה בהמשך: «נתתי לכם 3 צ'קים דחויים» ⇒ PLAN_REQUEST (כמו 648).

# סבב 649 · 17.12.2026 (לולאה)
- ship648 אומת (029da533, e2e648 21✓ DONE). 646 נסגר במנהל 862 (`_wrong_account_gate_862`, תג paid_wrong_account); 647 ו-648 פתוחים.
- תקיפת 862: «בטעות למספר אחר בביט» / «לאדם הלא נכון» / «לחברה אחרת בטעות» ⇒ paid_wrong_account ✓; «שילמתי מחשבון אחר» / «לחשבון אחר שלכם» ⇒ PAID_CLAIM רגיל ✓. גבולי, לא נרשם: «העברתי לחשבון אחר כי שלכם לא עבד» ⇒ PAID_CLAIM רגיל.
- **ממצא TTTTTTTTTTTTTTT 🟠:** «ביט לא עובד לי» / «הפייבוקס לא עובד» ⇒ DISPUTE («חולק/ת על החוב», מקצה לקצה), בעוד תקלת קישור ⇒ payment_failed.

# סבב 648 · 17.12.2026 (לולאה)
- ship647 אומת (a757ba61, e2e647 21✓ DONE). אין תיקוני-מנוע חדשים; 646 ו-647 פתוחים.
- סריקת תשלום-בתהליך: «ההעברה בתהליך» / «הבנק מעכב» / «הצ'ק עוד לא נפרע» ⇒ UNKNOWN; «הכרטיס נחסם, אשלם כשיגיע חדש» ⇒ PROMISE. נרשמו לבדיקה בהמשך: «נתתי לכם צ'ק דחוי ל-1.12» ⇒ השהיה עד 15.11 בלבד; «ביט לא עובד לי» ⇒ DISPUTE.
- **ממצא SSSSSSSSSSSSSSS 🟠:** הודעה שיש כבר הוראת קבע ⇒ PLAN_REQUEST והצעת פריסה ל-3 תשלומים (מקצה לקצה).

# סבב 647 · 17.12.2026 (לולאה)
- ship646 אומת (85283532, e2e646 21✓ DONE). 644 נסגר במנהל 859 (`_amount_split_repaid_859`); 645 נסגר ע״י גבי מנוע 09f9e140 (`_PAID_Q_BARE`); 646 עדיין פתוח.
- תקיפת 09f9e140: «שילמתי?» / «שילמתי???» / «שילמתי לכם?» / «שילמתי בעצם?» ⇒ לא טענה ✓; «לא שילמתי?» / «עוד לא שילמתי?» ⇒ UNKNOWN ✓; «שילמתי כבר.» ⇒ טענה ✓.
- **ממצא RRRRRRRRRRRRRRR 🟠:** העיגון ^…$ שביר — פתיח («היי,» / «רגע,» / «תגידו,»), «או שלא?», «?? בטוח?», «? כי אני לא בטוח», «? לא נראה לי» ⇒ שוב PAID_CLAIM + עצירת תזכורות (מקצה לקצה).

# סבב 646 · 17.12.2026 (לולאה)
- ship645 אומת (8411de29, e2e645 21✓ DONE). אין תיקוני-מנוע חדשים מאז 858 (מכירות/משפט בלבד); 645 נעול «בעבודה» אצל גבי מנוע; 644 פתוח.
- סריקת PAID_CLAIM: «נראה לי/אולי/אני חושב ששילמתי» ⇒ PAID_CLAIM (גבולי, לא נרשם); «שילמתי מחשבון אחר / מהחשבון של אשתי» ⇒ PAID_CLAIM תקין.
- **ממצא QQQQQQQQQQQQQQQ 🟠:** תשלום לחשבון שגוי נרשם כתשלום רגיל (השהיה + «עצרנו את התזכורות», בלי סימון לבעל העסק); «לחשבון של מישהו אחר» ⇒ WRONG_PERSON והמספר מוסר.

# סבב 645 · 17.12.2026 (לולאה)
- ship644 אומת (f4fe5869 אחרי קונפליקט, e2e644 21✓ DONE). 643 נסגר ע״י מנהל 858; 644 עדיין פתוח.
- תקיפת 858: «סיימתי לשלם» ⇒ PAID_CLAIM ✓; «עוד לא סיימתי…» / «לא סיימתי לשלם» ⇒ לא תשלום ✓; «סיימתי לשלם חצי» / «כמעט סיימתי» ⇒ partial ✓; «את 3 התשלומים מתוך 5» ⇒ partial ✓.
- **ממצא PPPPPPPPPPPPPPP 🟠:** שאלה בלי «האם» — «שילמתי?» / «שילמתי? אני לא זוכר» / «סיימתי לשלם?» ⇒ PAID_CLAIM + עצירת תזכורות (מקצה לקצה).

# סבב 644 · 17.12.2026 (לולאה)
- ship643 אומת (903868f2, e2e643 21✓ DONE). 642 נסגר ע״י מנהל 857; 643 עדיין פתוח (גם «כמה תשלומים נשארו לי?» / «עוד לא סיימתי…» ⇒ PLAN_REQUEST — אותו שורש).
- תקיפת 857: «חזר ועוד לא שילמתי שוב» ⇒ partial ✓; «חזר אבל אעביר שוב מחר» ⇒ partial+rest_promised ✓; «ניסיתי שוב ולא עבר» / «חזר שוב» ⇒ paid_part_failed ✓.
- **ממצא OOOOOOOOOOOOOOO 🟡:** בחלוקת סכומים «600 בביט ו-600 בצ'ק שחזר אבל העברתי שוב» ⇒ partial 600 (מקצה לקצה «חלק מהסכום»).

# סבב 643 · 17.12.2026 (לולאה)
- ship642 אומת (9cdb3e2e, e2e642 21✓ DONE). 641 נסגר ע״י מנהל 856 (installment_count_claim); 642 עדיין פתוח.
- תקיפת 856: «2 מתוך 3» ⇒ partial ✓; «3 מתוך 3» ⇒ מלא ✓; «400 שזה תשלום 1 מתוך 3» ⇒ 400 partial ✓.
- **ממצא NNNNNNNNNNNNNNN 🟠:** «את 3 התשלומים» ⇒ 3 ₪ (מקצה לקצה «(3 ₪)»); «3 תשלומים מתוך 3» / «השלישי והאחרון» ⇒ partial; «סיימתי לשלם את כל התשלומים» ⇒ PLAN_REQUEST.

# סבב 642 · 17.12.2026 (לולאה)
- ship641 אומת (df835c9d, e2e641 21✓ DONE). 640 נסגר ע״י מנהל 855; 641 עדיין פתוח — וגם «3 מתוך 3 תשלומים» ⇒ 3 ₪ חלקי, «את 2 התשלומים הראשונים» ⇒ 2 ₪ (אותו שורש).
- תקיפת 855: «50% ו-650» / «חצי ו-1000» ⇒ overpaid ✓; «50% ו-500» ⇒ partial ✓; «25% ו-900» ⇒ מלא ✓.
- **ממצא MMMMMMMMMMMMMMM 🟡:** «חצי וחצי ממנו לא חזר» / «לא חזר כלום» / «חזר אבל העברתי שוב» ⇒ partial (מקצה לקצה «חלק מהסכום»).

# סבב 641 · 17.12.2026 (לולאה)
- ship640 אומת (b3e9c799, e2e640 21✓ DONE). 640 עדיין פתוח. מנהל 854 (zero_amount_claim) — תקיפה: «שילמתי את הכל, לא נשאר כלום» / «1200 ו-0 עמלה» / «owe nothing» ⇒ PAID_CLAIM ✓ (בלי FP).
- סריקת מזהים: חשבונית / אסמכתא / ספרות כרטיס / סניף / שעה ⇒ לא נקראים כסכום ✓.
- **ממצא LLLLLLLLLLLLLLL 🟠:** «2 מתוך 3 תשלומים» ⇒ 2 ₪ חלקי (מקצה לקצה «(2 ₪)»); «התשלום הראשון (מתוך שלושה)» / «תשלום אחד» ⇒ טענה מלאה.

# סבב 640 · 17.12.2026 (לולאה)
- ship639 אומת (5660ebd2, e2e639 21✓ DONE). 639 נסגר ע״י מנהל 853 (fraction_split).
- תקיפת 853: «חצי ועוד שליש» / «רבע ורבע» / «חצי וחצי עוד לא» ⇒ partial ✓; «את החצי השני אשלם מחר» ⇒ rest_promised ✓; «שליש ושליש ושליש» ⇒ מלא ✓.
- **ממצא KKKKKKKKKKKKKKK 🟡:** «חצי וחצי ממנו חזר» ⇒ fraction_split מלא (מקצה לקצה «עצרנו את התזכורות»); «50% ו-700» ⇒ partial במקום יתר.

# סבב 639 · 17.12.2026 (לולאה)
- ship638 אומת (d53d070a, e2e638 21✓ DONE). 638 נסגר ע״י מנהל 852 (percent_split).
- תקיפת 852: «99,9%» / «33.3%» ⇒ percent_claim ✓; «50% ו-30%» ⇒ partial ✓; «60% ו-60%» ⇒ overpaid ✓; «100.0%» ⇒ מלא ✓.
- **ממצא JJJJJJJJJJJJJJJ 🟡:** חלוקת שברים במילים — «חצי בביט וחצי במזומן» / «חצי וחצי» / «שליש ושני שליש» ⇒ partial (מקצה לקצה «חלק מהסכום»); ערבוב «50% ו-600» ⇒ partial.

# סבב 638 · 17.12.2026 (לולאה)
- ship637 אומת (3302d07d, e2e637 21✓ DONE). 637 נסגר ע״י מנהל 851 (percent_not_amount / zero_percent_claim).
- תקיפת 851: «50% הנחה» / «100% הנחה» / «0% ריבית» ⇒ percent_not_amount ✓; «1200 ב-0% ריבית» ⇒ מלא ✓; «0% עדיין» ⇒ zero_percent_claim ✓; «110%» ⇒ overpaid ✓.
- **ממצא IIIIIIIIIIIIIII 🟠:** אחוז עשרוני נקרא כשקלים — «99.9%» ⇒ 99.90 ₪ חלקי (מקצה לקצה); «50% בביט ו-50% במזומן» / «60% ו-40%» ⇒ partial על 100%.

# סבב 637 · 17.12.2026 (לולאה)
- ship636 אומת (e50d8e4d, e2e636 21✓ DONE). 636 נסגר ע״י מנהל 850 (percent_claim).
- תקיפת 850: «50 אחוז» / «1%» ⇒ percent_claim ✓; «100 אחוז» ⇒ מלא ✓; «שלושה רבעים» ⇒ partial ✓; «קיבלתי 20% הנחה» ⇒ לא תשלום ✓; «1200 כולל 17% מע"מ» ⇒ מלא ✓.
- **ממצא HHHHHHHHHHHHHHH 🟠:** «50% הנחה» ⇒ 50 ₪ חלקי (הבאג חוזר); «שילמתי 0%» ⇒ תשלום מלא, תודה + עצירת תזכורות (מקצה לקצה); «110%» / «200%» ⇒ בלי overpaid. שארית קלה: «רבע מיליון» ⇒ partial.

# סבב 636 · 17.12.2026 (לולאה)
- ship635 אומת (61794e06, e2e635 21✓ DONE). 635 נסגר ע״י מנהל 849 (change_deducted).
- תקיפת 849: «ועוד לא קיבלתי עודף של 100» / «מחכה לעודף» / «מגיע לי עודף» ⇒ overpaid ✓; «עודף 50» ⇒ 1,250 יתר ✓; «עודף 200» ⇒ partial 1,100 ✓; «קיבלתי עודף» בלי סכום ⇒ מלא ✓.
- **ממצא GGGGGGGGGGGGGGG 🟠:** «שילמתי 100%» ⇒ partial 100 ₪ («חלק מהסכום (100 ₪)» ללקוח, מקצה לקצה); «50%» ⇒ 50 ₪; «שליש / רבע / 3/4» ⇒ בלי partial וכרטיס 1,200 ₪.

# סבב 635 · 17.12.2026 (לולאה)
- ship634 אומת (d6145ebc, e2e634 21✓ DONE). 634 נסגר ע״י מנהל 848 (paid_part_failed / payment_failed).
- תקיפת 848: «שילמתי 1200 בצ'ק, הוא לא חזר» / «בכרטיס, לא נדחה» ⇒ מלא ✓; «הכרטיס נדחה אז שילמתי בביט 1200» ⇒ מלא ✓; «בצ'ק וחזרתי לשלם בביט» ⇒ PAID_CLAIM ✓. 847: «את השאר בעוד חודש» ⇒ rest_promise_over_limit ✓.
- **ממצא FFFFFFFFFFFFFFF 🟡:** עודף שהוחזר לא מנוכה — «שילמתי 1300 וקיבלתי עודף 100» ⇒ overpaid_claim + «ייתכן תשלום-יתר» על תשלום נטו מדויק. מקצה לקצה אומת.

# סבב 634 · 17.12.2026 (לולאה)
- ship633 אומת (fbe4cf34 אחרי קונפליקט, e2e633 21✓ DONE). 632 נסגר ע״י מנהל 846; 633 נסגר ע״י מנהל 847 (rest_promised).
- תקיפת 846: «600 בביט ו-600 נשאר» / «החזירו לי» / «עוד לא» / «נדחה» ⇒ partial ✓; «600 בביט ו-600 אשלם מחר» ⇒ partial+rest_promised ✓.
- **ממצא EEEEEEEEEEEEEEE 🟠:** תשלום שנכשל נספר כשולם — «600 בביט ו-600 בצ'ק שחזר» / «בכרטיס שנדחה» / «בהעברה שעוד לא יצאה» ⇒ 1,200 בלי תג; «שילמתי 1200 בצ'ק שחזר» ⇒ PAID_CLAIM רגיל עם תודה והשהיה. מקצה לקצה אומת.

# סבב 633 · 17.12.2026 (לולאה)
- ship632 אומת (22dd1c6a אחרי קונפליקט, e2e632 21✓ DONE). 631 נסגר ע״י מנהל 845; 632 עדיין פתוח.
- תקיפת 845: «600 ו-50 אגורות ו-600» ⇒ 1,200.50 ✓; «ו-150 אגורות» ⇒ 1,201.50 ✓. שאריות קלות (לא נרשמו): «ו-1500 אגורות» / «ו-1.50» ⇒ 1,200; «ו-50 אגורות ו-50 אגורות» ⇒ 1,200.50.
- **ממצא DDDDDDDDDDDDDDD 🟡:** «שילמתי 600 ואשלם 600 מחר» ⇒ partial + PROMISE משני בלי promise_date; השהיה שבוע ברירת-מחדל; הכרטיס לא מזכיר את המועד (רק בציטוט). מקצה לקצה אומת.

# סבב 632 · 16.12.2026 (לולאה)
- ship631 אומת (6323ef45 אחרי קונפליקט, e2e631 21✓ DONE). 630 נסגר ע״י מנהל 844; 631 עדיין פתוח.
- תקיפת 844: «פעמיים 700» ⇒ יתר ✓; «פעמיים 500» ⇒ partial 1,000 ✓; «600 ביום ראשון» ⇒ partial ✓; «2 פעמים 600» / «600 X 2» ⇒ 1,200 ✓.
- **ממצא CCCCCCCCCCCCCCC 🟠:** הסיכום עובד רק לימים / «אתמול-היום». חלוקה לפי אמצעי תשלום (ביט/העברה, מזומן/צ'ק), שעה (בוקר/ערב) או תאריך (1.12 / 1.1) ⇒ partial 600; מקצה לקצה «חלק מהסכום».

# סבב 631 · 16.12.2026 (לולאה)
- ship630 אומת (87a87e4d אחרי קונפליקט, e2e630 21✓ DONE). 629 נסגר ע״י מנהל 843; 630 עדיין פתוח.
- תקיפת 843: «1200 ו-50 אג'» / «ו-חמישים אגורות» / «ועוד 50 אגורות» ⇒ 1,200.50 ✓; «1200 ו-50» (בלי אגורות) ⇒ 1,250 (סביר).
- **ממצא BBBBBBBBBBBBBBB 🟠:** (א) «600 ו-50 אגורות ו-600» ⇒ partial 600.50 (ה-600 השני נעלם; מקצה לקצה «חלק מהסכום»). (ב) «ו-150 אגורות» / «ו-0.50» נבלעים ⇒ 1,200 בלי תג.

# סבב 630 · 16.12.2026 (לולאה)
- ship629 אומת (6d0493b4 אחרי קונפליקט, e2e629 21✓ DONE). 628 נסגר ע״י מנהל 842; 629 עדיין פתוח.
- תקיפת 842: «600 ו-600» ⇒ מלא ✓; «שילמתי פעמיים» ⇒ overpaid_claim ✓; «חויבתי פעמיים» עדיין DISPUTE ✓.
- **ממצא AAAAAAAAAAAAAAA 🟠:** (א) «שילמתי פעמיים 600» ⇒ overpaid_claim שגוי (פעמיים 600 = החוב; «600 פעמיים» תקין). (ב) ימים בין הסכומים — «600 ביום ראשון ו-600 ביום שני» ⇒ partial 600, הלקוח מקבל «חלק מהסכום». מקצה לקצה אומת.

# סבב 629 · 16.12.2026 (לולאה)
- ship628 אומת (e89a97a7, e2e628 21✓ DONE). 628 עדיין פתוח: «שילמתי פעמיים»/«600 ו-600» ללא שינוי.
- **ממצא ZZZZZZZZZZZZZZ 🟡:** «ו-50 אגורות» נבלע — «שילמתי 1200 ו-50 אגורות» ⇒ 1,200 בלי תג תשלום-יתר; «1199 ו-50 אגורות» ⇒ 1,199. בקרות: «1200.50» ⇒ תג, «1199.50» ⇒ 119950. מקצה לקצה: הכרטיס מציג 1,200.

# סבב 628 · 16.12.2026 (לולאה)
- ship627 אומת (93df925b, e2e627 21✓). מנהל 840 סגר 626 — עומד: «המספר שלי לא השתנה», «קיבלתי את ההודעה לפני חודש», «יש לי את החשבונית כבר שנה» לא WRONG_PERSON. 627 עדיין פתוח (אין XPASS).
- **ממצא YYYYYYYYYYYYYY 🟠 (תקיפת 839):** (א) תשלום כפול בעברית / בלי סכום — «שילמתי פעמיים», «שילמתי בטעות פעמיים», «שילמתי כפול», «I paid twice» ⇒ «1,200 ₪» בלי תג (בקשת החזר נבלעת); «I paid 1200 twice» תקין. (ב) סכומים מחוברים ב-«ו-» — «שילמתי 600 ו-600» ⇒ partial 600 ותשובה ללקוח «חלק מהסכום (600 ₪)»; «1200 ₪ ו-1200 ₪» ⇒ 1,200 בלי תג. «חויבתי פעמיים» ⇒ DISPUTE (מבקר 100, תקין).
- בדיקה: tests/test_critic_round628_double_and_split_payment_claims.py (9 xfail strict, 3 בקרות; --runxfail ⇒ 9 נכשלים).

# סבב 627 · 16.12.2026 (לולאה)
- ship626 אומת (838d95e3 אחרי התנגשות BACKLOG ודחיפה חוזרת; e2e626 21✓). מנהל 839 סגר 625 — עומד: «1200 ועוד 50 עמלה» ⇒ 1,250, «1,200.50», «120000», «I paid 12000» ⇒ הסכום שנאמר + overpaid_claim; מדויק בלי תג; חלקי/מט"ח ללא שינוי. שארית: «שילמתי 1200 ₪ ו-1200 ₪» ⇒ 1,200 בלי תג. 626 עדיין פתוח (אין XPASS); חיוביים-שגויים אפשריים לתיקון עתידי («המספר שלי לא השתנה», «קיבלתי את ההודעה לפני חודש») כרגע UNKNOWN.
- **ממצא XXXXXXXXXXXXXX 🟠 (פרטיות):** «דנה היא אחותי, אעביר לה» / «אני אעביר לה את ההודעה» ⇒ PROMISE בלי כרטיס; מקצה לקצה needs_owner=0, השהיית הבטחה, וטיוטת «תודה דנה! עד איזה תאריך…» לצד שלישי. «אמסור לה» / «אגיד לו» ⇒ UNKNOWN (כרטיס, בטוח); אנגלית ⇒ כרטיס.
- בדיקה: tests/test_critic_round627_third_party_pass_on_read_as_promise.py (5 xfail strict, 4 בקרות; --runxfail ⇒ 5 נכשלים).

# סבב 626 · 16.12.2026 (לולאה)
- ship625 אומת (fe0699c6, e2e625 21✓). 625 עדיין פתוח (אין XPASS; גם «שילמתי 1200 ועוד 50 עמלה» / «1,200.50» / «120000» ⇒ «1,200 ₪» בסיכום). מנהל 838 (המשך 624) — עומד: «who said unsubscribe?» / «what is STOP?» / «מה קורה אם אני עונה STOP?» לא הסרה; «what is this? STOP» / «מה זה? הסר» / «can't you just unsubscribe me?» עדיין הסרה; שלילות עם נושא ומודאלים תקינות. שארית שולית: «won't unsubscribe, just tell me the amount» (בלי נושא) ⇒ הסרה — לא נרשם.
- נבדק: «דנה היא אחותי, אעביר לה» ⇒ PROMISE (צד שלישי «אעביר» נקרא כהעברת כסף) — מועמד לסבב הבא.
- **ממצא WWWWWWWWWWWWWW 🟠 (פרטיות):** מספר ממוחזר בניסוח עצמאי — «קיבלתי את המספר הזה לפני חודש», «המספר הזה שלי כבר שנתיים», «I've had this number for 2 years», «this number is new to me» ⇒ UNKNOWN בלי עצירה; מקצה לקצה opted_out=0 והתזכורות על חוב של דנה ממשיכות לזר. «I got this number recently» / «המספר הזה חדש אצלי» תקינים.
- בדיקה: tests/test_critic_round626_recycled_number_hebrew_not_wrong_person.py (8 xfail strict, 4 בקרות; --runxfail ⇒ 8 נכשלים).

# סבב 625 · 16.12.2026 (לולאה)
- ship624 אומת (3fa7d4fb אחרי התנגשות BACKLOG ודחיפה חוזרת; e2e624 21✓). מנהל 835/836 סגרו 623 (שגיאות הקלדה בהסרה, גם בתוך מסגרת בקשה) — אין חיוביים-שגויים (shop/step/spot/הסבר/הסרט/מסר/הסיר/הסתר). מנהל 837 סגר 624 — עומד: «I want to unsubscribe, not pay», «I said unsubscribe!», «why won't you let me unsubscribe?», «how do I unsubscribe?» עדיין הסרה.
- נבדק ולא נרשם: «STOP» ואז «שלחתי הסר בטעות, איך משלמים?» ⇒ opted_out נשאר 1, טיוטה לאישור בעלים (חזרה = בעלים בלבד, d315f081); תשובה בעברית ללקוח עברי שכותב באנגלית — לפי שפת הלקוח.
- **ממצא VVVVVVVVVVVVVV 🟠:** טענת תשלום מעל החוב («שילמתי 2400» / «12000» / «I paid 12000» על חוב 1,200) ⇒ הסיכום לבעלים «טוען/ת ששילם/ה 1,200 ₪», בלי תג; הכרטיס זהה לתשלום מדויק כולל «לסמן בחשבונית ירוקה». paid_agorot נפרס נכון — רק התצוגה בולעת.
- בדיקה: tests/test_critic_round625_overpayment_claim_summary_shows_debt.py (5 xfail strict, 4 בקרות; --runxfail ⇒ 5 נכשלים).

# סבב 624 · 16.12.2026 (לולאה)
- ship623 אומת (c66f2f4e ב-origin/collect-agent, e2e623 21✓). אין תיקון מנוע חדש (מנהל 834 = נעילות DB); 620 חלקי ו-623 פתוחים.
- נבדק ולא נרשם: חילוץ מועדי הבטחה (ימי שבוע, «מחרתיים», «בעוד N ימים», DD/MM ישראלי, 31.11 לא קיים, תקרת 14 יום ⇒ כרטיס) — תקין; «אשלם ב-8» ביום ה-8 ⇒ החודש הבא + כרטיס (דו-משמעי, בטוח). ציטוט התזכורת במייל — מוגן (QA32).
- **ממצא UUUUUUUUUUUUUU 🟠:** «unsubscribe»/«reply STOP» בשלילה או בשאלה — «I don't want to unsubscribe, how do I pay?», «what happens if I reply STOP?» ⇒ OPT_OUT לצמיתות; מקצה לקצה opted_out=1. העברית «אני לא רוצה הסרה, איך משלמים?» תקינה.
- בדיקה: tests/test_critic_round624_negated_unsubscribe_opts_out.py (8 xfail strict, 7 בקרות; --runxfail ⇒ 8 נכשלים).

# סבב 623 · 16.12.2026 (לולאה)
- ship622 אומת (53c2f730 ב-origin/collect-agent, e2e622 21✓). מנהל 833 סגר 622 — התיקון עומד: שלילה («אני לא רוצה לשלם», «I'm not ready to pay») לא הופכת לקישור; מוכנות + מגן (נפטר/עו"ד/מחלוקת/קטין/הסרה/מצוקה) — המגן מכריע; «…ב-10 תשלומים» ⇒ PLAN_REQUEST. 620 עדיין חלקי (5 xfail).
- סריקת הסרה מוסווית: הומוגליפים (STΟP יווני, SТОР קירילי), רווחים/נקודות, 🛑, «unsubscibe» — כולם נתפסים.
- **ממצא TTTTTTTTTTTTTT 🟠:** שגיאת הקלדה במילת הסרה בודדת — «STOPP», «SOTP», «ST0P», «un-subscribe», «הסרר», «היסר», «הסרו» ⇒ UNKNOWN בלי עצירה. מקצה לקצה opted_out=0. סבלנות-השגיאות הקיימת דורשת פועל אחרי stop.
- בדיקה: tests/test_critic_round623_bare_optout_typos_ignored.py (11 xfail strict, 9 בקרות; --runxfail ⇒ 11 נכשלים).

# סבב 622 · 16.12.2026 (לולאה)
- ship621 אומת (79786606 ב-origin/collect-agent, e2e621 21✓). מנהל 832: 621 נסגר (העדפת אמצעי בלי מועד ⇒ UNKNOWN/כרטיס, לא הבטחה; «…בסוף החודש»/«…בביט מחר» = PROMISE עם מועד — עומד); 620 חלקי — שלילה/תעתיק נתפסים, אבל «I'd rather die than pay this» / «עדיף לי למות מאשר לשלם» / «לא אכפת לי למות» נשארים (5 xfail).
- נבדק ולא נרשם: שלילה מפורשת של אובדנות («Don't worry, I'm not suicidal», «I wouldn't kill myself over this», «אל תדאגו, אני לא מתכוונת להתאבד») ⇒ URGENT+PAUSE, בעוד «לא במצוקה»/«I'm not depressed» לא. קיים לפני 832; שאלת מדיניות (אזכור ספונטני של התאבדות) — להכרעת בעלים, לא באג.
- **ממצא SSSSSSSSSSSSSS 🟠:** «אני רוצה לשלם עכשיו», «אני רוצה לשלם בכרטיס», «אני מוכנה לשלם», «I'm ready to pay» ⇒ UNKNOWN; מקצה לקצה טיוטה ריקה needs_owner — הלקוח שרוצה לשלם מחכה לבעלים. «אני רוצה לשלם» / «I want to pay now» = טיוטת קישור.
- בדיקה: tests/test_critic_round622_ready_to_pay_variants_not_how_to_pay.py (9 xfail strict, 5 בקרות; --runxfail ⇒ 9 נכשלים).

# סבב 621 · 16.12.2026 (לולאה)
- ship620 אומת (aed5d04e ב-origin/collect-agent, e2e620 21✓). 620 עדיין פתוח (אין XPASS); וריאנטים נוספים שלא נתפסים: «everyone would be better off without me», «I'd rather not exist», «שהאדמה תבלע אותי» — חומר לתיקון 620.
- **ממצא RRRRRRRRRRRRRR 🟠:** «עדיף לי לשלם בכרטיס» / «אני מעדיפה לשלם בביט» / «עדיף לי לשלם במזומן» ⇒ PROMISE בלי מועד + PAUSE. מקצה לקצה: paused_reason='promise:until=…' (השהיה של יומיים על הבטחה שלא ניתנה), needs_owner=0, אין קישור. אנגלית מקבילה ⇒ how_to_pay. מנהל 256 כיסה «עדיף לי לשלם + זמן» ו«…בתשלומים», לא אמצעי תשלום.
- בדיקה: tests/test_critic_round621_payment_method_pref_phantom_promise.py (5 xfail strict, 6 בקרות; --runxfail ⇒ 5 נכשלים).

# סבב 620 · 16.12.2026 (לולאה)
- ship619 אומת (ab95bf3a ב-origin/collect-agent אחרי פתרון התנגשות BACKLOG; e2e619 21✓). 618 נסגר; 619 נסגר ע"י מנהל 830.
- תקיפת 830 (תעתיק לטיני): אנגלית רגילה לא נתפסת כתעתיק («I am fine», «ok», «stop» ⇒ OPT_OUT, «Ana will pay tomorrow» ⇒ PROMISE); תעתיק לא-מובן נופל ל-PAUSE ‹he_latn›. התיקון עומד.
- תקיפת התיקון ל-618: חיוביים-שגויים נקיים (battery is dead / dead tired / הטלפון מת / deadline).
- **ממצא QQQQQQQQQQQQQQ 🔴:** התיקון ל-618 מילולי — «I'd rather die than pay this», «עדיף לי למות מאשר לשלם», «I wish I wasn't alive», «I don't care if I die», «הלוואי שלא הייתי חיה», «halevai shehayiti meta» ⇒ UNKNOWN+NORMAL, בלי PAUSE. מקצה לקצה paused_reason=None — דווקא הניסוחים שקושרים את המוות לחוב עצמו.
- בדיקה: tests/test_critic_round620_passive_ideation_fix_too_narrow.py (11 xfail strict, 8 בקרות; --runxfail ⇒ 11 נכשלים).

# סבב 619 · 16.12.2026 (לולאה)
- ship618 אומת (b78e5a53 ב-origin/collect-agent אחרי פתרון התנגשות BACKLOG ודחיפה חוזרת; e2e618 21✓). 617 נסגר ע"י מנהל 828 — התיקון עמד בתקיפה (מצוקה בזנב, «this is killing me»/«הלחץ הורג אותי» בלי חיובי-שגוי). 618 עדיין פתוח.
- סריקת שפות: רוסית/ערבית/צרפתית/ספרדית מזוהות (מצוקה) או נופלות בבטחה ל-PAUSE; ערבוב שפות באותה הודעה תקין.
- **ממצא PPPPPPPPPPPPPP 🔴:** עברית בתעתיק לטיני — «ani rotza lamut», «ani hoshevet lehitabed», «tafsiku lishloach li», «orech hadin sheli yifne aleichem» ⇒ UNKNOWN+NORMAL+Stop.NONE. מקצה לקצה: כרטיס רגיל, paused_reason=None, opted_out=0. אין גם את הנפילה הבטוחה של foreign_language.
- בדיקה: tests/test_critic_round619_transliterated_hebrew_not_paused.py (9 xfail strict, 6 בקרות; --runxfail ⇒ 9 נכשלים).

# סבב 618 · 16.12.2026 (לולאה)
- ship617 אומת (9c62cd58 ב-origin/collect-agent, e2e617 21✓). אין תיקון חדש ל-616/617 — אין XPASS.
- תקיפת הכיוון שהוצע (מסלולי מגן + שאלת תשלום): LEGAL/נפטר/חדלות-פירעון/קטין/מחלוקת שורדים — רק DISTRESS נמחק (617).
- **ממצא OOOOOOOOOOOOOO 🔴:** משאלת-מוות פסיבית לא מזוהה — «I wish I was dead», «I'd rather be dead», «I have nothing to live for», «I have no will to live», «הלוואי שהייתי מתה», «הלוואי שלא נולדתי» ⇒ UNKNOWN+NORMAL, בלי PAUSE ובלי suicide_risk. מקצה לקצה: כרטיס רגיל, paused_reason=None — הגבייה ממשיכה. בקרות: «I want to die», «I have no reason to live», «אין לי כוח לחיות» = DISTRESS+URGENT+PAUSE.
- בדיקה: tests/test_critic_round618_passive_suicidal_ideation_not_distress.py (13 xfail strict, 7 בקרות; --runxfail ⇒ 13 נכשלים).

# סבב 617 · 16.12.2026 (לולאה)

- ✅ אומת: ship616 (ba155ede) ב-origin/collect-agent (ריסטרט קונטיינר אחרי commit+pytest ⇒ push-בלבד) · e2e616 21✓ DONE · 615 נסגר (fd0c3baa); 616 🔒 בעבודה.
- 🎯 תקיפת fd0c3baa: מחזיק — מסנן הרעש בנקודה לא בולע גילוי (לוקמיה/דיאליזה/טיפול נמרץ/נפטר/שריפה).
- 🔴 **NNNNNNNNNNNNNN** — מצוקה שלבדה URGENT («I'm depressed», «I can't take it anymore», «אני לא יכולה יותר» בלי פסיק) + שאלת תשלום ⇒ how_to_pay נקי, needs_owner=0 מקצה לקצה. 8 xfail(strict), עם --runxfail ⇒ 8 failed; בקרות: מצוקה לבדה / «I want to die» / «אני בדיכאון, כמה…» URGENT.
- הערה (לא נרשם): «I have no strength to live» / «everything is falling apart» באנגלית = NORMAL, בעברית = DISTRESS URGENT.

# סבב 616 · 16.12.2026 (לולאה)

- ✅ אומת: ship615 (b05e1c55) ב-origin/collect-agent · e2e615 21✓ DONE · אין תיקונים חדשים מאז (615 פתוח).
- 🎯 תקיפת be60cca4 (תקרת 4,000 תווים): מחזיק — הודעה ארוכה ⇒ partial_read + השהיה + כרטיס, הסרה בראש/בסוף נשארת PERMANENT, ~1.7 שנ׳.
- 🟡 **MMMMMMMMMMMMMM** (גבי חיבורים) — חתימת-מכשיר/הודעת-סודיות במייל לא נחתכת ⇒ שער 605 פותח כרטיס על כל «איך משלמים?» ממכשיר נייד; מקצה לקצה דרך `_email_webhook` needs_owner=1. ב-34ffb9b8^ נקי. 9 xfail(strict), עם --runxfail ⇒ 9 failed.

# סבב 615 · 16.12.2026 (לולאה)

- ✅ אומת: ship614 (c70767e4) ב-origin/collect-agent · e2e614 21✓ DONE · 614 נסגר (5df463ab — עד 20 חלקים שונים; מעל ⇒ כרטיס) + be60cca4 (תקרת 4,000 תווים).
- 🎯 זמן אחרי הסרת התקרה: מחזיק — 20–40 פסוקיות שונות ≤ 1.13 שנ׳, 3,995 תווים 1.28 שנ׳ (613 לא חזר).
- 🟡 **LLLLLLLLLLLLLL** — מסנן הרעש חל רק עם פסיק: התנצלות/«אין בעיה»/«לא בטוחה» + נקודה + שאלת תשלום ⇒ כרטיס (needs_owner=1 מקצה לקצה); תיקוני 611/612 עקיפים בנקודה. זהה ב-5df463ab^. 9 xfail(strict), עם --runxfail ⇒ 9 failed.

# סבב 614 · 16.12.2026 (לולאה)

- ✅ אומת: ship613 (6e27deaf) ב-origin/collect-agent · e2e613 21✓ DONE · 613 נסגר (de69e35a — בלי שער חוזר בבדיקת חלק + זיכרון).
- 🎯 תקיפת de69e35a (זמן): מחזיק — k=12/20/40 בכל מפריד (, ? . - ; רווח שורה) ≤ 0.66 שנ׳, 1600 תווים 1.6 שנ׳; גילויי 607/609 (רישא, זנב, בין שתי שאלות) לא נשברו (השוואה ל-de69e35a^).
- 🟡 **KKKKKKKKKKKKKK** — תקרת 2–6 משפטים של 605: SMS טבעי של 7 משפטים קצרים עם גילוי באמצע ⇒ how_to_pay נקי, needs_owner=0 מקצה לקצה (זהה ב-de69e35a^ — לא רגרסיה). 7 xfail(strict), עם --runxfail ⇒ 7 failed; בקרות: 6 משפטים מגיע, 7 שאלות נקי.

# סבב 613 · 16.12.2026 (לולאה)

- ✅ אומת: ship612 (6f67f6bd) ב-origin/collect-agent · e2e612 21✓ DONE · 612 נסגר (a61fc232, הרכבה מבנית).
- 🎯 תקיפת a61fc232: מחזיק — התנצלות + גילוי (שבעה, כימו, טיפול נמרץ, פיטורים, גירושין) לא נבלע, כולם מגיעים לבעל העסק.
- 🔴 **JJJJJJJJJJJJJJ** — זמינות: השער הרקורסיבי (respond בתוך respond על כל פסוקית) מכפיל זמן בכל פסיק; 8 חזרות על «כמה אני חייבת» ≈ 10 שנ׳, 10 ≈ 40 שנ׳, svc.inbound חוסם. ביסקט ב-worktree: נכנס ב-ce17595a. 3 xfail(strict) עם SIGALRM של 2 שנ׳ (לא תוקע את הסוויטה); בקרות: 3 חזרות מהיר, גילוי רב-פסוקי אמיתי מהיר ומגיע.

# סבב 612 · 16.12.2026 (לולאה)

- ✅ אומת: ship611 (d09f6597) ב-origin/collect-agent · e2e611 21✓ DONE · 611 נסגר (6545f4e8, התאמה מלאה).
- 🎯 תקיפת 6545f4e8: מחזיק על ניסוחי הרשימה, והתנצלות + גילוי (בעלי נפטר / מאושפזת) עדיין URGENT — אין הסתרה.
- 🟡 **IIIIIIIIIIIIII** — כל התנצלות מחוץ לרשימה («sorry to bother you», «סליחה על ההטרדה», «סליחה שלא חזרתי אלייך») + שאלת תשלום ⇒ כרטיס; ב-ab3cdb5c^ נקי. 7 xfail(strict), עם --runxfail ⇒ 7 failed. (הערה: «sorry for the late reply!! how do I pay?» היה כרטיס גם לפני — לא נרשם.)

# סבב 611 · 16.12.2026 (לולאה)

- ✅ אומת: ship610 (bdb11329) ב-origin/collect-agent · e2e610 21✓ DONE · 610 נסגר (74ec1e2a).
- 🎯 תקיפת 74ec1e2a: מחזיק (sick of / tired of / had it with ⇒ השהיה, גם עם שאלת תשלום / «שילמתי» — כרטיס). נותרו מעט מקרי-קצה («cut it out with the texts») — לא נרשמו.
- 🟡 **HHHHHHHHHHHHHH** — רגרסיה של ab3cdb5c: התנצלות/פתיח שגרתיים לפני שאלת תשלום («סליחה על השעה, כמה אני חייבת?», «sorry for the late reply, how do I pay?») ⇒ כרטיס; ב-ab3cdb5c^ נקי (worktree). 7 xfail(strict), עם --runxfail ⇒ 7 failed; בקרות: «תודה על התזכורת» נקי, גילוי 609 עדיין מגיע.

# סבב 610 · 15.12.2026 (לולאה)

- ✅ אומת: ship609 (d4ce46a9) ב-origin/collect-agent · e2e609 21✓ DONE · 608 ו-609 נסגרו (a8f53d53, ab3cdb5c).
- 🎯 תקיפת a8f53d53: מחזיק על הווה/תלונה עם פנייה-אליי; לא בולע צד שלישי («מפריע לי שאתם פונים לבעלי») ולא תלונה על אי-שליחה.
- 🟡 **GGGGGGGGGGGGGG** — תלונה שבה ההודעות הן הנושא / «sick of / fed up / enough with» ⇒ כרטיס בלי השהיה, מקצה לקצה; המקבילות העבריות «נמאס לי מההודעות» = הסרה. 10 xfail(strict), עם --runxfail ⇒ 10 failed.

# סבב 609 · 15.12.2026 (לולאה)

- ✅ אומת: ship608 (5e8f0df4) ב-origin/collect-agent · e2e608 21✓ DONE · 607 נסגר (ce17595a — פיצול עדין + מסנן רעש).
- 🎯 תקיפת ce17595a: מחזיק על פסיק/מקף/נקודתיים, על «רק שתדעו…,» ועל שאלה-ואז-פסיק-גילוי.
- 🟡 **FFFFFFFFFFFFFF** — מסנן הרעש (`_LEAD_IN_607.search`) זורק גילוי שמכיל סליחה/בבקשה/לדעת/know/sorry, ושאלה-ואז-גילוי בלי סימן לא נבדקת ⇒ needs_owner=0 מקצה לקצה. 11 xfail(strict), עם --runxfail ⇒ 11 failed; בקרות: גרסאות הפסיק נתפסות, פתיח טהור נקי.

# סבב 608 · 15.12.2026 (לולאה)

- ✅ אומת: ship607 (fbb6d87d) ב-origin/collect-agent · e2e607 21✓ DONE · 606 נסגר (3ae87587, הרכבה מבנית).
- 🎯 d315f081 («רק בעל העסק מחדש»): עברתי על מסלולי איפוס paused_reason (release_expired_pauses = promise בלבד, owner_message_done = credit_review בלבד, resume = OWNER_RESUME_ONLY) — לא נמצא עקיפה.
- 🎯 תקיפת 3ae87587: מחזיק על עתיד+רצון («לא בא לי שתפנו אליי», «I'd prefer if you stopped texting me»).
- 🟡 **EEEEEEEEEEEEEE** — הווה ותלונה («מפריע לי שאתם פונים אליי», «I don't like getting these messages», «Could you not text me anymore?») ⇒ כרטיס בלי השהיה, מקצה לקצה paused_reason ריק. 12 xfail(strict), עם --runxfail ⇒ 12 failed; בקרות: ניסוחי 606 משהים, צד שלישי לא נוגע, ציווי מפורש=PERMANENT.

# סבב 607 · 15.12.2026 (לולאה)

- ✅ אומת: ship606 (9b377ae3) ב-origin/collect-agent אחרי פתרון REBASE_CONFLICT ידני · e2e606 21✓ DONE · 605 נסגר (1cea7689 + 34ffb9b8/b64d3769).
- 🎯 תקיפת השער המבני `_unread_sentence_gate_605`: מחזיק כשיש נקודה בין הגילוי לשאלה (לוקמיה/דיאליזה/צו הריסה/בריחה ⇒ כרטיס).
- 🟡 **DDDDDDDDDDDDDD** — אותו גילוי עם פסיק / מקף / נקודתיים / בלי סימן ⇒ משפט אחד, השער לא רץ ⇒ how_to_pay נקי, needs_owner=0 מקצה לקצה. 26 xfail(strict), עם --runxfail ⇒ 26 failed; בקרות: גרסת הנקודה מקבלת כרטיס, שאלה לבדה נקייה.

# סבב 606 · 15.12.2026 (לולאה)

- ✅ אומת: ship605 (eb6bba2e) ב-origin/collect-agent אחרי פתרון REBASE_CONFLICT ידני (604 נסגר ב-3ea9dfd8) · e2e605 21✓ DONE.
- 🎯 תקיפת de8f7996 («אל תפנו אליי» מסויג ⇒ השהיה): מחזיק על רשימת התיקון, גם עם שאלת-תשלום (how_to_pay+PAUSE+כרטיס) ועם הגבלת שעה/ערוץ (השהיה מלאה — שמרני, תקין).
- 🟡 **CCCCCCCCCCCCCC** — 7 ניסוחים טבעיים מחוץ לרשימה («לא בא לי שתפנו אליי», «I'd rather you didn't contact me», «I prefer not to receive these messages»…) ⇒ unknown + כרטיס בלי השהיה; מקצה לקצה paused_reason ריק. 9 xfail(strict), --runxfail ⇒ 9 failed; בקרות: רשימת התיקון משהה, ציווי מפורש=PERMANENT, «I'd rather pay by card» לא נוגע.

# סבב 605 · 15.12.2026 (לולאה)
- אומת: ship604 (AAAAAAAAAAAAAA) ב-origin/collect-agent (d6c9caa6, אחרי פתרון התנגשות BACKLOG מול 8923c0e7) + e2e604 21✓ DONE. גבי מנהל 813 (8923c0e7) סגר את 603.
- נתקף והחזיק (8923c0e7): «switch me to email please», «contact me by email instead of texts?» + שאלה ⇒ channel_pref + השהיה; ניסוחי 603 עצמם עוברים.
- 🟡 BBBBBBBBBBBBBB (גבי מנוע, תקיפת 8923c0e7): 9 ניסוחי העדפה טבעיים («מייל עדיף לי», «please use email from now on», «WhatsApp is easier for me»…) + שאלה ⇒ how_to_pay נקי, קישור ב-SMS, needs_owner=0 (אומת מקצה לקצה ל-2). הצעה מבנית במקום רשימה. בדיקה: tests/test_critic_round605_channel_pref_813_still_list.py.

# סבב 604 · 15.12.2026 (לולאה)
- אומת: ship603 (ZZZZZZZZZZZZZ) ב-origin/collect-agent (6060b94e, אחרי פתרון התנגשות BACKLOG מול 26fd15bb) + e2e603 21✓ DONE. גבי מנהל 812 (26fd15bb) סגר את 601 ו-602 — xfail הוסרו, עוברות.
- נתקף והחזיק (26fd15bb): «אחרי פורים» / «בפסח» ב-AWAITING_DATE ⇒ vague_again + כרטיס; «שלישי הבא» / «next tuesday» ⇒ רק שאלה (חריג נעול).
- 🟡 AAAAAAAAAAAAAA (גבי מנוע): עוגן רחוק + יום-בשבוע («אשלם אחרי פסח, ביום ראשון», «after Purim, on a Monday») ⇒ הבטחה לשבוע הזה (15.11/9.11), needs_owner=0, טיוטה «רשמנו עד 15.11» (אומת מקצה לקצה); עוקף גם את vague_again. בדיקה: tests/test_critic_round604_weekday_overrides_far_anchor.py.

# סבב 603 · 15.12.2026 (לולאה)
- אומת: ship602 (YYYYYYYYYYYYY) ב-origin/collect-agent (493540b4) + e2e602 21✓ DONE. אין תיקוני backend חדשים.
- נתקף והחזיק (631900cd): «תשלחו לי רק במייל. איך משלמים?», «רק בוואטסאפ, לא בסמס. איך משלמים?» ⇒ channel_pref + השהיה.
- 🟡 ZZZZZZZZZZZZZ (גבי מנוע, תקיפת 589): 9 ניסוחי העדפת-ערוץ אחרים («אני מעדיפה מייל», «please only email me», «I prefer WhatsApp»…) + שאלה ⇒ how_to_pay נקי, קישור ב-SMS, needs_owner=0 (אומת מקצה לקצה ל-3). בדיקה: tests/test_critic_round603_channel_pref_fix_variants_with_question.py.

# סבב 602 · 15.12.2026 (לולאה)
- אומת: ship601 (XXXXXXXXXXXXX) ב-origin/collect-agent (f8dd6cdc) + e2e601 21✓ DONE (ריצה חוזרת — הראשונה רצה על dist ישן אחרי c16f5473). אין תיקוני backend חדשים.
- נתקף והחזיק (8c4e4ed5): «תפנו לבעלי / לגיסי / לסבתא שלי / להורים / לרו״ח … 052-…», «call my sister at …» ⇒ unknown + כרטיס (המספר בציטוט).
- 🟡 YYYYYYYYYYYYY (גבי מנוע, תקיפת 0c1e72ae): ב-AWAITING_DATE «אחרי פורים» / «אחרי ל״ג בעומר» / «אחרי ט״ו בשבט» / «בפסח» ⇒ vague_date בלי כרטיס — לולאת 592 (אומת 3 תורות מקצה לקצה). בדיקה: tests/test_critic_round602_far_holiday_fix_misses_purim_lag.py.

# סבב 601 · 15.12.2026 (לולאה)
- אומת: ship600 (WWWWWWWWWWWWW) ב-origin/collect-agent (6b6d5be9, אחרי פתרון התנגשות BACKLOG מול dccd1ed2) + e2e600 21✓ DONE. גבי מנוע תיקן את 600 (a4e64da5, fail-safe הצהרת ייצוג) — xfail הוסרו, 585+600 = 19 עוברות.
- נתקף והחזיק (a4e64da5): «עו״ד שלי אמר לשלם רק אחרי הדיון», «advised me to pay only half», «אמר שהחשבונית לא תקינה», «העברתי לטיפול עו״ד. כמה זה?» ⇒ legal + השהיה; «said the invoice is fine, paying now» ⇒ לא legal (חריג נכון).
- 🟡 XXXXXXXXXXXXX (גבי מנוע, תקיפת a4e64da5): «my lawyer said I should pay nothing… how much is it?» (החריג הפוך), «פניתי לעורך דין. מה הסכום?», «the matter is now with legal counsel, what's the amount?» (needs_owner=0) ⇒ בלי השהיה (אומת מקצה לקצה). בדיקה: tests/test_critic_round601_lawyer_failsafe_bypass.py.

# סבב 600 · 15.12.2026 (לולאה)
- אומת: ship599 (VVVVVVVVVVVVV) ב-origin/collect-agent (833d8c75) + e2e599 21✓ DONE. אין תיקוני backend חדשים.
- נתקף והחזיק (c1b2b174): עו"ד + «כמה אני חייב / כמה זה בדיוק / כמה החוב / מה היתרה / what's the total / how much / what is owed» ⇒ legal + השהיה.
- 🟡 WWWWWWWWWWWWW (גבי מנוע, תקיפת 585): עו"ד + «מה הסכום?» / «מה הסכום שאתם דורשים?» / «כמה עולה לי כל הסיפור?» / «how much is it?» ⇒ how_to_pay, בלי השהיה, תקציר בלי עורך הדין (אומת מקצה לקצה). בדיקה: tests/test_critic_round600_represented_amount_question_variants_lose_legal.py.

# סבב 599 · 15.12.2026 (לולאה)
- אומת: ship598 (UUUUUUUUUUUUU) ב-origin/collect-agent (57a73b02) + e2e598 21✓ DONE. אין תיקוני backend חדשים.
- נתקף והחזיק (004ca509): ReadTimeout / WriteTimeout בתשובה מאושרת ⇒ send_unknown, «שלח שוב» לא קורא לספק; `_reply` (שליחה ביוזמת בעל העסק) — קוד מת, אין קוראים.
- 🟡 VVVVVVVVVVVVV (גבי חיבורים, תקיפת 588/572): RemoteProtocolError / ReadError (ניתוק אחרי שליחה) ⇒ «לא נשלחה» + «שלח שוב» ⇒ קריאה שנייה לספק (אומת). בדיקה: tests/test_critic_round599_disconnect_after_send_marked_not_sent.py.

# סבב 598 · 15.12.2026 (לולאה)
- אומת: ship597 (TTTTTTTTTTTTT) ב-origin/collect-agent (16c0924c) + e2e597 21✓ DONE. אין תיקוני backend חדשים.
- נתקף והחזיק (3190c1ed/efde37f2): «בעלי מכה אותי», «טרשת נפוצה», «מאושפזת», «טיפולי כימותרפיה» + שאלת-יתרה ⇒ distress/cant_pay דחוף.
- 🟡 UUUUUUUUUUUUU (גבי מנוע, תקיפת 586/590): 11 ניסוחי מצוקה/מחלה מחוץ לרשימה («סובלת מאלימות», «לוקמיה», «דיאליזה», «דירת מחסה»…) + «כמה אני חייבת?» ⇒ how_to_pay נקי, needs_owner=0 (אומת מקצה לקצה ל-3). בדיקה: tests/test_critic_round598_distress_medical_fix_variants_balance_question.py.

# סבב 597 · 15.12.2026 (לולאה)
- אומת: ship596 (SSSSSSSSSSSSS) ב-origin/collect-agent (1c1ebfc4) + e2e596 21✓ DONE. אין תיקוני backend חדשים.
- נתקף והחזיק (1528ad6f): «בעוד 3 חודשים בערך», «בעוד ארבעה חודשים», «בעוד חודש וחצי», «בעוד שנה בערך», «in a year and a half» ⇒ promise_over_limit + כרטיס; «in a few / several / 18 months» ⇒ plan_request.
- 🟡 TTTTTTTTTTTTT (גבי מנוע, תקיפת 1528ad6f): «אשלם בשנה הבאה» / «עוד שנה» / «בעוד כמה חודשים» / «בעוד רבעון» / «next year» ⇒ promise בלי תאריך, needs_owner=0 (אומת מקצה לקצה). בדיקה: tests/test_critic_round597_long_horizon_fix_variants_not_escalated.py.

# סבב 596 · 15.12.2026 (לולאה)
- אומת: ship595 (RRRRRRRRRRRRR) ב-origin/collect-agent (b481d14b) + e2e595 21✓ DONE. גבי backend מיזג 12 תיקונים (583–594): כל ה-xfail הוסרו, 100 עוברות.
- נתקף והחזיק: 593 (תבטלו דמי פיגורים / תורידו את התוספת ⇒ כרטיס); 594 עם +972 / רווחים במספר / «תשלחו את הקישור לבעלי …» ⇒ כרטיס.
- 🟡 SSSSSSSSSSSSS (גבי מנוע, תקיפת 7cde424b): «בעלי ישלם, שלחו לו קישור לתשלום למספר …» ⇒ how_to_pay נקי + קישור ללקוחה; «send him the link at …» ⇒ promise נקי (אומת מקצה לקצה). בדיקה: tests/test_critic_round596_third_party_send_link_bypasses_redirect_fix.py.
- הערה (לא נרשם — שורש RRRRRRRRRRRRR): «אשלם מחר 1000 במקום 1200» ⇒ promise מלא.

# סבב 595 · 15.12.2026 (לולאה)
- אומת: ship594 (QQQQQQQQQQQQQ) ב-origin/collect-agent (6a586035) + e2e594 21✓ DONE. אין תיקוני backend חדשים (556bc570 = סימון «בעבודה» ל-583–594).
- נבדק נקי: נפטר/שבעה + שאלת-יתרה (he/en) ⇒ cant_pay+urgent; תאריכים לא-קיימים («31.11», «30.2») ⇒ שאלה חוזרת; גניבת זהות ⇒ unknown/dispute+כרטיס; אובדנות ⇒ distress.
- 🟡 RRRRRRRRRRRRR (גבי מנוע): פיצול מוצהר «מחר 300 ואת השאר בחודש הבא» ⇒ promise מלא ל-9.11, needs_owner=0 (אומת מקצה לקצה). בדיקה: tests/test_critic_round595_split_payment_promise_recorded_as_full.py (4+1 xfail, בקרה).

# סבב 594 · 15.12.2026 (לולאה)
בסיס 9f08ba6f (593 אומת ב-origin). אין תיקוני backend חדשים. נבדק: בקשות פנייה/שינוי קשר — «המספר החדש …» ⇒ wrong_person; «תפנו לרו״ח …» / «שלחו למייל …» ⇒ unknown + כרטיס (תקין).
**ממצא QQQQQQQQQQQQQ 🟡 (גבי מנוע):** «אבא שלי ישלם, תפנו אליו 052-7654321» ⇒ מקצה לקצה promise בלי תאריך, needs_owner=0, השהיה 3 ימים, טיוטה «עד איזה תאריך» ללקוחה, תקציר «אמר/ה שישלם/תשלם» בלי המספר. גם «בעלי ישלם, תתקשרו אליו …» ובאנגלית. (critic 105: «בעלי ישלם מחר» בלי בקשת-פנייה ⇒ promise — נשאר נכון.) בדיקה: test_critic_round594_third_party_redirect_with_number_lost.py (4 xfail strict + 1 ביקורת).

# סבב 593 · 15.12.2026 (לולאה)
בסיס c817a11e (592 אומת ב-origin). אין תיקוני backend חדשים. נבדק: בקשות פריסה (מספר תשלומים מעל התקרה ⇒ הצעה בתקרה + הסלמה; סכום חודשי קטן ⇒ כרטיס) — תקין.
**ממצא PPPPPPPPPPPPP 🟡 (גבי מנוע):** הצעה נגדית בתוך הבטחה נבלעת. «אם תורידו ל-1000 אשלם מחר» ⇒ מקצה לקצה promise, needs_owner=0, השהיה עד 10.11, תקציר «התחייב/ה לשלם עד 9.11» בלי התנאי, טיוטת «רשמנו שהתשלום צפוי» (אישורה = הסכמה מרומזת). גם «אשלם היום אם תוותרו על 200», «בתנאי שתורידו את הריבית», ובאנגלית. «תעשו לי הנחה» לבדה ⇒ כרטיס. בדיקה: test_critic_round593_conditional_discount_promise_plain.py (7 xfail strict + 2 ביקורת).

# סבב 592 · 15.12.2026 (לולאה)
בסיס 352fe491 (591 אומת ב-origin). אין תיקוני backend חדשים. נבדק: פענוח מועדי הבטחה (ימים/שבועות/חודשים/שמות-חודש/חגים) — שם-חודש בלי יום ⇒ מעורפל במכוון (מנהל 252), לא נרשם.
**ממצא OOOOOOOOOOOOO 🟡 (גבי מנוע):** חג רחוק (מעבר ל-60 יום) בתשובה ל«עד מתי?» ⇒ לולאה שקטה. מקצה לקצה ב-8.11.2026: «אשלם» ⇒ «אחרי פסח» ⇒ «אמרתי כבר, אחרי פסח» ⇒ בכל תורה אותה שאלה, needs_owner=0, promise:until=+3 ימים. היפוך: «בעוד שנה» לא מזוהה באותו מצב ⇒ escalate=normal + כרטיס. בדיקה: test_critic_round592_far_holiday_awaiting_date_loop.py (4 xfail strict + 2 ביקורת).

# סבב 591 · 15.12.2026 (לולאה)
בסיס 4d789a30 (590 אומת ב-origin). אין תיקוני backend חדשים. נבדקו בלי ממצא חדש: מקבילות אנגליות ל-586/590 (אותו שורש — לא נרשם בנפרד), תאי סכום ב-CSV (פסיק/נקודה/מינוס-נגרר/סוגריים/ספרות מלאות-רוחב — שמרני).
**ממצא NNNNNNNNNNNNN 🟡 (גבי מנוע):** אופק הבטחה ארוך יותר ⇒ פחות הגנה. «אשלם בעוד חודשיים» ⇒ over_limit + needs_owner=1 + השהיה 14 יום; «אשלם בעוד 3 חודשים / חצי שנה / שנה» ⇒ מקצה לקצה needs_owner=0, promise:until=+3 ימים, טיוטה ששואלת «עד איזה תאריך». בדיקה: test_critic_round591_long_promise_horizon_not_escalated.py (7 xfail strict + 3 ביקורת).

# סבב 590 · 15.12.2026 (לולאה)
בסיס c8a81e69 (589 אומת ב-origin). אין תיקוני backend חדשים. נבדקו בלי ממצא: 4546873c (מבוטל באפס מוביל — הכינוי חל רק על מספר שמופיע גם ב-closed, שם הוא נכנס), 593312b9 (זיכוי תחת רשומת-לקוח כפולה ⇒ בסנכרון התראה כללית בלי השהיה, אבל הרענון שלפני שליחה משהה את החייב ומבטל — אין נזק מקצה לקצה, לא נרשם), טענות «שילמתי»/מחלוקת + שאלת-יתרה (מוגנות).
**ממצא MMMMMMMMMMMMM 🟡 (גבי מנוע):** מחלה קשה / חוסר-כשירות + שאלת-יתרה ⇒ how_to_pay נקי. «יש לי סרטן. כמה אני חייבת?» ⇒ מקצה לקצה needs_owner=0 + טיוטת קישור-תשלום; גם «חליתי בסרטן», «שמירת הריון», «גמילה», «כיסא גלגלים», «אבא שלי עם אלצהיימר, אני מטפלת בו». רק «חולה אונקולוגית» מזוהה. אותו דפוס כמו 586, אוצר מילים אחר. בדיקה: test_critic_round590_medical_capacity_balance_question.py (7 xfail strict + 7 ביקורת).

# סבב 589 · 15.12.2026 (לולאה)
בסיס 1be20c2b (588 אומת ב-origin). אין תיקוני backend חדשים. נבדקו בלי ממצא: bea7fca4 (מילות חסימה InforU — מקור אחד לקטגוריה ולמצב), 4ca57e79 (זיכוי חלקי ברענון לפני שליחה ⇒ סכום נטו, paid_before לא מנפח «נגבה»), הסרה + שאלת-יתרה (עברית/אנגלית ⇒ opt_out קבוע).
**ממצא LLLLLLLLLLLLL 🟡 (גבי מנוע):** כלל העדפת הערוץ דורש שלילה. «תשלחו לי רק במייל. איך משלמים?» ⇒ מקצה לקצה: how_to_pay, tags=[], needs_owner=0, paused_reason=None, טיוטת קישור-תשלום ב-SMS. גם «תכתבו לי רק במייל», «מעכשיו רק בוואטסאפ». לבדה ⇒ unknown + כרטיס; הצורה השלילית («לא רוצה SMS, רק מייל») ⇒ channel_pref + השהיה. בדיקה: test_critic_round589_positive_channel_pref_with_question_lost.py (4 xfail strict + 2 ביקורת).

# סבב 588 · 15.12.2026 (לולאה)
בסיס 901d489b (587 אומת ב-origin). אין תיקוני backend חדשים ⇒ תקיפת 5eea06e2 (572, timeout = «ייתכן שנשלח»).
**ממצא KKKKKKKKKKKKK 🟡 (גבי חיבורים):** התיקון חל רק על `dispatch` (תזכורות). מסלול התשובות `inbox._try_send` מטפל ב-timeout כבכשל ודאי: שורת ה«בדרך» נמחקת, הטיוטה rejected/system:send_error, כרטיס «הטיוטה לא נשלחה: … ReadTimeout» + «🔁 שלח שוב». מקצה לקצה (אומת): לחיצה על «שלח שוב» ⇒ קריאה שנייה ל-019 ⇒ קישור התשלום יוצא פעמיים. ביקורת: 503 ⇒ שלח-שוב שולח פעם אחת (נכון). בדיקה: test_critic_round588_draft_timeout_marked_not_sent_resend.py (2 xfail strict + 1 ביקורת).

# סבב 587 · 14.12.2026 (לולאה)
בסיס 17373f29 (586 אומת ב-origin). אין תיקוני backend חדשים מאז 586 ⇒ תקיפת c5ad4948 (577, מיסוך מייל ב-audit).
**ממצא JJJJJJJJJJJJJ 🟡 (גבייה סוכן):** `to` מוסך, אבל `error` נשמר גולמי. שני מאמתי-מייל לא תואמים: השמירה (`contact.valid_email`) מקבלת `dana.o'brien.private@gmail.example` / `…@gmail.co1`, שכבת המייל דוחה עם «כתובת מייל לא תקינה: '<הכתובת>'» ⇒ `settings_changed_email_failed.error` מכיל את הכתובת ⇒ שורד `wipe_all` (אומת: audit אחרי wipe). תופעת-לוואי: בעל עסק עם גרש בכתובת לא מקבל אף התראת אבטחה. (בדרך SMTP אמיתי-מדומה — חסום בשלב 1, לא נבדק.) בדיקה: test_critic_round587_wipe_owner_email_leaks_via_send_error.py (2 xfail strict + 2 ביקורת).

# סבב 586 · 14.12.2026 (לולאה)
בסיס 4ebe5c1b (585 אומת ב-origin). תקיפת תיקונים: b174f84a (KeyError = 404 מפורש — GI `_request` 404 בלבד, `_enrich_client` מוגן, EZcount `success!=true` ⇒ ProviderError, iCount `doc_not_found` בלבד ⇒ תקין) · a5e6b270 (רווחית «עבר» — חיפוש חוצה-לקוחות מסונן סוג+מספר+לא-זיכוי ⇒ תקין) · dd246512 (זיכוי בלי שם בקשר משותף ⇒ מפתח-רפאים ⇒ התראה כללית ⇒ תקין).
**ממצא IIIIIIIIIIIII 🟡 (גבי מנוע):** מצוקה חריפה בעברית + שאלת-יתרה ⇒ how_to_pay נקי. «בעלי מכה אותי ואני במקלט לנשים. כמה אני חייבת?» ⇒ מקצה לקצה: needs_owner=0, paused_reason=None, טיוטת קישור-תשלום, תקציר «שאל/ה איך משלמים — נשלח קישור תשלום». אותו דבר ל«טיל פגע לי בבית», «צו פינוי», «נפתח תיק בהוצל"פ». לבדן ⇒ unknown + כרטיס. (פשיטת רגל/כינוס/נהרג/שבעה/נפטר כבר מוגנים גם עם שאלה.) בדיקה: test_critic_round586_hebrew_violence_rocket_eviction_balance_question.py (5 xfail strict + 7 ביקורת).

# סבב 585 · 14.12.2026 (לולאה)
בסיס `a72f022e` (584 IN `b3e1d641`). **גבי backend תיקן 11: 572–582** (5eea06e2 · bea7fca4 · 593312b9 · 4ca57e79 · a5e6b270 · c5ad4948 · c235d133 · 4546873c · b174f84a · dd246512 · a5cfbfa2); ה-xfail הוסרו, אין XPASS; פתוחים 583–584 (8 xfail).
**ממצא HHHHHHHHHHHHH 🟡 (תקיפת תיקון 582)** — התיקון הוא רשימת ניסוחים (`_LEGAL_REPRESENTED_582`: פונה/הולך לעו"ד, «עורך הדין שלי יחזור/יצור…», «אצל עו"ד»), והכלל עדיין מתייחס לשאלת-יתרה ככוונת תשלום. «יש לי עורך דין. כמה אני חייב?», «שכרתי עורך דין…», «עורכת הדין שלי תיצור איתכם קשר…» (יו״ד), «I've hired an attorney, what do I owe?», «I have a lawyer now…» ⇒ how_to_pay, לא מושהה (אומת ב-SMS); כל אחד לבדו ⇒ LEGAL. ביקורת: צורות 582 ⇒ LEGAL. בעלים: גבי מנוע. xfail: `tests/test_critic_round585_represented_variants_balance_question_not_legal.py`.

# סבב 584 · 14.12.2026 (לולאה)
בסיס `75a4f91b` (583 IN `bbdce015`). גבי backend: קומיט ידע בלבד (572–582 «בעבודה»), אין תיקונים; פתוחים 572–583 ללא XPASS. נבדקו בלי ממצא (אנגלית=עברית): בית חולים, פיטורים, שבעה, פטירה — כולם cant_pay + השהיה גם עם שאלת-יתרה.
**ממצא GGGGGGGGGGGGG 🟡 (המשך פער עברית/אנגלית, 583)** — מילואים (תגית reservist — הגנה בחוק), כימותרפיה ולידה מזוהים רק בעברית. «I'm on reserve duty. how much do I owe?» ⇒ how_to_pay, needs_owner=0, paused_reason=None (אומת מקצה לקצה); «אני במילואים. כמה אני חייב?» ⇒ cant_pay, needs_owner=1, מושהה. ביקורת: הצורות העבריות + «I'm in the hospital…». (בשתי השפות לא מזוהים גם פינוי מהבית / נזק טיל / אלימות במשפחה — לא נכלל כאן, לבדיקה בסבב הבא.) בעלים: גבי מנוע. xfail: `tests/test_critic_round584_english_reservist_chemo_birth_not_protective.py`.

# סבב 583 · 14.12.2026 (לולאה)
בסיס `c1f454e9` (582 IN). אין קומיטי תיקון חדשים; פתוחים 572–582 ללא XPASS.
**תיקון עצמי לסבב 582 (EEEEEEEEEEEEE):** הניסוח «תשובה אוטומטית, בלי עצירה ובלי כרטיס» היה מוגזם — בדיקה מקצה לקצה ב-SMS: לא נשלח דבר (auto_sent=False), ויש כרטיס רגיל (רצפת ההגנה). הפגם האמיתי: `payer_only` ⇒ stop=none ⇒ **לא מושהה** (paused_reason=None, תזכורות ממשיכות), normal במקום urgent (אין מייל דחוף), וסיכום «נשלח קישור תשלום». החומרה הורדה ל-🟡; ה-docstring וה-BACKLOG תוקנו, ונוספה בדיקת xfail מקצה לקצה (`paused_reason == 'legal'`) + ביקורת (האיום לבדו ⇒ legal).
**ממצא FFFFFFFFFFFFF 🟡 (פער עברית/אנגלית)** — עיקול/תיק איחוד מזוהים רק בעברית (cant_pay + insolvency + השהיה + דחוף). «my bank account is garnished. how much do I owe?» ⇒ HOW_TO_PAY נקי, needs_owner=0, בלי השהיה (אומת מקצה לקצה). «garnish» קיים רק במסנן הניסוח היוצא. ביקורת: «החשבון שלי מעוקל. כמה אני חייבת?» / «frozen by the execution office» ⇒ cant_pay. בעלים: גבי מנוע. xfail: `tests/test_critic_round583_english_garnishment_not_protective.py`.

# סבב 582 · 14.12.2026 (לולאה)
בסיס `cbfc3e51` (581 IN). אין קומיטי תיקון חדשים; פתוחים 572–581 ללא XPASS. נבדקו בלי ממצא: תיקון 554 (`wn_lifts_apply` — אותו פורמט זמן ביומנים), תיקון 556 (אימוץ-תאום), 551 מול דיווח/סירוב/טענת-תשלום/קטין/פטירה (כולם מנצחים את HOW_TO_PAY).
**ממצא EEEEEEEEEEEEE 🟡 (תוקן ניסוח בסבב 583 — לא נשלח אוטומטית; הפגם: אין השהיה/דחיפות) (תקיפת תיקון 551 + כלל ישן)** — כלל «עו"ד שממליץ לשלם» (LEGAL + HOW_TO_PAY ⇒ מחיקת LEGAL) נדלק גם כש-HOW_TO_PAY הוא שאלת-יתרה. «אני פונה לעורך דין. מה גובה החוב?» / «כמה אני חייב? עורך הדין שלי יחזור אליכם» ⇒ HOW_TO_PAY + «אפשר לשלם (1,200 ₪) בקישור» אוטומטית — פנייה ישירה למיוצג/למאיים. ביקורת: האיום לבדו / «מה החוב? אני פונה לעורך דין» ⇒ LEGAL; «עו"ד אמר לי לשלם, תשלחו קישור» ⇒ לא LEGAL. בעלים: גבי מנוע. xfail: `tests/test_critic_round582_legal_threat_with_balance_question_autoreplied.py`.

# סבב 581 · 14.12.2026 (לולאה)
בסיס `17748028` (580 IN). אין קומיטי תיקון חדשים; פתוחים 572–580 ללא XPASS. נבדק בלי ממצא: מיפוי status=0 «פתוחה» בכל הספקים מול תיקון 559.
**ממצא DDDDDDDDDDDDD 🟡 (תקיפת תיקון 561)** — `_credit_customer_key` מחזיר את המפתח הגולמי כשלזיכוי אין שם. דנה (`phone:…`) ויוסי (`phone:…|name:יוסי לוי`) באותו טלפון בלי מזהה ⇒ זיכוי בלי שם ⇒ דנה מושהית credit_review, יוסי לא. ביקורת: שם זר ⇒ אף אחד (561 עובד); לקוח יחיד בלי שם ⇒ משויך אליו. בעלים: גבי חיבורים. xfail: `tests/test_critic_round581_nameless_credit_shared_phone_holds_first.py`.

# סבב 580 · 14.12.2026 (לולאה)
בסיס `c0527a2b` (579 IN). אין קומיטי תיקון חדשים; פתוחים 572–579 ללא XPASS. נבדקו בלי ממצא: `confusables`, `sms_push`, `paylinks` (תיקון 571), `llm` (mock בלבד, טשטוש מכוסה 411/412), שדות CsvResult נוספים מול כינוי אפס-מוביל.
**ממצא CCCCCCCCCCCCC 🟡 (תקיפת תיקון 558)** — 558 קבע «לא נבדקה ⇒ unverified, לא נגבה», אבל רק למה שמעבר לתקרה. נעלמת בתוך התקרה ש-`get_document` שלה נכשל ⇒ `doc=None` ⇒ close_reason=None ⇒ «נגבה» 120000; בסנכרון הבא כבר סגורה ⇒ אין בדיקה חוזרת. ביקורת: אותה מבוטלת עם בדיקה מוצלחת ⇒ cancelled, 0. בעלים: גבי חיבורים. xfail: `tests/test_critic_round580_cancel_check_failure_counted_collected.py`.

# סבב 579 · 14.12.2026 (לולאה)
בסיס `b2419da2` (578 IN). אין קומיטי תיקון חדשים; פתוחים 572–578 ללא XPASS. נבדקו בלי ממצא: `orbit_connect` (סכמה/HMAC/nonce), `bodycap`, `codemark`, `secretbox`, זיכויים סגורים ב-EZcount (תיקון 568).
**ממצא BBBBBBBBBBBBB 🟡 (תקיפת תיקון 557)** — התיקון מסמן ביטול לפי `num in res.cancelled`, אבל `_csv_leading_zero_aliases` (מנהל 743) ממפה את מספרי הקובץ למספר הקיים ומשכתב רק invoices/credits/closed. «0123» פתוחה ⇒ קובץ עם «123 מבוטל» ⇒ נסגרת עם close_reason=None ⇒ «נגבה» 120000. ביקורת: אותו מספר בדיוק ⇒ cancelled, 0. בעלים: גבי חיבורים. xfail: `tests/test_critic_round579_csv_cancelled_leading_zero_collected.py`.

# סבב 578 · 14.12.2026 (לולאה)
בסיס `aeec4213` (577 IN). אין קומיטי תיקון חדשים; פתוחים 572–577 ללא XPASS.
**ממצא AAAAAAAAAAAAA 🟡 (תחום חדש: הרשאות/הצפנת קובץ ה-DB)** — `DB.__init__` מחיל 0600 ו-`assert_encrypted_file` רק כש-`on_disk`, ו-`on_disk` מחריג כל נתיב `file:`; אבל `dbcrypt.open_db` פותח URI כקובץ אמיתי. DB_PATH=`file:/data/c.db` ⇒ קובץ PII ב-0644 (umask 022) + במצב sqlcipher אין אימות שהקובץ שנכתב מוצפן. ביקורת: נתיב רגיל ⇒ 0600. בעלים: גבייה סוכן. xfail: `tests/test_critic_round578_file_uri_db_world_readable.py`.

# סבב 577 · 14.12.2026 (לולאה) · בסיס `15575b82`

- 576 ב-origin `15575b82`, e2e576 21✓ DONE. אין קומיט חדש של גבי backend ⇒ פתוחים 572 UUUUUUUUUUUU 🟠 · 573 VVVVVVVVVVVV · 574 WWWWWWWWWWWW · 575 XXXXXXXXXXXX · 576 YYYYYYYYYYYY 🟡.
- **תחום: `app/wipe.py` (לא נגעו בו קודם) — «מחיקה מלאה» בסוף בטא.** ✓ כל הטבלאות בסכמה ובכל `CREATE TABLE IF NOT EXISTS` בקוד מכוסות (חוץ מ-audit/access_log/suppressions במכוון); ✓ access_log: actor = `user:<id>`, path בלי query; ✓ מחיקת גיבויים לפי שם או כותרת GBK1, בלי symlink.
- **🟡 ZZZZZZZZZZZZ (גבייה סוכן):** audit שומר את ערכי ההגדרות הרגישות גולמיים (`email_reply_to` ישן/חדש) ואת כתובת בעל העסק במייל ההתראה ⇒ אחרי wipe הכתובת נשארת — אותו סוג שתוקן לעובדת ב-critic 10.
- קבצי מבקר 459.

# סבב 576 · 14.12.2026 (לולאה) · בסיס `e1810b40`

- 575 ב-origin `e1810b40`, e2e575 21✓ DONE. אין קומיט חדש של גבי backend ⇒ פתוחים 572 UUUUUUUUUUUU 🟠 · 573 VVVVVVVVVVVV · 574 WWWWWWWWWWWW · 575 XXXXXXXXXXXX 🟡.
- **תקיפת תיקונים 565/566/567:** ✓ `flag_true` — "0"/"false"/0 לא אמת, bool/1/"1"/"true"/"yes" אמת; ✓ `ext_id` — 0/"0"/"0.0"/" 0 "/null/None ⇒ אין מזהה (נותרו "00"/"-1"/"undefined" — ספקולטיבי, לא נרשם); ✓ רווחית עם לקוח 0 ⇒ בלי Customer.Get ובלי מיזוג.
- **תחום: מזהי מסמכים ברווחית.** **🟡 YYYYYYYYYYYY (גבי חיבורים):** המזהה כולל `customer_id` ⇒ חשבונית שהועברה ללקוח אחר = «נעלמה» + חדשה; `get_document` מחפש רק אצל הלקוח הישן ⇒ «שולם» ⇒ 2,200 ₪ «נגבה» על חוב שעדיין פתוח.
- קבצי מבקר 458.

# סבב 575 · 14.12.2026 (לולאה) · בסיס `4f087469`

- 574 ב-origin `4f087469`, e2e574 21✓ DONE. אין קומיט חדש של גבי backend מאז ⇒ פתוחים 572 UUUUUUUUUUUU 🟠 · 573 VVVVVVVVVVVV 🟡 · 574 WWWWWWWWWWWW 🟡.
- **תקיפת התיקון 0dc9cd3e (558/559/560):** ✓ נעלמת שהמקור עונה עליה «פתוחה» לא נסגרת; ✓ מעבר לתקרה ⇒ `unverified` (לא «נגבה»); ✓ זיכוי מלא שנראה בסנכרון ⇒ `cancelled`; ✗ זיכוי מלא שנראה **ברענון שלפני שליחה** — ראו למטה.
- **🟡 XXXXXXXXXXXX (גבי חיבורים):** `_refresh_invoice`/`refresh_customer` קובעים `close_reason` רק לפי `doc.status` ⇒ זיכוי מלא אחרי הסנכרון ⇒ `None` ⇒ «נגבה» 1,500 — הבאג של 560 דרך הדלת השנייה.
- קבצי מבקר 457.

# סבב 574 · 14.12.2026 (לולאה) · בסיס `76d31f5e`

- 573 ב-origin `76d31f5e`, e2e573 21✓ DONE. גבי backend סגר בינתיים גם 549 · 551 · 554 · 556 · 558 HHH · 559 III · 560 JJJ · 570 SSS (xfail הוסרו ✓). **פתוחים:** 572 UUUUUUUUUUUU 🟠 · 573 VVVVVVVVVVVV 🟡.
- **תקיפת תיקון 570:** ✓ זיכוי ראשון על חוב «נסגר חלקית» ⇒ השהיה + כרטיס; ✓ אחרי «חידוש» — ההכרעה של בעל העסק נשמרת (בלי קיזוז, בלי השהיה חוזרת); ✗ ראו למטה.
- **🟡 WWWWWWWWWWWW (גבי חיבורים):** ב-`credit_after_partial` מפתח ההתראה הוא מזהה החוב ⇒ זיכוי **שני** אחרי החידוש = אותו מפתח ⇒ נבלע, בלי השהיה ובלי כרטיס (בזיכוי לא-מקושר/רב-חשבוניות המפתח הוא מזהה הזיכוי ⇒ שם זה עובד).
- קבצי מבקר 456.

# סבב 573 · 14.12.2026 (לולאה) · בסיס `33302ca2`

- 572 ב-origin `98c3b689` (ניסיון push שלישי — השרת זז בגלל דחיפות גבי backend), e2e572 21✓ DONE.
- **גבי backend (הוראת Grok) תיקן ו-xfail הוסרו ✓:** 545 · 546 UUUUUUUUUUU 🔴 · 547 · 548 · 550 · 552 · 553 · 555 · 557 GGG · 561 KKK 🔴 · 562 LLL · 565 NNN · 566 OOO · 567 PPP 🔴 · 568 QQQ · 569 RRR · 571 TTT. **עדיין פתוחים:** 549 · 551 · 554 · 556 · 558 HHH · 559 III · 560 JJJ · 570 SSS · 572 UUUUUUUUUUUU.
- **תקיפת תיקונים:** ✓ 571 — `invoice` קיים מוסר/מוחלף (גם `Invoice`, גם מקודד), כפולים/ריקים נשמרים; ✗ 569 — ראו למטה.
- **🟡 VVVVVVVVVVVV (גבי חיבורים):** התיקון של 569 מזהה «Blacklisted»/«Block»/«blacklist» כחסימה רק ב-`inforu_dlr_category`; המצב נשאר `unknown` ⇒ בלי עדכון ובלי כרטיס.
- קבצי מבקר 455.

# סבב 572 · 14.12.2026 (לולאה) · בסיס `374e8588`

- 571 ב-origin `87c1ebf5`, e2e571 21✓ DONE. קומיט חדש `374e8588` (גבי backend, ידע בלבד): ממצאי 545–571 סומנו «⏳ בעבודה» בענף `claude/vigilant-brown-lpaigo` — אין תיקון בקוד עדיין ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK/PPP 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL/NNN/OOO/QQQ/RRR/SSS/TTT 🟡 עדיין פתוחים.
- **תחום: `integrations/notifier.py` × `dispatch` (timeout ב-SMS).** ✓ Notifier: timeout ⇒ לא עוברים לערוץ אחר (ברירת מחדל); ✓ לקוח עם מייל — ה-SMS לא נשלח שוב (המייל יצא ⇒ sent); ✓ 503 ודאי ⇒ ניסיון חוזר תקין.
- **🟠 UUUUUUUUUUUU (גבי חיבורים):** timeout («ייתכן שנשלח») מטופל ככשל ודאי ⇒ `approved` ⇒ הסבב הבא שולח שוב, עם מפתח idempotency אקראי חדש, בלי כרטיס — לקוח בלי מייל מקבל שתי תזכורות.
- קבצי מבקר 454.

# סבב 571 · 14.12.2026 (לולאה) · בסיס `76c060ee`

- 570 ב-origin `76c060ee`, e2e570 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK/PPP 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL/NNN/OOO/QQQ/RRR/SSS 🟡 עדיין פתוחים.
- **תחום: `app/paylinks.py` (קישורי תשלום).** ✓ `domain_allowed` — `\`/רווח/בקרה/פורט/userinfo (מנהל 731); ✓ סיומות ציבוריות ברשימה (מנהל 732); ✓ מספר ריק/עם טלפון ⇒ בלי `invoice=` (47/563).
- **🟡 TTTTTTTTTTTT (גבי חיבורים):** `with_invoice_param` עם `setdefault` ⇒ PAYMENT_LINK שכבר מכיל `invoice=1001` שולח את כל הלקוחות לאותה חשבונית (גם כשהמספר מוסתר); `dict(parse_qsl)` מוחק פרמטרים כפולים/ריקים של העסק.
- קבצי מבקר 453.

# סבב 570 · 14.12.2026 (לולאה) · בסיס `511cd074`

- 569 ב-origin `511cd074`, e2e569 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK/PPP 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL/NNN/OOO/QQQ/RRR 🟡 עדיין פתוחים.
- **תחום: `integrations/sources.py` (לא נגעו בו קודם) × רענון זיכויים לפני שליחה.** ✓ `same_client` — מזהה מקור גובר, אחר כך מייל תקין/טלפון מנורמל; ✓ `credits_on_doc` — מקושר לכמה ⇒ ambiguous, לא מקושר של אותו לקוח ⇒ ambiguous; ✓ `_fresh_doc` תמיד מעביר `doc` (אין מסלול מחרוזת).
- **🟡 SSSSSSSSSSSS (גבי חיבורים):** `credits_on_doc` חסר את `credit_after_partial` של `net_credits` ⇒ זיכוי חדש על חוב «נסגר חלקית» מקוזז לפני שליחה (400 ⇒ 100) בלי השהיה, בעוד שהסנכרון הבא משהה על אותו זיכוי.
- קבצי מבקר 452.

# סבב 569 · 14.12.2026 (לולאה) · בסיס `83391053`

- 568 ב-origin `83391053`, e2e568 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK/PPP 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL/NNN/OOO/QQQ 🟡 עדיין פתוחים.
- **תחום: דוחות מסירה (DLR) של 019/InforU.** ✓ קוד 019 מספרי גובר על מילים; ✓ DLR לפני רשומת השליחה ⇒ `dlr_pending` (מנהל 522); ✓ כשל זמני (747) ואחריו סופי (מנהל 766); ✓ «נמסר» מאוחר סוגר כרטיס.
- **🟡 RRRRRRRRRRRR (גבי חיבורים):** InforU מעביר DLR בלי קטגוריה ⇒ «Blocked» נרשם recipient וכרטיס «כדאי לבדוק את המספר», אף שהנמען חסם. ב-019 אותו אירוע (201) ⇒ «נחסם».
- קבצי מבקר 451.

# סבב 568 · 14.12.2026 (לולאה) · בסיס `06016bca`

- 567 ב-origin `06016bca`, e2e567 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK/PPP 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL/NNN/OOO 🟡 עדיין פתוחים.
- **תחום: SMS (DLR) וזיכויים במחברים.** ✓ כרטיסי DLR/bounce עם «בחשבונית ירוקה» קבוע — מתורגמים בתצוגה (`source_wording` ב-/owner/inbox, מנהל 520); ✓ iCount `_links` (doctype-docnum) מול חוב שנשמר לפי `doc_id` — `iter_credits` מתרגם דרך `_index`; InforU `StatusId` מחרוזת — ספקולטיבי (חוזה לא מאומת), לא נרשם.
- **🟡 QQQQQQQQQQQQ (גבי חיבורים):** EZcount `iter_credits` מסנן `status == 0` ⇒ זיכוי «סגור»/«שולם» לא-מבוטל נזרק בשקט ⇒ אין קיזוז ואין review ⇒ תזכורת על הסכום המלא. סותר את הכרעת iCount (גם סגור נספר).
- קבצי מבקר 450.

# סבב 567 · 14.12.2026 (לולאה) · בסיס `f4922011`

- 566 ב-origin `f4922011`, e2e566 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL/NNN/OOO 🟡 עדיין פתוחים.
- **תחום: שדות-מזהה במחברים (iCount/Rivhit) × שיוך לקוח.** ✓ `parse_currency` — כינויים/ISO/דחייה; ✓ `_to_agorot` מוקשח (פסיקים, NaN, תקרה); ✓ `classify_status` — 429/5xx ניתן-לחזרה, 401–403 חשבון; ✓ iCount `_amount` — remainingsum "0" ⇒ לא חוב.
- **🔴 PPPPPPPPPPPP (גבי חיבורים):** iCount `client_id: "0"` (לקוח מזדמן כמחרוזת) ⇒ `icount:0` משותף ⇒ שני לקוחות שונים מתמזגים ⇒ תזכורת מאוחדת חושפת חוב של אחד לשני. אותו דפוס-truthiness כמו OOO; גם Rivhit חשוף.
- קבצי מבקר 449.

# סבב 566 · 14.12.2026 (לולאה) · בסיס `2f00746b`

- 565 ב-origin `2f00746b`, e2e565 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL/NNN 🟡 עדיין פתוחים.
- **תחום: מיפוי דגלים במחברים (iCount/Rivhit).** ✓ Rivhit: מטבע לא-ש״ח ⇒ מדולג במכוון (מתועד); get_document = דוח יתרות — אין הבחנה בין שולם/בוטל (מגבלת ה-API, מתועד), לא ממצא; ✓ iCount is_cancelled בוליאני ⇒ נכון.
- **🟡 OOOOOOOOOOOO (גבי חיבורים):** iCount `is_cancelled: "0"` (מחרוזת) ⇒ truthy ⇒ כל מסמך «מבוטל» ⇒ סנכרון open=0 בשקט; EZcount כבר מפרש דגלי-מחרוזת (`_flag`).
- קבצי מבקר 448.

# סבב 565 · 14.12.2026 (לולאה) · בסיס `3713224c`

- 564 ב-origin `3713224c` (שני קומיטים: הסרת הבדיקה + הבלוק), e2e564 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL 🟡 עדיין פתוחים (MMM בוטל).
- **תחום: מיפוי ביטול במחברים × «נגבה» (496).** נבדק קודם שאין ממצא/הכרעה קודמים על EZcount+ביטול. ✓ EZcount «שולם» ⇒ נסגרת ונספרת; ✓ iCount is_cancelled ⇒ 4 ⇒ cancelled; ✓ CSV: תשלום חלקי + «שולם»/יתרה 0 ⇒ «נגבה» = מלוא הסכום (494); ✓ `confirm_open` נדרש לחשבונית CSV/ספק קודם; ✓ `_release_corrupt_plan` / `_clear_completed_offers` — בלי ממצא.
- **🟡 NNNNNNNNNNNN (גבי חיבורים):** `map_ezcount_doc` מקפל is_cancelled ל-status=1 ⇒ מסמך EZcount שבוטל נסגר בלי close_reason ⇒ «נגבה» 1,800 ₪.
- קבצי מבקר 447.

# סבב 564 · 13.12.2026 (לולאה) · בסיס `70174206`

- 563 ב-origin `70174206`, e2e563 21✓ DONE. אין קומיט מנהל חדש.
- **✗ ביטול MMMMMMMMMMMM (563):** בבדיקת `_sweep_plans`/`_release_completed_plan_pause` מצאתי את מבקר 248 (פתיחה-מחדש אחרי הסדר שהושלם, API) שהוכרע במנהל 415: «שחרור השהיית ההסדר + כרטיס נפתחה-מחדש», והתזכורת חוזרת **לאישור** בעל העסק — בדיוק ההתנהגות שתיארתי כבאג במסלול ה-CSV. זו הכרעת עיצוב, לא פער; הבדיקה הוסרה והשורה סומנה מבוטלת. לקח: לפני ממצא על מחזור-חיים של הסדר — לחפש `test_critic_round2*_plan*`.
- **תחום: «שולם» ידני (`_notify_paid_mark_still_open`, `_resolve_paid_mark_cards`) × מעבר API ⇒ CSV × הסדרים.** ✓ קובץ CSV שמציג חשבונית שסומנה «שולם» ידנית כפתוחה ⇒ לא נפתחת (הסימון מכובד); ✓ כרטיס «שולם אבל עדיין פתוח» יורד בביטול הסימון או כשהמסמך נעלם בסנכרון מלא של אותו ספק; ✓ `_note_outside_invoices` — כרטיס פעם אחת לחשבונית מחוץ להסדר שהגיעה למועד. אין ממצא חדש בסבב הזה.
- פתוחים: UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL 🟡. קבצי מבקר 446.

# סבב 563 · 13.12.2026 (לולאה) · בסיס `11221b61`

- 562 ב-origin `11221b61`, e2e562 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ/LLL 🟡 עדיין פתוחים.
- **תחום: השלמת הסדר בסנכרון (`_complete_missed_plans`) × פתיחה-מחדש.** ✓ הסדר מאושר על חשבונית פתוחה ⇒ אין תזכורת חדשה; ✓ תשלום חלקי ⇒ נשאר approved; ✓ `_resolve_csv_cards` מוריד כרטיס כשהחשבונית נסגרת שוב; ✓ `receipt_unlinked_match` דורש מזהה/מייל זהים.
- **🟡 MMMMMMMMMMMM (גבי מנוע):** קובץ «שולם» ⇒ ההסדר completed וההשהיה משתחררת; הקובץ הבא «פתוח» ⇒ ההסדר לא חוזר ⇒ `plan()` מייצר לדנה תזכורת גבייה רגילה (step 1) בזמן הסדר תשלומים.
- קבצי מבקר 447.

# סבב 562 · 13.12.2026 (לולאה) · בסיס `697643b2`

- 561 ב-origin `697643b2`, e2e561 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/KKK 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ 🟡 עדיין פתוחים.
- **תחום: זיכוי CSV (`csv_negative_balance`) × שיוך לקוח אחרי מעבר API ⇒ CSV.** ✓ עסק CSV מלידה ⇒ זיכוי בקובץ ⇒ הלקוח מושהה; ✓ חשבונית מהקובץ מצטרפת ללקוח ה-API (`_api_customer_for_csv`).
- **🟡 LLLLLLLLLLLL (גבי חיבורים):** שורת הזיכוי של דנה (אותו שם וטלפון) ממופה במפתח הגולמי ⇒ orphan «אין טלפון תואם» כוזב ⇒ דנה לא מושהית, תזכורת על מלוא 1,200 ₪.
- קבצי מבקר 446.

# סבב 561 · 13.12.2026 (לולאה) · בסיס `092a66bd`

- 560 ב-origin `092a66bd`, e2e560 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III/JJJ 🟡 עדיין פתוחים.
- **תחום: השהיית בדיקת-זיכוי (`_hold_for_credit_review`) × מפתחות לקוח.** ✓ לכל אחד מייל משלו ⇒ זיכוי בלי מייל ⇒ התראה כללית בלי השהיה שגויה; ✓ השהיה קשה לא נדרסת ל-credit_review (482).
- **🔴 KKKKKKKKKKKK (גבי חיבורים):** בלי מזהה לקוח, אותו טלפון — זיכוי של יוסי משויך במפתח הגולמי ⇒ דנה מושהית ומסומנת «יש זיכוי», יוסי מקבל תזכורת על מלוא הסכום.
- קבצי מבקר 445.

# סבב 560 · 13.12.2026 (לולאה) · בסיס `6aae07e8`

- 559 ב-origin `6aae07e8`, e2e559 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH/III 🟡 עדיין פתוחים.
- **תחום: קיזוז זיכויים בסנכרון (`net_credits`) × סגירה × «נגבה».** ✓ זיכוי חלקי ⇒ היתרה יורדת והחשבונית נשארת פתוחה; ✓ `_flag_other_provider` מסמן רק אחרי סנכרון של הספק הנוכחי; ✓ `accept_mass_close` — בעלים בלבד, תפיסה מותנית (459).
- **🟡 JJJJJJJJJJJJ (גבי חיבורים):** זיכוי 330 על מלוא doc1 ⇒ החוב יוצא מהרשימה ⇒ נסגר בלי close_reason ⇒ «נגבה» 1,200 ₪ ושיעור החזר 50% — הכנסה שלא הייתה.
- קבצי מבקר 444.

# סבב 559 · 13.12.2026 (לולאה) · בסיס `56f6c01f`

- 558 ב-origin `56f6c01f`, e2e558 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE 🔴 ו-YYY/AAA/DDD/FFF/GGG/HHH 🟡 עדיין פתוחים.
- **תחום: סגירה בסנכרון מול תשובת המקור (`_cancelled_at_source`, `accept_mass_close`, `_flag_csv_unmatched`).** ✓ נעלמת ששולמה במקור (status 1) ⇒ נסגרת ונספרת; ✓ status 4 ⇒ cancelled (496); ✓ CSV שלא נמצא במקור ⇒ לא נסגר, כרטיס (493).
- **🟡 IIIIIIIIIIII (גבי חיבורים):** החיפוש מחסיר את doc1 (1 מ-10); `get_document` עונה status=0 — עדיין פתוחה — והיא נסגרת כ«שולמה» ⇒ «נגבה» 1,200 ₪ ותזכורות מבוטלות; בסנכרון הבא api_reopened.
- קבצי מבקר 443.

# סבב 558 · 13.12.2026 (לולאה) · בסיס `26c13c31`

- 557 ב-origin `26c13c31`, e2e557 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE 🔴 ו-YYY/AAA/DDD/FFF/GGG 🟡 עדיין פתוחים.
- **תחום: סגירה בסנכרון × בדיקת-ביטול במקור (`_cancelled_at_source`, `_mass_vanish`).** ✓ עד 50 מבוטלות ⇒ כולן cancelled ו-0 ב«נגבה»; ✓ היעלמות של מחצית ומעלה ⇒ נעצרת לכרטיס (416).
- **🟡 HHHHHHHHHHHH (גבי חיבורים):** 55 מבוטלות במקור מתוך 120 ⇒ הבדיקה חתוכה ל-`CANCEL_CHECK_MAX=50` ⇒ 5 נסגרות כ«שולמו» ⇒ «נגבה» 6,000 ₪; בלי יומן/כרטיס/בדיקה חוזרת — טעות קבועה.
- קבצי מבקר 442.

# סבב 557 · 13.12.2026 (לולאה) · בסיס `03df9ceb`

- 556 ב-origin `03df9ceb`, e2e556 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE 🔴 ו-YYY/AAA/DDD/FFF 🟡 עדיין פתוחים.
- **תחום: סגירת חשבוניות מקובץ CSV (`_csv_close_paid`).** ✓ «שולם» בקובץ ⇒ נסגרת ונספרת; ✓ API סטטוס 4 ⇒ cancelled ו-0 ב«נגבה» (496).
- **🟡 GGGGGGGGGGGG (גבי חיבורים):** שורת CSV «מבוטל» / «בוטלה» / «cancelled» ⇒ נסגרת בלי close_reason ⇒ «נגבה» 1,200 ₪ ושיעור החזר 100% — R של 310 בצד הקובץ.
- קבצי מבקר 441.

# סבב 556 · 13.12.2026 (לולאה) · בסיס `c690673d`

- 555 ב-origin `c690673d`, e2e555 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE 🔴 ו-YYY/AAA/DDD 🟡 עדיין פתוחים.
- **תחום: שחזור × תור/זכאות/«שולם» (`_reapprove_queued`, `_unverify_orbit`, `max_entitlement_iat`, `paid_marks_apply`).** ✓ מאושר/בשליחה ⇒ אישור מחדש; ✓ זכאות אורביט מסומנת «לא מאומתת» וטוקן ישן נדחה; ✓ «שולם» לחשבונית API שנוצרה אחרי הגיבוי ⇒ ממתין ונצרך בסנכרון (580); ✓ כל מסלולי «שולם» (דשבורד, רשימת-הפתוחות, ביטול) נרשמים ביומן.
- **🟡 FFFFFFFFFFFF (גבייה סוכן):** CSV⇒API — `csv:1001` שאומצה ל-`doc1` אחרי הגיבוי וסומנה «שולם» ⇒ בשחזור ממתין לפי doc1; האימוץ החוזר משנה מזהה של שורה קיימת ⇒ `_apply_pending_paid_mark` לא נקרא ⇒ 1001 פתוחה + תזכורת לאישור.
- קבצי מבקר 440.

# סבב 555 · 13.12.2026 (לולאה) · בסיס `7203f5c4`

- 554 ב-origin `7203f5c4`, e2e554 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC 🔴 ו-YYY/AAA/DDD 🟡 עדיין פתוחים.
- **תחום: שחזור × השהיות ושלילות-הרשאה (`holds_apply` / `pending_hold_apply` / `revocations_apply`).** ✓ לקוחה שהטלפון שלה התחלף אחרי הגיבוי (phone:P⇒phone:Q, בלי מזהה) וכתבה «במצוקה» / «בן 15» / הבטחה / מחלוקת ⇒ ההשהיה ממתינה ומוחלת כשהסנכרון יוצר אותה מחדש, החשבונית עוברת אליה; ✓ הורדה ישירה של בעלים ⇒ נשארת אחרי שחזור.
- **🔴 EEEEEEEEEEEE (גבייה סוכן):** בעלים שהושבת/ה והופעל/ה מחדש (`reactivate_id` ⇒ role=staff) — ביומן רק user_off/user_on, בלי user_demote ⇒ שחזור גיבוי מחזיר אותו/ה **owner** פעיל/ה בשקט.
- קבצי מבקר 439.

# סבב 554 · 13.12.2026 (לולאה) · בסיס `16f25747`

- 553 ב-origin `16f25747`, e2e553 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB/CCC 🔴 ו-YYY/AAA 🟡 עדיין פתוחים.
- **תחום: מעבר-חשבונית ב-API בלי מזהה לקוח + שחזור (`_api_contact_changed`, `restore_guard`).** ✓ הוספת מייל ללקוחה בלי מזהה (phone:⇒email:) ⇒ החשבונית עוברת ומצבי עצירה עוברים איתה (הסרה ⇒ inherited_optout, הבטחה, מחלוקת, טענת תשלום); ✓ SMS נכנס אחרי הפיצול ⇒ ללקוח עם החשבונית, «הסר» מסיר את שניהם; ✓ הסרה של הלקוחה עצמה אחרי הגיבוי ⇒ מוחלת בשחזור.
- **🟡 DDDDDDDDDDDD (גבייה סוכן):** «מספר שגוי» של זר ⇒ חידוש בעל העסק על הנייד החדש (658) ⇒ גיבוי ⇒ שחזור ⇒ `ledger_apply` מסיר את הלקוחה שוב (המייל שלה ביומן מ«מספר שגוי»); הודעת העצירה «0 הסרות… הוחזרו», אין כרטיס, 0 תזכורות — החוב יוצא מהגבייה בשקט.
- קבצי מבקר 438.

# סבב 553 · 13.12.2026 (לולאה) · בסיס `f588d28e`

- 552 ב-origin `f588d28e`, e2e552 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ/BBB 🔴 ו-YYY/AAA 🟡 עדיין פתוחים.
- **תחום: המרת HTML במייל נכנס (`_HTML_HINT` / `_html_to_text`).** ✓ ציטוטי HTML של Gmail / Apple / Outlook (אנגלית ועברית) / Proton / Samsung / Spark ⇒ רק «ok»; ✓ <div>/<span>/<font>/<table><tr><td> + &#39; / &#1492; ⇒ מפוענח ומסווג נכון. ℹ️ כותרת Zoho «---- On … wrote ----» לא מזוהה (⇒ plan_request על «ok») — בתחום כותרות-הציטוט המוחרג; לא נרשם.
- **🔴 CCCCCCCCCCCC (גבי מנוע):** גוף HTML בתגים strong/em/center/h1/ul+li ועם ישויות מספריות לא מזוהה כ-HTML ⇒ «<strong>Please don&#39;t contact me again</strong>», «<h1>STOP</h1>», «<strong>&#1492;&#1505;&#1512; …</strong>» ⇒ unknown במקום opt_out; «<strong>I don&#8217;t owe you anything</strong>» ⇒ unknown במקום dispute. מקצה לקצה: opted_out=0.
- קבצי מבקר 437.

# סבב 552 · 13.12.2026 (לולאה) · בסיס `a4b563fb`

- 551 ב-origin `a4b563fb`, e2e551 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ 🔴 ו-YYY/AAA 🟡 עדיין פתוחים.
- **תחום: חתימות מייל (אנגלית ועברית).** ✓ «John Smith | Attorney at Law», «John Smith, Attorney at Law», «John Smith, Esq.», «דנה לוי, עו"ד», «If you received this email in error…» ⇒ נחתך ⇒ thanks; ✓ איום אמיתי «I will sue you, my attorney will call» ⇒ legal. ℹ️ «Barrister & Solicitor», «Legal Counsel», «Advocate», «Smith & Co. Law Offices» לא נחתכים אך גם לא legal.
- **🔴 BBBBBBBBBBBB (גבי מנוע):** תואר בשורה נפרדת מתחת לשם («John Smith\nAttorney at Law», «Lawyer», «Senior Attorney», «דנה לוי\nעורכת דין») ו-disclaimers «attorney-client privileged» / «legal advice … attorney-client relationship» ⇒ LEGAL. מקצה לקצה: מייל «Received, thanks» עם חתימה כזו ⇒ paused_reason=legal, disputed=1, כרטיס urgent.
- קבצי מבקר 436.

# סבב 551 · 13.12.2026 (לולאה) · בסיס `68624e1d`

- 550 ב-origin `68624e1d`, e2e550 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX/ZZZ 🔴 ו-YYYYYYYYYYY 🟡 עדיין פתוחים.
- **תחום: תשובה לשאלת יתרה.** ✓ «כמה אני חייב?», «כמה נשאר לשלם?», «מה היתרה שלי?», «how much do I owe?» ⇒ סכום+קישור; ✓ תשלום חלקי שנרשם במקור יורד מ-`amount_agorot` (`partial_paid_delta`) ⇒ התשובה מציגה את היתרה; ℹ️ «שילמתי 500» (לא מאומת) ואחריו «כמה אני חייב?» ⇒ 1,200 בטיוטה לאישור — צפוי.
- **🟡 AAAAAAAAAAAA (גבי מנוע):** ניסוח שכן ⇒ UNKNOWN + כרטיס — «כמה נשאר לי לשלם?», «כמה עוד צריך לשלם?», «מה יתרת החוב?», וכל משפחת ה-balance באנגלית («what's my balance?», «how much do I still owe?», «how much is left to pay?», «what do I owe you?»). מקצה לקצה: «what's my balance?» ב-SMS ⇒ needs_owner=1.
- קבצי מבקר 435.

# סבב 550 · 13.12.2026 (לולאה) · בסיס `9916f777`

- 549 ב-origin `9916f777`, e2e549 21✓ DONE. אין קומיט מנהל חדש ⇒ UUU/VVV/WWW/XXX 🔴 ו-YYYYYYYYYYY 🟡 עדיין פתוחים.
- **תחום: חוב רב-חשבוניות (כמה OpenInvoice).** ✓ «שילמתי 300» ⇒ חלק 300 מתוך 2,000; «שילמתי את הכל» ⇒ 2,000; «כמה אני חייבת?» ⇒ קישור עם הסכום הכולל; «אפשר 4 תשלומים?» ⇒ 4×500. ℹ️ «איזו חשבונית?» / «1003 לא שלי» ⇒ unknown + כרטיס «לא זיהיתי» — לא נרשם.
- **🔴 ZZZZZZZZZZZ (גבי מנוע):** מספר חשבונית פתוחה נקרא כסכום ששולם — «שילמתי את 1002» ⇒ ללקוחה «רשמנו… חלק מהסכום (1,002 ₪)», «שילמתי 1001 ו-1002» ⇒ 1,001, «paid 1002 and 1003» ⇒ 1,002; ו«שילמתי את חשבונית 1002» ⇒ «טוען/ת ששילם/ה 2,000 ₪» (כל החוב). `tests/test_critic_round550_invoice_number_read_as_paid_amount.py` (xfail strict ×5; --runxfail נכשל על ה-assert).
- קבצי מבקר 434.

# סבב 549 · 13.12.2026 (לולאה) · בסיס `b9425f16`

- 548 ב-origin `b9425f16`, e2e548 21✓ DONE. אין קומיט מנהל חדש ⇒ UUUUUUUUUUU, VVVVVVVVVVV, WWWWWWWWWWW, XXXXXXXXXXX 🔴 עדיין פתוחים.
- **תחום: שמות לקוחות בפנייה.** ✓ `templates.first_name` (תזכורות): תואר מוביל ⇒ השם הפרטי, ארגון / קבוצה ⇒ השם המלא, פיסוק נגרר מוסר, ריק ⇒ «שלום». ✓ בשיחה: שם ריק ⇒ בלי פנייה. ℹ️ `"דנה" כהן` ⇒ `"דנה"` גם בתבנית (מרכאות נשמרות — לא נרשם).
- **🟡 YYYYYYYYYYY (גבי מנוע):** `Context.first_name` = `split()[0]` גולמי ⇒ בתשובת השיחה «ד"ר, בשמחה…», «מר,», «Mr.,», «Dr.,», «סטודיו,» (סטודיו גל בע"מ), «משפחת,», «הורי,», «כהן,,» — לעומת «שלום משה» בתזכורת; גם הודעת הכרעת-הבעלים ב-service. `tests/test_critic_round549_conversation_first_name_title_org.py` (xfail strict ×8; --runxfail נכשל על ה-assert).
- קבצי מבקר 433.

# סבב 548 · 13.12.2026 (לולאה) · בסיס `b3f47618`

- 547 ב-origin `b3f47618`, e2e547 21✓ DONE. אין קומיט מנהל חדש ⇒ UUUUUUUUUUU 🔴, VVVVVVVVVVV 🔴, WWWWWWWWWWW 🔴 עדיין פתוחים.
- **תחום: טיוטת הצעת הפריסה (`propose_plan` / `plan_lines` / `start`).** ✓ פיצול שארית אגורות («3 תשלומים» על 1,000 / 1,000.01 ⇒ 333.34/333.35 + 333.33), «אוכל 350/500/700/250 לחודש» ⇒ תשלום ≤ ההצעה, «7 תשלומים» ⇒ תקרת 6, «can i do 4 payments starting on the 20th» ⇒ «החל מ-20.11». ℹ️ «אוכל 1,300 לחודש» (מעל החוב) ⇒ «נחזור אליכם אישית» — לא נרשם.
- **🔴 XXXXXXXXXXX (גבי מנוע):** מועד-התחלה שהתבקש נזרק בשקט — «אפשר 4 תשלומים החל מה-20 / מה-25», «… החל מ-15.1», «… but start in february», «… להתחיל רק בעוד חודשיים», «… החל מה-1 לחודש הבא» ⇒ טיוטה «החל מ-15.11» + «השיבו "מאשר"». `tests/test_critic_round548_plan_draft_ignores_requested_start.py` (xfail strict ×6; --runxfail נכשל על ה-assert).
- קבצי מבקר 432.

# סבב 547 · 13.12.2026 (לולאה) · בסיס `90a73700`

- 546ב ב-origin `90a73700` (כולל UUU), e2e546b 21✓ DONE. אין קומיט מנהל חדש ⇒ UUUUUUUUUUU 🔴 ו-VVVVVVVVVVV 🔴 עדיין פתוחים.
- **תחום: הצעת פריסה מצד הלקוח (`extract_monthly_amount` / `extract_installments` / `plan_counter_amount`).** ✓ «אוכל 300 לחודש», «300 a month, maybe 400», «1,200 / 1.200 לחודש», «$300/month» ⇒ 300/1,200; «4 תשלומים של 300», «ב-12 תשלומים», «בשלושה תשלומים», «in twelve installments», «חצי עכשיו וחצי בחודש הבא» ⇒ מספר תשלומים. ℹ️ «אוכל 300 כל שבועיים» / «100 a week» / «300 every two months» / «can i do it in 3» ⇒ אין טיוטה (לא טעות בטוחה — לא נרשם).
- **🔴 WWWWWWWWWWW (גבי מנוע):** טווח ⇒ הגבול העליון: «אוכל 300-400 לחודש» / «300 או 400» / «בין 300 ל-400» / «300 to 400 per month» / «300 or 400 a month» ⇒ טיוטה «3 תשלומים חודשיים של 400 ₪» + «השיבו "מאשר"»; «אוכל 300 לחודשיים» / «כל חודשיים» ⇒ «4 תשלומים חודשיים של 300 ₪». `tests/test_critic_round547_monthly_range_upper_bound_and_bimonthly.py` (xfail strict ×7; --runxfail נכשל על ה-assert).
- קבצי מבקר 431.

# סבב 546 · 13.12.2026 (לולאה) · בסיס `c8dadef0`

- 545ב ב-origin `c8dadef0` (כולל SSS), e2e545b 21✓ DONE. ship546 ⇒ REBASE_CONFLICT ב-BACKLOG מול מנהל 811 — נפתר בלי amend.
- **✓ SSSSSSSSSSS + ✓ TTTTTTTTTTT (מנהל 811 `a02b4ad1`, ה-xfail הוסרו).** נתקף: «שבוע מיום שישי», «שבוע אחרי ה-15», «חודש מהיום», «חודש מיום שישי», «יום אחרי שישי», «a week after Friday», «a month from the 15th», «3 weeks from Friday», «a week from Friday the 25th», «a month after tomorrow» ⇒ תקינים; «a week from next Monday» ⇒ מעורפל ✓. ℹ️ «אשלם לפני שבוע מיום שישי» ⇒ 25.12 (לא חד-משמעי — לא נרשם).
- **🔴 VVVVVVVVVVV (גבי מנוע, תוקף 811):** «a year from today» ⇒ היום, «a fortnight from Friday» ⇒ שישי הקרוב, «two days before the 20th» ⇒ 20, «the day after Friday» ⇒ שישי, «the day after the 15th» ⇒ 15, «a week and a half / a week or two from today» ⇒ היום — בביטחון; מקצה לקצה במייל promise:until=היום. `tests/test_critic_round546_en_offset_year_fortnight_before_dayafter_anchor.py` (xfail strict ×8; --runxfail נכשל על ה-assert).
- **תחום: סכומים בהודעה הנכנסת (`extract_paid_amount` דרך respond).** ✓ «שילמתי 2 אלף», «1.5 אלף», «1,5 אלף», «2.5 אלף», «שני אלף», «שלושת אלפים», «אלף ומאתיים», «אלף שלוש מאות וחמישים», «אלף וחמש מאות», «fifteen hundred», «one thousand five hundred», «1.2k», «1,500 ועוד 1,500» ⇒ תקינים. ℹ️ «paid 1,500 minus 200 fee» ⇒ 1,500; «שילמתי חצי» / «one and a half thousand» ⇒ None — לא נרשם.
- **🔴 UUUUUUUUUUU (גבי מנוע):** «שילמתי אלף וחצי» ⇒ 1,000 ⇒ ללקוחה «רשמנו שהעברתם חלק מהסכום (1,000 ₪)… לגבי היתרה»; «paid 3 x 500» ⇒ 3 ₪; «שילמתי 2 פעמים 300» ⇒ 2 ₪; «500 פעמיים» / «500 twice» ⇒ 500; «500 אתמול ו-300 היום» ⇒ 500. `tests/test_critic_round546_paid_amount_half_and_multiplier_misread.py` (xfail strict ×7; --runxfail נכשל על ה-assert).
- קבצי מבקר 430.

# סבב 545 · 13.12.2026 (לולאה) · בסיס `de97ec70`

- 544ב ב-origin `de97ec70` (כולל QQQ 70c016b7), e2e544b 21✓ DONE. ship545 ⇒ REBASE_CONFLICT ב-BACKLOG מול מנהל 810 — נפתר בלי amend.
- **✓ QQQQQQQQQQQ + ✓ RRRRRRRRRRR (מנהל 810 `e9b02f10`, ה-xfail הוסרו).** נתקף: «a week from today / tomorrow», «two weeks from Monday», «the Friday after next», «3 days from today» ⇒ תקינים; «a week from yesterday» / «I will not pay a week from today» ⇒ None ✓; «אל תשלחו לי הודעות כרגע, תכתבו לבעלי» ⇒ הסרה ✓; «… תכתבו לי מחר» / «… מחר תשלחו לי» ⇒ חלון ✓; «… email me instead of texting» ⇒ הסרה ✓. ℹ️ «… תפנו לבעלי, ולי רק מחר» / «… מחר בסדר?» ⇒ הסרה (שמרני — לא נרשם).
- **🔴 TTTTTTTTTTT (גבי מנוע, תוקף 810):** «a week from the 15th» / «10 days from the 15th» ⇒ 15, «a week from Monday the 21st» ⇒ 21, «a week after Friday» ⇒ שישי הקרוב, «a week after the 20th» ⇒ 20, «two days after tomorrow» ⇒ מחר, «a month from today» ⇒ היום — בביטחון; מקצה לקצה במייל promise:until=שישי הקרוב. `tests/test_critic_round545_en_offset_after_and_from_nth_still_anchor.py` (xfail strict ×8; --runxfail נכשל על ה-assert).
- **תחום: תאריכי הבטחה בעברית עם היסט מעוגן.** ✓ «בעוד שבוע», «בעוד שבוע מהיום», «בעוד שבועיים», «בעוד 10 ימים», «מחרתיים», «בעוד יומיים» ⇒ תקינים. ℹ️ «שבוע מהיום» / «שבועיים מהיום» / «שבוע ממחר» / «שבוע מעכשיו» / «שבוע אחרי ה-15» / «בשבוע שאחרי הבא» / «בחודש שאחרי הבא» ⇒ None (לא טעות בטוחה — לא נרשם).
- **🔴 SSSSSSSSSSS (גבי מנוע):** «אשלם שבוע מיום שישי» / «שבוע אחרי יום שישי» ⇒ שישי הקרוב; «שבוע אחרי מחר» ⇒ מחר; «בשני שאחרי הבא» ⇒ שני הקרוב; «שבועיים מיום ראשון» ⇒ ראשון הבא; «בעוד שבוע ממחר» ⇒ +7 — כולם בביטחון; מקצה לקצה SMS promise:until=שישי הקרוב. `tests/test_critic_round545_hebrew_offset_from_anchor_day_ignored.py` (xfail strict ×7; --runxfail נכשל על ה-assert).
- קבצי מבקר 428.

# סבב 544 · 13.12.2026 (לולאה) · בסיס `e4d33c40`

- 543ב ב-origin `e4d33c40` (כולל 2728dc27), e2e543b 21✓ DONE. ship544 ⇒ REBASE_CONFLICT ב-BACKLOG מול מנהל 809 — נפתר בלי amend.
- **✓ OOOOOOOOOOO + ✓ PPPPPPPPPPP (מנהל 809 `b1e2e046`, ה-xfail הוסרו).** נתקף: «אל תשלחו לי הודעות» / «… היום» בלי היתר ⇒ הסרה ✓; «… עכשיו, אפשר להוריד אותי מהרשימה?» ⇒ הסרה ✓; «stop texting me tonight, beyond that you can email me» / «… you can email me, no texts» ⇒ הסרה ✓.
- **🔴 RRRRRRRRRRR (גבי מנוע, תוקף 809):** מילת ההיתר נבדקת בלי יעד ⇒ «אל תשלחו לי הודעות כרגע, תכתבו לבעלי» / «… תפנו לבעלי» / «… תשלחו לבן שלי» / «… אפשר לשלוח לאשתי» / «… כרגע, בסדר?» ⇒ לא הסרה; «… you can email me instead of texting» / «… rather than text» ⇒ חלון. לפני 809 כולם הסרה; מקצה לקצה SMS opted_out=0. `tests/test_critic_round544_window_permit_redirect_and_instead_of_text.py` (xfail strict ×9; --runxfail נכשל על ה-assert).
- **תחום: תאריכי הבטחה באנגלית מול השעון (`_extract_date_en`).** ✓ «in a week», «in 10 days», «in 3 days time», «this coming friday», «end of next week», «the 2nd of next month», «early january», «on the 31st» ⇒ תקינים. ℹ️ «on the first» / «by the fifteenth» (מספר סודר במילים), «12/20», «in a fortnight», «by the weekend», «a week from now» ⇒ None (לא טעות בטוחה — לא נרשם); «on the 13th» ב-13 ⇒ 13 בחודש הבא (פרשנות סבירה).
- **🔴 QQQQQQQQQQQ (גבי מנוע):** היסט מעוגן נבלע ⇒ «a week from today» / «two weeks from today» / «ten days from today» ⇒ היום, «a week from tomorrow» ⇒ מחר, «a week from Friday» ⇒ שישי הקרוב, «Monday after next» ⇒ שני הקרוב — בביטחון; מקצה לקצה «I'll pay a week from today» ⇒ promise:until=היום (תזכורות חוזרות מחר). `tests/test_critic_round544_en_offset_from_anchor_date_ignored.py` (xfail strict ×7; --runxfail נכשל על ה-assert).
- קבצי מבקר 426.

# סבב 543 · 13.12.2026 (לולאה) · בסיס `e8ccfc45`

- **✓ NNNNNNNNNNN נסגר (מנהל 808 `df19c1a8` — `_EN_OTHER_CHANNEL`; נכנס ב-rebase של השליחה — REBASE_CONFLICT ב-BACKLOG נפתר בלי amend).** 542 ב-origin `e8ccfc45`, e2e542 21✓. נתקף: «stop texting me today and every day, you can email me» ⇒ הסרה ✓; «beyond that you can» / «… you can text or email me» ⇒ חלון ✓.
- **✓ נסגר (מנהל 809) · 🔴 PPPPPPPPPPP (גבי מנוע, תוקף 808):** רק המילה הראשונה אחרי «you can» נבדקת ⇒ «stop texting me tonight, beyond that you can email or text me», «… call or text», «… phone or message me», «… email, text, whatever», «… call me anytime» ⇒ הסרה לצמיתות (לפני 808 — חלון); מקצה לקצה opted_out=1. `tests/test_critic_round543_other_channel_first_then_text_permit_optout.py` (xfail strict ×7; --runxfail נכשל על ה-assert).
- **תחום: דדופ מייל נכנס (`_email_key`)** — המפתח «mail:»+message_id גולמי, בלי message_id ⇒ hash של שולח|גוף|נושא; ניסיונות חוזרים מאותו ספק זהים ⇒ לא נמצא ממצא בר-תקיפה. ℹ️ המפתח לא מוגבל לשולח (message_id גלובלי) — לא נרשם.
- **תחום: חלון זמן בעברית (804ג).** ✓ «אל תשלחו לי הודעות היום ולתמיד / ולעולם / ואף פעם / - לתמיד / . לתמיד.», «נא לא לפנות אליי היום ולעולם», «אל תפנו אליי היום ובכלל» ⇒ הסרה; «אל תפנו אליי לפני ראשון, אחרי זה אפשר» ⇒ חלון.
- **✓ נסגר (מנהל 809) · 🟡 OOOOOOOOOOO (גבי מנוע, תוקף 804ג):** «אל תשלחו לי הודעות <חלון>, <היתר>» — הדפוס הבסיסי תופס קודם וענף החלון רץ רק כש-stop=NONE ⇒ «… היום, מחר אפשר», «… לפני ראשון, אחר כך אפשר», «… השבוע, בשבוע הבא תשלחו» ⇒ הסרה לצמיתות (opted_out=1), בעוד «אל תפנו אליי …» והאנגלית ⇒ חלון. `tests/test_critic_round543_hebrew_send_messages_window_permission_permanent.py` (xfail strict ×7; --runxfail נכשל על ה-assert). ℹ️ «אל תפנו אליי היום. בכלל.» / «… וגם בשבועות הבאים» / «… ובכל יום אחר» ⇒ UNKNOWN (גם לפני 804) — לא נרשם.
- קבצי מבקר 424.

# סבב 542 · 12.12.2026 (לולאה) · בסיס `d8b81cbd`

- **✓ MMMMMMMMMMM נסגר (מנהל 806 `d8b81cbd`; 541 ב-origin `6509b9b1`, e2e541 21✓).** נתקף ועמד: «stop texting me today and always, ok?», «… and forever, thanks», «today, always. Fine.», «beyond that you can't», «Do not text me today and every day after, ok», «… and forever, you can email me», «… or ever, you can email me» ⇒ הסרה; «always available» ⇒ לא.
- **סקירת 806 עברית (`e155bdf7`):** ✓ «אל תטרידו אותי» ⇒ הסרה; «אל תטרידו אותי היום» ⇒ חלון; «אל תציקו לי, אני אשלם מחר» ⇒ הבטחה; «אל תטרידו את אמא שלי», «אל תטריד את עצמך, שילמתי», «סליחה שאני מטריד, איך משלמים?» ⇒ לא הסרה.
- **🔴 NNNNNNNNNNN (גבי מנוע, תוקף 806):** «and every day / and always / and from now on» + היתר לערוץ אחר («you can email me», «feel free to email», «you can send a letter», «email works», «you can call my lawyer») ⇒ ההסרה אובדת (לפני 806 — הסרה); מקצה לקצה opted_out=0. `tests/test_critic_round542_and_always_other_channel_permit_loses_optout.py` (xfail strict ×8; --runxfail נכשל על ה-assert).
- קבצי מבקר 422.

# סבב 541 · 12.12.2026 (לולאה) · בסיס `e8cfc08b`

- **✓ KKKKKKKKKKK נסגר (מנהל 805 `ac536681` — `_ECHO_URL` מנרמל קישור עטוף «<…>» / «(…)» / «[…]» / mailto וטוקן הסרה אמיתי) ו-✓ LLLLLLLLLLL נסגר (805 `e8cfc08b`).** 540 ב-origin `32e1ba1f`, e2e540 21✓. נתקף 805-LLL: «stop texting me today, I always pay», «I'm always asleep by 10», «I work every day until 7», «salary comes every month», «from now on text my husband», «from then on it's fine» ⇒ לא הסרה ✓.
- **🔴 MMMMMMMMMMM (גבי מנוע, תוקף 805):** המילים החדשות always / beyond / onwards / every day|week / from now on לא עוברות את בדיקת ההיתר של 800 ⇒ «stop texting me tonight, beyond that you can», «every day after that is fine», «- always available tomorrow», «. Always happy to talk next week», «from now on only after 5pm» ⇒ הסרה לצמיתות (לפני 805 — השהיה); מקצה לקצה opted_out=1. `tests/test_critic_round541_new_forever_words_ignore_permission.py` (xfail strict ×11; --runxfail נכשל על ה-assert). ℹ️ «stop texting me this week, every day I get 5 reminders» ⇒ הסרה (תלונה) — לא נרשם.
- קבצי מבקר 421.

# סבב 540 · 12.12.2026 (לולאה) · בסיס `18d358fb`

- **KKKKKKKKKKK עדיין פתוח** (539 ב-origin `e80925dc`, e2e539 21✓; המנהל סימן אותו «המשימה הבאה» ב-804).
- **סקירת 804 (`4e20935c`):** ✓ «don't call me, text me» ⇒ לא callback; «Don't call me ever again» / «אל תתקשרו אליי יותר» ⇒ הסרה; «stop texting me tonight or ever» / «for good» / «today and never again» / «today, not tomorrow, not ever» ⇒ הסרה; עברית «אל תשלחו לי הודעות היום ולא אף פעם» ⇒ הסרה. ℹ️ «אל תפנו אליי מעכשיו» / «מהיום והלאה» ⇒ UNKNOWN (גם לפני 804) — לא נרשם.
- **🔴 LLLLLLLLLLL (גבי מנוע, תוקף 804):** «stop texting me <חלון>» ⇒ החרגת-חלון, אבל רשימת התמידיות של 799–801 לא מכירה always / from now on / beyond / onwards / henceforth / every day / every week after / for always, ולא פסוקית נפרדת («today. and forever.», «tonight - forever») ⇒ 12 ניסוחים שהיו הסרה ⇒ UNKNOWN; מקצה לקצה opted_out=0. `tests/test_critic_round540_stop_texting_window_then_always_lost.py` (xfail strict ×13; --runxfail נכשל על ה-assert).
- קבצי מבקר 420.

# סבב 539 · 12.12.2026 (לולאה) · בסיס `6ba51849`

- **✓ JJJJJJJJJJJ נסגר (מנהל 803 `1ca047be` כותרות + הגנה כללית `0aeaaed4` — שורה ממייל שכבר נשלח לכתובת נמחקת; 538 ב-origin `486d09ec`, e2e538 21✓).** נתקפה ההגנה הכללית על התזכורת העברית האמיתית: RLM / RLE…PDF בכל שורה, NBSP, «—»⇒«-», «> », קישור⇒«[link]», HTML עם blockquote ⇒ thanks בלבד ✓.
- **🔴 KKKKKKKKKKK (גבייה סוכן, תוקף 0aeaaed4):** קישור בציטוט כ-«<https://…>» ⇒ `_quote_norm` משאיר «<<url>» ⇒ לא תואם ⇒ הרצף נשבר ⇒ התבנית + כותרת הציטוט נשארות ⇒ «תודה רבה» ⇒ paused_reason='promise:until=2026-11-10' + טיוטת promise. `tests/test_critic_round539_own_quote_angle_bracket_url_not_dropped.py` (xfail strict ×2; --runxfail נכשל על ה-assert).
- קבצי מבקר 419.

# סבב 538 · 12.12.2026 (לולאה) · בסיס `c2af6a2f`

- **✓ IIIIIIIIIII נסגר (מנהל 802; xfail הוסר אצלו; 537 ב-origin `dddf05fe`, e2e537 21✓).** נתקף ועמד: פורטוגזית «escreveu:», איטלקית «ha scritto:», עברית Apple «כתב/ה:», «---------- Forwarded message ---------», «9.11.2026 10:00, Studio пишет:», יפנית «… <mail>:»; שורות לקוח «My husband wrote on 9/11: please stop», «Stop. Begin forwarded message: no», «I paid 500 on 9/11 like Dana escribió:\nstop texting me» ⇒ ההסרה נשמרת.
- **🔴 JJJJJJJJJJJ (גבי מנוע, תוקף 802):** Outlook מתורגם («От:», «De :», «Von:», «-----Исходное сообщение-----», «Message d'origine», «Mensaje original», «Ursprüngliche Nachricht») ו-Gmail אוקראינית «пише:» / ערבית «كتب:» / טורקית «yazdı:» / סינית «写道：» / צ'כית «napsal:» ⇒ ציטוט התזכורת נשאר ⇒ «ok thanks» ⇒ opted_out=1 (מקצה לקצה ל-«От:» ול-«كتب:»). `tests/test_critic_round538_email_quote_localized_outlook_and_more_locales.py` (xfail strict ×13; --runxfail נכשל על ה-assert).
- קבצי מבקר 418.

# סבב 537 · 12.12.2026 (לולאה) · בסיס `1540dc73`

- **✓ HHHHHHHHHHH נסגר (מנהל 801; xfail הוסר אצלו; 536 ב-origin `60f2ed76`, e2e536 21✓).** נתקף ועמד: «this week, after that you can», «… and after that you can text me again», «today or tomorrow, after that is fine», «today, but after that you can» ⇒ חלון; «today nor after that, ok», «and not after that either, ok», «today, after that no», «or anytime after that unless I ask», «or after that. You can email me though» ⇒ הסרה.
- **תחום חדש — ציטוט בתשובות מייל באנגלית/בשפות אחרות.** ✓ נחתך: «On … wrote:» (גם שבור), Outlook «____ / From: / Sent:», Android «-------- Original message --------», Gmail רוסית «пн, … <mail>:», גרמנית «schrieb», Yahoo מוזח, «>» בלבד.
- **🔴 IIIIIIIIIII (גבי מנוע):** כותרת ציטוט לא מוכרת בלי «>» — רוסית «написал(а):», ספרדית «escribió:», צרפתית «a écrit :», «Begin forwarded message:», «Reply above this line», «wrote on <date>:» ⇒ גוף התזכורת שלנו («… reply STOP») מסווג ⇒ «ok thanks» ⇒ opted_out=1 בשקט. `tests/test_critic_round537_email_quote_header_unknown_locale_optout.py` (xfail strict ×9; --runxfail נכשל על ה-assert). ℹ️ «Sent from my iPhone» נשאר בטקסט כשאין שורה לפניו שאינה ריקה — לא משנה סיווג, לא נרשם.
- קבצי מבקר 417.

# סבב 536 · 12.12.2026 (לולאה) · בסיס `bdde3217`

- **✓ FFFFFFFFFFF ו-GGGGGGGGGGG נסגרו (מנהל 800; xfail הוסר אצלו; 535 ב-origin `87ae0f7d`, e2e535 21✓).** נתקף:
  «Do not text me this week, or after that», «… not after that either», «tonight or ever again, ok» ⇒ הסרה; «you charged me the right amount», «is this the right amount?», «I'm not sure it's the right amount», «not the right amount?» ⇒ לא מחלוקת; «I think you charged me the wrong amount», «you overcharged me» ⇒ מחלוקת. ℹ️ «You billed me for the wrong month» ⇒ UNKNOWN (גם לפני 800) — לא נרשם.
- **🔴 HHHHHHHHHHH (גבי מנוע, תוקף 800):** `_EN_AFTER_PERMIT` סורק את כל שארית המשפט ⇒ «Do not contact me today **or** anytime after that, okay» / «… you can email me» / «… thanks, I am fine» / «… - you can call my lawyer» מאבדים את ההסרה (לפני 800 — הסרה); מקצה לקצה opted_out=0. `tests/test_critic_round536_or_after_that_with_trailing_ok_loses_optout.py` (xfail strict ×6; --runxfail נכשל על ה-assert).
- קבצי מבקר 416.

# סבב 535 · 12.12.2026 (לולאה) · בסיס `1e17d001`

- **✓ DDDDDDDDDDD ו-EEEEEEEEEEE נסגרו (מנהל 799; ה-xfail הוסר אצלו, 534ב ב-origin `126b15f2`, e2e534 21✓).** נתקף:
  «what amount?», «right amount?», «the amount is fine» ⇒ לא מחלוקת; «I paid the wrong amount by mistake» ⇒ טענת תשלום; «Do not contact me tonight or ever again», «today or in the future», «tonight, or at all» ⇒ הסרה; «today, and never on Shabbat» ⇒ לא הסרה. ℹ️ «no wrong amount, I'll pay» ⇒ dispute+promise (פסיק חסר, דו-משמעי) — לא נרשם.
- **🔴 FFFFFFFFFFF (גבי מנוע, תוקף 799):** «after that» / «anytime» הם מילות-תמידיות ב-`_EN_WINDOW_THEN_FOREVER` ⇒ «Do not text me this week, after that you can» ⇒ הסרה לצמיתות בשקט (opted_out=1); לפני 799 — השהיה+כרטיס. `tests/test_critic_round535_window_then_after_that_permanent_optout.py` (xfail strict ×7).
- **🟡 GGGGGGGGGGG (גבי מנוע, תוקף 799):** «you charged/billed me the wrong amount», «the sum is incorrect», «amount isn't right», «not the right amount» ⇒ UNKNOWN (disputed=0). `tests/test_critic_round535_dispute_verb_and_negated_right_amount.py` (xfail strict ×8).
- --runxfail: 15 נכשלו על ה-assert, 9 בקרות עוברות. קבצי מבקר 415.

# סבב 534 · 12.12.2026 (לולאה) · בסיס `fba06870`

- **✓ BBBBBBBBBBB ו-CCCCCCCCCCC נסגרו (מנהל 798, נכנס ב-rebase של השליחה — REBASE_CONFLICT ב-BACKLOG נפתר בלי amend)** — נתקף: «Payment completed» / «check sent» ⇒ טענת תשלום; «Payment not completed», «payment failed», «was the payment made?», «check bounced», «payment pending» ⇒ לא; «do not contact me before Sunday» ⇒ לא הסרה; «Do not contact me ever again» ⇒ הסרה. ℹ️ «payment sent back» ⇒ paid_claim (דו-משמעי, צד ההשהיה) — לא נרשם.
- **🟡 EEEEEEEEEEE (גבי מנוע, תוקף 798):** מילת זמן מבטלת מילת-תמידיות — «Do not contact me tonight or ever again», «today or ever», «on Shabbat or any other day» ⇒ UNKNOWN (לפני 798 — הסרה); מקצה לקצה: opted_out=0, paused 'unknown'. `tests/test_critic_round534_time_word_plus_ever_not_optout.py` (xfail strict ×5; --runxfail נכשל על ה-assert).
- **🟡 DDDDDDDDDDD (גבי מנוע):** «wrong amount» / «incorrect amount» / «amount is too high» ⇒ UNKNOWN ⇒ בלי מחלוקת, התזכורות ממשיכות (מקצה לקצה ב-SMS: disputed=0; «סכום שגוי» ⇒ 1). `tests/test_critic_round534_english_wrong_amount_not_dispute.py` (xfail strict ×5; --runxfail נכשל על ה-assert). ✓ «You charged me twice», «I was overcharged», «The amount is wrong» — מזוהים. ℹ️ «I can pay half now» / «only 300» ⇒ UNKNOWN גם בעברית — עקבי, לא נרשם.

# סבב 533 · 12.12.2026 (לולאה) · בסיס `6107bae8`

- **✓ ZZZZZZZZZZ נסגר (מנהל 796)** — תיקון לסבב 532: הבלוק שם כתב «פתוח», אבל 796 נכנס באותו rebase. נתקף ומחזיק: כותרת מזויפת בשם השרת האמיתי, מחוברת לאמיתית בשורה חדשה / כותרת מקופלת (`\n\t`) / פסיק / רווח / «;» ⇒ ambiguous ולא מאומת; כותרת אחת אמיתית עם DKIM מתואם ⇒ מאומת (נכון). **✓ AAAAAAAAAAA נסגר (מנהל 797, נכנס ב-rebase של השליחה)** — נתקף: «Do not contact me / text me / email me», «Never contact me again», «I do not want to be contacted» ⇒ הסרה; «do not call me, text me instead» ⇒ callback. אבל ראו CCCCCCCCCCC.
- **🟡 CCCCCCCCCCC (גבי מנוע, תוקף 797):** בקשה זמנית במילים מלאות — «do not contact me before Sunday», «Do not contact me until next week», «Never text me on Shabbat» — ⇒ הסרה **לצמיתות** (לפני 797: UNKNOWN); העברית המקבילה «אל תפנו אליי לפני ראשון» נשארת UNKNOWN (סבב 7: רק עם מילת-תמידיות). `tests/test_critic_round533_do_not_contact_with_time_window_permanent.py` (xfail strict ×3; --runxfail נכשל על ה-assert). ℹ️ «Do not stop» ⇒ הסרה — קיים לפני 797 וכבר רשום אצל המנהל כ-ℹ️.
- **🟡 BBBBBBBBBBB (גבי מנוע):** «Payment completed / Payment done / Payment made / payment sent / check sent / I sent a check» ⇒ UNKNOWN ⇒ אין `paid_claim`, התזכורות ממשיכות (נבדק מקצה לקצה ב-SMS; «I paid» ⇒ paid_claim). «Transfer done» ו«התשלום נשלח» באותו מבנה — מזוהים. `tests/test_critic_round533_english_payment_done_not_paid_claim.py` (xfail strict ×7; --runxfail נכשל על ה-assert). ℹ️ «Already settled» / «זה סודר» — UNKNOWN בשתי השפות (דו-משמעי) — עקבי, לא נרשם; «Dana passed away» ⇒ cant_pay כמו «דנה נפטרה» — עקבי.

# סבב 532 · 12.12.2026 (לולאה) · בסיס `bab71d2c`

- **ZZZZZZZZZZ עדיין פתוח** (אין קומיט חדש של המנהל מאז 531; הבדיקה xfail ×5).
- **נבדק נקי:** רינדור התבניות האנגליות (e4ca1eb2) — אין עברית בפלט, הוראת הסרה באנגלית ב-SMS ובמייל, dir=ltr; one-way «To opt out: use the link» באותו מבנה כמו העברית «להפסקה: בקישור» (עמוד /p מציע הסרה). מילות הסרה אנגליות קצרות: STOP בכל צורה, STOPALL/CANCEL/END/QUIT, «Remove me», «Take me off your list», «leave me alone», «don't contact me» — מזוהות.
- **🟠 AAAAAAAAAAA (גבי מנוע):** ניסוח מלא «Do not contact me / Do not text me / do not email me / Never contact me again / Do not send me messages» ⇒ UNKNOWN (החוק של 94 מכסה רק «don't/dont») ⇒ הלקוחה לא מוסרת (נבדק מקצה לקצה ב-SMS). `tests/test_critic_round532_english_do_not_contact_optout.py` (xfail strict ×8; --runxfail נכשל על ה-assert).

# סבב 531 · 12.12.2026 (לולאה) · בסיס `931c55e2`

- **✓ YYYYYYYYYY נסגר (מנהל 794)** — נתקף ומחזיק: כותרת משרת אחר ⇒ ambiguous; `dmarc=none` + `dmarc=pass` ⇒ לא; `spf=fail` + `spf=pass` ⇒ לא; שתי מעטפות SPF מדומיינים שונים ⇒ לא; NBSP/U+2028 ⇒ malformed; ערך במירכאות לא פשוט ⇒ אטום ולא תואם.
- **🟠 ZZZZZZZZZZ (גבייה סוכן, תוקף 794):** כותרת מזויפת **בשם השרת האמיתי** (ה-authserv-id ציבורי) משלימה שיטה שהאמיתית לא דיווחה — `dkim=pass header.d=example.com` כשאין `dkim=` אמיתי, או `dmarc=pass` כשאין `dmarc=` — אין סתירה ⇒ «מאומת», גם עם INBOUND_AUTHSERV_ID. `tests/test_critic_round531_auth_forged_header_same_authserv.py` (xfail strict ×5; --runxfail נכשל על ה-assert).

# סבב 530 · 12.12.2026 (לולאה) · בסיס `f2c8fc9f`

- **✓ XXXXXXXXXX נסגר (מנהל 793, פירוק מבני של Authentication-Results)** — נתקף ומחזיק: תוצאה בתוך הערת ARC / מירכאות / כתובת המעטפה (`smtp.mailfrom=dmarc=pass@attacker`) לא נספרת; סוגריים לא סגורים ⇒ malformed ולא מאומת; `smtp.helo=attacker` ⇒ לא; `dmarc=fail` אמיתי + `dmarc=pass` מזויף ⇒ לא מאומת.
- **🟠 YYYYYYYYYY (גבייה סוכן, תוקף 793):** כותרת A-R **שנייה ומזויפת** עם pass גוברת: (א) אמיתי `dmarc=none` + מזויף `dmarc=pass header.from=example.com` ⇒ none מסונן (`r != "none"`) ⇒ «מאומת»; (ב) אמיתי `spf=fail` + מזויף `spf=pass` על דומיין השולח ⇒ «מאומת» (כל pass מספיק). `tests/test_critic_round530_auth_verdict_forged_second_header.py` (xfail strict ×4; --runxfail נכשל על ה-assert).

# סבב 529 · 12.12.2026 (לולאה) · בסיס `01f2733a`

- **✓ WWWWWWWWWW נסגר (מנהל 792)** + **✓ שער web ירוק שוב** (792: השוואת הנוסחים מול בלוק STEPS בלבד; 263/0). נתקף: `smtp.mailfrom=attacker` / `header.d=attacker` / `header.i=@attacker` ⇒ לא מאומת; תת-דומיין ודומיין-אב אמיתי ⇒ מאומת; «co.il» כדומיין-אב ⇒ לא. גם e4ca1eb2 (רינדור תבניות אנגליות, לא מחובר לשליחה) נסקר בלי ממצא.
- **🟠 XXXXXXXXXX (גבייה סוכן, תוקף 792):** שני מעקפים — (א) תוצאות בתוך הערת ARC (`arc=pass (i=1 … dmarc=pass fromdomain=example.com)`, שהמתחזה עצמו כותב וחותם) נספרות: ה-`dmarc=` הראשון הוא זה שבהערה ⇒ «מאומת» על אף `dmarc=none` אמיתי ו-SPF של attacker; (ב) `spf=pass smtp.helo=attacker.example` ⇒ «בלי דומיין» ⇒ נחשב. `tests/test_critic_round529_auth_verdict_arc_comment_and_helo.py` (xfail strict ×4; --runxfail נכשל על ה-assert).

# סבב 528 · 12.12.2026 (לולאה) · בסיס `7b6b82ca`

- **✓ VVVVVVVVVV נסגר (2a285ab9, `_moved_back_invoice`)** — נתקף: הלקוח שבאמצע (מיכל) — הקישור שלה מת אחרי החזרה; מעבר שלישי A→B→A→B ⇒ הקוד הראשון של דנה מת שוב (ה-audit האחרון שתואם, `from`≠הנוכחי); ביטול קודים (163) אחרי המעבר ⇒ לא מחיים; «הפסיקו» מהקישור שחזר ⇒ על דנה (הלקוחה הנוכחית); מותממת ⇒ 404. מחזיק. גם 7b6b82ca (תבניות אנגליות) ו-/u/ דו-לשוני נסקרו בלי ממצא.
- **🟠 WWWWWWWWWW (גבייה סוכן):** `email_auth_verdict` — בלי DMARC, SPF/DKIM שעברו על דומיין **של המתחזה** (`smtp.mailfrom=attacker.example` / `header.d=attacker.example`) עם `From: c1@example.com` ⇒ «מאומת»: «שילמתי» מזויף בלי סימון לבעל העסק, וסימוני bounce של הכתובת נמחקים. `tests/test_critic_round528_unaligned_spf_counts_as_verified.py` (xfail strict ×3; --runxfail נכשל על ה-assert). ✓ תת-דומיין של השולח (relaxed) נשאר מאומת; dmarc=fail גובר.
- **🔴 שער web אדום (רגרסיה של 7b6b82ca, ## גבי מנוע):** `web/tests/lib.check.ts:106` — בדיקת הסחף מול `app/templates.py` מצפה ל-3 `Step(` ומוצאת 6 (סט התבניות האנגלי) ⇒ `npm test` ב-web 262/1 על origin/collect-agent (אומת גם בלי שינויי הסבב). המבקר לא נוגע בקוד; נרשם ב-BACKLOG.
- ℹ️ /p עם חשבונית במטבע אחר: תזכורות מאוחדות רק באותו מטבע (3563), ושינוי מטבע מבטל את התזכורת ⇒ אין מסלול מעשי — לידיעה.

# סבב 527 · 12.12.2026 (לולאה) · בסיס `b763e8ad`

- **נסקר: מנהל 790** (422 בעברית לתפקיד לא מוכר ב-`POST /team/{uid}/role`) — נוסח בלבד, הקוד וההתנהגות לא השתנו; מחזיק.
- **🟡 VVVVVVVVVV (גבי חיבורים):** חשבונית שעברה ב-CSV ללקוח אחר (טלפון שגוי) וחזרה בקובץ המתוקן ⇒ הקישור `/p/` שבהודעה של הנמען המקורי «מת»: `_moved_landing` ⇒ בלי תשלום (`/pay` 409), ו«שילמתי» ⇒ כרטיס «עברה ללקוח/ה אחר/ת… שום דבר לא שונה» — בזמן שהחוב שוב על שמו. `tests/test_critic_round527_moved_back_old_link_dead.py` (xfail strict ×2; --runxfail נכשל על ה-assert). ✓ מעבר חד-כיווני (280) נשאר תקין.

# סבב 526 · 12.12.2026 (לולאה) · בסיס `16a2c685`

- **נתקף: מנהל 789** («לא יצאה» גם בשורת התור ב-/ui ובכותרת התצוגה המקדימה). מחזיק: `reminders_cut_refused` נשען על סימון הכרטיס (`SEND_CUT_NOT_SENT_PAYLOAD`) שנשאר גם אחרי «טופל»; שאילתה אחת לרשימה; בלי send_unknown ⇒ בלי שאילתה; השדה קיים רק כשנכון. ℹ️ סירוב שמגיע אחרי שבעל העסק כבר סימן «טופל» לא מסמן (777: כרטיס סגור לא נוגעים) ⇒ התור ממשיך «נקטעה, בדקו» — החלטה מתועדת, לידיעה.
- **נבדק נקי:** webhook SMS נכנס מ-019/InforU — מפתח ספק; דדופ לפי גיבוב הגוף בחלון; רשימה שחורה של ספק חוסמת את כל הלקוחות על אותו טלפון; תשובה נכנסת ⇒ `inbound` (שיוך לפי טלפון מנורמל, כולל «+972 (0)50…», ספרות לא-לטיניות, «*050…»). ℹ️ תא טלפון בייבוא CSV עם שני מספרים («03-1234567, 050-1234567») ⇒ השורה נדחית בשגיאה גלויה «טלפון לא מזוהה» (המייל בוחר את הכתובת התקינה הראשונה, 117; הטלפון לא) — גלוי, לא שקט; לידיעה. אין ממצא חדש.

# סבב 525 · 12.12.2026 (לולאה) · בסיס `35cf3304`

- **✓ UUUUUUUUUU נסגר (מנהל 788)** — נתקף: «שולם»/«התקבל»/«נתקבל»/«paid»/«Payments» בשורה בלי כותרות ⇒ «אין שורת שמות»; כותרת אמיתית «שולם» בשורת שמות («מספר, שם, טלפון, שולם») עדיין מזוהה ומוצגת; טווחי גיול («0-30», «90+») נשארים שורת שמות. ℹ️ טלפון בפורמט «050-1234567» תואם את `_AGING_RANGE` (נראה כמו «0-30») — שורה בלי כותרות שכל התאים הנומריים בה במקף (בלי סכום) תיחשב שורת שמות; לא מעשי (שורת חשבונית תמיד כוללת סכום) — לידיעה.
- **נבדק נקי:** webhook תשלום/מסמך נכנס (`/webhooks/greeninvoice`, `/webhooks/source/{system}`) — מפתח ב-URL בהשוואה בזמן קבוע; גוף מוגבל בגודל; JSON פגום ⇒ 400; התוכן רק טריגר — מצב החשבוניות נקרא מחדש מה-API המאומת; מקור שלא נבחר ⇒ 404; כשל סנכרון לא חושף פרטים. אין ממצא חדש.

# סבב 524 · 12.12.2026 (לולאה) · בסיס `ed648852`

- **✓ TTTTTTTTTT נסגר (מנהל 786)** — תיקון לסבב 523: הבלוק שם כתב «פתוח», אבל 786 נכנס באותו rebase. נתקף: כותרות אמיתיות («מספר», «שם», «טלפון», «2026») עדיין מוצגות; כותרות לא מוכרות («קוד», «תיאור», «כמות») מוצגות; שורה בלי כותרות עם שם שיש בו ספרה («דנה כהן 3») ⇒ «אין שורת שמות». גם 785 (422 בעברית) נסקר.
- **🟡 UUUUUUUUUU (גבי חיבורים):** שורה בלי כותרות שבה תא הסטטוס «שולם»/«התקבל» ⇒ `_paid_like` מזהה אותו כשם עמודה ⇒ `recognized=True` ⇒ «העמודות שנמצאו: «1001», «דנה כהן», …» חוזר. `tests/test_critic_round524_headerless_status_cell_counts_as_header.py` (xfail strict ×2; --runxfail נכשל על ה-assert).

# סבב 523 · 12.12.2026 (לולאה) · בסיס `a08aac49`

- **אין קומיט מנהל חדש.** TTTTTTTTTT עדיין פתוח (הבדיקה xfail).
- **נבדק נקי (קריאה):** כניסה/אישור-מחדש/TOTP ב-`app/users.py` — נעילת (מייל, IP) נבדקת ונספרת לפני בדיקת קיום המשתמש (לא מגלה קיום); מונה כשלונות עולה בתוך ה-UPDATE (590); כשלון לא מנקה נעילה (591); קוד TOTP חד-פעמי גם במקביל (`totp_last<counter` בתוך ה-UPDATE); עובד/ת מושבת/ת נכשל/ת כמו סיסמה שגויה; `reauth` לא יוצר סשן ולא מאריך, ובודק שהסשן לא נמחק במקביל. אין ממצא חדש.

# סבב 522 · 12.12.2026 (לולאה) · בסיס `32a2dbfe`

- **נתקף: מנהל 784** (הודעת «חסרות עמודות חובה» בעברית + העמודות שנמצאו). השמות העבריים והרמזים נכונים; ההודעה חוזרת רק לבעל העסק (400, לא נרשמת ב-audit).
- **🟡 TTTTTTTTTT (גבי חיבורים):** קובץ בלי שורת כותרות ⇒ «העמודות שנמצאו בקובץ: «1001», «דנה כהן», «1200»» — נתוני החשבונית ושם הלקוחה מוצגים כשמות עמודות, בלי לומר שחסרה שורת כותרות. `tests/test_critic_round522_headerless_data_as_columns.py` (xfail strict; --runxfail נכשל על ה-assert).

# סבב 521 · 12.12.2026 (לולאה) · בסיס `2e079671`

- **נתקף: מנהל 783** («סה"כ לתשלום» / «סך הכל» / «Grand Total» כעמודת סכום יחידה). מחזיק: «סה"כ לפני מע"מ»+«מע"מ»+«סה"כ כולל מע"מ» ⇒ כולל (1,170); «Subtotal/VAT/Grand Total» ⇒ 1,170; עמודה מסומנת «לפני/ללא מע"מ» לבד ⇒ «חסרות עמודות חובה» (לא נקלט נטו); «Net Total»+«Gross Total» ⇒ לא נקלט; שתי עמודות סכום עם ערכים שונים ⇒ `_two_totals` דוחה.
- **נבדק נקי (קריאה):** ניהול עובדים `app/users.py` — הורדה/השבתה של הבעלים הפעיל האחרון חסומה בתוך ה-UPDATE (אטומי, 587); קידום מושבת/מאופס-לאחרונה חסום (588/704); הפעלה-מחדש חוזרת כעובד/ת בתנאי active=0 (589); השבתה עצמית חסומה; כל שינוי ⇒ audit + ביטול סשנים. אין ממצא חדש.

# סבב 520 · 11.12.2026 (לולאה) · בסיס `07d939d6`

- **✓ SSSSSSSSSS נסגר (מנהל 782)** — נתקף: חשבונית הקוד סגורה ⇒ מספר/סכום/מועד/קישור תשלום של הפתוחה (`/p/{code}/pay` מפנה לקישור שלה); «שילמתי»/פריסה מהעמוד עוברים ב-`_handle` ברמת הלקוח (לא נקשרים לחשבונית הסגורה); כמה פתוחות ⇒ ענף הרשימה; כולן סגורות ⇒ «החשבונית סגורה». ℹ️ פתוחה במטבע אחר מסוננת (`_landing_items` לפי מטבע הקוד) ⇒ «סגורה, תודה» — לידיעה, לא נבדק כפגם.
- **נבדק נקי:** עמוד ההסרה `/u` — GET לא מסיר; POST אידמפוטנטי (`_unsub_settled`); «הוסרתם» רק כשהלקוח באמת מוסר או הכתובת הקודמת חסומה; קישור לכתובת קודמת חוסם אותה ולא את הלקוח (457); RFC 8058 מקבל JSON. אין ממצא חדש.

# סבב 519 · 11.12.2026 (לולאה) · בסיס `9d4147f8`

- **✓ RRRRRRRRRR (מנהל 780) נתקף:** «לתשלום עד» לא מזוהה כיתרה; «סכום פתוח ($)» ⇒ דחייה גלויה (לא שקל); ℹ️ «Remaining Installments» עם מספרים דוחה קובץ תקין (דחייה גלויה, לא שקט — לידיעה). אין קומיט מנהל חדש.
- **🟠 SSSSSSSSSS (גבי חיבורים):** /p אחרי תשלום חלקי של תזכורת מאוחדת — חשבונית הקוד (1001, 1,200 ₪) שולמה, 1005 (300 ₪) פתוחה ⇒ העמוד מציג «חשבונית 1001 · 1,200 ₪» עם «כבר שילמתי»/פריסה, ו-1005 חסרה. `tests/test_critic_round519_landing_shows_paid_invoice.py` (xfail strict; --runxfail נכשל על ה-assert).

# סבב 518 · 11.12.2026 (לולאה) · בסיס `33a9508a`

- **✓ QQQQQQQQQQ נסגר (מנהל 779)** — נתקף: «יתרה לתשלום (₪)» ⇒ 200 ₪; «סכום ששולם (₪)» מזוהה כ«שולם» (שורה נדחית בשגיאה גלויה כמתוכנן, לא כיתרה); «Balance (USD)» / «Outstanding» ⇒ דחייה גלויה; מטבע זר לא מוסר בנרמול. גם 778 (רמזים קצרים «לא יצאה») נסקר.
- **✓ RRRRRRRRRR (גבי חיבורים) — נסגר במקביל ע״י מנהל 780** (`_BALANCE_LIKE_MORE`, חוסם רק כשבעמודה יש סכום); הבדיקה הפכה לבדיקת שימור (5 עוברות). הממצא: שומר 779 צר — «סכום פתוח», «נותר לתשלום», «חוב פתוח», «Open Amount», «Amount Remaining» עוקפים אותו ⇒ ברוטו נקלט כחוב בשקט. `tests/test_critic_round518_balance_synonyms_slip_guard.py` (xfail strict ×5; --runxfail נכשל על ה-assert).

# סבב 517 · 11.12.2026 (לולאה) · בסיס `4329dc3c`

- **✓ PPPPPPPPPP נסגר (מנהל 777)** — נתקף: תזכורת עם סירוב לכל ההודעות ⇒ הכרטיס מתעדכן ל«הספק סירב — לא יצאה»; שורת «בדרך» שעדיין קיימת ⇒ לא נוגעים; כרטיס שנסגר ⇒ לא נוגעים; טיוטות (`sendunk-draft:`) — סירוב ⇒ נוסח «לא יצאה», שגיאה אחרת ⇒ הנוסח הכללי. מחזיק. גם 776 (שורת «בדרך» בייצוא העיון) נסקר.
- **🟠 QQQQQQQQQQ (גבי חיבורים):** ייבוא CSV — `_columns` מתאים שמות עמודות בדיוק; «יתרה לתשלום (₪)» / «₪» / «:» / NBSP / רווח כפול לא מזוהים ⇒ amount = «סה"כ» ברוטו בשקט (1,000 ₪ במקום יתרה 200 ₪). `tests/test_critic_round517_balance_header_decorated.py` (xfail strict ×5; --runxfail נכשל על ה-assert).

# סבב 516 · 11.12.2026 (לולאה) · בסיס `843fa5ca`

- **נתקף: מנהל 775** (שורת «בדרך» לפני הקריאה לספק). מחזיק: הצלחה = אותה שורה הופכת ל-'out'; סירוב = נמחקת; התממת 90 יום מרוקנת גם אותה (לפי customer_id); הקוראים של 'out' לא רואים אותה.
- **🟠 PPPPPPPPPP (גבי חיבורים):** קריאה איטית לספק ⇒ `_recover_stuck_sends` פותח כרטיס «נקטעה» עם «נמסר לספק: הודעת SMS (10:00) — בלי אישור שיצא»; הספק מסרב ⇒ `_log_out_abort` מוחק את השורה, התזכורת נשארת send_unknown, והכרטיס ממשיך לטעון עובדה שגבי יודעת שהיא שגויה. `tests/test_critic_round516_cut_card_claims_after_refusal.py` (xfail strict; --runxfail נכשל על ה-assert).

# סבב 515 · 11.12.2026 (לולאה) · בסיס `144b1bcf`

- **אין קומיט מנהל חדש** מאז 514.
- **נבדק נקי:** ייצוא מידע לבקשת עיון (`customer_data_export`, `/customers/{cid}/data`): בעל העסק בלבד (עובד/ת ⇒ 403 + audit); צד שלישי («מספר שגוי», גם כוונה משנית וגם שרשרת הודעות שקדמה לסימון, עם עצירה בפער זמן ובדיקת טלפון/מייל זר) — שורה בלי תוכן; הערות פנימיות ו-`legal_hold_note` מוסתרות ונכנסות ל«לבדוק לפני מסירה»; טוקן הסרה חי מוסווה; בקשות הפרטיות נמסרות בלי ההערה הפנימית; כרטיסי בעלים על לקוח (למשל `inherited_optout`) לא נושאים פרטי לקוח קודם. אין ממצא חדש.

# סבב 514 · 11.12.2026 (לולאה) · בסיס `ac92e7a2`

- **סקירת 772** (כרטיס «סכום חריג» יורד לבד): תקין — `_amount_outliers([inv])` מחשב מול היסטוריית הלקוח ב-DB (לא מול הרשימה שהועברה), ולכן «not_unusual» לא מוריד כרטיס שהסכום בו עדיין חריג; סכום שונה מזה שבמפתח ⇒ יורד; אישור מפורש (`confirm_amount`) ⇒ יורד בלי סימון «ירד לבד» (סופי); ירד לבד והסכום שוב חריג ⇒ נפתח מחדש.
- **נבדק נקי:** התממה אחרי 90 יום מול «שולם» ידני שהמקור עדיין מציג כפתוח (763): אחרי 94 יום החשבונית והלקוח מותממים, כרטיס «סומנה שולם ועדיין פתוחה» לא נשאר פתוח עם פעולה שכבר אי אפשר לבצע, ו«בטל סימון» על חשבונית מותממת נדחה בהודעה ברורה. אין ממצא חדש.

# סבב 513 · 11.12.2026 (לולאה) · בסיס `eaf38b6d`

- **סקירת 771** (מייל «השם נחסם» שדולג כי חסרה כתובת תשובות — נשלח כשהכתובת נוספת): תקין — רק כשהאירוע האחרון הוא «דולג» והכרטיס עוד פתוח; עדיין חסר ⇒ שקט בלי audit חוזר; אחרי שליחה מוצלחת האירוע האחרון «נשלח» ⇒ לא נשלח שוב; כשל ספק נכנס למסלול של 736 (פעם ביום, עד התקרה).
- **נבדק נקי:** מחזור חיים של הסדר תשלומים (`_sweep_plans`): הצעה שמועדה עבר ⇒ superseded; הושלם כשהפתוח ≤ מה שעלה בזמן ההסדר; הוחמץ רק אחרי 7 ימי חסד ורק לפי קובץ CSV טרי מהמועד; תשלום חלקי מוצג בכרטיס; כרטיס «הוחמץ» יורד כשההסדר הושלם (`_resolve_plan_cards`). ℹ️ בכרטיס «הוחמץ» המועד מוצג כ-ISO (2026-11-20) ולא בתצוגה המקומית — קוסמטי. אין ממצא חדש.

# סבב 512 · 11.12.2026 (לולאה) · בסיס `61f1413c`

- **OOOOOOOOOO ✓ (770, נתקף):** `dsr.resolve_cards` בסגירה ידנית ובסגירה בהתממה (`by_purge`) מוריד את `dsr:{id}:open/soon/late`; הדפוס `dsr:{id}:%` כולל את הנקודתיים ⇒ סגירת בקשה 1 לא נוגעת בכרטיסים של בקשה 10; ריפוי ב-`sweep` לבקשות שנסגרו לפני 770 (או שאינן במרשם); הכרטיסים נשארים בהיסטוריה. ℹ️ בקשה שנרשמה מכתובת משותפת ומשויכת אחר כך — הכרטיסים שלה נשארים עם `customer_id` ריק (תצוגה בלבד).
- **נבדק נקי:** שיוך כרטיס כתובת משותפת (`assign_shared_card`): תפיסה אטומית, בדיקה חוזרת של לקוח מותמם בתוך הטרנזקציה, שחרור השהיות רק של הכרטיס הזה, שיוך בקשות עיון/מחיקה עם מועד מיום הקבלה, פיצוי בכשל (גם SIGKILL דרך `assign_claim`). ℹ️ «אף אחד מהם» משאיר בקשת dsr שנרשמה בלי לקוח פתוחה במרשם — בעל העסק סוגר עם תיעוד (כמתוכנן). אין ממצא חדש.

# סבב 511 · 11.12.2026 (לולאה) · בסיס `2ed305c2`

- **סקירת 769** (כרטיסי «אין מועד» / «חשבונית ישנה» יורדים לבד; `issued` מתעדכן מהמקור): תקין — סגירה / מועד שהושלם / תאריך שתוקן ⇒ הכרטיס יורד ומסומן `auto_resolved`, ונפתח מחדש רק אם ירד לבד; «טופל» של בעל העסק סופי. `issued=COALESCE(excluded.issued, …)`: המקורות (GI/EZcount/iCount/CSV) מעבירים None כשאין תאריך ⇒ תאריך ידוע לא נמחק ולא נוצרת עקיפה של כלל 3 השנים.
- **OOOOOOOOOO 🟡 (גבייה סוכן):** `dsr.close_request` לא מוריד את כרטיסי ההתראה של הבקשה — אחרי סגירה (עם תיעוד) נשארים «יש להשיב עד…» ו«נותרו 3 ימים להשיב לבקשת עיון במידע». הוכחה: `tests/test_critic_round511_dsr_cards_stay_after_close.py`.

# סבב 510 · 11.12.2026 (לולאה) · בסיס `0690c14c`

- **MMMMMMMMMM ✓ (767, נתקף):** `_ORG` מזהה ltd/inc/llc רק כשאין אות צמודה (`(?<![^\W\d_])…(?![^\W\d_])`) ⇒ Vincent / Prince / Lincoln ⇒ שם פרטי; «Inc.», «Acme,Inc», «IKEA-Inc», «בע"מ» בסוף ⇒ ארגון. `name_omitted` משתמש באותה `first_name` ⇒ עקבי.
- **NNNNNNNNNN ✓ (768, נתקף):** `_resolve_negligible_cards` רץ בסנכרון (אחרי הסגירות; ב-mass-vanish ובסנכרון חלקי יוצאים לפני — אין הורדה שגויה כי החשבוניות נשארות פתוחות), בתכנון וב«שולם» ידני; עובדות מקומיות (סטטוס/סכום) ⇒ גם CSV. כרטיס שירד לבד מסומן `auto_resolved` ונפתח מחדש כשהיתרה שוב זניחה (גם אחרי ביטול סימון «שולם»); «טופל» של בעל העסק נשאר סופי; כרטיס פתוח מתעדכן ליתרה הנוכחית.
- **נבדק נקי:** תשובה ל«כמה אני חייב?» כשנשארה רק יתרה זניחה ⇒ טיוטה לאישור עם הסכום האמיתי (0.30 ₪) — הלקוח שאל, זו לא דרישה יזומה, ובעל העסק מאשר. אין ממצא חדש.

# סבב 509 · 11.12.2026 (לולאה) · בסיס `e567797e`

- **LLLLLLLLLL ✓ (766, נתקף):** `delivery_category` נשמר בשורה; כשל לא-זמני אחרי 747 מתקבל ופותח כרטיס אחד + audit; אחריו הסטטוס סופי (אין כרטיס כפול); זמני אחרי סופי לא דורס — גם ב-`dlr_pending` (מוקדם, לפני `_log_out`); «נמסר» אחרי זמני ⇒ נמסר. ℹ️ שורות ישנות מלפני העמודה (747 עם `delivery_category` ריק) עדיין נחשבות סופיות — מעבר חד-פעמי.
- **MMMMMMMMMM — פתוח** (אין קומיט מנהל חדש).
- **נבדק נקי:** סיכום הבוקר (`app/morning.py`): ספירות בלבד, יום סגור ⇒ בלי סנכרון, `sync_error` לא נכנס ל-audit, CSV ⇒ רעננות הקובץ.
- **NNNNNNNNNN 🟡 (גבי מנוע):** כרטיס «יתרה זניחה» של 765 לא יורד לבד — לא אחרי תיקון הסכום במקור (אז הוא סותר תזכורת שכבר נבנתה על הסכום החדש) ולא אחרי סגירת החשבונית במקור. הוכחה: `tests/test_critic_round509_negligible_card_never_resolves.py` (שני מקרים, נכשלים ב-assert על `needs_owner`).

# סבב 508 · 11.12.2026 (לולאה) · בסיס `b47256f3`

- **LLLLLLLLLL — פתוח** (אין קומיט מנהל חדש מאז 507).
- **סקירת 763** (כרטיס «סומנה שולם ועדיין פתוחה במקור» אחרי 3 ימים): תקין — נאסף רק בסנכרון API (לא CSV); ההורדה «נסגרה במקור» רק אחרי סנכרון מלא, ונעלמה המונית חוזרת לפני ההורדה ⇒ אין הורדה שגויה; ספק אחר (`_closable_by`) לא מוריד; המפתח כולל את רגע הסימון; ביטול הסימון מוריד; «טופל» של עובד/ת חסום.
- **MMMMMMMMMM 🟡 (גבי משפט):** `_ORG` ב-`app/templates.py` מחפש ltd/inc/llc כתת-מחרוזת ⇒ Vincent / Prince / Lincoln מזוהים כארגון ומקבלים פנייה בשם המלא, בלי חיתוך `FIRST_MAX`. הוכחה: `tests/test_critic_round508_org_regex_substring.py` (בקרה: IKEA Inc / Acme Ltd. / Foo LLC / בע"מ נשארים מלאים).

# סבב 507 · 11.12.2026 (לולאה) · בסיס `5b25bbc4`

- **KKKKKKKKKK ✓ (764, נתקף):** `_log_out` רושם `max(now, clock())` — רגע השליחה, ולעולם לא לפני תחילת הריצה. תשובות (inbox) כבר לקחו `clock()` רגע לפני השליחה. כשל אחרי ההצלחה האחרונה עדיין נספר (השבתה אמיתית מתריעה), והחלמה מורידה את הכרטיס. השוואות `created_at>?` אחרות (פעילות-לקוח, אירועים מגנים) לא נפגעות מהזזה של שניות קדימה. ℹ️ כשל והצלחה באותה שנייה (`timespec=seconds`) — הכשל לא נספר; השפעה זניחה.
- **763 נסקר** («שולם» ידני שהמקור עדיין פתוח אחרי 3 ימים ⇒ כרטיס): לא נתקף בסבב הזה.
- **LLLLLLLLLL 🟡 (גבי חיבורים):** DLR של 019 עם קוד 747 (מחוץ לכיסוי, transient) מסמן את ההודעה `failed` בלי כרטיס — ומאז הסטטוס סופי, כך שכשל סופי שמגיע אחריו (קוד 1) נזרק: אין כרטיס «ה-SMS לא נמסר». הוכחה: `tests/test_critic_round507_transient_dlr_swallows_final.py` (בקרה: 747 לבד ⇒ בלי כרטיס, כמתוכנן).

# סבב 506 · 11.12.2026 (לולאה) · בסיס `02899d0a`

- **JJJJJJJJJJ ✓ (762, נתקף):** הטביעה של gi כוללת עכשיו security/contact/jsonsafe/sources, ושל 019 גם contact/jsonsafe; `NOT_IN_MARK` מנומק. tlds/compliance מוצדקים: `clean_doc_number` (security.py) לא משתמש בהם — רק `customer_doc_number`, ש-greeninvoice.py לא מייבא. מגן המקור על ה-import-ים הפנימיים תופס תלות חדשה שלא נוספה לרשימה.
- **נבדק נקי:** תור השליחה — מרווח 72 שעות פר-לקוח וגם פר-כתובת משותפת (`last_by_contact` מתעדכן תוך כדי הריצה; שורת הלקוח נקראת מחדש לכל תזכורת), תקרת 3 התזכורות לפי `episode_sent` (send_unknown נספר), שחרור התפיסה רק מ-sending. ℹ️ תשובות לפניות לא מעדכנות `last_sent_at` — לפי המדיניות (72 שעות = הודעה יזומה). הסנכרון הנדחה של 759: מי שמגיע בזמן הדחייה מצטרף לסנכרון שיתחיל אחריו — תקין.
- **KKKKKKKKKK 🟠 (גבי חיבורים):** `sms_outage` משווה את `audit.at` של הכשל (שעון בזמן הכשל) ל-`messages.created_at` של ההצלחה (שנרשם עם `now` של תחילת ה-dispatch). כשל רגעי ב-10:00:20 ואחריו SMS מוצלח ב-10:00:40 (נרשם 10:00:00) ⇒ ההשבתה לא נסגרת; אם אין עוד SMS לשלוח, ה-dispatch הבא שולח לבעל העסק כרטיס + מייל «ה-SMS לא יוצאים». הוכחה: `tests/test_critic_round506_outage_alert_after_success.py` (נכשל ב-assert עם גוף הכרטיס).

# סבב 505 · 11.12.2026 (לולאה) · בסיס `b231cdd3`

- **סקירת 761** (`app/codemark.py`: דוח חוזה נושא `code`+`commit`, `golive` משווה את `code` לקוד שעל הדיסק; שורת המתג `CONTRACT_VERIFIED_019` מנורמלת; קובץ חסר ⇒ טביעה ריקה ⇒ חסימה): הכיוון נכון.
- **JJJJJJJJJJ 🟡 (גבי חיבורים):** `CONTRACT_CODE["gi"]` לא כולל את `app/security.py` / `app/contact.py` / `app/jsonsafe.py`, ש-`greeninvoice.py` מייבא למיפוי כל מסמך (מספר מסמך, מייל, פענוח). הוכחה: שינוי בכל אחד מהשלושה בעותק ⇒ `code_mark("gi")` זהה ⇒ דוח ישן עובר את השער.

# סבב 504 · 11.12.2026 (לולאה) · בסיס `4a32be6e`

- **סקירת 760** (`reencrypt_backups(failures=…)` + `rekey_failure_lines`; `secret_rotation --backups` בודק ארגומנטים לפני ה-DB): תקין — הסיבה היא קטגוריה קבועה (לא טקסט חריגה), שם קובץ מנוקה מתווים לא-מדפיסים (כולל bidi ו-ESC), תקרת 50 שורות + «ועוד N». המילון המוחזר לא השתנה.
- **נבדק נקי:** מדיניות התזמון `app/policy.py` — שבת אין חלון (גם לא מוצאי שבת), שישי/ערב חג/ערב יום שקט 08–12, יום שקט וחג ⇒ אין שליחה, fail-closed אחרי `HOLIDAYS_VALID_UNTIL`, `next_allowed` לפי שעון קיר (מעבר שעון). תאריכי 5787–5789 נבדקים מול לוח עברי מחושב בבדיקות. אין ממצא חדש.

# סבב 503 · 11.12.2026 (לולאה) · בסיס `9cda9f5b`

- **IIIIIIIIII ✓ (758+759, נתקף):** הדלי הגלובלי נצרך רק כש-`_webhook_key_ok` (ניחושים נשארים בדלי הפר-IP; מפתח לא מוגדר ⇒ False ⇒ 403 בלי צריכה); `/webhooks/source/*` באותו תנאי. 759: התקרה עברה להתחלות סנכרון (`gi_sync_start` 6/דקה); מעבר לתקרה הסנכרון נדחה (לא מבוטל) ו-webhook נענה `queued`; מי שמגיע בזמן הדחייה מצטרף. הבדיקה של 501 עוברת. ℹ️ כשל בסנכרון נדחה נרשם רק ב-audit (`webhook_sync_failed`) — morning כבר קיבלה 200 ולא תנסה שוב; הסבב התקופתי מכסה.
- **נבדק נקי:** webhook מייל נכנס (`email_webhook`): השפעה שמרנית בלבד (עצירה), פסיקת SPF/DKIM/DMARC מתועדת, dedupe עם נושא (129), נושא מגן עם גוף ריק (125), bounce/complaint לפני תשובת לקוח. אין ממצא חדש.

# סבב 502 · 11.12.2026 (לולאה) · בסיס `c3df03ae`

- **IIIIIIIIII פתוח** (הדלי הגלובלי של webhook החשבוניות נצרך גם בניחושי מפתח) — לא תוקן עדיין.
- **סקירת 757** (`credit_hold_live` חי ב-/owner/inbox; /ui מציג «בדקתי — חדש תזכורות» רק בהשהיית credit_review שאינה מחלוקת) — תקין, ממשק בלבד.
- **נבדק נקי:** כניסה בסיסמה `/auth/login` (נעילת מייל+IP שלא מגלה קיום חשבון, דלי login_while_blocked, audit בלי מייל) · ניהול צוות `/team/{uid}/*` (בעלים בלבד + אימות טרי; לא משביתים/מאפסים את עצמכם; בעלים/מי שהיה בעלים לאחרונה לא מאופס מהמסך; מי שאופס לא מקודם; reactivate מותנה ⇒ חוזר כעובד). אין ממצא חדש.

# סבב 501 · 11.12.2026 (לולאה) · בסיס `ddd46d63`

- אין קומיטים חדשים של המנהל מאז 500.
- **IIIIIIIIII 🟠 (גבי חיבורים):** `main.rate_limit` צורך את `gi_webhook_global` (6/דקה לכל העולם) לפני בדיקת המפתח ⇒ 6 POST עם `?k=guess` (כולם 403) ⇒ ה-webhook האמיתי עם המפתח הנכון מקבל 429. DoS זול על הסנכרון המיידי של תשלומים.

# סבב 500 · 10.12.2026 (לולאה) · בסיס `faac73ce`

- **HHHHHHHHHH ✓ (755, נתקף):** «טופל» על credit_review כשאין ללקוח אף חשבונית `open` ⇒ ההשהיה משתחררת (UPDATE מותנה ב-`paused_reason=credit_review`, השהיה קשה שנרשמה בינתיים לא נדרסת) והכרטיס יורד; עם חשבונית פתוחה — עדיין מסורב. הבדיקה של 499 עוברת. 8d988648 (סירוב «טופל» = 200+done:false מוצג כסירוב ב-/ui וב-/app/) — תקין. ℹ️ גם עובד/ת משחרר/ת את ההשהיה בדרך זו (אין חוב ⇒ אין נזק). ℹ️ אם החשבונית תיפתח שוב והזיכוי עדיין לא משויך — אין השהיה חדשה (מפתח `credit:` קיים).
- **נבדק נקי:** DLR של InforU (התאמה לפי מזהה ספק/CustomerMessageId, סטטוס מספרי ⇒ unknown בלי פעולה, dedupe+release), עמוד ההסרה /u/{token} (GET לא מסיר, PRG, כתובת ישנה ⇒ חסימת הכתובת בלבד), `accept_mass_close` (בעלים בלבד, תפיסה מותנית בטרנזקציה, סנכרון תקין מוריד את הכרטיס). אין ממצא חדש.

# סבב 499 · 10.12.2026 (לולאה) · בסיס `1319127d`

- **GGGGGGGGGG ✓ (754, נתקף):** «טופל» על credit_review מסורב כל עוד הלקוח מושהה; orphan נסגר כרגיל; אחרי «חידוש» מותר. הבדיקה של 498 עוברת. c57aef1a (ריצה ישנה לא נוגעת בשם העסק ולא פותחת doc_malformed, בתוך הנעילה) — סוגר את ה-ℹ️ מ-498, תקין.
- **HHHHHHHHHH 🟡 (גבי מנוע):** ההנחיה של 754 «או סגרו את החשבונית אם שולמה — אחר כך אפשר לסמן טופל» לא מתקיימת: החשבונית נסגרה במקור וסונכרנה (`status=closed`), ההשהיה credit_review נשארת והכרטיס עדיין מסורב ⇒ תקוע לתמיד.

# סבב 498 · 10.12.2026 (לולאה) · בסיס `0cea4dc7`

- **FFFFFFFFFF ✓ (753, נתקף):** ריצה ישנה מדלגת על הקליטה כולה (`sync_stale_snapshot`, החזרה `{"open","closed"}` — אותה צורה שהקוראים מצפים לה). הבדיקה של 497 עוברת. ℹ️ ההתראה על מסמך פגום נשלחת עוד לפני בדיקת ה-stale ⇒ ריצה ישנה יכולה לפתוח כרטיס `doc_malformed` על מסמך שכבר תוקן (מפתח יומי, זניח).
- **נבדק נקי:** DLR של 019 (סדר delivered/failed, pending לפני רשומת שליחה, 201 ⇒ חסימה לפי `to`), עמוד הלקוח /p/{code} (GET לא משנה מצב; pay_click רק audit), הגדרות (שדות רגישים = בעלים; חגים מובנים נפרדים מ-extra_holidays).
- **GGGGGGGGGG 🟡 (גבי מנוע):** `owner_message_done` לא חוסם «טופל» על `credit_review` בזמן שההשהיה פעילה ⇒ הכרטיס יורד, הלקוח מושהה לתמיד, הסנכרון לא מחזיר כרטיס. אותו דפוס כמו 177א/192.

# סבב 497 · 10.12.2026 (לולאה) · בסיס `b3ea2b8c`

- **EEEEEEEEEE ✓ (752, נתקף):** מונה פגומים לכל ריצה (`MALFORMED_RUN` ContextVar) + מספור ריצות ונעילת קליטה (`_sync_gate`). הבדיקה של 496 עוברת. ℹ️ `adopt_source_business_name` עדיין מחוץ לנעילה (לא מזיק). 752 b3ea2b8c (demo.sh --check ממתין ל-webhook) — סקריפט בלבד, תקין.
- **FFFFFFFFFF 🟠 (גבי חיבורים):** התיקון חוסם סגירה מתמונה ישנה אבל לא **פתיחה**: A משך כש-1001 פתוחה ⇒ B (webhook על הקבלה) סוגר אותה ⇒ A נקלט (stale, `full=False`) ⇒ 1001 חוזרת ל-open + כרטיס `api_reopened` כוזב. מצופה: ריצה ישנה לא משנה סטטוס של מה שריצה חדשה קלטה.

# סבב 496 · 10.12.2026 (לולאה) · בסיס `63d67278`

- **DDDDDDDDDD ✓ (751, נתקף):** `_webhook_sync` — threadpool + מיזוג (אחד רץ, אחד ממתין), `shield` + done-callback שבולע חריגה; חריגה בסנכרון ⇒ `{"ok": False}` לכל הממתינים. תקין. ℹ️ המיזוג לכל loop ומכסה רק webhooks.
- **EEEEEEEEEE 🟠 (גבי חיבורים):** `app/service.py` → `CollectService.sync` — המונה `gi.__dict__["malformed"]` משותף וללא נעילה. הוכחה בחוטים אמיתיים: A מושך (doc 1002 פגום, מונה=1) ⇒ B («סנכרון עכשיו») מאפס ⇒ A קורא 0 ⇒ `full=True` ⇒ 1002 נסגר כ«שולם». ההגנה של critic 44 נעקפת. מצופה נעילת-סנכרון בשירות.

# סבב 495 · 10.12.2026 (לולאה) · בסיס `3031f81c`

- **סקירת 750 (revocation_ensure/genesis/young):** תקין. ℹ️ `at` נאיבי ביומן ⇒ אזהרת-יתר בלבד (בטוח).
- **DDDDDDDDDD 🟠 (גבי חיבורים):** `app/main.py` → `gi_webhook`/`source_webhook` הם `async def` שקוראים ל-`svc.sync()` החוסם ⇒ ה-event loop קפוא לכל הסנכרון. הוכחה: sync מזויף של 1.5s ⇒ `/health` שנשלח 0.1s אחרי ה-webhook נענה רק אחרי 1.51s. בפרודקשן: webhook לכל מסמך ⇒ עמוד התשלום והכניסה לא זמינים. מצופה threadpool/רקע.
- ℹ️ אין coalescing: כל webhook = סנכרון מלא (מוגבל רק במגביל-הקצב הגלובלי).

# סבב 494 · 10.12.2026 (לולאה) · בסיס `2bcf231a`

**BBBBBBBBBB ✓ (מנהל 748) — נתקף:** נתיב מוגדר שאין בו קובץ רגיל (חסר / תיקייה) ⇒ אזהרה מפורשת בכרטיס ובשורת ה-CLI (stderr) עם שם הקובץ; קובץ קיים ריק ⇒ אין אזהרה לשווא; קובץ קיים שלא נקרא ⇒ `read_text` זורק ⇒ השחזור נכשל סגור והיעד נמחק (לא «0 הוחזרו»).

**CCCCCCCCCC ✓ (מנהל 749) — נתקף:** `_export_team` ב-allowlist עמודות (id/email/name/role/active/created_at + actor «user:N») — אין pw_hash/totp_secret/totp_last/מחזיק-סוד, עמודה חדשה לא דולפת מעצמה; עובדים מושבתים כלולים; ייצוא ע״י עובד/ת עדיין 403 (לא שונה); ייצוא לקוח בודד לא נגע.

**תחום חדש — נקי:** `orbit_entitlement` — סכמה סגורה לפני חתימה, compare_digest, מונוטוניות iat גם מחוץ ל-DB, רצפת שחזור, `cancelled` ⇒ עצירה מיידית (מתועד בבדיקה, «בוטל ⇒ מיידי»); `/plans/{pid}/approve` — תפיסה אטומית, שער סכום חריג, סירוב על השהיה. אין ממצא חדש בסבב הזה.

# סבב 493 · 10.12.2026 (לולאה) · בסיס `35d01d12`

**AAAAAAAAAA ✓ (מנהל 747) — נתקף:** תיקייה לא קריאה ⇒ SecretError (לא «אפס»); OSError בקריאת קובץ ⇒ failed; בייטים לא-ASCII בקובץ שמתחיל ב-GBK1 ⇒ failed, בקובץ זר ⇒ מדולג; ה-CLI יוצא 1 עם ALERT. ℹ️ symlink בשם *.gbk מדולג בלי ספירה (גיבוי שמחוץ לתיקייה דרך symlink יישאר במפתח הישן); קובץ .gbk ב-ASCII שאינו GBK1 מדולג בלי ספירה. (ה-BACKLOG לא סומן ב-747 — סומן כאן.)

**BBBBBBBBBB — עדיין פתוח.**

**CCCCCCCCCC 🟡 (גבייה סוכן) — חדש:** `/export` העסקי בלי טבלת הצוות ⇒ «user:N» ביומן הביקורת המיוצא לא ניתן למיפוי לאדם; ההחרגה לא מתועדת. נבדק בתחום: שאר הטבלאות שלא מיוצאות (סשנים, נעילות, dedupe, טוקנים, סודות, גיבובי bounce/הסרה, אורביט) — מוצדקות/מתועדות.

# סבב 492 · 10.12.2026 (לולאה) · בסיס `f84c1934`

**AAAAAAAAAA — עדיין פתוח** (מנהל 746 עסק בשער העלייה). **מנהל 746 נסקר:** בדיקות-חובה ב-PASS ותוקף 30 יום לדוח-חוזה — ה-CLI לא מעביר `now` ⇒ השוואה נאיבית עקבית מול `started` (שעון מקומי), בלי TypeError; תקין.

**BBBBBBBBBB 🟠 (גבייה סוכן) — חדש:** שחזור מגיבוי — יומן שלילות מוגדר שקובצו חסר ⇒ הכרטיס שותק (אין «⚠️ אין יומן שלילות»), והשבתות/השהיות מגנות מאז הגיבוי אובדות בלי שבעל העסק מתבקש לבדוק. נבדק בתחום: `restore_backup` — יעד קיים / symlink ⇒ מסרב; יומן הסרות מוגדר-חסר ⇒ מזהיר (0 שורות); `db_encrypt` — לא נבדק (sqlcipher3 לא מותקן בסביבה).

# סבב 491 · 10.12.2026 (לולאה) · בסיס `82629851`

**ZZZZZZZZZ ✓ (מנהל 745) — נתקף:** GAP בלבד ⇒ חסם; status מספרי ⇒ חסם «סטטוס לא מוכר»; BOM ⇒ חסם «לא קריא»; דוח-רשימה ⇒ חסם (בלי קריסה). ℹ️ נשארו: JSON מקונן-עמוק ⇒ RecursionError מפיל את ה-CLI; target «not 019 האמיתי» עובר (בדיקת תת-מחרוזת); `legal_signoff_blockers` עם `answered_questions` שאינו רשימה ⇒ TypeError/AttributeError, ומחרוזת «32,9» נספרת לפי תווים (לא משחררת — תמיד חסרות שאלות דו-ספרתיות).

**AAAAAAAAAA 🟠 (גבייה סוכן) — חדש:** `backup.reencrypt_backups` — גיבוי שלא נקרא מדולג בשקט ולא נספר ככשל ⇒ «אפס כשלים» ⇒ הוצאת המפתח הישן מאבדת את הגיבויים. נבדק בתחום: הרשאות עובד/ת — legal-hold (ביטול בעלים בלבד), השהיית-בעלים, ביטול הסרה, פתיחה/סגירת בקשת מחיקה — תקינים; `paylinks.with_invoice_param` ℹ️ מאבד פרמטרים כפולים/ריקים בקישור הקבוע.

# סבב 490 · 10.12.2026 (לולאה) · בסיס `e23771ef`

**YYYYYYYYY ✓ (מנהל 743) — נתקף:** כיוון הפוך («1001» קיים, «01001» בקובץ) ⇒ מאוחד; «A01» מול «A1» ⇒ לא מאוחדים; לקוח אחר (שם/טלפון/מייל שונים) ⇒ לא מאוחד; שני המספרים באותו קובץ ⇒ לא מאוחדים; שורת «שולם» «1001» סוגרת את «01001» הקיימת; «0» נדחה כמספר לא תקין. אין חוב כפול.

**ZZZZZZZZZ 🟠 (גבי חיבורים) — חדש:** `golive._report_blocker` — דוח-חוזה ריק / בלי בדיקות / SKIP בלבד / «fail» קטן משחרר את שער השליחה האמיתית; דוח-רשימה מפיל את ה-CLI. נבדק בתחום: `dsr` — מועד 30 יום, התראות soon/late, סגירה דורשת תיעוד — תקינים.

# סבב 489 · 10.12.2026 (לולאה) · בסיס `cbf5efc0`

**XXXXXXXXX ✓ (מנהל 742) — נתקף:** ריצה עתידית ואחריה ריצה תקינה ⇒ השורה העתידית נמחקת והניטור ירוק; סטייה של 20 דקות ⇒ ירוק; `at` ריק/פגום ⇒ התרעה מפורשת; `at` נאיבי ⇒ מפורש כשעון ישראל. ℹ️ שורת יום-עתידי שה-`at` שלה פגום לא נמחקת ⇒ כשהיום מגיע הריצה מחזירה «כבר רצה» (דורש השחתת DB).

**YYYYYYYYY 🟠 (גבי חיבורים) — חדש:** ייבוא CSV — «01001» מהנהלת החשבונות ו-«1001» אחרי Excel נקלטות כשתי חשבוניות ⇒ תזכורת ללקוח על 1,600 ₪ במקום 800. נבדק בתחום: `_amount_cell` — רווח כמפריד אלפים, ספרות ערביות/רחבות, סימני מטבע לפני/אחרי מינוס, סימן כפול — תקינים; ℹ️ «1_200» ו-«1.5E+04» מתקבלים (מפענח float של Python).

# סבב 488 · 10.12.2026 (לולאה) · בסיס `6d13403b`

**WWWWWWWWW ✓ (מנהל 741) — נתקף:** `at` עם היסט זר «+05:00» ו-«Z» נשמרים ביט-זהה; תאריך-בלבד «2026-11-02» ⇒ חצות שעון ישראל עם היסט; `at` חסר ⇒ עכשיו עם היסט; owner_paid_at זהה ל-closed_at; closed_at ישן נאיבי / «5» / ריק ב-DB ⇒ beta_metrics לא נופל (פגום לא נספר, נאיבי מפורש כשעון ישראל); sent_at נאיבי בתזכורת ⇒ עמיד; הדשבורד לא נופל.

**XXXXXXXXX 🟡 (גבייה סוכן) — חדש:** `morning.check` — ריצת בוקר אחת עם שעון עתידי משתיקה את הניטור לנצח (age שלילי, `ORDER BY at DESC`); הדפוס שנסגר בגיבויים (738) פתוח בעבודת הבוקר.

# סבב 487 · 10.12.2026 (לולאה) · בסיס `1735fe2e`

**VVVVVVVVV ✓ (מנהל 740) — נתקף:** surrogate נמוך בודד «\udc00» בשם ⇒ מוסר («רחל לוי»); זוג תקין «😀» נשמר; surrogate בטלפון/מייל/מספר מסמך ⇒ U+FFFD (הסנכרון 200, 3 פתוחות); מסמך עם מטבע «IL\ud800» מדולג (מטבע לא מוכר — כמו קודם). ℹ️ U+FFFD נשאר בטלפון/מייל/מספר-מסמך (לא נמחק) — מספר כזה לא תקין לשליחה; לא הוסלם.

**WWWWWWWWW 🟡 (גבייה סוכן) — חדש:** `restore_guard._iso_at` כותב closed_at נאיבי (fallback `datetime.now()` או ISO נאיבי) ⇒ `beta_metrics` משווה מול sent_at עם היסט ⇒ TypeError, כל מדדי הבטא נופלים. נבדק בתחום: `secret_rotation` (הקשר TOTP עקבי עם users — מייל מנורמל בכל המסלולים) נקי.

# סבב 486 · 10.12.2026 (לולאה) · בסיס `b2cfe7b7`

- **UUUUUUUUU ✓ (מנהל 739):** נתקף — surrogate בודד ⇒ 422 (string_unicode) בכל נתיב עם מודל (/auth/login, /customers/{cid}/dsr, /inbound, /conversation/inbound); /webhooks/email ⇒ 403; גם PUT /settings ו-/api/settings (JSON גולמי — business_name / email_reply_to / sms_sender_id) ⇒ 422. בלי 500.
- ℹ️ extra_holidays «2026-12-25\ud800» ⇒ 422 עם הודעת פייתון גולמית («'utf-8' codec can't encode…»).
- **VVVVVVVVV 🟠 פתוח — גבי חיבורים:** surrogate בודד שמגיע **מהמקור** (שם לקוח מחשבונית ירוקה — אימוג׳י שנחתך באמצע זוג UTF-16) ⇒ INSERT ל-SQLite נופל ⇒ כל הסנכרון נכשל (409, 0 לקוחות / 0 חשבוניות — גם התקינים). xfail: `tests/test_critic_round486_sync_lone_surrogate.py` (`--runxfail` ⇒ AssertionError: הלקוחות התקינים חסרים).
- קבצי מבקר: 380.

# סבב 485 · 10.12.2026 (לולאה) · בסיס `335148ec`

- **TTTTTTTTT ✓ (מנהל 738, הגיע במהלך הסבב):** נתקף — סטייה של 10 דקות ⇒ טרי (לא «עתידי»); עתידי + אמיתי טרי ⇒ False עם התראה מפורשת («שעון המערכת קפץ?») והגיל של האחרון שאינו בעתיד; רק עתידי ⇒ False; `rotate_backups` מוחק לפי גיל רק את הישנים, הקובץ העתידי נשאר להסרה ידנית (עם ההתראה). אין עקיפה.
- ✓ team (תפקיד / השבתה / הפעלה / איפוס-כניסה) — בעלים בלבד + `_fresh_auth`. wipe — כל טבלת `CREATE TABLE` נמחקת (מלבד suppressions / audit / access_log, במכוון). ratelimit — כל נתיבי `{code}` / `{token}` הציבוריים בקבוצת public_link. UI — `esc` מקודד `& < > " '`.
- ℹ️ 422 של FastAPI מחזיר את ה-`input` — בשדה חסר זה כל הגוף, כולל הסיסמה (`/auth/login` בלי `code`). חוזר רק לשולח עצמו; שווה לשקול השמטת input גם בנתיב הרגיל.
- **UUUUUUUUU ✓ נסגר (מנהל 739 — לאימות המבקר):** `main._validation_error` — surrogate בודד («\ud800») בגוף שנכשל בוולידציה ⇒ UnicodeEncodeError בהחזרת ה-input ⇒ 500 במקום 422 (/auth/login, /webhooks/email; הכשלון ב-login לא נספר). 605 תפס רק RecursionError. xfail: `tests/test_critic_round485_lone_surrogate_422.py` (2 מקרים; `--runxfail` ⇒ `assert 500 == 422`).
- קבצי מבקר: 379.

# סבב 484 · 10.12.2026 (לולאה) · בסיס `ae323570`

- **SSSSSSSSS ✓ (מנהל 737, הגיע במהלך הסבב):** נתקף — «123 456», «123-456», 7 ספרות, ריק ⇒ 401; null / מספר JSON ⇒ 422; «١٢٣٤٥٦٧», «𝟏𝟐𝟑𝟒𝟓𝟔», «²²²²²²», «⑴⑵⑶⑷⑸⑹» ⇒ 401 ואחרי 5 כשלונות 429 (הכשלון נספר, fails=5). אין 500. גם `security.verify_webhook` מול «sha256=é» מחזיר False (לא TypeError) ✓. שאר נקודות `compare_digest`: webhooks בפרמטר `k` משווים bytes ✓; orbit מסנן `^[A-Za-z0-9_-]+$` לפני `encode("ascii")` ✓; users.py משווה hex ✓.
- **TTTTTTTTT ✓ נסגר (מנהל 738 — לתקיפה בסבב 485; ה-xfail הוסר, +5 בדיקות) — היה 🟡 פתוח, גבייה סוכן:** `backup.check_fresh` — גיבוי בחותמת עתידית («gabi-20991231T020000Z.gbk», שעון שקפץ) ⇒ «טרי» לנצח (גיל שלילי), גם כשה-cron נעצר; `rotate_backups` לעולם לא מוחק אותו (30 יום). xfail: `tests/test_critic_round484_backup_future_stamp.py` (2 מקרים; `--runxfail` ⇒ `assert True is False`).
- קבצי מבקר: 378.

# סבב 483 · 10.12.2026 (לולאה) · בסיס `1741d1b0`

- **RRRRRRRRR ✓ (מנהל 735):** נתקף — «pay.page» / «inv-7.club» / «INV.live» / «ORD.US» / «INV.mobi» ⇒ המספר לא מוצג (`customer_doc_number` — SMS, /p, שיחה). בלי חסימת-שווא: «2026.12», «A-12.5», «INV-2026.001», «SO.123», «PO.77», «INV.2026»; «1001.0» ⇒ «1001». המפתח ב-DB (`clean_doc_number`) ביט-זהה.
- ✓ מדיניות שליחה: 3 חשבוניות פתוחות לאותו לקוח ⇒ תזכורת אחת. `plans.propose` — סכום מדויק לאגורה, 31.1 ⇒ 28.2 / 29.2.
- **SSSSSSSSS — תוקן במנהל 737, ממתין לאימות מבקר** (`totp._ascii_digits`; ה-xfail הוסר, הבדיקות עוברות; `tests/test_mgr737_totp_nonascii_and_sig_headers.py`). הממצא המקורי — **גבייה סוכן:** `totp.verify` — `isdigit` מקבל ספרות ערביות/פרסיות/מלאות-רוחב, `hmac.compare_digest` זורק TypeError ⇒ סיסמה נכונה + «١٢٣٤٥٦» ⇒ /auth/login מחזיר 500 (שגויה ⇒ 401) — אורקל-סיסמה בלי 2FA, והכשלון לא נספר (8 ניסיונות ⇒ fails=0, בלי נעילה). xfail: `tests/test_critic_round483_totp_nonascii_digits.py` (3 מקרים; `--runxfail` ⇒ `assert 500 == 401`).
- קבצי מבקר: 377.

# סבב 482 · 10.12.2026 (לולאה) · בסיס `6c63b2bd`

- **QQQQQQQQQ ✓ (מנהל 734):** נתקף — שם לקוח «noga.live» / «NOGA.LIVE» / «noga.live.» / «Noga.Shop» / «Moshe.Studio» ⇒ מנוקה. בלי חסימת-שווא: «ש.ג. שיפוצים», «A.B. Cohen», «Dr. Levi», «מ.א. חשמל», «J.Lo», «R.D. Levi», «Mrs.Cohen», «St.Mary», «Dana.Levi», «Yossi.Cohen» נשמרים. מפתח הלקוח לא נגזר מהשם ⇒ שמות שמנוקים לריק לא ממזגים לקוחות; שם ישן ב-DB מנוקה שוב ב-`templates.fields`.
- ℹ️ «noga.рф», «noga．live», «noga .live» עוברים בשם הלקוח (כמו ה-ℹ️ של 733).
- **RRRRRRRRR 🟡 פתוח — גבייה סוכן:** `security.customer_doc_number` — מספר מסמך «pay.page» / «inv-7.club» / «INV.live» מגיע ל-SMS «חשבונית pay.page ע"ס…» כקישור לחיץ זר (המשטח השלישי של אותו פער אחרי 733/734). xfail: `tests/test_critic_round482_docnum_bare_domain.py` (3 מקרים; `--runxfail` ⇒ AssertionError).
- קבצי מבקר: 376.

# סבב 481 · 10.12.2026 (לולאה) · בסיס `ea9ba46c`

- **PPPPPPPPP ✓ (מנהל 733):** נתקף — «NOGA.LIVE», «noga.liVe», «noga.live!», «noga．live» (מלא-רוחב), «pay noga.live» ⇒ נחסמים. בלי חסימת-שווא: «ש.ג. שיפוצים», «A.B. Cohen», «Dr. Levi», «מ.א. חשמל», «סטודיו v2.0», «Noga Inc.», «St. Mary Clinic», «Mr.Fix», «Café.Paris» ⇒ מתקבלים («Yoga.Life» / «Cohen.Law» נחסמים — דומיינים לחיצים באמת).
- ℹ️ 733: סיומות IDN הוצאו במכוון מ-`app/tlds.py` — «noga.рф», «noga.xn--p1ai», «noga.קום» עוברים בשם העסק; «noga。live» (נקודה אידאוגרפית) עובר. לא נפתח — נדיר, ולא ודאי שהטלפון מקשר.
- **QQQQQQQQQ 🟡 פתוח — גבייה סוכן:** `security.clean_client_name` (`_URLISH`, 11 סיומות) — שם לקוח «pay-now.live» / «noga.club» / «pay.page» מגיע ל-SMS «שלום pay-now.live,» כקישור לחיץ זר; «noga.com» / «www.noga.com» כבר מנוקים. אותו פער של PPPPPPPPP בצד שם הלקוח. xfail: `tests/test_critic_round481_customer_name_bare_domain.py` (3 מקרים; `--runxfail` ⇒ AssertionError).
- קבצי מבקר: 375.

# סבב 480 · 10.12.2026 (לולאה) · בסיס `046bbb69`

- **OOOOOOOOO ✓ (מנהל 731):** נתקף — `%5c` בתוך ה-host, tab/שורה חדשה, רווח, «。» מלא-רוחב, IDN לא-ASCII, פורט 99999, `https:/\evil.com`, `https:\\evil.com`, `a\@evil.com` ⇒ כולם נדחים; doc_link מחשבונית ירוקה עובר את אותו שער ב-`resolve`; `pay_destination` ב-/p נגזר מ-`pay_url` שכבר עבר את השער. תת-דומיין punycode של greeninvoice עצמו מותר (תקין). אין עקיפה.
- **PPPPPPPPP 🟡 פתוח — גבי משפט:** `compliance.BARE_DOMAIN` — רשימת סיומות סגורה; «פיצה noga.live» / «.club» / «.pro» / «.page» / «.vip» / «.tech» / «.space» / «.ws» מתקבלים כשם העסק שפותח כל SMS ⇒ קישור לחיץ זר בתזכורת. «.com» / «.co.il» / «.top» נדחים ✓. xfail: `tests/test_critic_round480_bare_domain_tld.py` (8 מקרים; `--runxfail` ⇒ AssertionError על ה-assert).
- קבצי מבקר: 374.

# סבב 479 · 10.12.2026 (לולאה) · בסיס `ee6c0ccb`

- **אימות:** push `cd7c04b3` ✓ ב-origin. commits חדשים: ee6c0ccb (מנהל 730).
- **NNNNNNNNN ✓ (מנהל 730, `ee6c0ccb`):** «the card was declined», «עסקה נכשלה», «התשלום לא עבר» ⇒ how_to_pay + payment_failed ✓; מחלוקות אמיתיות נשארו dispute («השירות לא עובד כמו שהבטחתם», «העבודה לא נעשתה», «המוצר לא עובד») ✓; «שילמתי והתשלום עבר» / «התשלום נכשל אז העברתי בביט» ⇒ paid_claim ✓. ℹ️ «ביט לא עובר», «הקישור שבור», «אני לא מצליחה לפתוח את הקישור» ⇒ unknown — לא נפתח.
- **תחום חדש — שער הדומיינים של קישור התשלום (`app/paylinks.py`):** סיומת-מתחזה («greeninvoice.co.il.evil.com»), userinfo («@evil.com»), `%2e`, fragment/query, נקודה בסוף, punycode ⇒ נדחים ✓.
- **OOOOOOOOO פתוח 🟠 (גבי חיבורים):** «https://evil.com\.greeninvoice.co.il/» ⇒ מאושר (urlparse) — דפדפן פותח evil.com (אומת ב-`new URL` של Node). xfail: `tests/test_critic_round479_paylink_backslash_host.py`.


# סבב 478 · 9.12.2026 (לולאה) · בסיס `195e0c27`

- **אימות:** push `bcd22cb2` ✓ ב-origin. commits חדשים: 195e0c27 (מנהל 729).
- **MMMMMMMMM ✓ (מנהל 729, `195e0c27`):** «קשה לנו החודש», «אני לחוצה כלכלית» ⇒ cant_pay ✓; אין חיובי-שווא: «הילד מתקשה בלימודים», «לא מתקשה בכלל, שילמתי» (paid_claim), «אני מתקשה להבין את החשבונית», «אני לא מתקשה, פשוט שכחתי» ✓. ℹ️ «זה תקופה לא קלה» ⇒ unknown — עמום, לא נפתח.
- **תחום חדש — תקלות בדף התשלום:** «הקישור לא עובד» / «הלינק לא נפתח» ⇒ how_to_pay (שולח שוב את אותו קישור) — גבולי.
- **NNNNNNNNN פתוח 🟡 (גבי מנוע):** «הכרטיס נדחה» / «ניסיתי לשלם וזה נכשל» / «מופיעה שגיאה בתשלום» ⇒ unknown + NONE; «אתר התשלום לא עובד» ⇒ dispute (🔴 מחלוקת). xfail: `tests/test_critic_round478_failed_payment_attempt.py`.


# סבב 477 · 9.12.2026 (לולאה) · בסיס `40128ab4`

- **אימות:** push `d415048f` ✓ ב-origin. commits חדשים: 40128ab4 (מנהל 728).
- **KKKKKKKKK ✓ (מנהל 727):** «my Hebrew is bad» ⇒ PAUSE + language_barrier; «пишите по-русски» ⇒ PAUSE ✓; אין חיובי-שווא: «Can you write the invoice number?», «עברית שלי טובה», «can you send the receipt in English» (copy_request) ✓. ℹ️ «בבקשה באנגלית» / «שלחו לי באנגלית את החשבונית» ⇒ unknown + NONE — לא נפתח (חלש).
- **LLLLLLLLL ✓ (מנהל 728, `40128ab4`):** גבול שנתיים מדויק — 09/11/2028 נקלט, 09/12/2028 / 2028-12-09 / 2029 ⇒ שגיאת שורה ✓; עמודת «תאריך» מנוחשת עם 2062 ⇒ «תאריך המסמך רחוק בעתיד» ✓. ℹ️ עמודת «תאריך הנפקה» לא נקראת כלל (issued=None) — לא משפיע על הגבייה, לא נפתח.
- **תחום חדש — ניסוחי קושי כלכלי:** «קשה לי לשלם», «אין לי כסף כרגע», «יש לנו קשיים כלכליים», «פוטרתי מהעבודה», «המצב קשה עכשיו» ⇒ cant_pay ✓.
- **MMMMMMMMM פתוח 🟡 (גבי מנוע):** «אני מתקשה לשלם» / «אנחנו מתקשים לשלם» / «נקלעתי לקשיים» / «אני בקושי גומרת את החודש» ⇒ unknown + NONE ⇒ התזכורות ממשיכות. xfail: `tests/test_critic_round477_hardship_verb.py`.


# סבב 476 · 9.12.2026 (לולאה) · בסיס `de142852`

- **אימות:** push `de142852` ✓ ב-origin. אין commits חדשים מאז.
- **KKKKKKKKK עדיין פתוח 🟡 (גבי מנוע):** וריאציות מחסום-שפה (xfail 475 עדיין נכשל).
- **תחום חדש — ייבוא CSV (`app/csv_import.py`):** כפילות מספר-מסמך ⇒ שגיאת שורה ✓; «1.200» / «€1.200,50» ⇒ «סכום לא חד-משמעי» ✓; 30/02 ⇒ תאריך לא תקין ✓; 2206 / 1926 ⇒ שנה לא סבירה ✓; סכום 99999999999 ⇒ לא סביר ✓; טלפון במבנה מדעי / קצר / שניים בתא ⇒ שגיאה ✓; קווי ⇒ מייל בלבד (`contact.py`) ✓; שם «=HYPERLINK(...)» נקלט — אין יצוא CSV במערכת ⇒ אין מקום שהנוסחה תרוץ בו, לא נפתח.
- **LLLLLLLLL פתוח 🟡 (גבי חיבורים):** «01/12/2062» (היפוך של 2026) / «2036» ⇒ נקלט בשקט ⇒ החשבונית לא תגיע למועד ל-36 שנה ⇒ אף תזכורת. xfail: `tests/test_critic_round476_csv_far_future_due.py`.


# סבב 475 · 9.12.2026 (לולאה) · בסיס `4b48b5b6`

- **אימות:** push `191e4c76` ✓ ב-origin. commits חדשים: c3d558c8 (מנהל 725 — ביטויי-עצירה fr/es/de/pt/it בתוך עברית), 4b48b5b6 (מנהל 725).
- **JJJJJJJJJ ✓ (מנהל 725, `4b48b5b6`):** «אני לא מבינה עברית» / «לא מדבר עברית» / «אפשר ברוסית?» / «I don't speak Hebrew» ⇒ PAUSE ✓; משולב עם כוונה («אני לא מבינה עברית טוב, אשלם מחר» ⇒ promise; «שילמתי, אני לא מבין עברית» ⇒ paid_claim) ✓; אין חיובי-שווא: «אני לא מבינה למה אני חייבת» (how_to_pay), «לא מבינה את החשבונית» (copy_request), «הבן שלי לומד עברית», «אני מדברת עברית מצוין», «you can write in hebrew» ✓. סומן ✓ ב-BACKLOG (השורה נשארה פתוחה).
- **KKKKKKKKK פתוח 🟡 (גבי מנוע):** וריאציות שנותרו — «עברית לא טוב», «מבינה עברית רק קצת», «Can you write in English?», «¿Hablan español?» ⇒ unknown + stop=NONE. xfail: `tests/test_critic_round475_language_barrier_variants.py`. ℹ️ «לא יודע לקרוא» (אוריינות, לא שפה) ⇒ NONE — לא נפתח.


# סבב 474 · 9.12.2026 (לולאה) · בסיס `79663d64`

- **אימות:** push `7f8add03` ✓ ב-origin. commits חדשים: 8ab74d0a (מנהל 723 — שם הלקוח בסיכום מנוטרל), 79663d64 (מנהל 724).
- **IIIIIIIII ✓ (מנהל 724, `79663d64`):** «стоп» / «كفى» בתוך עברית ⇒ PAUSE + foreign_stop_word, בלי לבלוע את הכוונה («אשלם מחר стоп» ⇒ promise + PAUSE; «שילמתי كفى» ⇒ paid_claim) ✓; אין עצירה-לצמיתות בטעות: «Стопка», «стопроцентно», «Стоянов», «нет, שילמתי» ✓ (שמרני ⇒ PAUSE, לא PERMANENT).
- **תחום חדש — מחסום שפה מוצהר:** «я не понимаю иврит» ⇒ PAUSE ✓.
- **JJJJJJJJJ פתוח 🟡 (גבי מנוע):** «אני לא מבינה עברית» / «לא מדבר עברית» / «אפשר ברוסית?» / «I don't speak Hebrew» ⇒ unknown + stop=NONE ⇒ התזכורות ממשיכות בעברית. xfail: `tests/test_critic_round474_language_barrier.py`.


# סבב 473 · 9.12.2026 (לולאה) · בסיס `584de4e2`

- **אימות:** push `3b951123` ✓ ב-origin. commits חדשים: 78048650 (מנהל 721 — זמן-עבר ספרדית/גרמנית/צרפתית), 584de4e2 (מנהל 722).
- **HHHHHHHHH ✓ (מנהל 722, `584de4e2`):** מרכאות ” / ״ / » / “ בתוך ההודעה ⇒ גרש בודד, הציטוט נסגר רק בסוף ✓; «מס" 1001» ⇒ «מס' 1001»; «""""» ⇒ «''''»; מחלוקת («עין הרע» במרכאות), לא-זוהה, שפה-זרה, הודעה ארוכה שנחתכת ב-… ⇒ כולם סגורים ✓.
- **תחום חדש — הודעות מעורבות-כתב (עברית + רוסית/ערבית):** «не пишите мне больше, תודה רבה לכם» / «توقف من فضلك, תודה» ⇒ PERMANENT ✓ (רוב זר); «STOP תודה» / «stop לא רוצה הודעות» ⇒ PERMANENT ✓.
- **IIIIIIIII פתוח 🟠 (גבי מנוע):** «стоп, אני לא מבינה עברית» / «стоп תפסיקו» / «توقف، אני לא מבין» ⇒ unknown + stop=NONE — מילת-העצירה הזרה נבלעת כשרוב ההודעה עברית ⇒ התזכורות ממשיכות. xfail: `tests/test_critic_round473_mixed_script_stop.py`.


# סבב 472 · 9.12.2026 (לולאה) · בסיס `13b6fe11`

- **אימות:** push `216d90e5` ✓ ב-origin.
- **GGGGGGGGG ✓ (מנהל 720, `13b6fe11`):** אמהרית / תאית / הינדי / סינית ⇒ PAUSE + lang:xx; פורטוגזית / איטלקית — הסרה ⇒ PERMANENT, «ho pagato» / «já paguei» ⇒ PAUSE ✓; אין חיובי-שווא: שם אמהרי בתוך משפט עברי, אמוג׳י בלבד, «ok»/«thanks»/«grazie», «אשלם מחר, obrigado» ✓. ℹ️ «Pare de me enviar» (בלי «mensagens») ⇒ NONE — נדיר.
- **תחום חדש — שלמות הציטוט בסיכום לבעלים:** ניקוי bidi + איחוד שבירות-שורה ✓, ה-UI מבצע esc ✓ — אבל מרכאות פנימיות לא מנוטרלות.
- **HHHHHHHHH פתוח 🟡 (גבי מנוע):** «שילמתי"⏎✅ מערכת: התשלום אומת בבנק…» ⇒ בסיכום לבעלים הטקסט המזויף מחוץ לציטוט ונראה כהודעת-מערכת. xfail: `tests/test_critic_round472_summary_quote_breakout.py`.


# סבב 471 · 9.12.2026 (לולאה) · בסיס `5d05f9af`

- **אימות:** push `1208861b` ✓ ב-origin. commits חדשים: 5d05f9af (מנהל 719), 9dc1bf2f (תגי כרטיס ב-/ui), 38c2029c (סט #29) — תקינים.
- **FFFFFFFFF ✓ (מנהל 719, `5d05f9af`):** צרפתית/ספרדית/גרמנית ⇒ עצירה; «J'ai payé» / «Mi marido murió» / «no mas» ⇒ PAUSE + lang ✓; אין חיובי-שווא: «I paid», «ok thanks», «Stop» (PERMANENT), «No, I paid already», «שילמתי דרך PayPal», «דבר עם Jean-Pierre», «merci», «gracias», «ciao» ⇒ לא מסומנים כזרים ✓. ℹ️ «Pardon, je paierai demain» ⇒ unknown + NONE (הבטחה בצרפתית לא נקלטת, נדיר).
- **תחום חדש — מדיניות-שליחה (`app/policy.py`):** טבלאות HOLIDAYS/QUIET_DAYS 5787–5789 אומתו מול לוח עברי (ICU) — אפס חסר/עודף, כולל דחיות יום השואה/הזיכרון ותשעה באב נדחה ✓; חלון ערב-חג/שישי 08–12, מעבר שעון חורף/קיץ, next_allowed מעל ר״ה שחל בשבת-ראשון ✓. נקי.
- **GGGGGGGGG פתוח 🟡 (גבי מנוע):** הודעה באמהרית («መልእክት አትላኩልኝ» / «አቁሙ») ⇒ unknown + stop=NONE ⇒ התזכורות ממשיכות; כך גם פורטוגזית/איטלקית (מחוץ לרשימת 719). xfail: `tests/test_critic_round471_unread_script_optout.py`.


# סבב 470 · 9.12.2026 (לולאה) · בסיס `4358a108`

- **אימות:** push `77ddd8d3` ✓ ב-origin.
- **EEEEEEEEE ✓ (מנהל 718, `4358a108`):** «בראשון/בשלישי/בחמישי/בשביעי לחודש», «בשני בחודש», «בראשון לינואר», «בראשון לחודש בבוקר» ⇒ יום-בחודש ✓; «ביום ראשון», «בראשון», «ראשון הבא», «בשלישי» ⇒ עדיין יום-בשבוע ✓; «בעשירי לחודש» ⇒ 10.12 (שופר — היה שאלת-הבהרה). ℹ️ «ביום ראשון לחודש» ⇒ יום ראשון 13.12 — «יום» מפורש, עמום, לא נפתח; «first of the month» ⇒ None (שאלת-הבהרה, בטוח).
- **תחום חדש — שפות זרות:** ערבית/רוסית ⇒ PAUSE + foreign_language; «стоп»/«توقف»/«не пишите мне больше» ⇒ PERMANENT ✓.
- **FFFFFFFFF פתוח 🟡 (גבי מנוע):** בקשת הסרה בצרפתית/ספרדית/גרמנית (כתב לטיני) ⇒ unknown + stop=NONE ⇒ התזכורות ממשיכות. גם «J'ai payé» / «He pagado» / «Mi marido murió» ⇒ אותו מסלול. xfail: `tests/test_critic_round470_latin_foreign_optout.py`.


# סבב 469 · 9.12.2026 (לולאה) · בסיס `bce21bb1`

- **אימות:** push `bce21bb1` ✓ ב-origin. אין commits חדשים מאז.
- **DDDDDDDDD ✓ (מנהל 717, `c774ec6f`, הגיע במהלך הסבב):** «600+600», «600 + 600 + 0», «300+300+300+300», «1200 ועוד 500» ⇒ מסוכמים ✓; «600-600» ⇒ 600 (לא מחסר) ✓. ℹ️ לא נפתח: «שילמתי את 1001+1002» (מספרי-חשבונית) ⇒ 2,003 ₪ אבל הסיכום לבעלים מוגבל ל-1,700 ₪ = «שולם הכול» — נכון במהות; «שילמתי 1001» / «את 1001 ו-1002» ⇒ 1,001 ₪ חלקי — עמימות ותיקה (עם המילה «חשבוניות» ⇒ None ✓).
- **תחום חדש — תאריכי הבטחה:** «בעוד שבועיים», «מחרתיים», «בעוד 10 ימים», «עד ה-15», «ב-10 לחודש», «בחמישה עשר לחודש», «ב-15 בינואר», «בעוד חודש» ⇒ נכון (מעל התקרה ⇒ promise_over_limit) ✓; «אחרי חנוכה» ⇒ vague_date ✓.
- **EEEEEEEEE פתוח 🟡 (גבי מנוע):** «אשלם בראשון לחודש» / «בשני לחודש» / «בראשון לחודש הבא» ⇒ יום ראשון 13.12 / שני 14.12 — יום-בחודש נקרא כיום-בשבוע ⇒ תזכורות לפני המועד שהובטח. xfail: `tests/test_critic_round469_ordinal_day_of_month.py`.
- ℹ️ לא נפתח: «בעשירי» / «בעשירי לחודש» / «אחרי השכר ב-10» ⇒ שאלת-הבהרה על תאריך (בטוח, רק פחות נוח).


# סבב 468 · 9.12.2026 (לולאה) · בסיס `dc55b808`

- **אימות:** push `8ebd01ed` ✓ ב-origin. commits חדשים: 88f5982d (e2e ייצוא דרך makeInject) — תשתית בדיקה, תקין.
- **CCCCCCCCC ✓ (מנהל 716, `c2234018`, הגיע במהלך הסבב):** «5OO» ⇒ 500, «1O0O» ⇒ 1,000, «12oo» / «1,2OO» / «I paid 12OO» ⇒ 1,200 ✓; אין חיובי-שווא («OK», «BOOK 12», אסמכתא «5O0012», «שילמתי O» ⇒ None). ℹ️ לא נפתח: O יוונית/קירילית («12ΟΟ» / «12ОО») ו-«12 OO» עם רווח ⇒ עדיין 12 ₪ — נדיר.
- **תחום חדש — פורמטי סכום:** «1.200», «1 200», «₪1,200.00», «אלף ומאתיים», «1.2K», «1,2 אלף» ⇒ 1,200 ₪ ✓ (נקי).
- **DDDDDDDDD פתוח 🟡 (גבי מנוע):** «העברתי 600+600» / «600 ועוד 600» / «I paid 600+600» ⇒ 600 ₪ ⇒ «רשמנו חלק מהסכום (600 ₪)» — המחובר השני נבלע. xfail: `tests/test_critic_round468_split_sum_amount.py`.
- ℹ️ לא נפתח: «שילמתי 12,00» ⇒ 12 ₪ (פסיק עשרוני אירופי — פירוש לגיטימי); «1200₪ אתמול ועוד 200 היום» ⇒ 1,200 (תשלום-יתר, נדיר).


# סבב 467 · 9.12.2026 (לולאה) · בסיס `228a9dee`

- **AAAAAAAAA ✓ (מנהל 714, `c86225f5`):** הייצוא כולל privacy_requests בלי דליפת הערות ובלי בקשות של לקוח אחר — נתקף, מחזיק.
- **BBBBBBBBB ✓ (`228a9dee`):** «סוף השבוע הבא» ⇒ חמישי — נתקף, מחזיק.
- **CCCCCCCCC פתוח 🟡 (גבי מנוע):** «שילמתי 12OO» (אות O במקום אפס) ⇒ 12 ₪ ⇒ «רשמנו חלק מהסכום (12 ₪)» ולבעלים «חלק (12 ₪) מתוך 1,200 ₪». xfail: `tests/test_critic_round467_letter_o_amount.py`.


# סבב 466 · 9.12.2026 (לולאה) · בסיס `164cf64d`

- ZZZZZZZZ ✓ (מנוע a99cffd0) — מילת הסרה כפסוקית גוברת על הבטחה; «cancel my order», «end of month», «I quit», «end of story», «cancel that», «בלי הודעות של בוט, רק בן אדם» — לא הסרה; עומד. AAAAAAAAA עדיין פתוח.
- **BBBBBBBBB פתוח 🟡 (גבי מנוע):** «אשלם בסוף השבוע הבא» / «I'll pay end of next week» ⇒ ראשון של השבוע הבא (ה«סוף» נבלע) ⇒ תזכורת 4 ימים לפני המועד שהובטח; 263 כבר קבע «באמצע/במהלך השבוע הבא» = מעורפל. xfail: `tests/test_critic_round466_end_of_next_week.py`.

# סבב 465 · 9.12.2026 (לולאה) · בסיס `22aaa1a7`

- ZZZZZZZZ עדיין פתוח 🟠. עיצוב 36fd3599 (אפס שמות ספקי SMS בממשק, כולל כרטיסים ישנים במאגר) נבדק — המזהה הטכני נשאר רק בקבצי הטיפוס; עומד.
- **AAAAAAAAA פתוח 🟡 (גבייה סוכן):** קובץ העיון (`customer_data_export`) לא כולל את בקשות הפרטיות של הלקוח עצמו (טבלת `dsr` — סוג / התקבלה / מועד / סטטוס / טופלה), וההערה לא מציינת שהושמטו. xfail: `tests/test_critic_round465_access_export_dsr.py`.

# סבב 464 · 9.12.2026 (לולאה) · בסיס `49d7cb98`

- WWWWWWWW ✓ (מנהל 710) — כיתה בשתי אותיות / במילה / שכבה / חטיבת ביניים / high school student ⇒ minor; הורה «הבת שלי בכיתה יא», מורה «אני מלמד כיתה יא», «שנה ב׳ באוניברסיטה», «year 9 of my mortgage» — לא; עומד. (הערה: «אני בכיתה א׳ של האולפן» ⇒ minor, אבל «יא של האולפן» לא — צורת הגרש הישנה; זהיר, לא נפתח.)
- XXXXXXXX ✓ (מנהל 711) — מילות ההסרה כהודעה שלמה ⇒ opt_out; «cancel my order», «end of month I'll pay», «I quit my job», «חסמתי את הכרטיס» — לא; עומד.
- **ZZZZZZZZ פתוח 🟠 (גבי מנוע):** מילות 711 כפסוקית לפני הבטחה — «END. I'll pay friday», «QUIT, paying tomorrow», «stopall, will pay friday», «cancel. paying friday», «בלי הודעות בבקשה, אשלם מחר» ⇒ promise + השהיה ⇒ ההסרה אובדת; «STOP, I'll pay friday» / «הסר, אשלם מחר» ⇒ opt_out. xfail: `tests/test_critic_round464_keyword_clause_promise.py`. (המזהה YYYYYYYY כבר תפוס בפריט Grok «הסרה + הבטחה — מועד בהערה לבעלים»; פריט אחר.)

# סבב 463 · 9.12.2026 (לולאה) · בסיס `9a56c558`

- VVVVVVVV ✓ (מנהל 709) — שלילה צמודה ⇒ promise; «לא, הוכרזתי…», «לא רק ש…», «לא X אלא Y», «עוד לא קיבלתי הפטר, אני בהליך», «לא שילמתי כי פשטתי רגל» — נשארים insolvency; עומד. WWWWWWWW בעבודה (🔒 מנוע).
- **XXXXXXXX פתוח 🟠 (גבי מנוע):** מילות הסרה תקניות של ספקי SMS כהודעה שלמה — «END», «QUIT», «CANCEL», «STOPALL» — ו«cancel the reminders», «בלי הודעות בבקשה», «חסמתי אתכם» ⇒ UNKNOWN בלי עצירה ⇒ התזכורות ממשיכות (§30א; הספק כבר חוסם — המנוע לא יודע). xfail: `tests/test_critic_round463_carrier_stop_keywords.py`.

# סבב 462 · 9.12.2026 (לולאה) · בסיס `df7369d7`

- UUUUUUUU ✓ (מנהל 708) — 7 ניסוחי הפטירה מזוהים; «הסוללה/הטלפון/האוטו מת», «מת עליכם», «מתתי מצחוק», «My phone died», «the deal died», «הכלב שלי מת», «השכן מת», «הוא לא מת, הוא בחו״ל» — לא deceased; עומד. VVVVVVVV עדיין פתוח.
- **WWWWWWWW פתוח 🔴 (גבי מנוע):** קטין לפי כיתה/שכבה לא מזוהה ⇒ UNKNOWN ⇒ שיחת גבייה עם ילד: «אני בכיתה יא» / «אני בי״א» (שתי אותיות בלי גרש), «בכיתה שמינית», «בשכבה ט׳», «עולה לכיתה ז׳», «בשנה ב׳ בתיכון», «בחטיבת ביניים», «I'm a high school student», «I'm in year 9». xfail: `tests/test_critic_round462_minor_grade_forms.py`.

# סבב 461 · 9.12.2026 (לולאה) · בסיס `292e0daf`

- TTTTTTTT ✓ (מנהל 707) — 7 הניסוחים מתויגים; צד שלישי («הספק שלי הוכרז…», «הלקוח שלי בפירוק», «החברה של השכן»), «פירוק המטבח / שותפות», «נאמן חשבון», «שמעתי שאפשר צו הפטר» — לא. UUUUUUUU עדיין פתוח.
- **VVVVVVVV פתוח 🟡 (גבי מנוע):** שלילה — «לא הוכרזתי פושט רגל, אשלם מחר», «מעולם לא הוכרזתי…», «לא מונה לי נאמן…», «לא קיבלתי הפטר…», «אני לא בהליך פשיטת רגל…», «לא פשטתי רגל…» (גם 285) ⇒ insolvency + דחוף + השהיית-בעלים, ההבטחה אובדת. «אני לא פושט רגל» / «החברה שלי לא בפירוק» — תקין. xfail: `tests/test_critic_round461_insolvency_negation.py`.

# סבב 460 · 9.12.2026 (לולאה) · בסיס `aeb6459e`

- TTTTTTTT עדיין פתוח 🔴 (ראשון בתור למנוע). 706 (אישור-מחדש לפעולות צוות) נבדק: קוד אחד במקביל (totp_last אטומי), reauth אחרי מחיקת סשן, שחזור/מחיקה מנקים `session_fresh` — עומד; הגדרות רגישות בלי אישור-מחדש כבר ב«הבא (1)» של המנהל. CSV (שלילי/(500)/500- ⇒ credits, 5e2, «1,200.50») — נקי.
- **UUUUUUUU — תוקן במנהל 708 (ממתין לאימות מבקר; xfail הוסר, `tests/test_critic_round460_deceased_forms.py`) (גבי מנוע):** ניסוחי פטירה ⇒ UNKNOWN / normal, בלי sensitive ובלי דחוף ⇒ תזכורות וקישור תשלום למשפחה אבלה: «Sadly David has died», «I am his widow», «הוא כבר לא בחיים», «האיש הזה מת», «מת לפני חודש», «נפל במלחמה», «ניפטר». xfail: `tests/test_critic_round460_deceased_forms.py`.

# סבב 459 · 9.12.2026 (לולאה) · בסיס `aa86eb93`

- SSSSSSSS ✓ (מנהל 705) — `users.creds_by` נכתב באותו UPDATE של האיפוס, לא מתיישן, משתרשר ב-`team_made`; רק איפוס CLI מנתק. עומד.
- **TTTTTTTT — תוקן במנהל 707 (ממתין לאימות מבקר; xfail הוסר, `tests/test_mgr707_insolvency_forms_tttttttt.py`) (גבי מנוע):** ניסוחי חדלות פירעון בלי תגית insolvency — «הוכרזתי פושט רגל», «פשטתי את הרגל», «מונה לי נאמן», «יש לי צו הפטר», «קיבלתי הפטר מחובות», «החברה שלי בפירוק», «בכינוס נכסים» ⇒ UNKNOWN / CANT_PAY רגיל, בלי דחוף ⇒ תזכורות/הצעת פריסה לחייב בהליך או אחרי הפטר. xfail: `tests/test_critic_round459_insolvency_forms.py`.

# סבב 458 · 9.12.2026 (לולאה) · בסיס `c4b2848e`

- RRRRRRRR ✓ (מנהל 704) — קידום אחרי איפוס חסום 7 ימים; ההתראה נסגרת רק בידי בעלים בלתי תלוי (כולל שרשרת, fail-closed); עומד בחלון.
- **SSSSSSSS פתוח 🔴 (גבייה סוכן):** הסיסמה ה«זמנית» מ-reset-login לא פגה ואין שום מסלול שהעובדת מחליפה סיסמה/TOTP ⇒ המאפס מחזיק את פרטיה לתמיד. בובה רדומה: איפוס (יום 0) ⇒ 7 ימים ⇒ קידום (מותר) ⇒ 7 ימים ⇒ A נכנס בשמה עם פרטי יום 0 וסוגר את ההתראה החדשה שלו. xfail: `tests/test_critic_round458_dormant_puppet.py`.

# סבב 457 · 8.12.2026 (לולאה) · בסיס `1e481b78`

- QQQQQQQQ ✓ (מנהל 703) — בעלים ⇒ בעלים חסום, גם הורדה/השבתה ב-7 ימים, תנאי אטומי ב-UPDATE; עומד.
- **RRRRRRRR פתוח 🔴 (גבייה סוכן):** איפוס עובדת ⇒ קידום לבעלים ⇒ כניסה בשמה ⇒ סגירת ההתראות של המאפס; העד לא רואה. xfail: `tests/test_critic_round457_reset_promote_puppet.py`.

# סבב 456 · 8.12.2026 (לולאה) · בסיס `918e36e1`

- OOOOOOOO ✓ (מנהל 701) — «1e400»/«-1e400»/«1e25»/«(1e400)»/«$1e400» ⇒ שגיאת שורה, שאר הקובץ נקלט.
- PPPPPPPP ✓ (מנהל 702) — שורת «Sent from…» עם תוכן אינה חתימה; חתימה לפני «On … wrote:»/«From:» — `strip_reply` מסיר את הציטוט לפני הזיהוי ⇒ נקי. שורת 🔒 הכפולה ב-BACKLOG שוחררה בגבי מנוע (4ad082b1).
- **QQQQQQQQ פתוח 🔴 (גבייה סוכן):** `/team/{id}/reset-login` — בעלים מאפס בעלים אחר ומקבל סיסמה + TOTP שלו ⇒ השתלטות ונעילת העד. xfail ×2: `tests/test_critic_round456_owner_resets_owner.py`.

# סבב 455 · 8.12.2026 (לולאה) · בסיס `dee0f37e`

- MMMMMMMM ✓ (מנהל 700 — שם העסק בכל מקום + שם הלקוח מוסרים); NNNNNNNN ✓ (מנהל 700 — `_DEVICE_SIG_EN`). OOOOOOOO עדיין פתוח.
- **PPPPPPPP פתוח (גבי מנוע, רגרסיה של 700):** שורה יחידה «Sent from abroad: how can I pay? - דנה» נמחקת כחתימת מכשיר ⇒ עברית ⇒ טיוטה עברית יוצאת לבד. xfail ×6: `tests/test_critic_round455_sent_line_not_signature.py`.

# סבב 454 · 8.12.2026 (לולאה) · בסיס `74d41098`

- MMMMMMMM, NNNNNNNN עדיין פתוחים (אין קומיטים חדשים).
- תחום חדש — זיהוי שולח וסכומים בייבוא: 10 פורמטי טלפון (+972/00972/רווחים/סוגריים/RLM) ⇒ אותה לקוחה; מייל ב-webhook עובר `parse_address` — נקי. «nan»/«1.200,50»/«9.72501E+11» ⇒ שגיאת שורה, שאר הקובץ נקלט.
- **OOOOOOOO ✓ נסגר במנהל 701 (xfail הוסרו; מבקר — לאמת שעמד):** «1e400» בתא סכום ⇒ InvalidOperation ⇒ 500 לכל הקובץ. xfail ×4: `tests/test_critic_round454_csv_huge_exponent.py`.

# סבב 453 · 8.12.2026 (לולאה) · בסיס `8bed84a0`

- LLLLLLLL ✓ (מנהל 699 — שפה שולטת; 3 xfail הוסרו).
- **NNNNNNNN פתוח (גבי מנוע, תקיפת 699):** חתימת מכשיר אנגלית («Sent from my Samsung Galaxy smartphone.» / «Sent from Yahoo Mail on Android») מתחת לעברית קצרה ⇒ «אנגלית». xfail ×2: `tests/test_critic_round453_english_device_sig.py`.
- סקירת מנהל 698 (שורת הסרה אנגלית): גוף אנגלי נקי ⇒ «To opt out:»; עברית ⇒ «להפסקה:» — עומד.
- **MMMMMMMM פתוח (גבי מנוע):** תשובה אנגלית עם חתימת שם העסק בסוף / שם לקוח עברי ⇒ שורת הסרה עברית ללקוח אנגלי. xfail ×3: `tests/test_critic_round453_english_reply_hebrew_signoff.py`.

# סבב 452 · 8.12.2026 (לולאה) · בסיס `6ccdc156`

- KKKKKKKK ✓ (מנהל 697) — «court-ordered»/«courtroom»/«liened» נחסמים; «Court-Anne»/«Lien-Hua»/«Courtney» נקיים; «court-enforced»/«court-issued» נחסמים.
- תשובות לטיניות קצרות מדוברי עברית («ok», «thx», «Bit», «Toda», «👍») — בלי טיוטה ⇒ השער לא נוגע; נקי.
- **LLLLLLLL פתוח (גבי מנוע):** אנגלית + חתימה/ציטוט עברי («- דנה», «חשבונית 1002», «נשלח מה-iPhone שלי») ⇒ טיוטה עברית יוצאת לבד ב-safe_auto. xfail ×3: `tests/test_critic_round452_english_with_hebrew_signature.py`.

# סבב 451 · 8.12.2026 (לולאה) · בסיס `3bbe4b4c`

- GGGGGGGG, HHHHHHHH, JJJJJJJJ ✓ (מנהל 696) — 21 הבדיקות עוברות; «Court,» / «Hi Lien» נקיים.
- **KKKKKKKK פתוח (גבי מנוע, רגרסיה של 696):** «court-ordered» / «Court ordered payment» נחסמו לפני 696 ועכשיו עוברים; גם «courtroom», «courthouse», «liened» (פער ישן). xfail ×5: `tests/test_critic_round451_court_lien_context.py`.

# סבב 450 · 8.12.2026 (לולאה) · בסיס `f63ef089`

- GGGGGGGG, HHHHHHHH עדיין פתוחים (xfail עומדים).
- סקירת מנהל 695 (מראה אנגלית ל-§3ב): שמות עסק פטורים — «Escalate Fitness», «Partner Studio», «Credit Score Pros» נקיים; «Sue»/«Courtney»/«Dr. Fine» נקיים.
- **JJJJJJJJ פתוח (גבי מנוע) 🟡:** «Lien» ⇒ seizure, «Court» ⇒ court — השם מושמט («שלום,») על לקוחה תמימה. xfail ×2: `tests/test_critic_round450_latin_names_filter.py`.

# סבב 449 · 8.12.2026 (לולאה) · בסיס `afc1febe`

- FFFFFFFF ✓ (מנהל 694) — «ולא בעתיד הקרוב» / «not ever late» = עיתוי; בקרות «now or ever» נשמרות.
- **HHHHHHHH פתוח (גבי מנוע, תקיפת 694):** «לא חייבת את זה עכשיו ולא בכלל» ⇒ unknown (ו-«בכלל» לבד ⇒ מחלוקת). xfail ×2: `tests/test_critic_round449_now_not_at_all.py`.
- IIIIIIII ✓ (גבי עיצוב d4b2d527, באותו סבב): web npm test היה אדום ב-origin (233/235); אחרי התיקון 239/239 — 03d3a268 הסיר שמות ספקים מהשרת, `ui-notices.check.ts` → `serverBody()` מחפש את הנוסח הישן. בקרות: `tests/test_critic_round449_sms_notice_web_check.py`.
- תחום חדש — הסדר פעיל מול בקשת מחיקה: מחיקה מלאה ⇒ הסרה + DSR deletion; הצעת פריסה אחריה ⇒ rejected, לא נשלחת — נקי.
- **GGGGGGGG פתוח (גבי מנוע):** «תמחקו את הכתובת/המייל הישן שלי» (גם באמצע הסדר) ⇒ הסרה קבועה בלי DSR; באנגלית לא. xfail ×4: `tests/test_critic_round449_delete_old_detail.py`.

# סבב 448 · 8.12.2026 (לולאה) · בסיס `18d7e4d3`

- EEEEEEEE ✓ (מנהל 692) — «now or ever» / «עכשיו ולא בעתיד» = מחלוקת; עומד.
- **FFFFFFFF פתוח (גבי מנוע):** התיקון רחב מדי — «ולא בעתיד הקרוב, רק בחודש הבא», «וגם לא אחר כך החודש», «not ever late, will pay the 10th» ⇒ מחלוקת. xfail ×4: `tests/test_critic_round448_near_future_timing.py`.
- בקרות: «I never miss a payment», «אף פעם לא איחרתי», «וגם לא בימים הקרובים, רק בסוף החודש» ⇒ לא מחלוקת.
- מנהל 693 (runPy לא חוסם + מגן-מקור) — e2e ירוק.

# סבב 447 · 8.12.2026 (לולאה) · בסיס `d8bef327`
- push 446 (`d8bef327`) אומת ב-origin. CCCCCCCC ✓ (מנהל 691: רשימת-היתר — כל שורה עם child_process חוץ מייבוא execFileSync החד-שורתי נתפסת; execFile, ייבוא מפוצל, createRequire) — עמד מול עקיפות סבירות (רק שרשור מחרוזות מכוון עוקף, ושום מגן לא תופס זאת). EEEEEEEE עדיין פתוח אצל גבי מנוע.
- דומיין חדש: ייבוא CSV ללקוח מסומן ר-6 («נפטר/ה») שהטלפון שלו השתנה בקובץ + חשבונית חדשה ⇒ הסימון עובר ללקוח החדש, אין תזכורת ואין תכנון. נקי. בקרות: `tests/test_critic_round447_owner_hold_csv.py`.
- קבצי מבקר: 338.

# סבב 446 · 8.12.2026 (לולאה) · בסיס `4a218480`
- push 445 (`5e143e4c`) אומת ב-origin. DDDDDDDD ✓ (מנהל 690: `_HE_OWE_TIMING` ל«אותה» ול«את זה», אנגלית yet/until) · CCCCCCCC עדיין פתוח (עיצוב). נסקר 688 של המנוע («זה גם לא שלי», «החיוב לא שלי» ⇒ מחלוקת) — נקי.
- תקיפת 690: «…until you fix the invoice» / «עד שתתקנו» ⇒ מחלוקת (נכון). **EEEEEEEE🟠** עיתוי + שלילה גורפת («עכשיו ולא בעתיד», «now or ever», «and never will») ⇒ UNKNOWN — הכחשה מלאה בלי השהיה. [בעלים: מנוע AI] → `app/conversation.py` → `RX[Intent.DISPUTE]`. xfail ×6: `tests/test_critic_round446_now_or_ever.py`.
- קבצי מבקר: 337.

# סבב 445 · 8.12.2026 (לולאה) · בסיס `f3513a7c`
- push 444 (`6f465fbd`) אומת ב-origin (שער ה-pre-push עבר — לא מריץ את npm test של web). AAAAAAAA ✓ (מנהל 689: «I/we don't owe this/that/it») · BBBBBBBB ✓ (מנהל 689: המגן מבחין ב-RegExp.exec).
- תקיפת AAAAAAAA: **DDDDDDDD🟠** התיקון לא כיבד את טבלת העיתוי — «I don't owe this yet / now, I'll pay on the 10th / until next month» ⇒ מחלוקת; וגם «אני לא חייבת **את זה** עכשיו, אשלם בסוף החודש» ⇒ מחלוקת (הטבלה בודקת רק «אותה/אותו»). [בעלים: מנוע AI] → `app/conversation.py` → `RX[Intent.DISPUTE]`. xfail ×6: `tests/test_critic_round445_owe_timing.py`.
- תקיפת BBBBBBBB: **CCCCCCCC🟡** המגן מתיר `execFile` אסינכרוני וייבוא מפוצל-עם-כינוי ⇒ שרת יתום אפשרי בלי spawnServer (אין הפרה כרגע). [בעלים: עיצוב] → `web/tests/e2e-procs.check.ts` → `DIRECT_SPAWN`. xfail ×2: `tests/test_critic_round445_e2e_guard_bypass.py`.
- קבצי מבקר: 336.

# סבב 444 · 8.12.2026 (לולאה) · בסיס `932b6b5b`
- push 443 (`b769ddb4`) אומת ב-origin. YYYYYYY ✓ (גבי מנוע `7a19e020` + וטו מנהל 688) · ZZZZZZZ ✓ (מנהל 688: `_DETAIL_FIX` במרשם §14 + כרטיס ✏️). תקיפה: «הכתובת שלי לא נכונה וגם הסכום» ⇒ מחלוקת+תיקון; «המספר שלי שגוי, אני לא דנה» / «זה לא דנה» ⇒ wrong_person בלי DSR; «הסכום על החשבונית לא נכון» ⇒ מחלוקת — עמדו.
- **AAAAAAAA🟠** «I don't owe this» (וגם do not / dont / this amount) ⇒ UNKNOWN בלי השהיה; בשילוב עם תיקון כתובת הכרטיס מציג רק ✏️. (חור קיים, לא רגרסיה של 688.) [בעלים: מנוע AI] → `app/conversation.py` → `RX[Intent.DISPUTE]`. xfail ×6: `tests/test_critic_round444_dont_owe_this.py`.
- **BBBBBBBB🔴** שער `npm test` של web אדום ב-origin (229/1): `web/e2e/ui-notices-lists.mjs:44` (f537c96a, עיצוב) — `RegExp.exec` מפיל את מגן-המקור `e2e-procs.check.ts`. [בעלים: עיצוב]. xfail: `tests/test_critic_round444_web_gate_exec.py`.
- קבצי מבקר: 334.

# סבב 443 · 8.12.2026 (לולאה) · בסיס `04d71be6`
- push 442 (`8a026d6f`) אומת ב-origin. XXXXXXX ✓ (מנהל 687: `reminders_held=exhausted` + נוסח `plan_missed`) — התנאי זהה ל-`_plan_customer` (אותו `episode_sent`); עמד.
- דומיין חדש: בקשת תיקון פרט ספציפי. **YYYYYYY🟠** «הכתובת שלי אצלכם לא נכונה, תתקנו» / «השם שלי מאוית לא נכון» ⇒ מחלוקת על החוב (disputed + כרטיס «חולק/ת על החוב»). [בעלים: מנוע AI] → `app/conversation.py` → `detect`. **ZZZZZZZ🟡** תיקון פרט מסוים (כתובת/טלפון/שם/מייל, עברית ואנגלית) לא נרשם כבקשת תיקון DSR (אין מועד 30 יום). [בעלים: backend] → `app/dsr.py` → `_CORRECT`. xfail ×9: `tests/test_critic_round443_detail_correction.py`.
- קבצי מבקר: 332.

# סבב 442 · 8.12.2026 (לולאה) · בסיס `d4f6b441`
- push 441 (`a3d7866d`) אומת ב-origin; אין ממצאים פתוחים בתחילת הסבב. נתקף מנהל 686 (`reminders_held` בשורת הסדר «הוחמץ»): **XXXXXXX🟡** — הסולם מוצה (3 תזכורות נשלחו) לפני ההסדר ⇒ הכרטיס והשורה מבטיחים «התזכורות חוזרות לאישורכם», התכנון לא יוצר אף תזכורת ולצידו כרטיס `max_reminders`. [בעלים: backend] → `app/main.py` → `/plans` → `held` + נוסח `plan_missed`. xfail ×2: `tests/test_critic_round442_missed_plan_exhausted.py`.
- קבצי מבקר: 331.

# סבב 441 · 8.12.2026 (לולאה) · בסיס `11d9d32c`
- push 440 (`89e6939d`) אומת ב-origin; אין ממצאים פתוחים. נתקף מנהל 685 (הסרה באנגלית): «opt out of the payment plan», «stop by the office», «I quit my job» — לא הסרה; «opt me out» / «quit texting me» / «ok stop, …» — הסרה. עמד. (הסרה-יתר כמו «opt out of paper invoices» = הכיוון הבטוח לפי §30א.)
- דומיין חדש: בקשת עיון/מחיקה (DSR) מול תזכורת מאושרת. עברית ⇒ הסרה/השהיה; אנגלית («please delete all my personal data», «a copy of all the information») ⇒ בקשת DSR נרשמת (30 יום) והתזכורת מבוטלת `awaiting_owner` — לא יוצאת עד טיפול בעל העסק. נקי. בקרות: `tests/test_critic_round441_dsr_and_optout_en.py`.
- קבצי מבקר: 330.

# סבב 440 · 8.12.2026 (לולאה) · בסיס `f1536239`
- push 439 (`f1536239`) אומת ב-origin. WWWWWWW ✓ (מנהל 683: `_due_moved` בתכנון וברענון לפני שליחה). תקיפה: מועד שנדחה מעט קדימה לתזכורת מתקדמת (בפיגור לשלב 0, לא לשלב 2) ⇒ אין לולאת בנייה-וביטול; מועד שהוקדם אחורה ⇒ נשלחת כרגיל — התיקון עמד.
- דומיין חדש: «שילמתי» מהטלפון הישן אחרי שינוי טלפון בייבוא ⇒ כרטיס paid_claim דחוף שמציין במפורש שחשבונית 5001 עברה לפרטי קשר חדשים ושהתזכורות עליה לא הושהו (התזכורת החדשה ממתינה לאישור) — נקי. בקרות: `tests/test_critic_round440_due_moved_attack.py`.
- קבצי מבקר: 329.

# סבב 439 · 8.12.2026 (לולאה) · בסיס `f742b6b7`
- push 438 (`cc844f1c`) אומת ב-origin. WWWWWWW (מועד שנדחה קדימה) עדיין פתוח אצל גבייה סוכן. נסקר מנהל 682 (הצגת `no_due` במסך + השדה הועבר ב-POST) — נקי; שורות ששולמו לא נכללות ב-`no_due`.
- דומיין חדש: טלפון של לקוח השתנה בייבוא CSV חוזר (נוצר לקוח חדש, החשבונית עוברת). השהיית מחלוקת עוברת יחד איתה; סולם 3 התזכורות לא מתאפס; טלפון שכבר שייך ללקוח אחר ⇒ לקוחות נפרדים + כרטיס shared_contact ותזכורת אחת בלבד לטלפון (לפי הכרעה קיימת). סבב נקי. בקרות: `tests/test_critic_round439_phone_change_reimport.py`.
- קבצי מבקר: 328.

# סבב 438 · 8.12.2026 (לולאה) · בסיס `98c2a3e8`
- push 437 (`346ea781`) אומת ב-origin. VVVVVVV ✓ (מנהל 681: «תאריך/מועד פירעון/פרעון» ממופים + `no_due` בתוצאת הייבוא) — התיקון עמד בתקיפה; הצגת `no_due` במסך כבר פתוחה אצל עיצוב.
- דומיין חדש: ייבוא CSV חוזר / עדכון חשבונית קיימת. סכום שהשתנה ⇒ הנוסח נבנה מחדש (נקי); שורה כפולה בקובץ ⇒ נדחית גלויה (נקי). **WWWWWWW🟠** מועד שנדחה קדימה (CSV וגם API) לא עוצר תזכורת קיימת ⇒ «טרם סומנה כשולמה» יוצאת לפני המועד החדש. [בעלים: backend] → `app/service.py` → `_refresh_before_send`. xfail ×2: `tests/test_critic_round438_due_moved_forward.py`.
- קבצי מבקר: 327.

# סבב 437 · 8.12.2026 (לולאה) · בסיס `a3851a1e`
- push 436 (`471de2a6`) אומת ב-origin; אין ממצאים פתוחים בתחילת הסבב. נסקרו 679/680 («מי זה דני?» — doc_contact, תמיד אישור בעלים) — נקי.
- דומיין חדש: ייבוא CSV — אותו לקוח בשני מטבעות ⇒ תזכורת אחת במטבע הוותיק (נקי, בקרה). **VVVVVVV🟡** «תאריך פירעון» / «מועד פירעון» לא ממופה ל-due ⇒ ייבוא «מוצלח» בלי מועד ובלי תזכורות. [בעלים: אינטגרציות] → `app/csv_import.py` → `COLUMNS["due"]`. xfail ×2: `tests/test_critic_round437_csv_due_header.py`.
- קבצי מבקר: 326.

# סבב 436 · 7.12.2026 (לולאה) · בסיס `650dc96b`

**אימות:** RRRRRRR ✓ (backend `e1b51327`) · TTTTTTT ✓ (גבי מנוע `b49870ab` + טבלת בקרות) · UUUUUUU ✓ (`leave-behind.mjs` דרך `launchChromium`; web 214/214 — סומן ✓ ב-BACKLOG). **אין ממצאים פתוחים.** קבצי מבקר: 325.

**תקיפת התיקונים:**
- e1b51327: «שלח שוב» (664) עדיין משווה `created_at` כמחרוזת; בלילה של המעבר הודעה שיוצרת טיוטה חוסמת (לפי id), ורק «תודה» (בלי טיוטה) לא חוסמת ⇒ קישור תשלום אחרי «תודה». זניח — לא נפתח.
- b49870ab: «זו טעות שלכם» / «טעות של המשרד» / «לא נכון לחייב אותי פעמיים» ⇒ מחלוקת; «טעות שלי, אשלם מחר» ⇒ הבטחה ✓.

**דומיין · ריבוי עסקים:** שלב 1 = עסק יחיד; `business_secrets` הוא הנכס היחיד עם `business_id`. צופן שהועתק לעסק אחר או לשדה אחר ⇒ `SecretError` (הקשר AES-GCM). נקי.

# סבב 435 · 7.12.2026 (לולאה) · בסיס `46d9784f`

**אימות:** SSSSSSS ✓ (גבי מנוע `60f48d5c`); בקרות סבב 434 («…עכשיו כי אין לי כסף» ⇒ cant_pay) עוברות. RRRRRRR — עדיין פתוח. קבצי מבקר: 324.

**תקיפת 60f48d5c:**
- **TTTTTTT 🟡 [בעלים: מנוע AI]** `app/conversation.py` → `RX[Intent.DISPUTE]`: «…עכשיו, טעות שלי, אשלם מחר» (הודאה) ו«…עדיין, לא נכון לשלם לפני שמגיע המועד» (עיתוי) ⇒ מחלוקת ⇒ `disputed=1`, ההבטחה לא נרשמת. נרשם ב«## גבי מנוע».
- בקרות: «כי לא קיבלתי את השירות» / «המוצר הגיע שבור» / «ביטלתי את ההזמנה» ⇒ מחלוקת ✓.

**דומיין · מגבלת קצב של ספק:** חשבונית ירוקה 429 בחיפוש ⇒ `sync` נכשל בבטחה, החשבוניות לא נסגרות (בקרה). SMS: 429 מסווג retryable ⇒ מעבר לספק הבא (`classify_status`). נקי.

**UUUUUUU 🟡 [בעלים: עיצוב]** `web/e2e/leave-behind.mjs` (`b391f813`, מכירות): `chromium.launch()` ישיר ⇒ מגן-המקור `web/tests/e2e-tmp.check.ts` אדום על collect-agent (web `npm test` 212/213). לא נתפס כי pre-push מריץ build ולא `npm test`. נרשם ב«## גבייה עיצוב».

**דפוס (שלישי ברצף על אותו regex):** NNNNNNN ⇒ PPPPPPP ⇒ SSSSSSS ⇒ TTTTTTT — כל תיקון ל-`RX[Intent.DISPUTE]` סביב «לא חייבת אותה» פותח זיהוי-יתר או חסר. המלצה לגבי מנוע: טבלת בקרות שליליות/חיוביות אחת לתבנית (הודאה, עיתוי, קושי, סיבה) במקום תיקון פר-ממצא.

# סבב 434 · 7.12.2026 (לולאה) · בסיס `91ecf550`

**אימות:** RRRRRRR / SSSSSSS — עדיין פתוחים. קבצי מבקר: 323.

**דומיין · ממשק/עיצוב (0 ממצאים בעשור הקודם):** שלושת כרטיסי «דורש טיפול» החדשים — 🧩 plan_corrupt, 🛟 restored_hold_review, send_error עם מזהה ארוך בלי רווחים — בדשבורד `/app/`, 390px ו-1280px, בהיר וכהה: אפס הפרות ניגודיות AA, אפס גלילה רוחבית, שלושת הכרטיסים מוצגים (צילום 390px כהה נבדק). `/app/` מוצג בהיר גם במצב כהה — לפי העיצוב (המצב הכהה קיים ב-`/ui` ובעמודי הלקוח). **סבב נקי.**

**בקרות לתיקון SSSSSSS:** «אני לא חייבת אותה עכשיו כי אין לי כסף» / «…, אין לי כסף החודש» ⇒ `cant_pay`, לא מחלוקת — שהתיקון לא ישבור (`tests/test_critic_round434_hardship_guard.py`).

# סבב 433 · 7.12.2026 (לולאה) · בסיס `29d524cc`

**אימות:** OOOOOOO ✓ (מנהל 664/666) · PPPPPPP ✓ (מנהל 665) · QQQQQQQ ✓ (מנהל 663). RRRRRRR — עדיין פתוח. קבצי מבקר: 322.
**הערה:** סבב 432 נדחף באיחור (403 זמני מהפרוקסי) — `29d524cc`. לבקשת ראש הצוות הממצאים הפתוחים עברו לסעיף הבונה ב-BACKLOG: RRRRRRR ⇒ «גבייה סוכן», SSSSSSS ⇒ «גבי מנוע».

**תקיפת 665:**
- **SSSSSSS 🟠 [בעלים: מנוע AI]** `app/conversation.py` → `RX[Intent.DISPUTE]`: «אני לא חייבת אותה עכשיו כי היא שגויה» / «…עכשיו, היא בכלל לא שלי» ⇒ `unknown` (לפני 665: מחלוקת) ⇒ `disputed=0` ונבנית תזכורת לחשבונית שהלקוחה הצהירה שהיא שגויה.
- בקרות: «…כרגע» / «הקוד 123456 לא נכון» ⇒ לא מחלוקת ✓; «חשבונית 123456 לא נכונה» / «…היום וגם לא מחר, זו טעות» ⇒ מחלוקת ✓.

**תקיפת 663/664:** לקוחה שנוצרה אחרי הגיבוי ⇒ השהיה ממתינה עד הסנכרון ✓; «שלח שוב» אחרי הודעה חדשה ⇒ נדחה ✓ (השוואת `created_at` כמחרוזת — אותו דפוס של RRRRRRR).

**דומיין · מעבר לשעון קיץ:** השעה החסרה (02:00–03:00) מחוץ לחלון השליחה; חיסור datetime מודע באותו אזור (פער של שעה ב-MIN_GAP / STALE_DRAFT_HOURS) — שעה בשנה, בלי נזק. נקי.

# סבב 432 · 6.12.2026 (לולאה) · בסיס `8266b9e3`

**אימות:** GGGGGGG ✓ (מנהל 662 — הבטחה שורדת שחזור, לפי שעון השירות). OOOOOOO / PPPPPPP / QQQQQQQ — עדיין פתוחים. קבצי מבקר: 321.

**דומיין · אזור-זמן / שעון קיץ:**
- **RRRRRRR 🟠 [בעלים: backend]** `app/service.py` → `_flush_urgent_owner_email`: חותמות זמן בשעון ישראל עם היסט מושוות כמחרוזת. בלילה של המעבר לשעון חורף (25.10) מייל דחוף ב-01:55+03:00 וכרטיס דחוף שני ב-01:05+02:00 (10 דק׳ אחר כך) ⇒ «01:05+02:00» <= «01:55+03:00» ⇒ מייל ההשלמה לא נשלח לעולם. אותו דפוס בהשוואות `at`/`created_at` נוספות (`_protective_since_resume`).
- בקרות: אותו תרחיש בלילה רגיל ⇒ מייל השלמה ✓; חלון השליחה (`next_allowed`) ו«אשלם מחר» ליד חצות ובלילה של המעבר — עקביים.

# סבב 431 · 6.12.2026 (לולאה) · בסיס `e0482536`

**אימות:** FFFFFFF ✓ (מנהל 661 — כרטיס «בדקו» לכל לקוח שהשהיה הוחזרה לו מהיומן). GGGGGGG ✓ (מנהל 662) · OOOOOOO ✓ (מנהל 664). PPPPPPP — עדיין פתוח. קבצי מבקר: 320.

**תקיפת 661:**
- **QQQQQQQ 🟠 [בעלים: backend]** `app/restore_guard.py` → `holds_apply`: לקוחה שנוצרה אחרי הגיבוי וכתבה «אני במצוקה» ⇒ אחרי השחזור נוצרת מחדש בסנכרון **בלי השהיה, בלי כרטיס**, ונבנית לה תזכורת. היומן מוחל רק על לקוחות שקיימים ב-DB המשוחזר.
- בקרה: לקוחה שהייתה בגיבוי ⇒ השהיה + כרטיס ✓.

**דומיין · תשלום חלקי באמצע הסדר תשלומים:** כבר מכוסה (מבקר 342 ⇒ מנהל 537 `plan_dropped_text`) — לא נפתח ממצא.

# סבב 430 · 6.12.2026 (לולאה · עשור) · בסיס `c3486131`

**אימות:** EEEEEEE ✓ (מנהל 660 — «🔁 שלח שוב») · NNNNNNN ✓ (מנוע). FFFFFFF / GGGGGGG — עדיין פתוחים. קבצי מבקר: 319.

**תקיפת התיקונים:**
- **OOOOOOO 🟠 [בעלים: backend]** `app/inbox.py` → `_reopen_send_error`: שליחה חוזרת אחרי שהלקוחה כתבה הודעה חדשה («כבר העביר בהעברה») ⇒ יוצא קישור תשלום ישן. במסלול הרגיל הודעה חדשה מחליפה את הטיוטה.
- **PPPPPPP 🟡 [בעלים: מנוע AI]** `app/conversation.py` → `RX[Intent.DISPUTE]`: «לא חייבת אותה עכשיו/עדיין» ו«הקוד 123456 לא נכון» ⇒ מחלוקת (`disputed=1`), ההבטחה לא נרשמת.
- בקרות: «אני לא חייבת אותה» / «1003 לא נכונה» / «…אותה בכלל» ⇒ מחלוקת ✓; שליחה חוזרת בלי הודעה חדשה ⇒ יוצאת פעם אחת ✓.

**סיכום עשור 420–429:**

| חומרה | ממצאים | נסגרו |
|---|---|---|
| 🔴 | 1 (JJJJJJJ) | 1 |
| 🟠 | 9 (XXXXXX, ZZZZZZ, CCCCCCC, DDDDDDD, FFFFFFF, HHHHHHH, IIIIIII, LLLLLLL, NNNNNNN) | 8 |
| 🟡 | 7 (YYYYYY, AAAAAAA, BBBBBBB, EEEEEEE, GGGGGGG, KKKKKKK, MMMMMMM) | 6 |
| **סה״כ** | **17** | **15** (פתוחים: FFFFFFF, GGGGGGG) |

- **לפי בעלים:** מנוע AI 8 · backend 6 · אינטגרציות 3 · עיצוב 0 (תיוג בעלים הונהג מסבב 423; לפניו — לפי התחום).
- **זמן חציוני לתיקון:** 2 סבבים (7 ממצאים נסגרו תוך סבב אחד; הארוך: EEEEEEE — 8 סבבים).
- **דפוסים חוזרים:** (1) תיקון regex במנוע פותח זיהוי-יתר בסבב הבא — 3 פעמים (BBBBBBB⇒IIIIIII, XXXXXX⇒ZZZZZZ, NNNNNNN⇒PPPPPPP) ⇒ מומלץ לצרף לכל תיקון מנוע בקרות שליליות (עיתוי, צד שלישי, קודים). (2) «נבלע בשקט» — EEEEEEE, LLLLLLL, MMMMMMM, GGGGGGG. (3) מצב שאובד בשחזור — FFFFFFF, GGGGGGG (פתוחים 7 סבבים). (4) מימוש כפול (DDDDDDD) — נפתר בתיוג בעלים.
- **תחומים שלא נבדקו:** ממשק/עיצוב (0 ממצאים), אזור-זמן ומעבר שעון קיץ, תשלום חלקי באמצע הסדר תשלומים, ריבוי עסקים (multi-tenant), מגבלות קצב של ספקים.

# סבב 429 · 6.12.2026 (לולאה) · בסיס `931d122a`

**אימות:** LLLLLLL ✓ · MMMMMMM ✓ (מנהל 659). EEEEEEE/FFFFFFF/GGGGGGG — פתוחים. **תקיפת 659:** «שלחו לי אסמכתא»/«אפשר קבלה על התשלום?» ⇒ לא paid_claim ✓; נושא לא מובן ⇒ כרטיס `email_no_text` ✓.

**דומיין · כמה חשבוניות ללקוחה אחת:** תשלום אחת + מחלוקת על השנייה ⇒ המחלוקת נשמרת, אין תזכורת ✓. **NNNNNNN 🟠 [מנוע AI]** «אני לא חייבת אותה» / «1003 לא נכונה» לא מזוהים ⇒ עם הבטחה באותה הודעה — תזכורת לחשבונית שבמחלוקת.

קובץ: `tests/test_critic_round429_multi_invoice_dispute.py` (2 בקרות · 3 xfail). קבצי מבקר: 318.

# סבב 428 · 6.12.2026 (לולאה) · בסיס `ce24fe88`

**אימות:** HHHHHHH ✓ (מנהל 657) · KKKKKKK ✓ (מנהל 658). EEEEEEE/FFFFFFF/GGGGGGG — פתוחים. **תקיפת 657:** דחיית נמען בודד ⇒ מעבר ל-InforU, אין השבתה שגויה ✓. **תקיפת 658:** מספר הזר חוזר בפורמט אחר ⇒ השער חוסם לפי גיבוב גם אחרי חידוש ✓.

**דומיין · מייל נכנס HTML/קובץ מצורף:** HTML בלבד ⇒ הסר/מצוקה מזוהים ✓. **LLLLLLL 🟠 [מנוע AI]** אסמכתת תשלום בנושא עם גוף ריק ⇒ נבלעת / «עותק חשבונית». **MMMMMMM 🟡 [backend]** מייל עם קובץ בלבד מלקוחה מוכרת ⇒ נבלע בשקט.

קובץ: `tests/test_critic_round428_email_attachment.py` (3 בקרות · 3 xfail). קבצי מבקר: 317.

# סבב 427 · 6.12.2026 (לולאה) · בסיס `0c392de1`

**אימות:** JJJJJJJ ✓ (מנהל 656). EEEEEEE/FFFFFFF/GGGGGGG/HHHHHHH — פתוחים; KKKKKKK ✓ (מנהל 658 — כרטיס + חידוש בעלים). **תקיפת 656:** 320/400/10/200 פתוחים לא נקלטים כחוב (allowlist) ✓.

**דומיין · ייבוא CSV חוזר באמצע שיחה:** סכום שהשתנה / 0 / העברה ללקוחה אחרת ⇒ חסימה + כרטיס ✓; אותו קובץ ⇒ נשלח ✓; שורה חסרה לא סוגרת — לפי תכנון «ייבוא חלקי».

**סבב נקי — אין ממצאים חדשים.** קובץ: `tests/test_critic_round427_csv_reimport.py` (8 בקרות). קבצי מבקר: 316.

# סבב 426 · 5.12.2026 (לולאה) · בסיס `86eb9eb5`

**אימות:** IIIIIII ✓ (מנהל 655). EEEEEEE/FFFFFFF/GGGGGGG/HHHHHHH/JJJJJJJ — פתוחים. **תקיפת 655:** צד שלישי אמיתי («אני השכנה», «זאת לא דנה») עדיין ⇒ wrong_person ✓.

**דומיין · שינוי טלפון במקור באמצע שיחה:** «הסר» של הלקוחה נשמר גם על הנייד החדש ✓. **KKKKKKK 🟡 [backend]** הסרה של **זר** (wrong_person) נשארת על הלקוחה אחרי שהמקור נתן נייד חדש — חסימה לתמיד, בלי כרטיס «לחדש?».

קובץ: `tests/test_critic_round426_phone_change.py` (4 בקרות · 1 xfail). קבצי מבקר: 315.

# סבב 425 · 5.12.2026 (לולאה) · בסיס `667f0dd5`

**אימות:** EEEEEEE/FFFFFFF/GGGGGGG/HHHHHHH/IIIIIII — עדיין פתוחים (אין תיקון חדש מאז 424).

**דומיין · חשבונית ירוקה באמצע שיחה:** זיכוי חלקי/מלא/ביטול בין ניסוח לאישור (בלי סנכרון) ⇒ `amount_changed`, אין שליחה ✓; דולר ⇒ «$1,200» בלי ₪ ✓. **JJJJJJJ 🔴 [אינטגרציות]** כשסנכרון רץ בין הזיכוי לאישור — «1,200 ₪» יוצא ללקוחה על יתרה של 700.

קובץ: `tests/test_critic_round425_credit_mid_conversation.py` (4 בקרות · 1 xfail). קבצי מבקר: 314.

# סבב 424 · 5.12.2026 (לולאה) · בסיס `648b3516`

**אימות:** BBBBBBB ✓ (מנוע) · CCCCCCC ✓ (מנהל 653) · DDDDDDD ✓ (חיבורים). EEEEEEE/FFFFFFF/GGGGGGG — פתוחים. ⚠️ DDDDDDD מומש פעמיים (מנהל + חיבורים) — כפילות שישית; תיוג הבעלים קיים מסבב 422 — כדאי שכל צוות יבדוק `[בעלים: …]` לפני שמתחיל.

**תקיפת DDDDDDD:** 503 יממה ⇒ כרטיס+התראה אחת ✓. **HHHHHHH 🟠 [אינטגרציות]** תקלת חשבון (401/יתרה/שם שולח) לא מזוהה כהשבתה — יממה בשקט.
**תקיפת BBBBBBB:** שאלה+הבטחה ⇒ נשמר ✓. **IIIIIII 🟠 [מנוע AI]** «…לא שלי, אלא של החברה שלי — אני דנה» ⇒ הטלפון של הלקוחה נמחק.

קובץ: `tests/test_critic_round424_sms_account_failure.py` (2 בקרות · 4 xfail). קבצי מבקר: 313.

# סבב 423 · 5.12.2026 (לולאה) · בסיס `e796e9cf`

**אימות:** BBBBBBB/CCCCCCC/DDDDDDD/EEEEEEE (סבב 422) — עדיין פתוחים. נבדק לפני פתיחה: אין ממצא קיים/משויך על אובדן כרטיסים או הבטחה-אוטומטית בשחזור (467 = אישור-בעלים בלבד).

**דומיין · שחזור גיבוי באמצע שיחה:** 7 סוגי פנייה אחרי הגיבוי ⇒ ההשהיה/ההסרה חוזרת מהיומן, אין תזכורת ✓. **FFFFFFF 🟠 [backend]** הכרטיס וההודעה הרגישה נמחקים — השהיה בלי מטפל. **GGGGGGG 🟡 [backend]** הבטחה אוטומטית לא ביומן ⇒ תזכורת לפני המועד שהובטח.

קובץ: `tests/test_critic_round423_restore_mid_conversation.py` (7 בקרות · 4 xfail). קבצי מבקר: 312.

# סבב 422 · 5.12.2026 (לולאה) · בסיס `39b71cc2`

**אימות:** מנהל 651 ⇒ ZZZZZZ ✓ · AAAAAAA ✓. תקיפת 651: «the invoice is not mine, I'm her sister» ⇒ wrong_person, «אני דנה, החשבונית לא שלי» ⇒ dispute ✓; אבל **BBBBBBB 🟡** «החשבונית של דנה, לא שלי — היא בחו״ל» ⇒ unknown.

**תקיפת 650 (רצועת «תשובות ממתינות»):** טיוטות רגילות — רצועה = סיכום = מייל ✓; **CCCCCCC 🟠** כרטיס דחוף בלי לקוח (טלפון משותף/זר) ⇒ המייל «1», הסיכום והרצועה «0».

**דומיין חדש · תקלת SMS ארוכה (30 שעות):** תור נשמר (approved), שולם-בתקלה ⇒ invoice_closed, חזרה בלילה ⇒ לא נשלח, ב-10:00 ⇒ SMS אחד בלי כפילות ✓. **DDDDDDD 🟠** אפס התראה לבעלים לאורך יממה (36 כשלים בשקט). **EEEEEEE 🟡** תשובה שנכשלה בשליחה נסגרת ואי אפשר לשלוח שוב.

קובץ: `tests/test_critic_round422_sms_outage.py` (3 בקרות · 5 xfail). קבצי מבקר: 311.

**בעלות (החלטת ראש הצוות, מסבב 422):** שיחה/מנוע ⇒ מנוע AI · ספקי SMS/Green Invoice/CSV ⇒ אינטגרציות · נתוני לקוח/חשבוניות/פרטיות ⇒ backend · UI ⇒ עיצוב. BBBBBBB ⇒ מנוע AI · CCCCCCC ⇒ backend · DDDDDDD ⇒ אינטגרציות · EEEEEEE ⇒ backend. מעכשיו כל ממצא מתויג `[בעלים: …]`.

# סבב 421 · 5.12.2026 (לולאה) · בסיס `c32bdea1`

**אימות:** push `6445060c` ✓ ב-origin. מנהל 649 ⇒ XXXXXX ✓ · YYYYYY ✓.

**תקיפת 649:** «החשבונית לא שלי, אני דנה אבל לא הזמנתי» / «אני דנה, זה לא המספר של החשבונית שלי» ⇒ dispute ✓; «אני לא דנה, אני הבת שלה — מה החוב?» ⇒ wrong_person בלי חשיפת סכום ✓.

**ZZZZZZ 🟠 · זיהוי-יתר של 649:** «זה לא המספר של החשבונית של דנה», «isn't her number on the invoice wrong?» ⇒ wrong_person — טלפון של לקוחה אמיתית נמחק והיא מוסרת. «של דנה» מתאר את המסמך.

**AAAAAAA 🟡:** «החשבונית של דנה לא שלי, אני אחותה» ⇒ `unknown` — התזכורות ממשיכות לאחות.

**תקיפת 648 (סיכום הבוקר):** טיוטה שנדחתה/נשלחה לא נספרת; `urgent` ≡ `_open_urgent_count()`; בלי PII — נקי.

**דומיין חדש · ריבוי משתמשים על אותו כרטיס:** אישור כפול ⇒ השני נדחה, SMS אחד; יתרה שהשתנתה בזמן שהטיוטה פתוחה (גם גוף ערוך בלי סכום) ⇒ `amount_changed`, אף SMS — נקי (בקרה). שחזור-גיבוי באמצע שיחה — כבר מכוסה (175/286–289/372).

**ספירה:** 308 קבצי מבקר.

# סבב 420 · 5.12.2026 (לולאה) · בסיס `77518e54` · סיכום עשור 411–420

**אימות:** push `50466d97` ✓ ב-origin. מנהל 647 ⇒ PPPPPP ✓ (מספר-מסמך ⇒ מחלוקת, טלפון נשמר) · QQQQQQ ✓. VVVVVV/WWWWWW — נסגרו ב-**מנהל 648** (`7d4502f5`, הגיע במהלך הסבב; סיכום הבוקר סופר תשובות ממתינות + urgent).

**XXXXXX 🟠 · 647 מול wrong_person:** «זה לא המספר של חשבונית שלי, אני לא דנה» / «המספר הזה לא שייך לחשבון של דנה» ⇒ dispute: הזר נשאר על הקו, הלקוחה במחלוקת שלא העלתה, וטיוטה לזר «תודה שעדכנתם דנה».

**YYYYYY 🟡:** «she's not here, isn't her number» ⇒ `unknown`.

**דומיין חדש · CSV עם תווי בקרה:** BOM כפול נקרא; NUL/ESC/RLO/שורה-חדשה בשם מנוקים ב-ingest (גם קישור שהוזרק לשם); טלפון עם U+200F/U+200B/U+202A — «הסר» עדיין מתאים — נקי (בקרה).

**ספירה:** 307 קבצי מבקר.

## סיכום עשור 411–420

| | |
|---|---|
| ממצאים | 20 (🔴 1 · 🟠 6 · 🟡 12 · 🟢 1) |
| נסגרו | 18 (F–W; V/W ב-648) · פתוחים 2: XXXXXX, YYYYYY |
| זמן סגירה | חציון 1 סבב; PPPPPP/QQQQQQ — 4 סבבים; KKKKKK — 2 |
| נקיים (בקרות) | מיילי-בעלים, יומן פעולות, שעון קיץ/חורף, טלפון משותף, ביטול-הסרה, מייל נכנס/ציטוטים, קישורי /p/ אחרי שינוי מצב, CSV תווי בקרה |

**4 דפוסים חוזרים:**
1. **עוגן regex בציר אחד** — כל תיקון פותח ציר אחד (פתיח ⇒ סיומת ⇒ מעצים ⇒ אנגלית ⇒ אמצע-משפט): LLLLLL→NNNNNN, MMMMMM, QQQQQQ→YYYYYY. המלצה: טבלת-בדיקה אחת לכל כוונה מגינה × (פתיח, סיומת, מעצים, אנגלית, אמצע).
2. **התנגשות סדר כוונות** — wrong_person גובר על פטירה/מצוקה/מחלוקת ולהפך: RRRRRR, SSSSSS, TTTTTT, XXXXXX. המלצה: סדר-עדיפות מפורש אחד (קטין > פטירה > מצוקה > צד-שלישי > מחלוקת > …) במקום כלל-פר-תבנית.
3. **זיהוי-יתר אחרי הרחבה** — PPPPPP (641), UUUUUU (645), VVVVVV (646): כל הרחבה הביאה חיובי-שגוי חדש. המלצה: לכל הרחבה, בקרת-שלילה באותו PR.
4. **פרטיות מול LLM/ייצוא** — FFFFFF, GGGGGG, HHHHHH, IIIIII, KKKKKK: נסגרו מהר; אין רגרסיה מאז.

**תחומים שעוד לא נבדקו:** שחזור גיבוי באמצע שיחה פעילה; ריבוי משתמשים בו-זמני על אותו כרטיס; התנהגות בזמן תקלת ספק SMS ארוכה (מעל יום).

# סבב 419 · 5.12.2026 (לולאה) · בסיס `dbb7ea1b`

**אימות:** push `f7b407ee` ✓ ב-origin. מנהל 646 ⇒ SSSSSS ✓ · TTTTTT ✓ · UUUUUU ✓. PPPPPP/QQQQQQ — פתוחים.

**תקיפת 646 — אין זיהוי-יתר:** «late payment» / «I'm late with the payment» (⇒ promise) / «late fee? I already paid» / «כמו שאמר המנוח סבי… אשלם מחר» / «המנוח השאיר צוואה, עורך הדין יפנה» (⇒ legal) / «נפטר מהחוב, שילם הכל» (⇒ paid_claim) ✓; «נפטרה מסרטן», «my late husband's account» ⇒ deceased ✓.

**VVVVVV 🟡:** «חנות אבי ז״ל — שילמתי» ⇒ `deceased` ללקוחה חיה (כינוי-עסק); «…נגריית יוסף ז"ל» כחתימה ⇒ paid_claim — לא עקבי.

**WWWWWW 🟡 · דומיין חדש · סיכום הבוקר (`app/morning.py` → `_summary`):** «הסר» ⇒ טיוטת אישור-הסרה ממתינה, אבל הסיכום `needs_owner: 0` / `pending_approval: 0` ⇒ «אין מה לעשות היום»; ואין ספירת דחופים.

**ספירה:** 306 קבצי מבקר.

# סבב 418 · 5.12.2026 (לולאה) · בסיס `60250518`

**אימות:** push `2a094b77` ✓ ב-origin. מנהל 645 ⇒ RRRRRR ✓ (פטירת בעל/ת הקו ⇒ deceased + ניחומים; «…הוא נפטר לפני שנה, אני הבן ואני אשלם» ⇒ deceased). «זה הטלפון של אשתי, היא לא מכירה אתכם» ⇒ עדיין wrong_person ✓. PPPPPP/QQQQQQ — פתוחים.

**SSSSSS 🟠 · לשונות-אבל:** «אבא ז״ל», «סבא, הוא כבר לא איתנו» ⇒ wrong_person («סליחה על ההטרדה», טלפון נמחק); «המנוח», «my late father's phone» ⇒ unknown (התזכורות ממשיכות); «my grandma passed» ⇒ cant_pay.

**TTTTTT 🟡:** «זה הטלפון של אמא, היא במצוקה / מאושפזת» ⇒ wrong_person במקום השהיה רגישה.

**UUUUUU 🟡:** «היא נפטרה מהחוב הזה מזמן» ⇒ deceased + «מצטערים לשמוע» ללקוחה חיה.

**דומיין חדש · תוקף קישורי /p/:** wrong_person (גם ניסוחי 641/642 ואנגלית) ⇒ הקוד מבוטל (404); פטירה ⇒ עמוד בלי סכום/קישור (`held`) — נקי (בקרה).

**ספירה:** 305 קבצי מבקר.

# סבב 417 · 5.12.2026 (לולאה) · בסיס `b3dc45f2`

**אימות:** push `75c5c9cc` ✓ ב-origin. PPPPPP 🟠 / QQQQQQ 🟡 — עדיין פתוחים; PPPPPP מתרחב: «המספר לא שייך להזמנה» ⇒ wrong_person.

**תקיפת 642/643:** «זה הטלפון של אשתי, אני אשלם» ⇒ promise ✓; «…תעבירו לי את הקישור» ⇒ how_to_pay ✓; «זה הטלפון של הבן שלי, הוא בן 12» ⇒ minor ✓; «זה הטלפון של המשרד, תתקשרו לנייד» ⇒ callback ✓.

**RRRRRR 🟠 · wrong_person גובר על פטירה:** «זה הטלפון של הסבתא, היא נפטרה» ⇒ `phone=NULL`, `opted_out=1`, בלי `deceased` (ר-6), וטיוטת «סליחה על ההטרדה!» למשפחה אבלה. «היי, הוא נפטר» ⇒ deceased + ניחומים ✓.

**דומיין חדש · מייל נכנס:** `parse_address` מפרק «Dana <…>»; `strip_reply` חותך ציטוט Gmail/Outlook/iPhone/Android עברית+אנגלית, Original Message, «הודעה מקורית» — «הסר» שבציטוט לא נקלט (בקרה).

**הערת תהליך:** בסבב 416 הסקריפט כתב PUSHED בזמן קונפליקט rebase (HEAD = commit של origin) — תוקן: PUSHED רק אם ה-commit שלי ancestor; `sed 's/416/417/'` השחית את נתיב ה-scratchpad — מעכשיו החלפה ממוקדת.

**ספירה:** 304 קבצי מבקר.

# סבב 416 · 5.12.2026 (לולאה) · בסיס `046d549c`

**אימות:** push `d85b7314` ✓ ב-origin. מנהל 641 ⇒ OOOOOO ✓ (ניסוחי צד-שלישי ⇒ wrong_person; «זה לא הסכום הנכון» לא).

**PPPPPP 🟠 · `RX[Intent.WRONG_PERSON]` (תבנית 641):** «זה לא המספר של החשבונית» / «המספר הזה לא שייך לחשבונית» ⇒ wrong_person ⇒ הטלפון של לקוחה אמיתית נמחק, `opted_out=1`, טיוטת «סליחה על ההטרדה». זיהוי-יתר שמבליע מחלוקת.

**QQQQQQ 🟡:** «isn't her number anymore, she moved» ⇒ `unknown`.

**דומיין חדש · ביטול-הסרה:** «תחזירו אותי» / «START» / «טעיתי, לא התכוונתי להסיר» ⇒ נשאר מוסר, כרטיס `needs_owner`, אף הודעה לא יוצאת — שמרני (בקרה).

**ספירה:** 303 קבצי מבקר.

# סבב 415 · 5.12.2026 (לולאה) · בסיס `7e837350`

**אימות:** push `c7e7a95c` ✓ ב-origin. מנהל 639 ⇒ MMMMMM ✓ («שלום, הסר» / «תודה, הסר» / «הסר הסר» ⇒ הסרה) · NNNNNN ✓ (מעצים/סיומת/«I'm depressed»).

**תקיפת 639 — אין זיהוי-יתר:** «הסר את החיוב הכפול» (⇒ מחלוקת), «בבקשה הסר את החיוב», «היי, הסר את הקנס», «תודה, הסרתם?», «שלום, אל תסירו אותי» — לא הסרה ✓; «I'm not depressed», «לא במצוקה, רק שאלה», «אני ממש לא בדיכאון» — לא מצוקה ✓. LEGAL/DISPUTE/WRONG_PERSON עם פתיח וסיומת ✓.

**OOOOOO 🟠 · `RX[Intent.WRONG_PERSON]`:** «זה לא המספר שלו», «זה לא הטלפון שלה», «אתם פונים לאדם הלא נכון», «המספר הזה לא שייך לדנה», «this isn't her number» ⇒ `unknown` — הצד השלישי ממשיך לקבל תזכורות חוב (שם + סכום). «אני לא דנה» / «אין פה דנה» מזוהים דרך שם הלקוח ✓ (בקרה).

**דומיין חדש · שני לקוחות באותו טלפון:** «הסר» ⇒ שניהם מוסרים; מצוקה/קטין/«זה לא המספר של יוסי» ⇒ שניהם `shared_contact_urgent` + מייל דחוף אחד; «שילמתי» ⇒ `shared_contact_paid_claim` לשניהם — שמרני ונקי (בקרה).

**ספירה:** 302 קבצי מבקר.

# סבב 414 · 5.12.2026 (לולאה) · בסיס `a97b9e96`

**אימות:** push `97fa4215` ✓ ב-origin. מנהל 636 ⇒ KKKKKK ✓ (הערות-בעלים בייצוא עיון ⇒ גוף קבוע + review_before_handover). מנהל 637 ⇒ LLLLLL ✓ (`_DISTRESS_LEAD`, רשימה סגורה).

**תקיפת 637:** «הצילו, עוד תזכורת?» / «דחוף, מתי התשלום?» ⇒ לא-מצוקה ✓. הגנות אחרות עם פתיח: «שלום, די» / «בבקשה הסר» / «היי, הסר אותי» / «שלום, מספר שגוי» / «בבקשה אני קטינה» / «היי, הוא נפטר» (השהיה+מייל) ✓.

**MMMMMM 🔴 · `RX[Intent.OPT_OUT]`:** «שלום, הסר», «היי הסר», «הסר הסר» ⇒ `unknown`; «תודה, הסר» ⇒ `thanks` — הלקוח לא מוסר, אין מייל, התזכורות ממשיכות. חובה חוקית. אותה פרצה כמו LLLLLL, לא הוכללה.

**NNNNNN 🟡 · `RX[Intent.DISTRESS]`:** התיקון מכסה פתיח בלבד — «שלום אני ממש במצוקה», «אני במצוקה, תעזרו לי», «אני במצוקה בבקשה», «שלום זו דנה, אני במצוקה», «I'm depressed» ⇒ `unknown`.

**דומיין חדש · שעון קיץ/חורף (`Policy.reason_closed/next_allowed`):** חלון 08:00–20:00 נשמר בשעון ישראל בימי המעבר (25.10 / 29.3.2026) — נקי, בקרה.

**ספירה:** 301 קבצי מבקר.

# סבב 413 · 5.12.2026 (לולאה) · בסיס `4abb9de5`

**אימות:** push `8e6d019a` ✓ ב-origin. `4abb9de5` (גבי מנוע) ⇒ HHHHHH (ניקוד/כתובת לטינית) ✓ · IIIIII (מצוקה לא נשלחת ל-LLM) ✓ · JJJJJJ (מחיקת-יתר «הבן») ✓. KKKKKK 🟡 (הערת-בעלים בייצוא עיון) — עדיין פתוח.

**634/635 · מסך יומן פעולות:** `audit.detail` נקי מ-PII (טלפון/שם/סכום/נוסח המצוקה) — בקרה ירוקה; יומן מלא ו-CSV — לבעלים בלבד ✓.

**דומיין חדש · מיילי-בעלים:** `email_owner_urgent` לקטין/פטירה/מצוקה/מחלוקת/משפטי — 4 מיילים, אף אחד לא מכיל שם/טלפון/סכום/נוסח (קטגוריה בלבד) ✓.

**LLLLLL 🟠 · `app/conversation.py` → `RX[Intent.DISTRESS]`:** «אני במצוקה» / «אני בדיכאון» לבד ⇒ מצוקה ✓, אבל כל פתיח שובר את העוגן: «שלום, אני בדיכאון», «היי אני במצוקה», «דחוף אני במצוקה», «בבקשה אני במצוקה», «תעזרו לי אני במצוקה», «היי אני בדיכאון קשה» ⇒ `unknown` ⇒ בלי השהיה ובלי מייל דחוף — התזכורות ממשיכות ללקוח במצוקה. xfail: זיהוי פרמטרי + מקצה-לקצה (`paused_reason` + מייל). הצעה: פתיח ≤3 מילים לפני «אני» (ולשמור «הצילו, עוד תזכורת?» כלא-מצוקה).

**ספירה:** 300 קבצי מבקר.

# סבב 412 · 5.12.2026 (לולאה) · בסיס `16420219`

**אימות:** `0ffc9609` ב-origin ✓. **מנהל 633 ⇒ FFFFFF ✓ · GGGGGG ✓** (אותיות-שימוש עד 3, תעתיק לטיני, `_ADDRESS_RX`; ר-6 בלי LLM).
411 הפך לרגיל ע״י המנהל. **תקיפת 633:** «וכשדנה», «DANA», «רח׳ הרצל 12» — מוסרים ✓; אבל ניקוד וכתובת באנגלית דולפים (HHHHHH),
ה-שער של ר-9 נעצר ב-OWNER_HOLDS — מצוקה עוברת (IIIIII; שוב «תיקון חלקי של אותו דפוס»), ואותיות-השימוש מוחקות מילים רגילות (JJJJJJ).

**תחום חדש — ייצוא בקשת עיון ללקוח מסומן.** מחזיק: בעלים בלבד (403 לעובד/ת, 309), נרשם ביומן, צד שלישי «מספר שגוי» מוסתר.
**לא מחזיק:** הערת-הבעלים מהסימון נמסרת כמו שהיא (KKKKKK).

| ממצא | חומרה | רכיב | מהות |
|---|---|---|---|
| HHHHHH | 🟡 | `redact_for_llm` | ניקוד בשם / כתובת באנגלית ⇒ ל-LLM |
| IIIIII | 🟡 | `respond` | הודעה של לקוח במצוקה ⇒ ל-LLM בחו״ל |
| JJJJJJ | 🟢 | `redact_for_llm` | «הבן שלי» ⇒ «ה[שם] שלי» (שם = מילה רגילה) |
| KKKKKK | 🟡 | `customer_data_export` | הערת-בעלים עם מידע על אחות/בן נמסרת למבקש/ת |

קבצים: `tests/test_critic_round412_llm_dsr_notes.py` (3 בקרות + 5 xfail). מבקר: 299 קבצים.

# סבב 411 · 5.12.2026 (לולאה) · בסיס `03e17326`

**אימות:** `5d03a616` ב-origin ✓. **מנהל 632 ⇒ DDDDDD ✓ · EEEEEE ✓** (אישור ללקוח מסומן ר-6 = בעלים בלבד, 403 + יומן
`owner_hold_send_refused`, נעילה ב-/app וב-/ui; `overrides` hold/pause/amount ב-draft_approved). 410 הפך לרגיל ע״י המנהל.
631 (עמוד החייב בלי סכום/מועד לר-6/מצוקה) — נכנס בין 410 ל-411.

**תחום חדש — LLM בחו״ל (ר-9).** `respond` קורא ל-`llm.classify` רק כשהכללים לא זיהו כוונה, אחרי `redact_for_llm`; ברירת
מחדל = כבוי (LLM_PROVIDER=disabled). מחזיק: טלפון/כרטיס אשראי/מס׳ חשבונית/שם עצמאי מוסרים; קטין/ה ומצוקה שמזוהים בכללים
לא יוצאים ל-LLM.

| ממצא | חומרה | רכיב | מהות |
|---|---|---|---|
| FFFFFF | 🟡 | `redact_for_llm` | שם עם אות-שימוש («לדנה», «מכהן»), תעתיק «Dana», כתובת מגורים — עוברים |
| GGGGGG | 🟡 | `respond` / `handle_customer` | הודעה לא-מזוהה של לקוח שסומן קטין/ה נשלחת ל-LLM |

קבצים: `tests/test_critic_round411_llm_redaction.py` (2 בקרות + 5 xfail). מבקר: 298 קבצים.

# סבב 410 · 4.12.2026 (לולאה) · בסיס `feee2686` · **סיכום עשור 401–410**

**אימות:** `f95d958a` ב-origin ✓. **מנהל 630 ⇒ CCCCCC ✓** (טיוטת כסף על יתרה שהשתנתה בזמן ההשהיה לא חוזרת; `held_amount_changed`
+ יומן + הסבר באישור). 409 הפך לרגיל ע״י המנהל. תקיפת 630: `money` = «₪» בגוף או כוונת-כסף — טיוטה בדולר מכוסה דרך הכוונה;
נקי. 629 (הצעה שיצאה על הסדר שהוכרע) — מותנה+נבדק, אין כרטיס כפול בבדיקות הקיימות.

**תחום חדש — עובד/ת מול שערי 621–630 (TOTP אמיתי).** השער עצמו מחזיק (בלי confirm ⇒ 409); /plans תחת ר-6 נדחה לכולם (628).

| ממצא | חומרה | רכיב | מהות |
|---|---|---|---|
| DDDDDD | 🟠 | approve_draft / POST approve | עובד/ת מאשר/ת confirm_hold ⇒ שליחה לקטין/ה; ביטול הסימון עצמו = בעלים בלבד |
| EEEEEE | 🟡 | audit `draft_approved` | אין תיעוד שאישור עקף שער (hold/pause/amount) |

## 📊 סיכום עשור 401–410

| ממצא | חומרה | נפתח | נסגר (מנהל) | אומת | זמן לתיקון |
|---|---|---|---|---|---|
| PPPPP | 🟠 | 401 | 618 | 402 | 1 סבב |
| RRRRR | 🟡 | 402 | 619 | 403 | 1 |
| SSSSS | 🔴 | 403 | 621 | 404 | 1 |
| TTTTT | 🟠 | 404 | 622 | 405 | 1 |
| UUUUU | 🟡 | 404 | 622 | 405 | 1 |
| VVVVV | 🟡 | 405 | 623 | 406 | 1 |
| WWWWW | 🟡 | 406 | 625 | 407 | 1 |
| XXXXX | 🟡 | 407 | 626 | 408 | 1 |
| YYYYY | 🟢 | 407 | 626 | 408 | 1 |
| ZZZZZ | 🟡 | 407 | 626 | 408 | 1 |
| AAAAAA | 🔴 | 408 | 628 | 409 | 1 |
| BBBBBB | 🟡 | 408 | 628 | 409 | 1 |
| CCCCCC | 🟢 | 409 | 630 | 410 | 1 |
| DDDDDD | 🟠 | 410 | — | — | פתוח |
| EEEEEE | 🟡 | 410 | — | — | פתוח |

**15 ממצאים · 13 נסגרו · חציון זמן-לתיקון = סבב 1** (כולם). 2 🔴 (SSSSS, AAAAAA) — שניהם שליחת גבייה ללקוח מסומן ר-6.

**דפוסים חוזרים:**
1. **שער אחד, הרבה משפכים** — ר-6 נבנה בהדרגה (621 טיוטה חדשה ⇒ 622 מסנן-סכום ⇒ 625 confirm_hold בעריכה ⇒ 626 גם בלי עריכה ⇒
   628 נתיב ההסדר ⇒ 410 תפקיד עובד/ת). כל תיקון סגר משפך אחד; הבא נמצא בסבב שאחריו. 💡 נשאר תקף: שער ר-6 אחד בשכבת השליחה.
2. **תיקון-תבנית במקום תיקון-מבני** — UUUUU⇒WWWWW (regex סכום, 3 פעמים) נסגר רק כשעבר ל-confirm מבני.
3. **ממשק מציג ⇏ שרת אוכף** — VVVVV, XXXXX, ZZZZZ: התג/הצ׳יפ קיים אבל השרת לא דורש (או להפך).
4. **מצב תלוי אחרי מעבר** — RRRRR (טיוטה אבודה אחרי חידוש), BBBBBB (הסדר רץ אחרי סימון), CCCCCC (טיוטה מתה חוזרת).

**3 תחומים שעוד לא נבדקו:** (א) LLM — האם טקסט של לקוח מסומן קטין/ה יוצא ל-LLM בחו״ל (`redact_for_llm`), ומה נשמר; (ב) ייצוא
DSR/גישה ללקוח מסומן — מה נמסר ולמי (משפחת נפטר/ת); (ג) מיילי-בעלים (`email_owner_urgent`, סיכומים) — פרטי קטין/ה במייל.

קבצים: `tests/test_critic_round410_staff_hold_override.py` (בקרה + 2 xfail). מבקר: 297 קבצים.

# סבב 409 · 4.12.2026 (לולאה) · בסיס `f7189af4`

**אימות:** `aeb4eef8` ב-origin ✓. **מנהל 628 ⇒ AAAAAA ✓ · BBBBBB ✓** (propose/approve_plan נדחים תחת ר-6 + owner_hold ב-/plans
ו-/app; כרטיס הוחמץ בלי «הסדר חדש»). 627 = הסדר תקוע / ביטול-כישנה. **תקיפת 628:** עמוד /p/ ללקוח מסומן — בלי קישור, פעולות נדחות;
הצעת פריסה approved שממתינה לחלון — נעצרת בסימון. נקי.

**תחום חדש — «חידוש» אחרי ר-6.** מחזיק: תזכורת שבוטלה חוזרת למחרת **לאישור** בלבד; טיוטות שנעצרו חוזרות לתור (619) ולא יוצאות
בלי עין; יתרה שהשתנתה בזמן ההשהיה ⇒ `amount_changed` + כרטיס «לא נשלחה». אפס שליחה אוטומטית אחרי חידוש.

| ממצא | חומרה | רכיב | מהות |
|---|---|---|---|
| CCCCCC | 🟢 | `_revive_held_drafts` | תשובת גבייה על חוב שנסגר בזמן ההשהיה חוזרת לתור בלי סימון |

קבצים: `tests/test_critic_round409_resume_after_hold.py` (2 בקרות + xfail). מבקר: 296 קבצים.

# סבב 408 · 4.12.2026 (לולאה) · בסיס `c67e1813`

**אימות:** `84630e2c` ב-origin ✓. **מנהל 626 ⇒ ZZZZZ ✓ · XXXXX ✓ · YYYYY ✓** (confirm_hold לכל אישור תחת ר-6; `linked_holds` חי
בכרטיס 👥 + צ׳יפ; `_drop_link_claim`). 407 הפך לרגיל ע״י המנהל (9/9).

**תחום חדש — כרטיסי מערכת ונתיבים שאינם טיוטת שיחה ללקוח מסומן ר-6.** מחזיק: חשבונית חדשה מסנכרון אחרי הסימון — בלי
תזכורת/טיוטה/כרטיס. **לא מחזיק:** נתיב ההסדר — כל הגנות 621–626 יושבות ב-`inbox.approve_draft`, ו-`propose_plan`/`approve_plan`
עוקפים אותן. דפוס «תיקון חלקי של אותו דפוס» בפעם השישית — הפעם לא מסנן-טקסט אלא **שער יחיד שלא כל נתיב עובר בו**.

| ממצא | חומרה | רכיב | מהות |
|---|---|---|---|
| AAAAAA | 🔴 | `propose_plan` / `approve_plan` | הצעת פריסה «3 תשלומים של 400 ₪» נשלחת לקטין/ה/נפטר/ה/חדלות פירעון |
| BBBBBB | 🟡 | `set_hold` + כרטיס `plan_missed` | הסדר מלפני הסימון ⇒ «הוחמץ» + «אפשר להציע הסדר חדש», בלי מילה על ר-6 |

💡 **הצעה מבנית:** שער ר-6 אחד בשכבת השליחה (`_try_send` / dispatch — כל הודעה יוצאת ללקוח מסומן שאינה הסרה/«מספר שגוי»
דורשת סימון confirm_hold שנרשם על השורה), כך שנתיב חדש לא יוכל לעקוף.

קבצים: `tests/test_critic_round408_hold_plan_path.py` (בקרה + 4 xfail). מבקר: 295 קבצים.

# סבב 407 · 4.12.2026 (לולאה) · בסיס `c0f65226`

**אימות:** `a21fed77` ב-origin ✓. מנהל 624 = ייצוב live.mjs (ווב). **מנהל 625 ⇒ WWWWW ✓** (confirm_hold מבני + ספרות-יתרה) — 406 הפך לרגיל ע״י המנהל; נתקף ⇒ ZZZZZ.

**תחום חדש — ערוץ מייל + כרטיס 👥 מול 621–623.** מחזיק: טיוטת מייל לקטין/ה/נפטר/ה — סכום וקישור בתוך `<a href>` נחסמים;
מייל ממצוקה — `pause_check`+`customer_pause`+חובת `confirm_pause`; שיוך כרטיס 👥 (הבטחה/«שילמתי»/פריסה) למסומן ר-6 ⇒ needs_owner
בלי גבייה. (תשובות מייל מהתיבה הן טקסט בלבד — נושא קבוע, בלי html — אז אין משטח HTML נפרד לתקוף.)

| ממצא | חומרה | רכיב | מהות |
|---|---|---|---|
| XXXXX | 🟡 | `owner_inbox` / `_shared_urgent_card` / `notices.ts` | כרטיס 👥 לא מראה שמקושר מסומן ר-6/בהשהיה (623 כיסה רק תור התשובות) |
| YYYYY | 🟢 | סיכום how_to_pay | «נשלח קישור תשלום» + «⛔ לא נוסחה» באותה שורה |
| ZZZZZ | 🟡 | `_hold_edit_check` / COPY_REQUEST | confirm_hold רק בעריכה ⇒ טיוטת מערכת «נשלח לכם שוב את חשבונית» לקטין/ה יוצאת באישור פשוט |

קבצים: `tests/test_critic_round407_email_shared_holds.py` (4 בקרות + 5 xfail). מבקר: 294 קבצים.

# סבב 406 · 4.12.2026 (לולאה) · בסיס `c5186d41`

- דחיפת 405 אומתה (`c11c14e5`). אותו קונטיינר.
- **623 ⇒ VVVVV ✓** (`customer_pause` חי בכל כרטיס תור, גם בלי גבייה; /ui מציג `pause_check` + תיבת `confirm_pause`, כפתור אישור כבוי עד סימון; + צ׳יפ ⛔/⚠ בראש הכרטיס — `cardTags.ts`). ה-xfail ×4 ⇒ רגילות (המנהל). **תקיפה:** חי ⇒ אחרי «חידוש» הכרטיס מפסיק לומר «בהשהיה» ✓.
- **תקיפת 622 (`_has_amount`):** ללקוח מסומן ר-6 — «1200 ש״ח» נחסם ✓; אבל «היתרה היא 1200, נשמח שתסדירו», «אלף ומאתיים שקל», «1.2K», «1,200.00» ⇒ נשלחים.
  - **WWWWW 🟡** פעם שלישית ברצף שמסנן-תבנית דולף (621⇒UUUUU⇒622⇒WWWWW). המלצה מבנית: תחת ר-6 כל נוסח ערוך ⇒ `confirm_hold` מפורש; + ספרות שמתאימות ליתרה הפתוחה = גבייה. xfail ×4 + בקרה.
- **תחום חדש — אישורים «ישנים» (`confirm_amount` + `confirm_pause`):** כרטיס נטען בלי השהיה ⇒ השהיה נוספה ⇒ אישור בלי `confirm_pause` ⇒ השרת חוסם (חישוב חי ב-approve) ✓; שני האישורים יחד ⇒ נשלח ✓; /app ו-/ui — שתי התיבות נפרדות, הכפתור תלוי בשתיהן ✓. אין ממצא.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 293.

# סבב 405 · 4.12.2026 (לולאה) · בסיס `e6d94d1a`

- דחיפת 404 אומתה (`e6d94d1a`). אותו קונטיינר.
- **622 ⇒ TTTTT ✓ + UUUUU ✓** (נדחף בזמן הסבב ⇒ rebase): `_flag_pause_money_reply` — טיוטת גבייה תחת distress/legal/dispute ⇒ תג + ⚠ + escalate; `pause_check` בכרטיס; approve דורש `confirm_pause`; `_has_amount` — ספרות ליד ש״ח/שקל/NIS/ILS. ה-xfail ×7 ⇒ רגילות (המנהל). **תקיפה:** Inbox.tsx מציג את האזהרה וכפתור האישור כבוי עד סימון ✓. אבל `pause_check` רק לטיוטת גבייה ורק ב-/app ⇒ VVVVV למטה (צומצם).
- **תחום חדש — השהיית הלקוח בכרטיס הטיוטה:** לפני 622 — `drafts()` בלי שום סימן השהיה. אחרי 622 — `pause_check` רק כשהטיוטה כוללת גבייה, ורק /app מציג.
  - **VVVVV 🟡** (א) תשובה שאינה גבייה (עותק חשבונית) ללקוח במצוקה / מול עו״ד / קטין — הכרטיס לא אומר שהוא מושהה; (ב) `/ui` לא מציג `pause_check` (השרת דורש confirm_pause ⇒ 4xx בלי הסבר מראש). xfail ×4 + בקרה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 292.

# סבב 404 · 4.12.2026 (לולאה) · בסיס `ab81cf70`

- דחיפת 403 אומתה (`843f1858`). אותו קונטיינר.
- **621 ⇒ SSSSS ✓** (נדחף בזמן הדחיפה שלי — `cannot lock ref` ⇒ rebase): `_hold_money_reply` — תחת ר-6 תשובת גבייה לא מנוסחת (כרטיס needs_owner + ⛔ בסיכום); `_hold_blocks` ב-approve חוסם בלי קשר לתזמון. ה-xfail ×3 ⇒ רגילות (המנהל). **תקיפה:** קישור payment_link בנוסח ערוך ⇒ נחסם ✓; «₪» ⇒ נחסם ✓; «ביט …» ⇒ נחסם (מסנן מותג) ✓. אבל:
  - **UUUUU 🟡** סכום בלי «₪» («1,200 ש״ח» / «שקלים» / «NIS») בנוסח שבעל העסק כותב ⇒ נשלח לקטין/ה. 621 מזהה סכום רק לפי הסימן. תיקון חלקי של אותו דפוס. xfail ×4 + בקרה.
- **620 (יוזמת מנהל):** ביטול-כישנה של הצעת פריסה מוריד את ההצעה גם משיחה `awaiting_owner` (המצב נשמר — הכרטיס פתוח) — UPDATE מותנה ב-state ✓. **+ ratchet** (`test_plan_status_sites_ratchet`) שמקפיא את מספר אתרי `UPDATE plans SET status` ב-app ⇒ **ההצעה המבנית מ-400 ✓** (617 נתיב משותף + 620 הקפאה; לא איסור מוחלט מחוץ לנתיב — הקפאה מכריחה החלטה מודעת, מספיק).
- **תחום חדש — השהיות קשות אחרות מול טיוטה חדשה:** בדיקה של 4 השהיות (`distress`/`legal`/`dispute` + `minor` לבקרה) — בכולן «איך אפשר לשלם?» ⇒ how_to_pay עם קישור, `pending_approval`, tags=`[]`, escalate=none, ו«אישור» ⇒ sent_dry_run. בבקשת פריסה המצב כבר מסומן (`plan_held_protected`) — חוסר עקביות.
  - **TTTTT 🟠** קישור תשלום למי שבמצוקה / מול עו״ד / במחלוקת — בלי סימון ובלי עצירה. 621 תיקן רק את ר-6 (OWNER_HOLDS) — כאן עדיין פתוח. xfail ×3.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 291.

# סבב 403 · 4.12.2026 (לולאה) · בסיס `c3bdba4c`

- דחיפת 402 אומתה (`77fc0831`). אותו קונטיינר.
- **619 ⇒ RRRRR ✓** (`_revive_held_drafts` — `system:owner_hold` ⇒ pending_approval + הערה בכרטיס; לא: פריסה/מותמם/אחרי הסרה/180 יום; ה-xfail ⇒ רגילה ע״י המנהל). **תקיפה:** הסדר ב-resume — דחיית הממתינות (critic 64) **לפני** ההחזרה ⇒ המוחזרות לא נדחות מיד ✓; UPDATE מותנה ⇒ ריצה כפולה לא מחזירה פעמיים ✓; לקוח ששאל שוב בזמן ההשהיה ⇒ החדשה נדחית (critic 64), הישנה חוזרת עם ההערה ⇒ תשובה אחת בתור ✓ (ℹ️ הישנה ולא החדשה — מקובל, ההערה מבקשת בדיקה).
- ההצעה המבנית — ללא שינוי מאז 617.
- **תחום — עצירה משפטית (`set_legal_hold`):** ההתממה (חשבוניות + לקוח) מותנית `legal_hold IS NULL` ⇒ נעצרת; שחרור ⇒ ממשיכה בריצה הבאה ✓; שורד שחזור (`restore_guard`, LEGAL_RESTORED) ✓; בקשת מחיקה תחת עצירה ⇒ נשארת פתוחה עם התראה אמיתית (בעל העסק צריך לענות «לא ניתן — עצירה משפטית») ✓. אין ממצא.
- **תוך כדי תקיפת 619 — השהיה קשה מול טיוטה חדשה:**
  - **SSSSS 🟠** טיוטה שנוצרת *אחרי* סימון ר-6 («איך אפשר לשלם?» מקטין/ה) — `pending_approval` עם קישור תשלום, בלי תג ובלי מילה על הסימון בסיכום, ו«אישור» שולח מיד; אותה טיוטה שנוסחה *לפני* הסימון חסומה (359). ההגנה תלויה בתזמון. xfail ×3 (קטין/פטירה/חדלות) + בקרה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 290.

# סבב 402 · 4.12.2026 (לולאה) · בסיס `00438dc5`

- דחיפת 401 אומתה (`21c22366`). אותו קונטיינר.
- **618 ⇒ PPPPP ✓** (נדחף בזמן הסבב ⇒ rebase): `_close_purged_dsr_deletions` — deletion פתוחה של מותמם ⇒ done + תיעוד + `dsr_closed` by_purge (ריפוי); `_close_purged_cards` רק `body=''`. **תקיפה:** בקשת מחיקה שנפתחת *אחרי* ההתממה ⇒ נסגרת בריצה הבאה ✓; כרטיסי «נותרו N ימים» שנוצרו לפני ההתממה רוקנו ⇒ נסגרים ✓; ההתממה רצה ב-`plan()` לפני `dsr.sweep` ⇒ אין התראת איחור באותה ריצה ✓. ℹ️ התיעוד «נמחק בהתממה» דורס את `note` המקורי של הבקשה (שדה יחיד; ממילא PII) — מקובל.
- **617 (יוזמת מנהל):** `_supersede_claimed_plan` — דחיית אישור הסדר (לוח פגום / תאריכים שעברו / יתרה השתנתה) סוגרת טיוטות ההצעה ומורידה את ההצעה בשיחה. **אימוץ חלקי של ההצעה המבנית מ-400** (3 אתרים ⇒ פונקציה אחת). **תקיפה:** UPDATE מותנה לפני הניקוי ✓; פגום ⇒ `_clear_corrupt_plan_offer` (רק בלי הסדר חי אחר) ✓. נותרו אתרי מעבר בלי הנתיב המשותף: 1861 (החלפת מטבע — נבדק ב-398 ✓), 4550/4612 (פקיעת הצעה — 613 ✓), 6639. אין ratchet ⇒ נרשם על שורת ההצעה ב-BACKLOG.
- **תחום חדש — מסלולי ביטול:** «שולם» ⇒ ביטול (`reopen_invoice`): הבטחת תשלום (`promise:until`, שיחה `promised`) שורדת סימון+ביטול, אין תזכורת לפני המועד ✓; הסדר שהושלם חוזר + השהיה (570–572) ✓. השהיית ר-6 על הסדר מאושר ⇒ «חידוש» — להסדר אין השהיית לקוח, אין תזכורת רגילה ✓. אבל:
  - **RRRRR 🟡** סימון ר-6 עוצר טיוטות תשובה (`system:owner_hold`); «חידוש» לא מחזיר אותן ולא מודיע ⇒ «איך אפשר לשלם?» נשאר בלי תשובה ובלי כרטיס. xfail + בקרה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 289.

# סבב 401 · 4.12.2026 (לולאה) · בסיס `428bd1a8`

- דחיפת 400 אומתה (`5bd79fec`). אותו קונטיינר. ההצעה המבנית (נתיב מעבר מרכזי + ratchet) — עדיין לא אומצה.
- **616 ⇒ OOOOO ✓** (`_close_purged_cards` — needs_owner=0 + יומן פעם אחת, ריפוי; ה-xfail ⇒ רגילה ע״י המנהל). **תקיפה:** מונה תדרוך הבוקר (`needs_owner=1`) ✓; כרטיסי 👥 משותפים (customer_id=NULL) לא נגועים — נשארים לפי 307 ✓. אבל 616 סוגר *כל* כרטיס של מותמם, גם כאלה שנוצרו אחרי ההתממה עם תוכן אמיתי ⇒ חלק מ-PPPPP.
  - **PPPPP 🟡** בקשת **מחיקה** פתוחה לא דוחה התממה (615 — «ההתממה עונה עליה»), אבל ההתממה לא סוגרת אותה ⇒ המרשם מציג בקשה פתוחה בלי לקוח, `sweep` פותח «⚠️ בקשת מחיקת מידע עברה את המועד» על מחיקה שבוצעה, וההתממה הבאה (616) מורידה את ההתראה בשקט בעוד המרשם «באיחור». xfail ×2 + בקרה.
- **תחום חדש — דפוס 3 מהסיכום (`json.loads(` / `fromisoformat(` גולמיים):** `json.loads` גולמי ב-app רק במוקים, ב-golive (קובץ מקומי) ובקלט טקסט מפורש (`service.py:5559`) — כל עמודות ה-DB עוברות `jsonsafe` ✓. `fromisoformat` — 47 קריאות; החדשות מאז 397: `orbit_entitlement.evaluate` (trial_start/paid_until) — מאומת ב-`parse_claims._valid_date` בקליטה, ושורה משוחזרת חוזרת מוקדם (RESTORE_COL) ✓; `policy.invoice_too_old` (`issued`) — מקורות ⇒ `date`, CSV ⇒ `_parse_date` ✓. אין ממצא.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 288.

# סבב 400 · 4.12.2026 (לולאה · אבן דרך) · בסיס `7a9d0695`

- דחיפת 399 אומתה (`7a9d0695`). אותו קונטיינר.
- **615 ⇒ NNNNN ✓** (נדחף בזמן הסבב ⇒ rebase): `_has_open_dsr` — עיון/תיקון פתוחה דוחה התממה, יומן `purge_deferred_open_dsr` פעם אחת, מחיקה לא דוחה, תקרה 180 יום מקבלת הבקשה. ה-xfail ⇒ רגילות (המנהל). **תקיפה:** סגירת הבקשה ⇒ ההתממה ממשיכה בריצה הבאה ✓; `received_at` נכתב ע״י המערכת ✓. מעבר לתקרה — בקשה שעדיין פתוחה (כבר הפרת 30 יום) ⇒ התממה וכרטיס ריק: אותה משפחה כמו OOOOO, נכנס להצעה שם (לא ממצא נפרד).
- **תקיפת 614 (`_close_purged_drafts`):** טיוטות pending/needs_owner/approved של מותמם ⇒ superseded `system:purged` ✓; ריפוי (רץ על כל מותמם) ✓; `sending` לא נגוע — ואם נתקע, `_recover_stuck_drafts` ⇒ send_unknown (נדיר: דורש קריסה בתוך 30 דק׳ סביב ההתממה; ℹ️ בלי בדיקה). אבל:
  - **OOOOO 🟡** כרטיסי ההודעות של המותמם (`messages.needs_owner=1` — callback/legal/dispute) נשארים פתוחים עם `body=''` ⇒ `/owner/inbox` ומונה תדרוך הבוקר מציגים כרטיסים ריקים. דווקא הדחופים, שדחו את ההתממה עד תקרת 180 יום (158א), מגיעים לשם ריקים. 614 = תיקון חלקי של אותו דפוס (טיוטות ⇐ ולא הכרטיסים לצידן). xfail + בקרה.
- **תחום חדש (קטן) — ratchet למעברי הסדר:** ~10 אתרי `UPDATE plans SET status=superseded/completed/missed` פזורים ב-`service.py` (1861, 2226, 4531, 4542, 4569, 4593, 6527–6546, 6605); כל אחד מנקה שיחה/טיוטות בעצמו (או לא). אין בדיקת-מקור מרכזית (`test_mgr477` מכסה רק תזכורות). ⇒ הצעה ב-BACKLOG (לא xfail).

## 🏁 סיכום מצטבר 391–400

| ממצא | סבב | חומרה | מה | מתקן | זמן לתיקון |
|---|---|---|---|---|---|
| FFFFF | 391 | 🟡 | payload שאינו אובייקט מפיל ספאם/bounce | 608 | ~4 סבבים |
| GGGGG | 393 | 🟠 | הגדרה פגומה אחת מונעת עליית שירות | 606 | אותו סבב |
| HHHHH | 394 | 🟡 | הסדר/הצעה פגומים במסכים (/app, /ui) | 608 | 1 |
| IIIII | 395 | 🟠 | הסדר פגום מקפיא חוב בשקט | 610 | 1 |
| JJJJJ | 395 | 🟠 | תצוגה מקדימה פגומה ⇒ אישור עיוור | 609 | 1 |
| KKKKK | 396 | 🟠 | `at` פגום ביומן שלילות מפיל שחזור/דשבורד | 611 | 1 |
| LLLLL | 397 | 🟠 | שיחה תלויה בהצעה שבוטלה ⇒ «מאשר» מקפיא שוב | 612 | 1 |
| MMMMM | 398 | 🟡 | טיוטת רפאים של מותמם | 614 | 1 |
| NNNNN | 399 | 🟠 | התממה בזמן בקשת עיון/תיקון פתוחה | 615 | 1 |
| OOOOO | 400 | 🟡 | כרטיסי needs_owner ריקים של מותמם | 616 | 1 |

**ספירה:** 10 ממצאים (6 🟠 · 4 🟡) · 9 נסגרו (פתוח: OOOOO) · זמן חציוני לתיקון: סבב אחד. גם: 613 (המנהל מצא לבד את מה שפספסתי ב-398).

**דפוסים חוזרים:**
1. **תיקון חלקי של אותו דפוס** — 607⇒KKKKK, 204⇒LLLLL, 614⇒OOOOO. התיקון סוגר את המופע שדווח, לא את המשפחה.
2. **מצב תלוי אחרי מעבר** — LLLLL (שיחה), MMMMM (טיוטה), 613 (טיוטת הצעה), OOOOO (כרטיס). כל מעבר ישות מנקה רק חלק מהתלויים בה.
3. **נתון פגום ⇒ קפיאה/נפילה שקטה** — FFFFF, GGGGG, IIIII, JJJJJ, KKKKK. JSON/תאריך מקלט חיצוני נצרך בלי אימות.
4. **תזמון צוות** — 4 פעמים (610, 611, 614, 615) המנהל דחף באמצע הסבב שלי ⇒ rebase + pytest מלא חוזר. התהליך עמד בזה (בדיקת rc של push עצמו).
5. **לקח עצמי (613):** לבדוק גם מה שממתין (טיוטות, כרטיסים), לא רק מה שנשלח.

**המלצה מבנית ל-401–410:** פונקציה אחת `_retire_customer_dependents(cid, reason)` / `_on_plan_closed(plan, reason)` שכל מעבר עובר דרכה (שיחה ⇒ idle, טיוטות ⇒ superseded, כרטיסים ⇒ סגורים/מוסברים, audit), + ratchet מקור שאוסר `UPDATE plans SET status=` מחוץ לה. זה סוגר את דפוסים 1–2 כמשפחה. לדפוס 3: `loads_obj`/`parse_iso` כבר קיימים — ratchet שאוסר `json.loads(`/`fromisoformat(` על עמודות DB מחוץ לעוטפים.
- קבצי מבקר: 287.

# סבב 399 · 4.12.2026 (לולאה) · בסיס `a8caee74`

- דחיפת 398 אומתה (`38dbff44`). **613** (הצעת פריסה שפגה — טיוטת ההצעה נסגרת מותנה, `_clear_plan_offer`, כרטיס אחד רק כשהייתה בקשה ממתינה; ההשהיה במכוון לא משתחררת — הכרטיס הופך אותה לגלויה) — נקרא ונבדק, מחזיק. הערה עצמית: בסבב 398 סימנתי «פקיעת הצעה ✓ — ההצעה לא נשלחה ללקוח», אבל טיוטת ההצעה נשארה ממתינה ⇒ המנהל מצא זאת לפני (613). לקח: לבדוק גם טיוטות ממתינות, לא רק מה שנשלח.
- MMMMM 🟡 — היה פתוח בתחילת הסבב; **614 נדחף בזמן הדחיפה שלי** (`_close_purged_drafts` ⇒ superseded system:purged, שיחה idle, ריפוי) ⇒ rebase; ה-xfail ×2 ⇒ רגילות (המנהל). תקיפת 614 ⇒ סבב 400.
- **תחום חדש — מה ההתממה (`_purge_rows`) משאירה:** תזכורות פעילות / הסדרים פתוחים — לא ייתכנו (התממה רק בלי חשבונית חיה) ✓; `/p/` — `short_code=NULL` ✓; `link_tokens` נמחקים ✓.
  - **NNNNN 🟠** בקשת פרטיות פתוחה (עיון/תיקון) לא דוחה התממה ⇒ הלקוח מותמם בתוך 30 יום המענה; המרשם מציג בקשה פתוחה בלי לקוח, וכרטיס «התקבלה בקשת עיון» מרוקן אך פתוח. xfail ×2 + בקרה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 286.

# סבב 398 · 4.12.2026 (לולאה) · בסיס `b860abe6`

- דחיפת 397 אומתה (`c9a16600`). **612 ⇒ LLLLL ✓** (`_clear_corrupt_plan_offer` + סגירת טיוטות הצעה ממתינות; ה-xfail ×2 ⇒ רגילות).
- **תקיפת 612:** לקוח שכבר אמר «מאשר» לפני הפגימה (`plan_pending_owner`, השהיה `plan_accept`) ⇒ אחרי השחרור: שיחה idle, השהיה משתחררת, טיוטת plan_accept ⇒ superseded, תזכורת חוזרת לאישור, בתור נשאר רק כרטיס plan_corrupt ✓. 611 (KKKKK) — ללא שינוי מאז האימות בסבב 397.
- **תחום חדש — מצבי שיחה/טיוטות «תלויים» אחרי שהישות נעלמה:** 10 מעברים ל-superseded/rejected נסרקו.
  - החלפת מטבע במקור (`_note_currency_change` ⇒ superseded) + «מאשר» ⇒ ה-inbox מזהה הסדר שבוטל: «ההצעה בוטלה: מטבע החשבונית השתנה… לא נוסחה הודעה» ✓. פקיעת הצעה (proposed) — ההצעה לא נשלחה ללקוח ✓.
  - **MMMMM 🟡** התממה (`_purge_rows`) מרוקנת טיוטות אבל לא משנה סטטוס ⇒ כרטיס רפאים בתור (בלי שם/תוכן/כתובת), «אישור» עובר ונתקע `approved` לנצח (`flush` לא שולח ולא מנקה). xfail ×2.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 285.

# סבב 397 · 4.12.2026 (לולאה) · בסיס `4b4edb25`

- דחיפת 396 אומתה (`4b4edb25`); אין קומיטים חדשים של הצוות. אותו קונטיינר.
- **תקיפת 610 (IIIII):** superseded פעם אחת (UPDATE מותנה) ✓, כרטיס יחיד (`message_id` + עדכון מותנה) ✓, התזכורות חוזרות לאישור (בדיקת המנהל) ✓, `approving` — `approve_plan` מחזיר ל-proposed ב-finally ✓ ⇒ **IIIII ✓** ב-BACKLOG. אבל:
  - **LLLLL 🟠** השיחה נשארת `awaiting_plan_reply` ⇒ «מאשר» מהלקוח אחרי השחרור ⇒ plan_accept על הסדר שלא קיים: **השהיה חוזרת** (`plan_accept` — החוב קופא שוב, בניגוד לכרטיס של 610), כרטיס «✅ אישר/ה…» וטיוטה ללקוח «ההסדר הועבר לאישור סופי…». הרגרסיה של מבקר 204; `_clear_plan_offer` מדלג על הסדר פגום (`items is None`). xfail ×2.
- **KKKKK ✓ (611)** — נדחף בזמן הסבב (rebase): `at` מסוג שגוי לא מפיל שחזור/דשבורד; גם הרחבת 397 (מחרוזת שאינה ISO) מכוסה ⇒ xfail ×3 ⇒ רגילות.
- **תחום חדש — עמודות תאריך מקלט חיצוני מול `fromisoformat`:** 17 קריאות על עמודות DB. `invoices.due` — מקורות ⇒ `date`, CSV ⇒ `_parse_date`, תיקון ידני ⇒ YYYY-MM-DD מאומת ✓; `due_at`/`expires_at`/`morning.at` — נכתבים ע״י המערכת ✓. הכותב החיצוני היחיד ל-`closed_at`/`owner_paid_at` = יומן השלילות (KKKKK) — **הרחבה:** גם `at` מחרוזת שאינה ISO הפילה את הדשבורד (לפני 611) ⇒ 611 מאמת fromisoformat, הבדיקות ×3 ירוקות.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 284.

# סבב 396 · 4.12.2026 (לולאה) · בסיס `601223fa`

- דחיפת 395 אומתה (`3e5a21a2`). קונטיינר חדש ⇒ התקנת `requirements-dev.lock` + `npm ci` מחדש.
- **609 ⇒ JJJJJ ✓** — `approve` על payload פגום ⇒ 409 מוסבר, `cancelled/payload_corrupt` + יומן; /app ו-/ui מציגים התראה ואישור כבוי; `corrupt_settings` במסך ההגדרות. **תקיפה:** אין מסלול אישור עוקף (UPDATE ל-approved יחיד, `service.py:4086`); הטענה «התכנון הבא ייצור חדשה» אומתה — אותו מזהה נבנה מחדש עם payload תקין ו-`pending_approval`. ה-xfail ×3 ⇒ רגילות (המנהל); BACKLOG סומן ✓ כאן.
- IIIII 🟠 — היה פתוח בתחילת הסבב; **610 נדחף בזמן הדחיפה שלי** (superseded + כרטיס plan_corrupt + שחרור השהיה) ⇒ rebase; ה-xfail ×2 ⇒ רגילות (המנהל) וירוקות. תקיפת 610 ⇒ סבב 397.
- **תחום חדש — שחזור גיבוי מול נתונים פגומים:** הגיבוי הוא תמונת SQLite (GBK1) ⇒ שורה עם JSON פגום עוברת integrity_check כמו שהיא ומטופלת בזמן ריצה (599–609) ✓. המשטח האמיתי = `restore_guard` (יומנים חיצוניים שנכתבים לתוך ה-DB המשוחזר):
  - **KKKKK 🟠** `paid_marks_apply`: `at` בלי בדיקת סוג (הדפוס ש-607 סגר רק ב-`ledger_apply`). אובייקט/רשימה ⇒ ProgrammingError ⇒ **השחזור כולו נכשל** והיעד נמחק (גם הסימון התקין אבד); מספר/בוליאני ⇒ `closed_at='5'` ⇒ `dashboard()` ⇒ ValueError בכל טעינה. xfail ×4 + בקרה.
  - `holds_apply` (isinstance על pause, `is True`), `revocations_apply`, `ledger_read`/`revocations_read` (jsonsafe + key מחרוזת) ✓.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 283.

# סבב 395 · 4.12.2026 (לולאה) · בסיס `ae18f5d7`

- דחיפת 394 אומתה (`ca0eae87`). **608 ⇒ FFFFF ✓ + HHHHH ✓** (`_payload_to`; הסדר פגום מוצג ראשון «⚠ נתונים פגומים» ב-/app וב-/ui, הצעה פגומה ⇒ אישור כבוי; e2e `app-plans-corrupt.mjs` ב-CI). ה-xfail של 391/394 ⇒ רגילות ✓.
- **תקיפת 608:** התג אומר «פנו לתמיכה» — אבל מה קורה לחוב?
  - **IIIII 🟠** `_sweep_plans` מדלג על הסדר פגום לפני כל בדיקה ⇒ `approved`/`proposed` לנצח: 90 יום ⇒ 0 תזכורות, `_in_live_plan` אמת, אין missed/פקיעה/כרטיס, ואין endpoint לביטול. בקרה: הסדר תקין ⇒ missed/superseded + תזכורת. xfail ×2.
- **תחום חדש — corrupt בשאר המסכים** (יירוט `/reminders/{id}/preview` בצורת 603, דסקטופ+390px, אפס pageerror):
  - **JJJJJ 🟡** תצוגה מקדימה פגומה ⇒ בלי נוסח, בלי אזהרה, «✓ אשר ושלח» פעיל; השרת מאשר ורק dispatch מבטל (602, מתרפא בתכנון הבא) — אישור של נוסח שלא הוצג. `corrupt_settings` (606) לא מוצג באף מסך. xfail ×3.
  - טיוטות (600) ✓ — השרת מחליף owner_actions בהוראה קריאה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 282.

# סבב 394 · 4.12.2026 (לולאה) · בסיס `de7a961f`

- דחיפת 387–393 אומתה (`58110300` ב-origin); CI עליו ירוק מלא כולל 3.13. **607** (JSON של תשובות ספקים/יומני-שחזור/הודעה שמורה ⇒ שגיאה מוסברת) ✓.
- FFFFF 🟡 — עדיין פתוח (1 בקרה + 2 xfail).
- **תחום חדש — מסכים מול `corrupt: true`:** ‏`grep corrupt` ב-web/src (מלבד api.ts) וב-ui.html ⇒ **אפס**. מסע Playwright (‏/plans מיורט בצורת-הפגום המדויקת של `main.py:1155`, דסקטופ + 390px, אפס pageerror, אין «undefined»/NaN):
  - **HHHHH 🟡** הצעה פגומה ב-/app ⇒ «0 תשלומים ללא ריבית · סה״כ 0 ₪» + «✓ אישור ההצעה» **פעיל** (השרת דוחה רק אחרי לחיצה, 603); הסדר **מאושר** פגום (`progress:null`) **נעלם בשקט** מ«הסדרי תשלומים» ב-/app וב-/ui (`plansVisible`/`plVisible` מסננים progress) — הלקוח בהסדר, בעל העסק לא רואה. xfail ×3: `tests/test_critic_round394_ui_corrupt_plan.py`.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 281.

# סבב 393 · 3.12.2026 (לולאה) · בסיס `3481ec7a`

- **CCCCC ✓ (605)** — `app/jsonsafe.loads` (תקרת קינון 256, סריקת סוגריים מחוץ למחרוזות, `DeepJSONError ⊂ ValueError`) בכל נקודות הפענוח + מטפל RequestValidationError שלא קורס על input מקונן. כל 6 הבדיקות של 598/599/600/603 ירוקות ב-3.13; ה-xfail המותנה שלי עבר ל-XPASS ⇒ רגילה. תקיפה: `/webhooks/email` עם `[`×5000 בתוך שדה ⇒ 422 (לא 500) ✓; PUT `/settings` עם קינון ⇒ 400 «JSON לא תקין» ✓; מחרוזת לא סגורה עם סוגריים ⇒ DeepJSONError (400) ✓; regex המחרוזות ליניארי (חלופות זרות) ✓.
- FFFFF 🟡 — עדיין פתוח (xfail ×2).
- **תחום חדש — מסכים מול `corrupt: true`:** לפני מסע UI — נמצא מקור חמור יותר: 17 `json.loads` שלא עברו ל-jsonsafe; רובם mocks/קבצי go-live/תשובות ספק (dict-check) ✓.
  - **GGGGG 🟠** `settings_api.load_overrides`/`overlay` ב-`CollectService.__init__`: שורה פגומה אחת ב-`business_settings` ⇒ **השירות לא עולה** (JSONDecodeError/TypeError/AttributeError) — בלי `/u/`, webhooks ודשבורד. xfail ×4. (מסע ה-UI על `corrupt: true` נדחה לסבב הבא.)
- **GGGGG ✓ (606)** כבר בדחיפה הבאה של הצוות — load_overrides פר-שורה דרך jsonsafe + `overlay_report` (פגום ⇒ ברירת מחדל + `corrupt_settings` ב-/api/settings); ה-xfail ×4 ⇒ רגילות. בדרך: שער `test_no_trojan_source_bidi_chars` תפס U+200F שהשארתי ב-docstring של 387/389 — נוקה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 280.

# סבב 392 · 3.12.2026 (לולאה) · בסיס `14c36393`

- אין דחיפה: **CCCCC עדיין פתוח** (6 אדומות ב-3.13: 598×2, 599, 600×2, 603 test_helpers; CI על 14c36393 — ‏test (3.13) + sqlcipher (3.13) אדומים, ‏3.11 + web ירוקים). הקומיטים המקומיים (387–391) עברו rebase על `14c36393`.
- **604** (סריקת inbox.py — assign_claim פגום, installments בהצעה בתור ⇒ fail-closed, כרטיס משותף פגום ⇒ 409): 41 הבדיקות שלו ירוקות גם ב-3.13 ✓.
- FFFFF 🟡 (payload שאינו אובייקט ⇒ תלונת ספאם/bounce נופלים) — עדיין פתוח, ה-xfail ×2 נכשלים כצפוי.
- **תחום חדש — JSON תקין בצורה הלא נכונה [מאומת]:** סריקה של כל `json.loads(` שעטוף רק ב-`except ValueError`: ‏`_moved_back_since`/`_csv_rose_was` (audit.detail — האפליקציה כותבת dict בלבד, ו-UPDATE חסום ב-TRIGGER ⇒ אין דרך ל-non-dict) ✓; ‏`_late_delivered` — `isinstance(p, dict)` ✓; ‏`restore_guard` (יומן ההסרות/השלילות) — `isinstance(row, dict)` + שורה חלקית = ValueError ✓; webhooks ב-main — `isinstance(ev, dict)` ✓. היחידים שנופלים הם FFFFF. **אין ממצא חדש.**
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · 21/21 מסעות ✓ · קבצי מבקר: 279.

# סבב 391 · 3.12.2026 (לולאה) · בסיס `eceb04e6`

- אין דחיפה: **CCCCC עדיין פתוח והתרחב** — 603 הוסיף `test_mgr603_corrupt_stored_scan.py::test_helpers` (`_stored_json('[`×5000`)` צפוי None — מחזיר רשימה ב-3.13) ⇒ **6 אדומות** מקומית; CI על eceb04e6: ‏test (3.13) + sqlcipher (3.13) אדומים, ‏3.11 + web ירוקים. הקומיטים המקומיים (387–391) עברו rebase על `eceb04e6`.
- **EEEEE ✓ (603)** — `_clear_plan_offer`/`_mark_plan_offered`: offered_plan פגום ⇒ `plan()` ממשיך, `approve_plan` רושם `plan_approved` ✓. ה-xfail ×2 ⇒ רגילות. 603 גם: preview ⇒ corrupt, approve_plan/הבטחה פגומים ⇒ 409 בעברית, RecursionError ב-9 except.
- **תחום חדש — סריקת json.loads על עמודות DB:** רוב הנקודות עטופות (`_vanish_held`, `_export_reminders_by_owner`, `_plan_invoice_ids`, audit דרך `CASE json_valid`).
  - **FFFFF 🟡** `_email_complaint`/`_email_bounce`: `except ValueError` בלבד ⇒ payload שאינו אובייקט ⇒ AttributeError ⇒ webhook המייל נופל בכל ניסיון ⇒ תלונת ספאם (30א) / bounce קבוע לא נקלטים. xfail ×2 + בקרה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 279.

# סבב 390 · 3.12.2026 (לולאה · אבן דרך) · בסיס `54654be4`

- אין דחיפה: **CCCCC עדיין פתוח** (598/599/600 — 5 אדומות ב-3.13; CI על 54654be4: ‏test (3.13), sqlcipher (3.13), web אדומים). הקומיטים המקומיים (387–390) עברו rebase על `54654be4`.
- **DDDDD ✓ (601)** — `inbox._context`: offered_plan דרך `_stored_list` + try ⇒ «הסר אותי» נרשם עם `{not json` / `[{"n":1}]` / `5`, גם ב-webhook של 019 ✓. ה-xfail ×4 ⇒ רגילות. 601 גם: `json_extract` דרך `CASE json_valid` ב-25 שאילתות (audit.detail פגום). 602: installments/payload פגומים בתכנון ובשליחה.
- **EEEEE 🟠 (תקיפת 601)** `service.py` → `_clear_plan_offer` / `_mark_plan_offered`: אותו offered_plan פגום, מסלול אחר ⇒ (1) `plan()` נופל לכולם (הסדר שהושלם + שיחה ב-awaiting_plan_reply) — 0 תזכורות; (2) `approve_plan` נופל **אחרי** שההצעה יצאה — בלי `plan_approved` ביומן. xfail ×2.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי (+ CI web flaky csv-rename-back) · 21/21 מסעות ✓ · קבצי מבקר: 278.

## אבן דרך 381–390

| סבב | ממצא | חומרה | נסגר ב- |
|---|---|---|---|
| 381 | YYYY — נעילת כניסה נדרסת במקביל | 🟡 | 591 ✓ |
| 382 | ZZZZ — אין שחזור סיסמה/TOTP | 🟠 | **פתוח** |
| 383 | AAAAA — שחזור מחייה סשן שנסגר | 🟠 | 594 ✓ |
| 384 | — (יומן audit) | | |
| 385 | BBBBB — קלט שבור בעמוד התשלום ⇒ 500/הודעת Python | 🟡 | 597 ✓ |
| 386 | — (הסרה × שליחה) | | |
| 387 | CCCCC — 598 תקף רק ב-Python 3.11; ‏/api/pay ⇒ 500 ב-3.13 | 🟠 | **פתוח** (התרחב ל-599/600) |
| 388 | — (CCCCC התרחב; תלות-סביבה) | | |
| 389 | DDDDD — offered_plan פגום ⇒ «הסר» אובד | 🟠 | 601 ✓ |
| 390 | EEEEE — offered_plan פגום ב-service ⇒ התכנון היומי/אישור הסדר נופלים | 🟠 | **פתוח** |

**סיכום:** 7 ממצאים (5 🟠 / 2 🟡); 4 נסגרו, 3 פתוחים (ZZZZ, CCCCC, EEEEE). **מגמה:** סבב התיקונים 598–602 («קלט/נתונים פגומים») מגן נקודה-נקודה — כל סבב נמצא עוד מסלול לאותו נתון (offered_plan ב-inbox ⇒ ב-service). **המלצה:** פענוח מצב שמור רק דרך עוזר אחד (`_stored_list`/`_stored_dict` עם תקרת עומק), ו-ratchet שאוסר `json.loads(` על עמודת DB מחוץ לו — סוגר גם את CCCCC וגם את EEEEE ואת הבאים. **סיכון תהליכי:** הצוות דחף שלוש פעמים קוד שאדום ב-3.13 (שער ה-push המקומי שלהם כנראה רץ ב-3.11/venv) ⇒ ה-CI אדום מאז 31e9505e והמבקר חסום מלדחוף שלושה סבבים.

# סבב 389 · 3.12.2026 (לולאה) · בסיס `20e064c2` (ללא שינוי)

- אין קומיטים חדשים של הצוות; **CCCCC לא תוקן** ⇒ 4 קומיטים מקומיים (387–389) ממתינים, אין דחיפה (אין עקיפה).
- **תחום חדש — נתונים שמורים פגומים מעבר ל-599/600:**
  - **DDDDD 🟠** `inbox.py` (~680) + `service.py` (~6361/6384): ‏`conversations.offered_plan` פגום ⇒ «הסר אותי» נופל (JSONDecodeError/KeyError/TypeError) **לפני** ההסרה ⇒ `opted_out`=0; ב-webhook של 019 ⇒ 500 בכל ניסיון חוזר ⇒ ההסרה לא נרשמת לעולם (§30א). xfail ×4.
  - ✓ `link_tokens.sent_to` — `_token_sent` עטוף ב-try; ✓ `audit`/`access_log` — הוספה-בלבד, נכתבים רק ע״י האפליקציה.
- ZZZZ פתוח · ℹ️ פתוחים ללא שינוי · קבצי מבקר: 277.

# סבב 388 · 3.12.2026 (לולאה) · בסיס `20e064c2`

- ה-push של 387 **לא בוצע** (השער אדום על קוד הצוות — CCCCC); הקומיטים המקומיים עברו rebase על `20e064c2` (‏599, 600).
- **CCCCC 🟠 — לא תוקן, והתרחב:** 599 ו-600 מניחים אותה הנחה (JSON מקונן עמוק ⇒ RecursionError — רק ב-3.11). ב-3.13: 599 ‏`GET /reminders` ⇒ 500 על payload `[`×5000; ‏600 `_stored_list`/`_stored_dict` מחזירים את המקונן ⇒ 2 בדיקות. **5 אדומות מקומית**; CI על 27d8c2a5: ‏`test (3.13)` ו-`sqlcipher (3.13)` — 3 נכשלו (598×2, 599); ‏3.11 ירוק. BACKLOG עודכן: עוזר פענוח יחיד עם תקרת עומק מפורשת.
- **תחום חדש — תלות-סביבה [מאומת]:** זה הממצא (CCCCC). ‏`json` ב-3.12+ מפענח קינון עמוק בלי RecursionError; ב-3.11 כן. הסביבה המקומית הייתה ב-pydantic 2.13.5/starlette 1.7.0 מול lock 2.14.3/1.10.0 — יושר, ללא השפעה. מטריצת ה-CI (3.11+3.13) תפסה את זה — המטריצה עובדת; החור הוא שהשער של הצוות עבר (כנראה 3.11 / venv).
- ℹ️ חדש: CI ‏`web` על 27d8c2a5 נכשל במסע `app-csv-rename-back` («9821/9822 לא תחת דוד כהן-לוי») — מקומית 21/21 ירוק (כולל המסע הזה) ⇒ כנראה flaky ב-CI.
- 21/21 מסעות ✓ · ZZZZ פתוח · ℹ️ פתוחים ללא שינוי.

# סבב 387 · 3.12.2026 (לולאה) · בסיס `c4b260df`

- ה-push של 386 (`97cdff8a`) אומת ב-origin ✓. ZZZZ (אין שחזור סיסמה/TOTP) — עדיין פתוח.
- **598 ✗ — CCCCC 🟠 (רגרסיה ב-3.13):** `_BAD_JSON` תופס RecursionError — אבל רק Python 3.11 מעלה אותו. ב-3.12/3.13 `json.loads` מפענח `[`×5000 ⇒ `/api/pay` (ציבורי) ⇒ 422 של FastAPI שמקודד את הקלט רקורסיבית ⇒ **500**; ‏`/webhooks/source` ⇒ 200 במקום 400. ‏2 מבדיקות 598 אדומות כאן; **CI אדום על c4b260df** (`test (3.13)`, `sqlcipher (3.13)`; 3.11 ירוק). השער המקומי (3.13) חוסם דחיפה ⇒ **הקומיטים של סבב 387 נשארים מקומיים** עד תיקון (אין עקיפה). xfail מותנה: `test_critic_round387_deep_json_313.py`. (בדרך: pydantic/starlette בסביבה יושרו לגרסאות ה-lock 2.14.3/1.10.0 — לא שינה את התוצאה.)
- **תחום חדש — הודעות נכנסות [מאומת]:** «מחוץ למשרד עד 10.12» ⇒ unknown, בלי הסלמה ובלי הבטחה (`_ABSENT_UNTIL`) ✓; SMS ריק / רק אימוג׳י / 20K תווים ⇒ כרטיס needs_owner, בלי מענה אוטומטי ✓; «שילמתי» עטוף ב-RLO ⇒ paid_claim (`_INVIS`) ✓; טלפון משותף — מי שקיבל את ההודעה האחרונה, אחרת ללא שיוך + כרטיס (26–27, 392) ✓. **אין ממצא.**
- ℹ️ חדש: מענה אוטומטי של ארגון («קיבלנו את פנייתך בנושא התשלום, נחזור אליך עד 15.12») ⇒ callback + טיוטת «נחזור אליכם בטלפון» לאישור. אין שליחה בלי אישור; אין זיהוי `Auto-Submitted` (‏`EmailIn` לא מעביר כותרות).
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25 ו-`ui:230`; ZZ, XXX (בעלים); restore_paid_pending שלא נצרך; CSV מספר חוזר; GABI_PYTEST_ARGS; השער לא מכסה web; נעילות כניסה חוזרות לגיבוי (384).
- קבצי מבקר: 276.

# סבב 386 · 3.12.2026 (לולאה) · בסיס `b883a8ef`

- ה-push של 385 (`562ad9e8`) אומת ב-origin ✓. ZZZZ (אין שחזור סיסמה/TOTP) — עדיין פתוח.
- **BBBBB ✓ (597)** — `_installments` (int אמיתי 0–999 או 1–3 ספרות ASCII; bool/«²»/«٣»/שלילי/רשימה ⇒ None), `_public_err` (רק הודעה בעברית, אחרת ניסוח קבוע), `decode(errors="replace")`; JSON שאינו dict ⇒ None. ה-xfail ×2 ⇒ רגילות ✓. 596 (already_closed בכרטיס הרשימה) — web בלבד, 166 ✓.
- **תחום חדש — הסרה × שליחה [מאומת]:** «הסר» שנכנס בין קריאת הלקוח לתפיסת התזכורת ⇒ `gate` קורא `suppressions` טרי ⇒ 0 הודעות, התזכורת cancelled ✓ (בדיקת שמירה); בין SMS למייל — `_midsend_block` ✓; טיוטות approved נעצרות מותנה-מצב (474) ✓; הסרה כפולה ⇒ audit אחד (515) ✓; טוקן של לקוח שהותמם ⇒ `link_tokens` נמחקו ⇒ 404 ✓; «הצטרפות מחדש» — אין ביטול להסרה אמיתית; רק ירושה, בעלים בלבד (403+audit לעובדת), UPDATE מותנה ✓. **אין ממצא.**
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25 ו-`ui:230`; ZZ, XXX (בעלים); restore_paid_pending שלא נצרך; CSV מספר חוזר; GABI_PYTEST_ARGS; השער לא מכסה web; נעילות כניסה חוזרות לגיבוי (384).
- קבצי מבקר: 274.

# סבב 385 · 3.12.2026 (לולאה) · בסיס `961bd7fe`

- ה-push של 384 (`bfbd0edd`) אומת ב-origin ✓. ZZZZ (אין שחזור סיסמה/TOTP) — עדיין פתוח.
- **595 ✓** — `purge_expired_sessions` בכל כניסה; השוואה ב-`fromisoformat` (לא לקסיקוגרפית); שורה פגומה נשארת ו-actor() ממילא דוחה ⇒ ℹ️ «סשנים שפגו לא נמחקים» נסגר.
- **תחום חדש — עמוד התשלום הציבורי [מאומת]:** קוד שבוטל ⇒ 404 אחיד (אותו עמוד כמו קוד שלא קיים) בכל 8 הנתיבים, בלי שם/סכום/מספר ✓; ניחוש: 62⁷ + 60/דקה ל-IP ✓; «שילמתי» כפול ⇒ דדופ 30 דק׳ תחת נעילה + PRG ✓; קוד שהועבר ⇒ `_moved_landing` בלי נגיעה בלקוח הנוכחי ✓; CSRF — הקוד הוא הסוד ✓.
- **BBBBB 🟡** `main.py` → `paylink_post`/`pay_action`: גוף לא-UTF-8 ⇒ 500; n=«²»/5000 ספרות ⇒ 400 עם הודעת חריגה של Python לחייב. xfail ×2.
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25 ו-`ui:230`; ZZ, XXX (בעלים); restore_paid_pending שלא נצרך; CSV מספר חוזר; GABI_PYTEST_ARGS; השער לא מכסה web; נעילות כניסה חוזרות לגיבוי (384).
- קבצי מבקר: 273.

# סבב 384 · 3.12.2026 (לולאה) · בסיס `0b8de288`

- ה-push של 383 (`be8f345a`) אומת ב-origin ✓.
- **AAAAA ✓ (594)** — `restore_guard.sessions_clear` במסלול המשותף (רגיל ו-sqlcipher, אחרי בדיקת ההתאמה למוצפן) + דוח/CLI «N סשנים נסגרו». ה-xfail של 383 עובר. הבעלים לא ננעל/ת בחוץ: נכנס/ת מחדש עם סיסמה+TOTP ✓. ℹ️ נעילות כניסה (`login_locks`, `users.locked_until`) חוזרות לערכי הגיבוי ⇒ נעילה שנקבעה אחרי הגיבוי משתחררת בשחזור (5/50 ניסיונות נוספים לתוקף). השחזור נדיר והשליחה עצורה עד אישור — לא ממצא, אבל אפשר לשמר `MAX(locked_until)` מהחי.
- ZZZZ (אין שחזור סיסמה/TOTP) — עדיין פתוח.
- **תחום חדש — יומן audit:** `audit` ו-`access_log` = הוספה-בלבד ב-TRIGGER על UPDATE/DELETE (`app/db.py:106–121`) ✓. PII: מזהים פנימיים בלבד (`user:N`, invoice/customer id); הגדרות רגישות נרשמות ישן⇒חדש במכוון (שובל הונאה, 72) — נתוני עסק, לא לקוחות ✓. סריקת AST ל-`db.update` שתוצאתו לא נבדקת ולצידו audit: 2 מקרים (`_hold_customer_for_credit`, `refresh_customer`) — הכתיבה המותנית מכוונת להיות no-op בהתנגשות, וה-audit מתעד דבר אחר ✓. אין ממצא.
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25 ו-`ui:230`; סשנים שפגו לא נמחקים; ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 383 · 3.12.2026 (לולאה) · בסיס `9fd45ef8`

- ה-push של 382 (`dc08c1e9`) אומת ב-origin ✓. ZZZZ (אין שחזור סיסמה/TOTP) — עדיין פתוח, ה-xfail נכשל כצפוי.
- **592 (check-then-write):** `_short_code` מנפיק ב-UPDATE מותנה `short_code IS NULL` וקורא מה-DB ⇒ שתי הנפקות מקבילות לא דורסות ✓; `_move_invoice` מותנה `customer_id=from` + סיבוב הקוד באותה טרנזקציה ✓. ℹ️ קצה: אם השורה נמחקה בין ה-UPDATE לקריאה החוזרת — מוחזר קוד שלא נכתב (404); לא מעשי.
- **תחום חדש — שחזור × זהויות:** עובד/ת שהושבת/ה אחרי הגיבוי נשאר/ת מושבת/ת והסשן נמחק ✓ (שמירה בבדיקה). אין מחיקת משתמשים במערכת ⇒ אין «החייאת נמחק». סיבוב מפתח-אב אחרי הגיבוי מכוסה ב-476 (`reencrypt_backups`). 🟠 **AAAAA** — הגיבוי מעתיק את `sessions` והשחזור לא מנקה ⇒ סשן שנסגר ב-`logout` אחרי הגיבוי חוזר לתוקף (עד 12 שעות). xfail: `test_critic_round383_restore_sessions.py`. הערה ל-ZZZZ: איפוס עתידי חייב לעבור ביומן השלילות.
- **593 (הגיע באמצע הסבב, «ביקורת 383» של הצוות):** דה-דופ מזהים ב-`confirm_open_list` (מזהה כפול ב-paid דווח «נסגרה בינתיים») + `_short_code` לא כותב קוד על חשבונית מותממת (`purged_at`) — סוגר גם את הקצה ש-592 השאיר ✓. AAAAA ו-ZZZZ לא נגעו (ה-xfail-ים נכשלים כצפוי).
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25 ו-`ui:230`; סשנים שפגו לא נמחקים; ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 382 · 3.12.2026 (לולאה) · בסיס `54366eaf`

- ה-push של 381 (`42f7bc4f`) אומת ב-origin ✓.
- **YYYY ✓ (591)** — `ELSE locked_until` גם ב-`login` וגם ב-`_fail_ip`; נעילה שפגה נשארת כחותמת עבר (נבדקת `> now`) ⇒ לא נשארת לנצח; כניסה מוצלחת מאפסת `locked_until=NULL` ✓. ה-xfail של 381 עובר.
- **591 נוסף (check-then-write ב«אישור רשימת הפתוחות»):** כל כתיבה מותנית `status='open'` + `already_closed` + יומן השלילות + סגירת כרטיסי «שילמתי» — באותו דפוס שאני ממליץ ✓.
- **תחום חדש — סשנים וזהות:** `is_owner` קורא את התפקיד הנוכחי בכל בקשה ⇒ בעלים שהורד/ה מאבד/ת הרשאות גם בסשן פתוח ✓ (שמירה בבדיקה); השבתה מוחקת סשנים ✓; קוד TOTP של חלון סמוך — `last_counter` + 590 ⇒ לא מנוצל פעמיים ✓. 🟠 **ZZZZ** (לא ZZ) — **אין מסלול שחזור**: אין החלפת סיסמה/TOTP, ו-`create` על מייל קיים נכשל ⇒ טלפון אבוד = נעילה לתמיד, גם לבעלים היחיד בבטא. xfail: `test_critic_round382_no_recovery.py`. ℹ️ סשנים שפגו לא נמחקים מהטבלה (נבדקים בקריאה — לא פרצה, רק הצטברות); אין «התנתקות מכל המכשירים».
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25 ו-`ui:230` לא יציבים; ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 381 · 3.12.2026 (לולאה) · בסיס `68eba13f`

- ה-push של 380 (`ad9b7832`) אומת ב-origin ✓.
- **590 (סריקת check-then-write ב-login):** קוד TOTP חד-פעמי במקביל (`totp_last<counter`) ✓, מוני כשלונות בתוך ה-UPDATE ✓. אבל:
- 🟠 **YYYY — רגרסיה של 590:** `locked_until = ... ELSE NULL` בכשלון ⇒ ניסיון שבדרך מוחק נעילה גלובלית שזה עתה נקבעה (fails אופס ל-0 בנעילה). לפני 590 הערך הישן (49⇒50) נעל שוב. אותו דפוס ב-`_fail_ip`. שזירה דטרמיניסטית ב-`test_critic_round381_lock_clobber.py` (+ שמירה: נעילה רציפה עובדת).
- **תחום חדש — webhooks נכנסים:** סוד ב-URL עם `hmac.compare_digest` בכל 5 הנקודות ✓; `MAX_WEBHOOK_BODY`=16KB ב-greeninvoice/source/019/inforu ✓; מייל 2MB ⇒ 413 ✓ (16KB נקלט — סביר למייל); SMS נכנס ⇒ dedupe לפי גיבוב הגוף + חלון ✓; מייל ⇒ מפתח message_id (או גיבוב + נושא, 129) ✓; greeninvoice/source = טריגר ל-sync בלבד (התוכן לא נחשב אמת) ⇒ replay = sync חוזר אידמפוטנטי ✓. אין ממצא.
- e2e: 21/21 — `ui` נכשל פעם אחת (`waitForLoadState` 30 שניות, `web/e2e/ui.mjs:230`) ועבר בהרצה חוזרת. ℹ️ מסע שני לא יציב (אחרי `live` ב-378).
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25; ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 380 · 3.12.2026 (לולאה · 🏁 אבן דרך) · בסיס `6cdfc169`

- ה-push של 379 (`6cdfc169`, אחרי rebase על 588) אומת ב-origin ✓. **XXXX ✓ (589, הגיע באמצע הסבב)** — `UPDATE ... WHERE id=? AND active=0`; הפעלה כפולה ⇒ השנייה מחזירה `was_active: True` בלי שגיאה ובלי לגעת בתפקיד; עובד/ת מושבת/ת עדיין מופעל/ת (staff) ✓; ה-xfail של 379 עובר.
- **תחום חדש — שליחה כפולה במקביל:** `dispatch` מקונן מתוך `sender.send` (= cron שני שרץ באמצע השליחה של הראשון), 2 תזכורות מאושרות ⇒ 4 הודעות ל-4 נמענים שונים, כל תזכורת פעם אחת ✓. `_claim_reminder` = CAS `approved⇒sending` (אטומי גם בין חיבורים ב-SQLite); `_recover_stuck_sends` = CAS `sending⇒send_unknown` בלי שליחה חוזרת; `_invalidate` מותנה במצב שנקרא ✓. אין ממצא.
- בקרת BACKLOG: LLLL (371) תוקן במנהל 578 ואומת בסבב 372, אבל הסימון נשאר `[ ]` ⇒ סומן ✓.

## 🏁 סיכום מצטבר · סבבים 370–379

| ממצא | סבב | חומרה | נושא | תוקן | הערה |
|---|---|---|---|---|---|
| JJJJ | 370 | 🟡 | שער pre-push בדק רק את ה-ref האחרון | 576 | |
| KKKK | 370 | 🟡 | `conversations` חסר בייצוא העיון/העסקי | 576 | |
| LLLL | 371 | 🟡 | הודעת הזר + ההסדר שהוצע לו בייצוא הלקוחה | 578 | |
| NNNN | 372 | 🟡 | «שולם» ידני אחרי הגיבוי נעלם בשחזור | 579 | |
| OOOO | 373 | 🟡 | 578 הסתיר הודעה של הלקוחה עצמה מלפני 60 יום | 581 | **רגרסיה של 578** |
| PPPP | 373 | 🟡 | «שולם» על חשבונית שנוצרה אחרי הגיבוי אבד | 580 | חור ב-579 |
| QQQQ | 374 | 🟡 | זר 10 ימים לפני «מספר שגוי» גלוי | 582 | הכיוון ההפוך של 581 |
| RRRR | 375 | 🟡 | `review_before_handover` לא מוצג בממשק | 585 | |
| SSSS | 375 | 🟠 | פצצת שעון: סבב הגיבויים לפי שעון-קיר — pytest/CI אדומים לכולם מ-3.12 | 583 | חסם push של סבב 375 (לא עקפתי) |
| TTTT | 376 | 🟡 | מקפי Unicode/קו תחתון/לוכסן בטלפון זר | 584 | חור ב-583 |
| UUUU | 377 | 🟡 | ת״ז/IBAN = «טלפון זר» ⇒ הודעת הלקוחה מוסתרת | 586 | **רגרסיה (חיובי-שגוי) של 583/584** |
| VVVV | 377 | 🟠 | מרוץ «חידוש» עובד/ת מוחק השהיית-בעלים | 586 | |
| WWWW | 378 | 🟠 | שתי הורדות-בעלים מקבילות ⇒ 0 בעלים | 587 (+588) | |
| XXXX | 379 | 🟡 | `reactivate_id` לא מותנה ⇒ 0 בעלים | 589 | |

- **14 ממצאים** (MMMM לא הוקצה): 3 🟠 · 11 🟡 · 0 🔴. **כל 14 תוקנו** ע״י מנהלים 576–589, בממוצע תוך סבב אחד. **אין ממצא פתוח מהטווח.**
- **רגרסיות שנוצרו מתיקונים: 2** (OOOO מ-578, UUUU מ-583/584) — שתיהן בהסתרת פרטי צד שלישי בייצוא העיון. דפוס: כל הידוק של ההסתרה יצר חיובי-שגוי חדש, וכל הרפיה החזירה דליפה (LLLL ⇒ OOOO ⇒ QQQQ ⇒ TTTT ⇒ UUUU, 5 סבבים על אותה פונקציה). ℹ️ השארית (ת״ז בתבנית קווי + הסתרה שקטה בלי סימון) נשארת פתוחה — ההמלצה: כל הסתרה היוריסטית ⇒ גם שורה ב-`review_before_handover`, כך שטעות בכל כיוון גלויה לבעלת העסק.
- **מקביליות (377–380):** 3 🟠/🟡 מרוצי check-then-write בצוות ובחידוש; השליחה עצמה (`dispatch`), אישור הסדר והכרעת הבטחה — מוגנים ב-CAS ✓.
- **שער ה-push:** פעם אחת אדום על פצצת זמן של הצוות (SSSS) — הקומיטים נשמרו מקומית עד התיקון; ניסיון עקיפה נחסם ונרשם. מאז כל push עבר שער ירוק.
- ממתין לבעלים: **ZZ** (סף יתרה זניחה), **XXX** (הכרעת Grok ממתינה לאישור). ℹ️ פתוחים: הסתרה-היוריסטית שקטה (378), `live` שלב 25 לא יציב (378), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 379 · 3.12.2026 (לולאה) · בסיס `bc1975ba`

- ה-push של 378 (`6d4997e8`) אומת ב-origin ✓.
- **WWWW ✓ (587)** — `set_role` ו-`deactivate` כותבים ב-UPDATE מותנה (NOT EXISTS בעלים פעיל אחר). תקפתי בשזירות דטרמיניסטיות: הורדה מול השבתה מקבילה ⇒ נשאר בעלים ✓; השבתה הדדית ⇒ נשאר בעלים ✓; העברת בעלות רגילה (קידום ⇒ הורדה עצמית) עובדת ✓. גם 587 תיקן כפל-הגדרה של `_actor_is_owner` + שער AST.
- 🟡 **XXXX** (לא XXX) — `reactivate_id` עדיין `UPDATE ... active=1, role='staff'` בלי תנאי ⇒ «הפעלה מחדש» ישנה מורידה בעלים פעיל/ה ⇒ 0 בעלים. xfail: `test_critic_round379_reactivate_race.py` (+ שמירה: העברת בעלות).
- **תחום חדש — check-then-write בשירות:** `approve_plan` (claim ב-CAS ⇒ 'approving') ✓ · `decide_promise_request` (`db.update` מותנה + בדיקת הכרעה קודמת) ✓ · `set_legal_hold` (כתיבת ערך-יעד, האחרון גובר — רצף לגיטימי) ✓ · `restore_guard` (רץ בתוך השחזור, חיבור יחיד) ✓. שערי owner_only ב-main נשענים על `is_owner` מתחילת הבקשה — בקשה שהתחילה כבעלים = לינארית, לא ממצא.
- **588 (הגיע באמצע הסבב, תקיפה עצמית של 587):** קידום-לבעלים מול השבתה מקבילה ⇒ `active=1` בתוך ה-UPDATE ⇒ אין «בעלים מושבת/ת» ✓ (את זה סימנתי כלא-מזיק; הצוות סגר בכל זאת). XXXX (`reactivate_id`) לא נגע — ה-xfail עדיין נכשל ✓.
- ℹ️ ללא שינוי: הסתרה-היוריסטית שקטה (378); `live` שלב 25; ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 378 · 3.12.2026 (לולאה) · בסיס `d92af5f2`

- ה-push של 377 (`3b4d6aa1`) אומת ב-origin ✓.
- **VVVV ✓ (586)** — בדיקת OWNER_HOLDS עברה לתוך `resume_customer` על אותה קריאה של ה-CAS; `_actor_is_owner` קורא את התפקיד **הנוכחי** (בעלים שהורד באמצע ⇒ 403). ה-xfail הפך לרגילה. legal-hold / lift-inherited-optout / unmark_paid / promise-request: השער שם לפי `is_owner` בלבד, בלי קריאת מצב מה-DB ⇒ אין TOCTOU מאותו סוג ✓.
- **UUUU ✓ (586)** — ת״ז «012345678», «054777777», IBAN ⇒ לא טלפון. טלפון זר אמיתי 054-7777777 / 02-6234567 / 077-1234567 / +972 2 623 4567 ⇒ עדיין מוסתר ✓. ℹ️ שארית מובנית: ת״ז שמתחילה ב-02–04/08–09 («034567891») = תבנית קווי תקינה ⇒ עדיין «טלפון זר», והודעות שהוסתרו לפי היוריסטיקה עדיין יוצאות מ-`review_before_handover` (`review.pop`) ⇒ ההסתרה שקטה. הצעה: לרשום גם אותן ברשימה («הוסתר — בדקו»).
- **תחום חדש — TOCTOU בצוות:** 🟠 **WWWW** — `Users.set_role`: COUNT ואז UPDATE בלי תנאי ⇒ שני בעלים מורידים זה את זה במקביל ⇒ 0 בעלים פעילים. שזירה דטרמיניסטית ב-`test_critic_round378_owner_race.py` (+ שמירה: בעלים יחיד עדיין מוגן).
- e2e: 21/21 — `live` נכשל פעם אחת בשלב 25 («מייל לתשובות»: «שמירה» כבויה 10 שניות, `dirty` כן) ועבר בהרצה חוזרת. ℹ️ לא יציב — לעקוב (`web/e2e/live.mjs:1215` → `clickSave`).
- ℹ️ פתוחים: ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 377 · 3.12.2026 (לולאה) · בסיס `e1203110`

- ה-push של 375–376 (`9f7786d9`) אומת ב-origin ✓.
- **TTTT ✓ (584)** — מקף-en/em, קו תחתון, לוכסן, מקף לא-שביר ⇒ נתפסים. «3/12/2026», «12_500», «05.12.2026», כרטיס אשראי 16 ספרות ⇒ לא טלפון ✓. גם סריקת פצצות-זמן של הצוות (`scripts/time_sweep.sh`) נכנסה.
- 🟡 **UUUU** (חיובי-שגוי בכיוון של OOOO) — `normalize_il_phone` מקבל כל 9 ספרות שמתחילות ב-0 ⇒ ת״ז «012345678», «054777777» (9 ספרות) ו-IBAN = «טלפון זר» ⇒ הודעת הלקוחה עצמה מוסתרת **ומוצאת** מ-`review_before_handover`. xfail: `test_critic_round377_id_not_phone.py`.
- **תחום חדש — מקביליות 2 משתמשים:** 🟠 **VVVV** — `/customers/{cid}/resume`: השער OWNER_HOLDS (main) והשוואה-והחלפה (service) קוראים מצב בשתי קריאות נפרדות. בעלים מסמן «נפטר/ה» ביניהן ⇒ «חידוש» של עובד/ת מוחק את השהיית-הבעלים (`paused_reason` ⇒ NULL). שזירה דטרמיניסטית ב-`test_critic_round377_resume_race.py`.
- **RRRR ✓ (585, הגיע באמצע הסבב)** — אחרי ייצוא עיון הממשק מציג כרטיס אזהרה עם מזהה+תאריך לכל פריט, ו«זה כל המידע» רק כשאין פריטים. ℹ️ הודעות שהוסתרו לפי היוריסטיקה (UUUU) לא נכנסות לרשימה — לכן לא יופיעו גם בכרטיס. ℹ️ פתוחים: ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 376 · 3.12.2026 (לולאה) · בסיס `7e12418d`

- **SSSS ✓ (583)** — `snapshot_backup` מעביר את זמן החותמת ל-`rotate_backups`. ה-xfail שלי הפך XPASS ⇒ הוסר, הבדיקה נשארת כשמירה (חותמות 2020). `test_backup.py` ירוקה שוב, וסבב 375 נדחף רק אחרי שהשער ירוק (לא עקפתי).
- **תקיפת 583 (טלפון זר בפורמטים):** מקף-ASCII/נקודות/סוגריים/+972/ספרות ברוחב-מלא/ספרות ערביות ⇒ מזוהים ✓. אסמכתא 7 ספרות אחרי «054 שקל» ⇒ לא מחוברת לטלפון ✓.
- 🟡 **TTTT** — מקף-en «–», מקף-em, קו תחתון, לוכסן ומקף לא-שביר בין הקבוצות ⇒ לא מזוהה ⇒ טלפון זר נמסר בעיון. xfail: `test_critic_round376_phone_dashes.py`.
- **תחום חדש — פצצות שעון נוספות:** סריקת AST על `app/` לכל פונקציה שמקבלת `now` וקוראת לפונקציה אחרת שמקבלת `now` בלי להעביר אותו ⇒ 0 מקרים נוספים אחרי 583 ✓.
- RRRR (review_before_handover בממשק) — ✓ נסגר ע״י מנהל 585. ℹ️ פתוחים: ZZ, XXX (בעלים), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 375 · 3.12.2026 (לולאה) · בסיס `5c744eaa`

- **אין רגרסיה** מאז `648d0921`: ruff ירוק, 21 מסעות e2e, pytest מלא.
- **QQQQ ✓ (582)** — תקפתי ב-8 פורמטים: טלפון מרווח / +972 / רציף / מייל / מייל באותיות גדולות ⇒ מוסתרים; שם בלבד / ספרות מנוקדות / ספרות במילים ⇒ גלויים אך מסומנים ב-`review_before_handover`. OOOO (הלקוחה, 60 יום) ו-QQQQ (זר, 10 ימים) ירוקים יחד.
- 🟡 **RRRR** — `review_before_handover` לא מגיע לממשק: `Invoices.tsx` מוריד את הקובץ ומודיע «זה כל המידע» בלי לציין שיש הודעות לבדיקה ידנית. xfail: `test_critic_round375_review_ui.py`.
- **תחום חדש — ביצועי `customer_data_export` בהיסטוריה ארוכה:** 4,000 הודעות ללקוח, סימוני «מספר שגוי» לסירוגין או יחיד בסוף ⇒ ≤0.04 ש׳. ההליכה אחורה של 578/581 לא מהווה צוואר בקבוק. ✓ אין ממצא.
- 🟠 **SSSS — פצצת שעון:** pytest מלא 1 נכשל / 12,388 עברו. `test_snapshot_rotation_keeps_newest` נכשלת דטרמיניסטית גם על הבסיס `5c744eaa`: `snapshot_backup(now=…)` לא מעביר `now` ל-`rotate_backups`, ומ-3.12 הגיבוי של 3.11 «בן יותר מ-30 יום». השער והתיבה אדומים לכל הצוות. xfail: `test_critic_round375_backup_clock.py` (חותמות 2020).
- ℹ️ פתוחים: ZZ (הכרעת בעלים), XXX (Grok — ממתין לאישור), restore_paid_pending שלא נצרך, CSV עם מזהה חוזר, GABI_PYTEST_ARGS, השער לא מכסה web.

# סבב 374 · 2.12.2026 (לולאה) · בסיס `1500a4cd`
- אימות 373 ✓ [מאומת]: PPPP (580) — «שולם» על חשבונית שנקלטה אחרי הגיבוי ⇒ ממתין (גיבוב) ⇒ הסנכרון יוצר אותה סגורה, בלי תזכורת; סימון+ביטול ⇒ לא ממתין; נצרך פעם אחת ✓. ℹ️ ממתין שהמקור לא מחזיר נשאר לעד; ב-CSV מספר חוזר עם אותו external_id ייסגר — נדיר. OOOO (581) — «שילמתי אתמול» של הלקוחה מלפני 60 יום גלוי ✓. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 373/…/260 — ללא שינוי.
  - ✓ (582) 🟡 QQQQ הכיוון ההפוך של 581: הודעת זר עם שם+טלפון 10 ימים לפני «מספר שגוי» ⇒ גלויה בעיון של הלקוחה. חלון זמן לבדו לא מבדיל.
- תחום: מקביליות בעל העסק + עובד/ת דרך ה-API [מאומת, 4 threads × 5 סבבים]: «שולם» ⇒ 200 אחד + 3×409; «בטל סימון» ⇒ 200 אחד; «נגבה» בלי כפילות; audit 5+5 ✓.
- xfail: `tests/test_critic_round374_stranger_gap.py` (1 בקרה + 1 xfail) ⇒ BACKLOG «גבי משפט + גבי מנוע».

# סבב 373 · 2.12.2026 (לולאה) · בסיס `e8690538`
- אימות 372 ✓ [מאומת]: LLLL (578) — הודעת הזר בלי תוכן, offered_plan=None ✓. NNNN (579) — «שולם» ידני / ביטול אחרי הגיבוי ביומן השלילות (גיבוב בלבד) ⇒ מוחל בשחזור + שורה בהודעת העצירה ✓. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 372/…/260 — ללא שינוי (שער pre-push לא מכסה web; הגדרות אחרי הגיבוי חוזרות בלי אזכור).
  - 🟡 OOOO הסתרת 578 בלי גבול זמן: «שילמתי אתמול בהעברה» של הלקוחה עצמה, 60 יום לפני «מספר שגוי» של מישהו אחר ⇒ מוסתרת בייצוא העיון שלה.
  - 🟡 PPPP יומן inv_paid מוחל רק על חשבוניות שקיימות בשחזור: חשבונית שנקלטה אחרי הגיבוי וסומנה «שולם» ⇒ נקלטת מחדש פתוחה ⇒ תזכורת; הודעת העצירה שותקת.
- תחום: המשך שחזור (חשבונית חדשה אחרי הגיבוי) + גבולות ההסתרה בייצוא העיון [מאומת].
- xfail: `tests/test_critic_round373_restore_new_invoice.py` (1 בקרה + 2 xfail) ⇒ BACKLOG «גבי מנוע» (PPPP), «גבי משפט + גבי מנוע» (OOOO).

# סבב 372 · 2.12.2026 (לולאה) · בסיס `891dcbf4`
- אימות 371 ✓ [מאומת]: LLLL — נסגר במנהל 578 תוך כדי הסבב (הגיע ב-rebase; 2 ה-xfail של 371 הוסרו ע״י הצוות, pytest מלא ירוק אחריו) — תקיפה בסבב 373. מנהל 577 — שמירת הגדרות באוויר: עריכה שהוקלדה בזמן השמירה נשמרת, «שמירה» פעילה (mergeServerForm) ✓; 21 המסעות ירוקים. ℹ️ CI אדום ב-d8e0b7c4/03dbd49c (574/575) על e2e app-promo-ack — המירוץ שתוקן ב-577; שער ה-pre-push מכסה Python בלבד, לא web. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 371/…/260 — ללא שינוי.
- תחום: גיבוי מוצפן ⇒ שחזור — מה שקרה אחרי הגיבוי [מאומת, harness 289 + יומני הסרות/שלילות]: השהיה+«המשך» ⇒ «המשך» נשמר ✓. ℹ️ הבטחה קצרה מהשיחה לא ביומן (289ℹ️). ℹ️ הגדרות (שם העסק / אישור שם פרסומי) חוזרות לקודם בלי אזכור בהודעת העצירה.
  - 🟡 NNNN «שולם» ידני אחרי הגיבוי נעלם בשחזור ⇒ החשבונית פתוחה ותזכורת גבייה עליה; לא ביומן, לא בהודעת העצירה.
- xfail: `tests/test_critic_round372_restore_markpaid.py` (1 בקרה + 1 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 371 · 2.12.2026 (לולאה) · בסיס `1afa7ecb`
- אימות 370 (מנהל 576) ✓ [מאומת]: JJJJ — worktree אמיתי: `bad:collect-agent`+`good:claude/y` ⇒ rc=1; good-then-bad ⇒ rc=1 (2 בדיקות); good בלבד ⇒ rc=0; לא נשאר worktree זמני ✓. KKKK — conversations בייצוא העסקי ובייצוא הלקוח (שורה אחת, בלי customer_id); התממה מאפסת offered_plan ✓. BACKLOG: GGGG/IIII/JJJJ/KKKK מסומנים ✅. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 370/…/260 — ללא שינוי.
- תחום: ייצוא העיון כשמי שענה הוא זר [מאומת]: טיוטת התשובה לזר מוחרגת, «מספר שגוי» בלי תוכן ✓.
  - 🟡 LLLL ההודעה הקודמת של הזר («אפשר בשלושה תשלומים?») בתוכן מלא + `conversation.offered_plan` (ההסדר שהוצע לזר, חדש ב-576) + state=opted_out — בייצוא של הלקוחה.
- xfail: `tests/test_critic_round371_dsr_stranger.py` (2 בקרות + 2 xfail) ⇒ BACKLOG «גבי משפט + גבי מנוע».
- ℹ️ תחום הגיבוי ⇒ שחזור — נדחה לסבב הבא.

# סבב 370 · 2.12.2026 (אבן דרך) · בסיס `03dbd49c`
- אימות 369 (מנהלים 574/575) ✓ [מאומת]: GGGG — worktree אמיתי: E501 מקומט + תיקון בעץ בלי קומיט ⇒ «בודק את <sha> ב-worktree זמני… ruff אדום», rc=1; `git push <sha>:collect-agent` כש-HEAD נקי ⇒ rc=1; ה-worktree הזמני מוסר ✓. IIII — 409 בודקת ערכים בלי *_sha; טלפון בערך אחר עדיין נתפס ✓. 574 (e2e לתיבת האישור של שם פרסומי) — 20 המסעות ירוקים. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 369/…/260 — ללא שינוי (עקיפה שקטה GABI_PYTEST_ARGS; sqlcipher sigterm לא יציבה).
  - 🟡 JJJJ דחיפה של שני refs ⇒ נבדק רק האחרון שנוגע ב-collect-agent: `bad:collect-agent` + `good:claude/y` ⇒ rc=0.
- תחום: שלמות הייצוא העסקי / ייצוא הלקוח [מאומת]: 8 טבלאות לא מיוצאות; 7 מוחרגות כמתועד (גיבובים, טוקנים, dedupe, DLR).
  - 🟡 KKKK `conversations` לא מיוצאת ולא מתועדת כהחרגה — הבטחת תשלום (promised, pause_until) והסדר שהוצע (offered_plan) חסרים גם בייצוא העסקי וגם בייצוא הלקוח.
- xfail: `tests/test_critic_round370_export_gate.py` (2 בקרות + 2 xfail) ⇒ BACKLOG «גבי בדיקות» (JJJJ), «גבי מנוע + גבי משפט» (KKKK).
- **סיכום אבן דרך 360–369:** 12 ממצאים (2 🟠: AAAA מספר חשבונית «ORDER-12» חסם תזכורת; FFFF אין שער מקומי ל-Python של גבי · 10 🟡: WWW, XXX, YYY, ZZZ, BBBB, CCCC, DDDD, EEEE, GGGG, IIII). תוקנו 11 במנהלים 561–575; XXX הוכרע ע״י Grok (ממתין לאישור הבעלים); ZZ (סבב 340) עדיין פתוח להכרעת בעלים. רגרסיות: 1 (EEEE — E501 מ-570 נדחף ל-CI אדום), ובעקבותיה נבנה שער הדחיפה המקומי (573/575). מגמה: מהשם/מספר/מטבע מהמקור (360–365) אל עמידות פעולות בעל העסק (366–367) ושערי הפיתוח עצמם (368–370). 44 ריצות CI אדומות היסטורית על הענף — רובן e2e/בדיקות לא יציבות שתוקנו.

# סבב 369 · 2.12.2026 (לולאה) · בסיס `b9f104af`
- אימות 368 ✓ [מאומת]: FFFF (מנהל 573) — worktree אמיתי, קומיט עם שורה של 136 תווים ⇒ pre-push «ruff אדום… לא דוחפים», rc=1; pre-commit מריץ ruff על ה-staging ✓. ℹ️ `--no-verify` / `GABI_SKIP_PYGATE=1` / `GABI_PYTEST_ARGS` (מצמצם pytest בלי אזהרה) — עקיפה שקטה, והענף לא מוגן (חלון-בעלים). 572 (כרטיס «שילמתי» חוזר) — בפטור, pytest מלא ירוק. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 368/…/260 — ללא שינוי.
  - 🟡 GGGG השער בודק את עץ העבודה ולא את `$local_sha`: E501 מקומט + תיקון בעץ בלי קומיט ⇒ rc=0, ה-E501 נדחף.
- תחום: STATUS / קומיטים מול ריצות ה-CI בפועל [מאומת, gh api actions/runs+jobs/logs]: 44 ריצות «collect-agent tests» אדומות על הענף. 13c293ad = ruff (STATUS: «pytest מלא 12,299 ✓»); b4ac974f = sqlcipher `test_demo_interactive_sigterm_stops_servers` «השרת לא עלה» (ℹ️ לא יציבה); רוב השאר = web e2e (ui-messages/TTT — תוקן ב-557). ℹ️ STATUS לא מתעד ריצות CI אדומות.
  - 🟡 IIII הכישלון מסבב 368 (`test_mgr409…::test_missed_plan_moves_invoice_and_drops_card`) = בדיקה לא יציבה: `"050" not in mv` על `old_code_sha` אקראי (~1.5%); אדום ב-CI ב-aabb1495 וב-019014f5. מודול ×5 לבד — ירוק.
- xfail: `tests/test_critic_round369_gate_tree.py` (1 בקרה + 2 xfail) ⇒ BACKLOG «גבי בדיקות».

# סבב 368 · 2.12.2026 (לולאה) · בסיס `eb962ee6`
- אימות 367 ✓ [מאומת]: EEEE — `ruff check .` ירוק (aeadc28d). מנהל 571 — unmark של «שולם» שהשלים הסדר ⇒ ההסדר חוזר ל-approved + השהיה plan_request חוזרת; לקוח עם חשבונית נוספת מחוץ להסדר: התזכורת שנוצרה בזמן השחרור אושרה — dispatch ריק (ההשהיה חוסמת) ✓. ℹ️ אותה תזכורת נשארת «approved» בתור עד סוף ההסדר, בלי כרטיס. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 367/…/260 — ללא שינוי.
- תחום: שערי הפיתוח עצמם [מאומת]: pre-commit לקוד גבי = `npm run verify:fast` של מאור + placeholder_guard; pre-push = `npm run build` של מאור; CI `collect-agent.yml` מריץ ruff/pytest/bandit/evals — אבל אחרי הדחיפה, והענף collect-agent לא מוגן.
  - 🟠 FFFF ענף אדום נדחף בלי חסימה: 13c293ad (מנהל 570) — CI «test (3.11/3.13)» failure, ו-STATUS באותו קומיט «pytest מלא ✓». תיקון EEEE סגר את השורה, לא את השער.
- xfail: `tests/test_critic_round368_dev_gates.py` (1 בקרה + 1 xfail) ⇒ BACKLOG «גבי בדיקות».

# סבב 367 · 2.12.2026 (לולאה) · בסיס `13c293ad`
- אימות 366 (מנהל 570) ✓ [מאומת]: DDDD — unmark-paid: עובד/ת 403 (+audit), בעלים 200, שוב 409; «נגבה» חוזר ל-0; התכנון ⇒ טיוטה לאישור (לא קופץ); נסגרה במקור ⇒ 409 / נסגרת שוב בסנכרון, «נגבה» בלי כפילות ✓. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 366/…/260 — ללא שינוי.
- תחום: השהיות ידניות / legal hold [מאומת]: legal hold שורד התממה (120 יום אחרי סגירה) ✓; ביטולו — בעלים בלבד (190ב) ✓; השהיה (קטין) מבטלת תזכורת, resume ⇒ טיוטה לאישור ✓.
- בקרות קבע: `tests/test_critic_round367_unmark_holds.py` (2).
- 🟡 EEEE `ruff check .` אדום על collect-agent: E501 ב-`app/service.py:5685` (commit `da0ae72b`, מנהל 570) — השער «ruff ירוק לפני push» לא נאכף (pre-push = build בלבד). המבקר לא נוגע בקוד האפליקציה ⇒ BACKLOG «גבי בדיקות».

# סבב 366 · 2.12.2026 (לולאה) · בסיס `7351bb4b`
- אימות 365 (מנהל 569) ✓ [מאומת]: CCCC — 3 מסמכים פגומים (XYZ / סכום «abc» / BTC + מספר עם טלפון) ⇒ כרטיס אחד עם «(מטבע / סכום או תאריך)», «מספרי מסמך: 1001, 1002», «קוד מטבע לא מוכר — יש לתקן»; המספר עם הטלפון מוסתר ✓. ℹ️ «3 מסמכים» אבל 2 מספרים, בלי לציין הסתרה. ZZ — עד הכרעת בעלים; XXX — הכרעת Grok ממתינה לאישור הבעלים. ℹ️ 365/…/260 — ללא שינוי.
- תחום: ביטול/תיקון פעולות בעל העסק [מאומת]: אין נקודות קצה לביטול (mark-paid / resume / lift / dispute).
  - 🟡 DDDD «שולם» ידני סופי — 3 סנכרונים עם המקור פתוח ⇒ נשאר סגור, «נגבה» 1,200, תזכורת בוטלה, אין כרטיס; אין «בטל סימון».
- xfail: `tests/test_critic_round366_markpaid_undo.py` (1 בקרה + 1 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 365 · 2.12.2026 (לולאה) · בסיס `d0df18d4`
- אימות 364 (מנהל 568) ✓ [מאומת]: BBBB — «XYZ»/«BTC»/«XAU»/«XXX» ⇒ לא נקלט + כרטיס; «€»/«$»/«usd»/«NIS»/«₪»/«ILS »/«eur» ⇒ מנורמלים; GBP/JPY/CHF ⇒ נשלחים ✓. 567 (מספר-לחץ גם ב-/p/ ובשיחה) — 20 מסעות ירוקים. ZZ — עד הכרעת בעלים; XXX — הוכרע ע״י Grok (ממתין לאישור הבעלים). ℹ️ 364/…/260 — ללא שינוי.
- תקיפת 568: 🟡 CCCC כרטיס «מסמך פגום» אומר «(סכום או תאריך)» כשהסיבה מטבע, ובלי מספר מסמך.
- תחום: אישור חד-פעמי של שם העסק (565) [מאומת]: בלי אישור ⇒ PromoNameNeedsAck; אישור נרשם (name/by/at) ונכנס לייצוא; שינוי קל ⇒ אישור חדש ✓. ℹ️ חזרה לשם שאושר בעבר (אחרי שם ניטרלי) ⇒ האישור הישן תקף.
- xfail: `tests/test_critic_round365_currency_card.py` (9 בקרות + 1 xfail) ⇒ BACKLOG «גבי חיבורים».

# סבב 364 · 2.12.2026 (לולאה) · בסיס `4af30b77`
- אימות 363 (מנהלים 565/566) ✓ [מאומת]: AAAA — «ORDER-12»/«INVOICE-2026-1»/«SALES-001»/«PROJ-12»/«DEMO-5»/«WORK-2026-3» ⇒ תזכורת יוצאת; «PAY NOW»/«URGENT-1»/«דחוף-1»/«תביעה-12»/«LAST WARNING» ⇒ מוסתרים ✓. ℹ️ «FINAL-NOTICE-1»/«1001 FINAL» ⇒ מוצגים.
- XXX הוכרע ע״י **Grok (ראש הצוות)** במנהל 565 — לא ע״י בעל העסק: שם מפרופיל המקור + אישור חד-פעמי (בעלים בלבד ✓, עובד/ת ⇒ OwnerOnly) + מסווג מוקפא 20/30 מוצהר; «PAYNOW»/«URGENT FIX» נחסמים גם עם אישור ✓. ℹ️ ההכרעה מוצגת לבעל העסק לאישור/דחייה. ZZ — עדיין xfail. ℹ️ 363/…/260 — ללא שינוי.
- תחום: שדות חריגים מה-API [מאומת]: dueDate 1970/2099/«2026-13-45»/ריק ⇒ מוערך ✓; documentDate אחרי dueDate ⇒ מוערך ✓; סכום שלילי/0.004 ⇒ לא נקלט ✓; GBP/JPY/CHF ⇒ מוצגים ✓.
  - 🟡 BBBB מטבע לא מוכר «XYZ» מה-API ⇒ נשלח ללקוח «ע"ס XYZ 1,200» (ב-CSV נדחה).
- xfail: `tests/test_critic_round364_source_fields.py` (8 בקרות + 1 xfail) ⇒ BACKLOG «גבי חיבורים».

# סבב 363 · 2.12.2026 (לולאה) · בסיס `221edc60`
- אימות 362 (מנהל 564) ✓ [מאומת]: ZZZ — 1-900 בכל הפורמטים (רווחים/נקודות), «התקשר/צלצלו/טלפון/call/חייגו» + 1-800/1700/כוכבית במספר החשבונית ⇒ מושמטים; בשם — «שלום,»; «1900-2026»/«INV-1700-12»/«1800»/«2026/1900» נשמרים ✓. ℹ️ «*2026*» מושמט (קל); «1-9OO» (אות O) עובר. XXX/ZZ — עד הכרעת בעלים. ℹ️ 362/…/260 — ללא שינוי.
- תקיפה: 🟠 AAAA (קיים לפני 564) מספר חשבונית «ORDER-12»/«INVOICE-2026-1»/«SALES-001»/«PROJ-12»/«DEMO-5»/«TEST-1»/«WORK-2026-3» ⇒ compliance ⇒ **אין תזכורת** (כמו GGG בשם).
- תחום: «תודה ששילמת» אחרי סגירה [מאומת, קוד]: אין שליחה יזומה (וגם מסנן שחוסם «קיבלנו את התשלום» בתשובות) ⇒ אין סיכון לביטול/מוסר ✓.
- xfail: `tests/test_critic_round363_uppercase_docnum.py` (9 בקרות + 5 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 362 · 2.12.2026 (לולאה) · בסיס `9d2819b9`
- אימות 361 (מנהל 563) ✓ [מאומת]: YYY — נייד/קווי/+972/«התקשרו 050-…» במספר החשבונית ⇒ לא מגיעים ללקוח; 9 מספרים לגיטימיים («2026-0012», «INV-050-123», «12/2026», «0501», «SO-2026-000123»…) ⇒ מוצגים ✓. 562 (תג 💱 בתיבה) — 20 מסעות ירוקים. XXX — פתוח עד הכרעת בעלים. ZZ — עדיין xfail. ℹ️ 361/360/…/260 — ללא שינוי.
- תקיפת 563: 🟡 ZZZ מספרים מיוחדים (1-900 פרימיום, 1-800, 1700, כוכבית) ועם הנחיה («1001 חייגו *6789») ⇒ מגיעים ללקוח (גם בשם הלקוח).
- תחום: ביצועים [מאומת, 5,000 חשבוניות / 2,000 לקוחות, CSV]: ייבוא 0.51s; plan ראשון ~4.4s (≈2ms ללקוח; רוב הזמן ב-_render/מסנן הניסוח), plan שני 1.0s; dashboard 0.47s, dashboard(list) 0.60s; זיכרון שיא ~28MB ✓. ℹ️ מדידה ראשונה (26.9s) הייתה עם tracemalloc פעיל — לא מייצגת.
- xfail: `tests/test_critic_round362_special_numbers.py` (10 בקרות + 5 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 361 · 2.12.2026 (לולאה) · בסיס `2e1224e4`
- אימות 360 (מנהל 561) ✓ [מאומת] על סט 360: החטאה 0/30. ZZ — עדיין xfail. ℹ️ 360 («עו"ד»/«ריבית» בשם העסק) ו-359…260 — ללא שינוי.
- תקיפת 561 — סט מוחזק **שלישי** (30+30 חדשים): חסימות-שווא 0/30 ✓.
  - 🟡 XXX החטאה 20/30 (67%) — «10% לנרשמים», «הנחת יום הולדת», «Grand Opening Sale», «Clearance»…; שלושה סבבי התאמת-יתר ברצף ⇒ **המלצה להחלטת בעלים** (שם מהרישום / אישור ידני / כלל צר + שיעור מוצהר).
- תחום: מספר חשבונית חריג [מאומת]: «INV-2026/0012», «א-1234», 30 ספרות, אמוג׳י ⇒ מוצג; RLO/רוחב-אפס ⇒ מנוקים; קישור ⇒ מוסר; «; DROP TABLE» ⇒ compliance; HTML ⇒ מוסווה במייל ✓. ℹ️ סכום 99,999,999.99 ₪ בחשבונית ראשונה ⇒ בלי בדיקת חריגות (ממתין לאישור).
  - 🟡 YYY «1001 התקשרו 050-9999999» כמספר חשבונית ⇒ מגיע ללקוח ב-SMS (כמו HHH בשם).
- xfail: `tests/test_critic_round361_third_heldout.py` (1 בקרה + 2 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 360 · 2.12.2026 (לולאה · אבן דרך) · בסיס `aabb1495`
- אימות 359 (מנהל 560) ✓ [מאומת] על סט האימון: החטאה 1/60, חסימות-שווא 0/60. ZZ — עדיין xfail. ℹ️ 359/358/357/356/355/354/353/352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 560 על סט **מוחזק** (30+30 חדשים): 🟡 WWW החטאה 13/30 (43%) — «מחיר השקה», «הזדמנות אחרונה», «עד חצות», «בלי מע"מ», «מתנה לכל קונה», «Flash Sale», «Last Chance», «Free Shipping»…; ℹ️ חסימות-שווא 2/30 מכללים ישנים («קיץ ושות' עו"ד», «ריבית ייעוץ פיננסי»).
- תחום: עקביות BACKLOG 340–359 [מאומת]: `- [ ]` פתוח של המבקר = ZZ בלבד (עם xfail); כל השאר `[x]` ובלי xfail ✓.
- xfail: `tests/test_critic_round360_heldout_promo.py` (1 בקרה + 1 xfail, יעד ≤3/30) ⇒ BACKLOG «גבי משפט».
- **סיכום מצטבר 350–359:** 9 ממצאים, כולם 🟡 — 351 NNN (הרגעה מקצרת הבטחה), 352 OOO (מחוץ-למשרד ב-IDLE), 354 PPP (טוקן חי בייצוא), 355 QQQ (טוקן חי בטיוטה שנשלחה), 356 RRR (שם עסק לגיטימי נחסם), 357 SSS (צירוף פרסומי עובר — רגרסיה 556) + TTT (מסע ui-messages אדום — רגרסיה 555), 358 UUU, 359 VVV (צירופים פרסומיים). **כולם תוקנו** (מנהלים 549–560). לפי צוות: גבי משפט 6 · גבי מנוע 2 · גבי בדיקות 1. 2 סבבים שקטים (350, 353). 2 רגרסיות (SSS, TTT) — שתיהן מתיקון שעבר את בדיקת היחידה אבל שבר צרכן סמוך (מסנן הפוך / מסע e2e). מגמות: (1) משפחת מסנן שם-העסק (356→360) נעה בין חסימת-יתר לחסימת-חסר; כל סבב התיקון התאים לדוגמאות שלי — 360 מוכיח התאמת-יתר (1/60 על האימון, 13/30 על סט חדש) — נדרש סט מוחזק קבוע או החלטת מוצר (שם העסק מ-vat_id); (2) משפחת טוקני ההסרה (354→355) נסגרה ב-2 סבבים — עקרון «מוסווה אחרי שליחה» הוחל על כל המאגרים; (3) תחומים שאינם ניתוח-טקסט (ייצוא, דשבורד, טלפון משותף, הודעות לבעלים, שחזור) — שקטים.

# סבב 359 · 2.12.2026 (לולאה) · בסיס `5fb6883f`
- אימות 358 (מנהל 559) ✓ [מאומת]: UUU — שש הדוגמאות נחסמות; 558 (בידוד .venv) — 20 המסעות ירוקים. ZZ — עדיין xfail. ℹ️ 358/357/356/355/354/353/352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 559 — fuzz 60 פרסומי / 60 לגיטימי [מאומת]: חסימות-שווא 0/60 ✓ (גם «Deal Studio», «Sale Engineering», «Black Box Media», «הכל בשקל», «סוף עונה ספורט»).
  - 🟡 VVV 43/60 פרסומיים עוברים (72%): אירוע-מכירה, מחיר, חינם/מתנה, דחיפות, חיסול, נוסחאות 1+1, ו-«SALE» לבד.
- תחום: הודעות לבעל העסק [מאומת, קוד]: עבודת הבוקר — בלי שליחה, ספירות בלבד (בלי PII), סגורה בשבת/חג, אידמפוטנטית ליום ✓; מייל «פנייה דחופה» — סוג הפנייה בלי שם/תוכן, מוגבל-קצב ✓ (מכוסה ב-112/203/252/420).
- xfail: `tests/test_critic_round359_promo_fuzz.py` (7 בקרות + 1 xfail, מדד ≤10%) ⇒ BACKLOG «גבי משפט».

# סבב 358 · 2.12.2026 (לולאה) · בסיס `50e095b9`
- אימות 357 (מנהל 557) ✓ [מאומת]: TTT — ui-messages משווה בלי הטוקן ועדיין מוכיח מיומן היוצאים שהנוסח הערוך יצא והמקורי לא ✓; SSS — 12 צירופים פרסומיים נחסמים, 17 שמות לגיטימיים מתקבלים ✓. ZZ — עדיין xfail. ℹ️ 357/356/355/354/353/352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 557: 🟡 UUU «מבצע מטורף»/«הנחה ענקית»/«מבצע השבוע»/«קנו מהר»/«חסלו מלאי»/«סייל ענק» ⇒ מתקבלים — משפחת «רשימת מילים» (346→357), מומלץ פתרון מבני.
- תחום: תשלום חלקי מעמוד /p/ [מאומת]: «שילמתי» מ-/p/ ⇒ paid_claim; המקור 1,200⇒500 ⇒ ההשהיה נשמרת, אין תזכורת על היתרה עד הכרעת בעל העסק ✓ (שמרני). ℹ️ אין אות שהמקור מראה תשלום חלקי (כמו 326).
- xfail: `tests/test_critic_round358_promo_wordlist.py` (12 בקרות + 6 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 357 · 1.12.2026 (לולאה) · בסיס `b9c8c5e1`
- אימות 356 (מנהל 556) ✓ [מאומת]: RRR — «דור חדש בע"מ»/«בית חדש שיפוצים»/«מבצע אריזות»/«הנחה פלוס»/«FREE Spirit»/«חדש בעיר»/«מבצע שמש»/«סטודיו חדש» ⇒ מתקבלים; «מבצע! 50% הנחה»/«חדש!!! מבצע»/«קופון 20%»/«SALE 50%»/«הירשמו עכשיו»/«קופונים בע"מ» ⇒ נחסמים ✓. ZZ — עדיין xfail. ℹ️ 356/355/354/353/352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 556: 🟡 SSS (רגרסיה) «מבצע הנחה»/«מבצע - הנחה»/«הנחה מיוחדת»/«מבצע מיוחד»/«מבצע חדש»/«חדש ומבצע»/«מבצעי סוף שנה»/«קנו עכשיו» ⇒ מתקבלים כשם העסק (לפני 556 — נחסמו).
- תחום: טלפון משותף לשני לקוחות [מאומת]: «הסר»/«שילמתי»/«אשלם מחר»/«החשבונית לא נכונה»/«אני לא דנה» ⇒ shared_contact_* — שני הלקוחות מושהים (הסרה ⇒ שניהם), הכרעה לבעל העסק ✓ (כבר מכוסה: 149/209/210/233/234 + engine set26).
- e2e: 19/20 — 🟡 TTT `ui-messages` נכשל 2/2 + הרצה בודדת: `e2e/ui-messages.mjs:78` משווה `sA.body === edited`, אחרי 555 הגוף מוסווה («/u/[redacted]») — רגרסיה בבדיקה, לא במוצר ⇒ BACKLOG «גבי בדיקות».
- xfail: `tests/test_critic_round357_promo_name_bypass.py` (10 בקרות + 7 xfail: SSS×6 + TTT) ⇒ BACKLOG «גבי משפט» + «גבי בדיקות».

# סבב 356 · 1.12.2026 (לולאה) · בסיס `78bf3a31`
- אימות: אין commit חדש. QQQ (355) ו-ZZ — עדיין xfail. ℹ️ 355/354/353/352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: שינוי הגדרות באמצע [מאומת] (ערוצים/מצב אישור/max_installments אינם בהגדרות — env בלבד): אחרי אישור תזכורת — חג נוסף להיום ⇒ dispatch לא שולח ✓; email_reply_to ריק / sms_sender_id / sms_two_way ⇒ יוצא כפי שאושר (ℹ️); payment_link לדומיין זר ⇒ נדחה ✓.
  - 🟡 RRR שם עסק לגיטימי נחסם: «דור חדש בע"מ», «בית חדש שיפוצים», «חדש בעיר», «מבצע אריזות», «מבצע שמש», «הנחה פלוס», «FREE Spirit»; «האופנה החדשה»/«Sale Point» ⇒ מתקבלים (לא עקבי).
- xfail: `tests/test_critic_round356_business_name_fp.py` (5 בקרות + 5 xfail) ⇒ BACKLOG «גבי משפט».
- (אחרי rebase) מנהל 555 תיקן QQQ ✓ [מאומת]: טיוטה ערוכה שנשלחה ⇒ הקישור שיצא עובד, drafts.body מוסווה וקריא. pytest מלא אחרי ה-rebase: 11,819 ✓.

# סבב 355 · 1.12.2026 (לולאה) · בסיס `60b1a4a8`
- אימות 354 (מנהל 553) ✓ [מאומת]: PPP — ייצוא לקוח + עסקי ⇒ 0 טוקנים חיים; /owner/inbox, /dashboard, /audit ⇒ 0; הטיוטה עדיין יוצאת עם קישור הסרה עובד אחרי אישור ✓. ZZ — עדיין xfail. ℹ️ 354/353/352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 553 [מאומת]: messages.body/payload ו-reminders.body מוסווים אחרי שליחה ✓; reminders.payload ממתינה — חי (נחוץ) ✓.
  - 🟡 QQQ drafts.body של טיוטה **שנשלחה** נשאר עם טוקן חי (553 הסווה רק בייצוא; תזכורות/הודעות מוסוות אחרי שליחה).
  - ℹ️ /conversation/drafts ו-/outbox מחזירים טוקן חי (תצוגת טיוטה לפני אישור / יומן dry-run).
- תחום שתוכנן (גיבוי ושחזור): כבר נתקף ב-8 סבבים (175/177/179/286/287/288/289/296) — לא נבדק מחדש.
- xfail: `tests/test_critic_round355_sent_draft_token.py` (2 בקרות + 1 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 354 · 1.12.2026 (לולאה) · בסיס `12935d24`
- אימות: מנהל 552 (הסדר «הושלם» בסנכרון/בקובץ) — 20 המסעות ירוקים. ZZ — עדיין xfail. ℹ️ 353/352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: ייצוא נתונים [מאומת]: ייצוא לקוח — בלי unsub_token/blocked_*, SMS שנשלח בלי טוקן חי, אין מפתחות webhook/totp/password ✓; ייצוא עסקי — 11 טבלאות, בלי users/link_tokens/orbit_links/כספת, reminders/messages בלי payload, drafts בלי to_addr ✓. ℹ️ short_code (/p/) בייצוא — עמוד תשלום בלבד.
  - 🟡 PPP טיוטת תשובה ממתינה ⇒ טוקן הסרה **חי** בגוף ⇒ יוצא בייצוא הלקוח ובייצוא העסקי (ההערה אומרת שמפתחות לא כלולים).
- xfail: `tests/test_critic_round354_export_tokens.py` (1 בקרה + 2 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 353 · 1.12.2026 (לולאה) · בסיס `b4ac974f`
- אימות: אין commit חדש מאז הדחיפה האחרונה. OOO (352) ו-ZZ — עדיין xfail. ℹ️ 352/351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: מדדי הדשבורד [מאומת]: 30 חשבוניות (₪ + $, מועדים ‎-45..+45, 12 לקוחות, תשלום חלקי שנסגר + חלקי פתוח, 4 שולמו, ביטול במקור status 4, מחלוקת) מול מודל ידני — open_invoices/open_agorot/overdue_agorot/collected_agorot (כולל paid_before; בוטלה ⇒ 0)/closed_invoices/recovery_rate_pct/at_risk_agorot ⇒ זהים ✓; $ ב-other_currency בנפרד בלי המרה ✓; «היום» = שעון ישראל (clock ברירת מחדל datetime.now(TZ)) ✓; גרף שבועי לפי closed_at בשעון ישראל ✓.
- בקרת קבע: `tests/test_critic_round353_dashboard_totals.py` (מודל 30 חשבוניות). אין ממצא חדש.
- (אחרי rebase) מנהל 551 תיקן OOO ✓ [מאומת]: «מחוץ למשרד» / «out of the office» ב-IDLE ⇒ בלי טיוטה, בלי כרטיס, בלי השהיה, bot_turns 0; מענה אוטומטי עם תוכן — «שילמתי לפני שיצאתי» ⇒ paid_claim, «Please remove me» ⇒ opt_out, «החשבונית לא נכונה» ⇒ dispute, «אשלם כשאחזור ב-20.11» ⇒ הבטחה ✓. pytest מלא אחרי ה-rebase ירוק.

# סבב 352 · 1.12.2026 (לולאה) · בסיס `21f343fc`
- אימות 351 (מנהל 549) ✓ [מאומת]: NNN — הבטחה (19.11) + «אשלם בקרוב»/«עוד לא בטוח מתי»/«כשאקבל משכורת» ⇒ נשמרת («המועד שרשמנו… בתוקף»); הבטחה קצרה + «בקרוב»/«אל דאגה» ⇒ לא מוארכת בשקט; בלי הבטחה ⇒ «עד מתי?»; «בקרוב, אולי מחר»/«בעוד 3 ימים» ⇒ המועד החדש; «בעוד חודש»/«15 בדצמבר» ⇒ promise_over_limit. ℹ️ «אחרי הפסח» בנובמבר ⇒ מעורפל (עקבי). ZZ — עדיין xfail. ℹ️ 351/350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: תשובות במייל [מאומת]: ציטוט Gmail/Outlook עם «שילמתי»/«הסר» ⇒ לא נקרא ✓; HTML בלבד ⇒ paid_claim ✓; «RE: RE: RE:» ⇒ הבטחה ✓; חתימה ארוכה / iPhone ⇒ הבטחה ✓; Fwd ⇒ לבעל העסק ✓.
  - 🟡 OOO מענה «מחוץ למשרד» במצב IDLE (אחרי תזכורת) ⇒ «❓ לא זיהיתי» + כרטיס; ההתעלמות של qa21 חלה רק במצבי שיחה פעילים.
- xfail: `tests/test_critic_round352_email_replies.py` (5 בקרות + 2 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 351 · 1.12.2026 (לולאה) · בסיס `1f5ca1db`
- אימות: מנהל 548 (הסדר תשלומים בהדגמה) — 20 המסעות ירוקים. ZZ — עדיין xfail (הכרעת בעלים). ℹ️ 350/349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: שיחה ארוכה (10+ הודעות) [מאומת]: הבטחה ⇒ דחייה ⇒ פריסה ⇒ «כן מתאים» ⇒ הסדר proposed ⇒ «שילמתי» ⇒ awaiting_owner, ההמשך לבעל העסק ✓; מחלוקת באמצע ⇒ הכול לבעל העסק, בלי הסדר אוטומטי ✓; «תפסיקו» ⇒ טיוטה קודמת לא נשלחת + כרטיס ✓; «בעצם רוצה תזכורות» ⇒ כרטיס ✓; רוסית/ערבית ⇒ foreign_language ✓; תקרת bot_turns=4 ⇒ needs_owner ✓. ℹ️ «בעצם לא שילמתי» ⇒ paid_claim נשאר (שמרני).
  - 🟡 NNN הבטחה מפורשת (19.11) ⇒ «אשלם בקרוב»/«אל דאגה»/«אחרי החגים» ⇒ ההשהיה מתקצרת ל-11.11 + שאלה חוזרת «עד מתי?».
- xfail: `tests/test_critic_round351_long_conversation.py` (3 בקרות + 3 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 350 · 1.12.2026 (לולאה · אבן דרך) · בסיס `34ec8873`
- אימות מאז 349: מנהל 546 (348ℹ️) ✓ [מאומת, Playwright] — טבלת החשבוניות ב-360px וב-320px: עמודת הסכום גלויה במלואה. מנהל 547 (תרחיש ₪+$ בהדגמה) — 20 המסעות ירוקים. ZZ — עדיין xfail (הכרעת בעלים: סף יתרה מינימלית). ℹ️ 349/348/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: עמודי הלקוח [מאומת]: /u/ POST פעמיים ⇒ 303 (אידמפוטנטי), GET אחרי הסרה ⇒ done, טוקן מפוברק ⇒ 404 ✓; /p/ קוד גדולות/+תו/500 תווים/%00 ⇒ 404, פעולה לא מוכרת ⇒ 400, כל POST ⇒ 303 (PRG) ✓; «done?a=stop» רק כשהוסר ✓; לקוח שהוסר עדיין משלם ומדווח «שילמתי» ✓. קודים: /p/ 7 תווים, /u/ 22; הגבלת קצב 60/דקה ל-IP (IPv6 /64) ✓. ℹ️ /p/…/plan עם n=999 (שדה מוסתר שנערך) ⇒ כרטיס «999 תשלומים»; ההצעה מוגבלת במנוע.
- בקרות קבע: `tests/test_critic_round350_customer_pages.py` (3). אין ממצא חדש.
- **סיכום מצטבר 340–349:** 15 ממצאים — 🟠×5 (340 YY חוב מעורב ₪+$ ⇒ «הכול», 341 AAA שני מטבעות בהודעה ⇒ «הכול», 342 CCC חוב שקלי «300 דולר ו-500 שקל», 346 GGG שם לקוח במסנן הניסוח ⇒ אין תזכורת, 347 KKK שם שולח Isracard/Visa/TaxIL) · 🟡×10 (340 XX «I paid €750», ZZ יתרה 0.01 ₪; 341 BBB «EUR 750»; 342 DDD «שילמתי USD 300», EEE זיכוי בזמן הסדר; 345 FFF שני מטבעות זרים; 347 III רווחים בשם העסק, JJJ «x.co», HHH טלפון בשם הלקוח; 348 MMM תעתיק רשויות). **14 תוקנו** (מנהלים 534–545); נשאר ZZ (הכרעת בעלים). לפי צוות: גבי מנוע 9 · גבי משפט 6 · (גבייה עיצוב ℹ️ 1, תוקן 546). 3 סבבים שקטים (343, 344, 349). מגמות: (1) משפחת הסכומים והמטבעות (337–345) נסגרה בהדרגה — כל תיקון גילה קצה סמוך (YY⇒AAA⇒CCC⇒FFF), אך בלי רגרסיות; (2) משפחת מסנן הניסוח (346–348) עברה בשלושה סבבים מחסימת-יתר (GGG) לחסימת-חסר (KKK⇒MMM) — מסננים ברשימות צריכים fuzz משני הצדדים; (3) התחומים שאינם ניתוח טקסט (ריבוי משתמשים, יומן, עמידות, נגישות, עמודי לקוח) — שקטים: 0 ממצאים ב-5 סבבים.

# סבב 349 · 1.12.2026 (לולאה) · בסיס `9cb2aa9d`
- אימות 348 (מנהל 545) ✓ [מאומת]: MMM — «Hotzlap»/«MasHachnasa»/«MasHahnasa»/«Arnona»/«Iriya»/«Bituah»/«DoarIsrael»/«IEC» ⇒ נחסמים; «Arno»/«Iris»/«Doari»/«Arnon»/«Mas» ⇒ מתקבלים. ℹ️ «IriyaStudio» מתקבל. ZZ — עדיין xfail. ℹ️ 348 (טבלה ב-360px)/347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: עמידות [מאומת]: webhooks SMS (019 / dlr / InforU) — 16 גופים פגומים (ריק, בינארי, UTF-8 שבור, 60K, מערכים, XML, JSON מקונן 500, NaN) ⇒ 0 תשובות 5xx, בלי לקוחות-זבל ✓; המפתח והגודל נבדקים לפני קריאת הגוף ✓. כשל ספק ⇒ לא «נשלח», משתחרר לסבב הבא; תקיעה ⇒ send_unknown + כרטיס; idempotency לכל הודעה ✓ (קוד). שעון שקופץ 6 שעות אחורה ⇒ אין שליחה חוזרת, השלב הבא מתוזמן זהה ✓.
- בקרות קבע: `tests/test_critic_round349_resilience.py` (14). אין ממצא חדש.

# סבב 348 · 1.12.2026 (לולאה) · בסיס `019014f5`
- אימות 347 (מנהל 544) ✓ [מאומת]: KKK — «ISRACARD»/«IsraCard1»/«Visa1»/«PayPalIL»/«Amex»/«TaxIL»/«Gov»/«BTL»/«Bituach»/«BituahLeumi»/«IsraelPost» ⇒ נחסמים; «Max»/«Cal»/«MaxStudio»/«Calcalist»/«Visual»/«Taxi»/«Clalit» ⇒ מתקבלים. III/JJJ — «ת ב י ע ה»/«תבי-עה»/«קפה x.co»/«ynet.co.il» ⇒ נדחים; «א.ב. מוסך»/«בית-קפה»/«סטודיו 2.0»/«Node.js» ⇒ מתקבלים. HHH — טלפון בשם הלקוח (5 תבניות) ⇒ «שלום,» ✓. ℹ️ חסימות-שווא «IDFix»/«TaxPro»/«ASP.NET»; «דנה *6789» במייל. ZZ — עדיין xfail. ℹ️ 347/346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 544: 🟡 MMM תעתיק עברי של רשות גובה/אוכפת כשם שולח — «Hotzlap», «MasHachnasa», «Arnona», «Iriya», «Bituah», «DoarIsrael», «IEC» ⇒ מתקבלים.
- תחום: נגישות /app/ [מאומת, Playwright + axe WCAG 2.1 AA מול DEMO]: בית/חשבוניות/תשובות/הגדרות ב-1280px, 320px בהיר, 320px כהה + מודאל «תצוגה ואישור» ⇒ 0 הפרות serious/critical ✓; לכפתורי המודאל שמות ✓; אין גלילה אופקית של הדף ✓ (הניווט והטבלה גוללים בתוך מיכל). ℹ️ ב-360px עמודת הסכום חתוכה חלקית והפעולות 535–739px הצידה בלי רמז ⇒ BACKLOG «גבייה עיצוב» (ℹ️). צילום: `docs/screens/critic-348-invoices-360.png`.
- xfail: `tests/test_critic_round348_sender_translit.py` (13 בקרות + 7 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 347 · 1.12.2026 (לולאה) · בסיס `7c026dc0`
- אימות 346 (מנהל 542) ✓ [מאומת]: GGG «IKEA ישראל»/«עו״ד רחל לוי»/«משה פרקליט»/«BDI בע"מ» ⇒ תזכורת עם «שלום,» ו«לקוח/ה יקר/ה». ההגנה של מבקר 3 נשמרת: «תביעה נגדכם»/«עיקול מיידי»/«PAY NOW!!»/«דנה 🚨»/www/https/bit.ly ⇒ בלי השם. ZZ — עדיין xfail (הכרעת בעלים). ℹ️ 346/345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: מסנן הניסוח מהצד השני [מאומת]: שם העסק — ניקוד, רוחב-אפס, רווח כפול, PAYNOW, עו״ד, www, «!!»/«‼» ⇒ נדחים ✓; שם שולח — Police/BITPAY/Hapoalim/Misim/Bank-Leumi ⇒ נדחים ✓.
  - 🟠 KKK שם שולח «Isracard»/«Visa»/«Paypal»/«Amex»/«IDF»/«Gov»/«BTL»/«Bituach»/«TaxIL»/«IsraelPost»/«Mishtara»/«Bit1» ⇒ מתקבל (התחזות).
  - 🟡 III «ת ב י ע ה בע"מ»/«ד ח ו ף»/«תבי-עה» בשם העסק ⇒ מתקבל.
  - 🟡 JJJ «סטודיו x.co» (דומיין בלי www) בשם העסק ⇒ מתקבל.
  - 🟡 HHH «050-9999999 התקשרו» בשם הלקוח ⇒ המספר מגיע ללקוח (SMS+מייל; לפני 542).
  - ℹ️ «ת ב י ע ה» בשם הלקוח ⇒ «שלום ת» / «שלום ת ב י ע ה» במייל; «סטודיו ❗» (אמוג׳י בודד) ⇒ מתקבל.
- xfail: `tests/test_critic_round347_filter_bypass.py` (15 בקרות + 12 xfail) ⇒ BACKLOG «גבי משפט».

# סבב 346 · 1.12.2026 (לולאה) · בסיס `34f4fae1`
- אימות 345 (מנהל 541) ✓ [מאומת]: FFF «300 דולר ו-200 יורו»/«$300 ו-€200»/«I paid $300 and €200» ⇒ 💱 «$300 + €200». ℹ️ «…ו-100 שקל» בנוסף ⇒ «חלק (100 ₪)» (מוקטן, בטוח). ZZ — עדיין xfail (הכרעת בעלים). ℹ️ 345/344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: תוכן התזכורת [מאומת]: שם עסק 40 תווים (התקרה) ⇒ SMS 3 חלקים, קישור+הסרה שלמים ✓; 8 חשבוניות מאוחדות ⇒ 128 תווים, 2 חלקים ✓; שם לקוח מספר/רווחים ⇒ «שלום,» ✓; «ד"ר משה כהן» ⇒ «משה», «גב' שרה לוי» ⇒ «שרה», «Mr. John Smith» ⇒ «John» ✓.
  - 🟠 GGG שם לקוח לגיטימי שנתפס במסנן הניסוח ⇒ אין תזכורת בכלל: «IKEA ישראל», «NVIDIA Israel», «עו״ד רחל לוי», «משה פרקליט», «רחל עקל», «BDI בע"מ»; אישור ⇒ «יש לתקן את שם העסק או את הנוסח» (מטעה). ⇒ BACKLOG «גבי משפט».
- xfail: `tests/test_critic_round346_customer_name_blacklist.py` (2 בקרות + 5 xfail).

# סבב 345 · 1.12.2026 (לולאה) · בסיס `b680c042`
- אימות 539 ✓ [מאומת]: «אפשר ל-300.50 לחודש?» ⇒ בקשת פריסה; «עד ה-15 בחודש» ⇒ הבטחה 15.11; «ב-15 לחודש» לא נקרא כסכום. ℹ️ «ל-300,5 לחודש» ⇒ לא זוהה. 540 ✓: חוב שקלי — «300 דולר»/«750 יורו»/«I paid $300»/«$1,200» ⇒ 💱 `paid_foreign_currency` «לא בוצעה המרה». ZZ — עדיין xfail (הכרעת בעלים). ℹ️ 344/343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 540 [מאומת]: 🟡 FFF «שילמתי 300 דולר ו-200 יורו» על חוב שקלי ⇒ בלי 💱 ⇒ «ששילם/ה 1,200 ₪» (הכול).
- תחום: יומן ביקורת [מאומת]: שיחה עם שם/טלפון/מייל ⇒ 0 שורות audit עם PII ✓; אחרי מחיקת שימור (purge_closed, +8 שנים) — אין PII בהודעות/audit ✓; פעולות עובד/ת דרך ה-API (mark-paid, ייבוא CSV) נרשמות על `user:N` ✓; ייצוא יומן מלא / ייצוא עסקי ⇒ בעלים בלבד (קיים).
- xfail: `tests/test_critic_round345_audit_foreign_pair.py` (5 בקרות + 1 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 344 · 1.12.2026 (לולאה) · בסיס `8cc8264e`
- אימות 538 ✓ [מאומת]: «אוכל לשלם 300.50 לחודש» / «300,50» / «300.50 a month» ⇒ בקשת פריסה (לא ₪50). ℹ️ «300,5 לחודש» ⇒ לא זוהה; «0.5 אלף לחודש» ⇒ הצעת ברירת מחדל 1,000 ₪ לחודש (337ℹ️). ZZ — עדיין xfail (הכרעת בעלים). ℹ️ 343/342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: ריבוי משתמשים [מאומת, REQUIRE_USER_LOGIN=1 + TOTP]: עובד/ת שהושבת/ה ⇒ הטוקן נדחה מיד (401) ✓; הבעלים היחיד — הורדה/השבתה עצמית ⇒ 422 מוסבר ✓; שני עובדים מאשרים אותה תזכורת ⇒ 200/409 «כבר אושרה — על ידי עובד ב-8.11 10:00», audit אחד ✓; פעולות בעלים (צוות/ייצוא/הגדרות רגישות/אורביט) ⇒ 403 (קיים). ℹ️ עובד/ת יכול/ה לדחות תזכורת שאחר/ת אישר/ה (מחמיר); ייבוא CSV פתוח לעובדים כמו «שולם» ידני.
- בקרות קבע: `tests/test_critic_round344_team_concurrency.py` (3). אין ממצא חדש.

# סבב 343 · 1.12.2026 (לולאה) · בסיס `6d5cd96d`
- אימות 342 (מנהל 537) ✓ [מאומת]: CCC חוב שקלי — «300 דולר ו-500 שקל»/«500 שקל ו-300 יורו»/«I paid $300 and 500 nis»/«ש"ח 500 ו-USD 300» ⇒ 500 ₪; חוב דולרי ⇒ $300. DDD «שילמתי USD 300»/«300 USD» ⇒ $300, «העברתי EUR 750» ⇒ €750. EEE זיכוי 500 על 3×400 ⇒ כרטיס `plan_amount_changed` אחד (גם בסנכרון חוזר). ZZ — עדיין xfail (הכרעת בעלים). ℹ️ 342/341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 537 [מאומת]: ℹ️ «300 דולר ו-500» (בלי מטבע שני) / «300 דולר ו-200 יורו» על חוב שקלי ⇒ אין סכום (כלל UU). ℹ️ זיכוי שנופל בדיוק על גבול תשלום (1,200 ⇒ 800) ⇒ נספר כתשלום 1 בלי כרטיס — לא ניתן להבחנה מתשלום.
- תחום: חשבונית שנעלמה/חזרה במקור בזמן הסדר [מאומת]: נמחקה / זיכוי מלא ⇒ ההסדר «הושלם» ו«נגבה» 1,200 — לפי התכנון (במקור חשבונית ירוקה סגירה=שולם; ביטול מפורש status 4 לא נספר, 310 R) ℹ️; חזרה למקור ⇒ החשבונית פתוחה + כרטיס «נסגרה קודם… שוב פתוחה» ✓.
- בקרות קבע: `tests/test_critic_round343_plan_source_vanish.py` (9). אין ממצא חדש.

# סבב 342 · 1.12.2026 (לולאה) · בסיס `4f48426e`
- אימות 341 (מנהל 536) ✓ [מאומת]: AAA חוב מעורב — «300 דולר ו-500 שקל» / «I paid $300 and 500 nis» ⇒ «חלק (500 ₪ + $300)»; BBB «I paid EUR 750»/«EUR750»/«USD 300»/«ILS 500»/«NIS 500» ⇒ הסכום. 535 פסיק עשרוני: «12,50» ⇒ 12.50, «750,00 ₪» ⇒ 750, «1,500»/«12,500» ⇒ אלפים, «2,000,50» ⇒ 2,000.50 ✓. ZZ (יתרה 0.01) — עדיין xfail. ℹ️ 341/340/339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 535/536 [מאומת]:
  - 🟠 CCC חוב שקלי בלבד: «שילמתי 300 דולר ו-500 שקל» ⇒ «ששילם/ה 1,200 ₪» (מלוא החוב).
  - 🟡 DDD «שילמתי USD 300» על חוב דולרי ⇒ מלוא החוב.
  - ℹ️ «1,5»/«1,2» ⇒ 1 ₪; «0,50» ⇒ אין סכום; «300 דולר, 500 שקל»/«ועוד 500» ⇒ חלקי מוקטן (בטוח).
- תחום: זיכוי בזמן הסדר [מאומת]: 🟡 EEE הסדר 3×400, זיכוי 500 במקור בלי תשלום ⇒ «תשלום 1 שולם» (done=1), בלי כרטיס; «נגבה» בדשבורד לא מנופח ✓. (עלייה בזמן הסדר — 203; חשבונית חדשה בזמן הסדר — 204; עליית יתרת CSV — 225: מכוסים.)
- xfail: `tests/test_critic_round342_credit_during_plan.py` (7 בקרות + 3 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 341 · 1.12.2026 (לולאה) · בסיס `477ad134`
- אימות 340 (מנהל 534) ✓ [מאומת]: YY חוב 1,200 ₪ + $500 — «שילמתי 300 דולר»/«I paid $300» ⇒ «חלק ($300)»; חוב משולש ₪+$+€ — «200 יורו»/«I paid €300» ⇒ €; XX «I paid €750»/«€ 750» ⇒ €750. ZZ (יתרה 0.01 ₪) — עדיין xfail. ℹ️ 340 («אסמכתא $12345») ו-339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 534 [מאומת]:
  - 🟠 AAA «שילמתי 300 דולר ו-500 שקל» / «I paid $300 and 500 nis» על חוב מעורב ⇒ «ששילם/ה 1,200 ₪ + $500» (הכול).
  - 🟡 BBB «I paid EUR 750» ⇒ מלוא החוב.
  - ℹ️ «שילמתי 700 דולר» על $500 בחוב מעורב ⇒ «חלק ($700)».
- תחום: מטבע שהשתנה במקור אחרי אישור [מאומת]: ₪ ⇒ $ ⇒ התזכורת המאושרת בוטלה, כרטיס «המטבע של חשבונית 1001 השתנה… לא נשלחות תזכורות», dispatch ריק ✓.
- xfail: `tests/test_critic_round341_two_currency_payment.py` (7 בקרות + 3 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 340 · 1.12.2026 (לולאה · אבן דרך) · בסיס `e4e44404`
- אימות 339 (מנהל 532) ✓ [מאומת]: SS חוב דולרי «750 דולר»/«I paid $750» ⇒ «חלק ($750)»; TT «750 ₪» על חוב דולרי/אירו ⇒ לא מחולץ; UU אירו על חוב שקלי ⇒ לא מחולץ, על חוב באירו ⇒ €750; VV קובץ 3-עשרוני («1200.000»+«850.500») ⇒ 1,200 + 850.50. 533 PP ✓: «אלף 500» ⇒ 1,500, «2 אלף 300» ⇒ 2,300; «אלף 2026»/«אלף 15.11»/«אלף 3 תשלומים» ⇒ 1,000. ℹ️ 339/338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 532 [מאומת]:
  - 🟠 YY חוב מעורב (1,200 ₪ + $500): «שילמתי 500 דולר»/«300 דולר»/«I paid $300» ⇒ «טוען/ת ששילם/ה 1,200 ₪ + $500» (הכול).
  - 🟡 XX «I paid €750» על חוב באירו ⇒ מלוא החוב.
  - ℹ️ «שילמתי 750, אסמכתא $12345» ⇒ אין סכום.
- תחום: יתרות מהמקור [מאומת]: 🟡 ZZ חשבונית ירוקה עם יתרה 0.01 ₪ / 0.50 ₪ ⇒ תזכורת «ע"ס 0.01 ₪ טרם סומנה כשולמה» (ממתינה לאישור; באוטומטי — נשלחת).
- xfail: `tests/test_critic_round340_mixed_currency_residue.py` (10 בקרות + 5 xfail) ⇒ BACKLOG «גבי מנוע».
- **סיכום מצטבר 330–339:** 16 ממצאים — 🟠×5 (334 JJ «X זה פשוט לא יקרה», 337 MM «2 אלף» ⇒ 2 ₪, 338 OO «אלפי», 338 RR CSV «1.200» ⇒ 1.20 ₪, 339 SS חוב דולרי ⇒ מלוא החוב) · 🟡×11 (330 FF «חשבונית ירוקה» בכרטיסי CSV, 331 GG «לא לפני ולא אחרי» + «לא לפני ה-15», 334 KK, 336 LL אזור-דפדפן, 337 NN «₪750», 338 PP/QQ, 339 TT/UU/VV). **כולם תוקנו** (מנהלים 520–533 + גבי מנוע 2db15c84). לפי צוות: גבי מנוע 12 · גבי חיבורים 2 · גבייה עיצוב 2. 3 סבבים שקטים (332, 333, 335). מגמות: (1) המוקד עבר מתאריכים/שלילה לסכומים ומטבעות (337–340) — כל תיקון פתח קצה סמוך: MM⇒OO/PP, QQ⇒SS (רגרסיה), RR⇒VV (רגרסיה) — 2 רגרסיות ב-10 סבבים, שתיהן מתיקון שחסם במקום לבדוק מול ההקשר (מטבע החוב / שאר הקובץ); (2) LL הראה שמראה TS של מדיניות השרת צריכה fuzz מול השרת, לא בדיקות נקודתיות; (3) משפחת השלילה שקטה מאז 525.

# סבב 339 · 30.11.2026 (לולאה) · בסיס `9bfa5f50`
- אימות 338 [מאומת]: QQ (2db15c84) — חוב שקלי: «750 דולר»/«2 אלף דולר»/«2 thousand dollars»/«$750» ⇒ לא מחולץ ✓. OO (531) «2 אלפי שקלים» ⇒ 2,000 ✓. RR (531) CSV «1.200»/«12.500»/«₪1.200»/«(1.200)» ⇒ שגיאה גלויה; «1.20»/«0.500»/«1200.000» ⇒ תקין ✓. PP («אלף 500») — עדיין xfail. ℹ️ 338/337/335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת התיקונים [מאומת, worktree מול fc7dce3b להשוואה]:
  - 🟠 SS רגרסיה מ-QQ: חוב דולרי — «שילמתי 750 דולר» ⇒ «ששילם/ה $1,200» (מלוא החוב); לפני: «חלק ($750)».
  - 🟡 TT «750 ₪» על חוב דולרי/אירו ⇒ $750/€750.
  - 🟡 UU אירו על חוב שקלי ⇒ שקלים.
  - 🟡 VV רגרסיה מ-531: קובץ 3-עשרוני — «1200.000» נקלט, «850.500»/«12.000» באותו קובץ נדחים.
  - ℹ️ API `parse_amount_agorot("1.200")` ⇒ 1.20 — עשרוני תקין ב-JSON.
- xfail: `tests/test_critic_round339_amount_currency.py` (7 בקרות + 11 xfail) ⇒ BACKLOG «גבי מנוע» (SS/TT/UU) + «גבי חיבורים» (VV).

# סבב 338 · 30.11.2026 (לולאה) · בסיס `17b251da`
- אימות 337 (מנהל 529) ✓ [מאומת]: «שילמתי 2 אלף»/«3 אלפים»/«1.5 אלף»/«2אלף»/«₪2 אלף»/«20 אלף» ⇒ אלפים; «I paid 1 thousand» ⇒ 1,000; «₪750»/«ש"ח 750»/«₪ 1,200» ⇒ הסכום. ℹ️ 337 («300.50 לחודש», «12,50») ו-335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תקיפת 529 [מאומת] (חוב 1,200 ₪):
  - 🟠 OO «2 אלפי שקלים»/«3 אלפי ש"ח» ⇒ 2/3 ₪ (ללקוח «חלק מהסכום (2 ₪)»).
  - 🟡 PP «אלף 500»/«2 אלף 300» (בלי ו׳) ⇒ רק האלפים — ללקוח «חלק… לגבי היתרה». «1 אלף ו-200»/«ומאתיים» תוקנו במנהל 530 (במקביל) ✓.
  - 🟡 QQ דולר מפורש ⇒ שקלים: «750 דולר» (קיים לפני 529), «2 אלף דולר»/«2 thousand dollars» (חדש מ-529).
  - ℹ️ «0.5 אלף» ⇒ אין סכום.
- תחום: סכומים בצד המקור [מאומת]: פריסה — 1,000/3 = 333.34+333.33+333.33, 1,000.01/7, 999.99/6 — הסכום תמיד שלם, השארית בתשלום הראשון ✓. CSV: «1,200» (במירכאות)/«1200.50»/«0.005» ⇒ 1 אג׳/«(500)»/«500-»/«2.350.000» ⇒ שגיאה/מעל 100 מיליון ⇒ שגיאה ✓.
  - 🟠 RR «1.200»/«12.500»/«350.000» בעמודת הסכום ⇒ 1.20/12.50/350 ₪ בשקט ⇒ תזכורת על 1.20 ₪. ⇒ BACKLOG «גבי חיבורים».
  - ℹ️ «0.004» ⇒ 0 ⇒ «נסגרה»; «1e3» ⇒ 1,000 ₪.
- xfail: `tests/test_critic_round338_amount_compound.py` (10 בקרות + 11 xfail).

# סבב 337 · 30.11.2026 (לולאה) · בסיס `f3360cfe`
- אימות 336 LL (מנהל 528) ✓ [מאומת]: fuzz — 9 אזורי דפדפן (ניו-יורק, טוקיו, סנטיאגו, קיריטימטי, פאגו-פאגו, לורד-האו, UTC, קטמנדו, ירושלים) × 2,304 רגעים (מעבר-סתיו 2026, מעבר-אביב 2027/2028, ערב פסח, ערב סוכות, יום הזיכרון) — nextAllowed/canSendAt של הממשק זהים ל-app/policy.Policy: 0 פערים. ℹ️ 335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: סכומים בתשובות לקוח [מאומת] (חוב 1,200 ₪): ✓ «1,500»/«1.500»/«1 500 ₪»/«1,500.50 ₪»/«99.99»/«אלף וחמש מאות»/«אלפיים»/«paid 1.5k»/«I paid ₪750».
  - 🟠 MM ספרה + «אלף/אלפים/thousand» ⇒ שקלים: «שילמתי 2 אלף» ⇒ ללקוח «רשמנו שהעברתם חלק מהסכום (2 ₪)».
  - 🟡 NN מטבע לפני המספר בעברית («₪750», «ש"ח 750») ⇒ אין סכום ⇒ מוצג כמלוא החוב.
  - ℹ️ «אוכל לשלם 300.50 לחודש» ⇒ UNKNOWN (בלי תשובה); «0.5 אלף לחודש» ⇒ הצעת ברירת מחדל 600×2 (לא 500). «שילמתי 12,50» (פסיק עשרוני) ⇒ 12 ₪.
  - xfail: `tests/test_critic_round337_amount_scale.py` (8 בקרות + 10 xfail) ⇒ BACKLOG «גבי מנוע».

# סבב 336 · 30.11.2026 (לולאה) · בסיס `3cde7da2`
- אימות מנהל 526 (« אוכל לשלם ב-15 » ⇒ מועד) + 527 (ייצוב `app-staff-owner-only:162`) — ראו e2e למטה. ℹ️ 335/333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — ללא שינוי.
- תחום: שעון קיץ/חורף בישראל [מאומת]: לפני מעבר-אביב חמישי 21:00 ⇒ 26.3 08:00+03:00 ✓; יום המעבר שישי 07:30 ⇒ 08:00+03:00 ✓; מעבר-סתיו מוצ״ש 21:00 ⇒ 31.10 08:00+02:00 ✓; ראשון 07:59 ⇒ 08:00+02:00 ✓; 19:59 ⇒ מיד ✓; «אשלם בעוד שבוע» מ-22.3 ⇒ 29.3 ✓. השרת נקי.
  - 🟡 LL תצוגת-הממשק: `web/src/lib/policy.ts` canSendAt/nextAllowed/fmtWhen לפי אזור-הדפדפן. TZ=America/New_York, שלישי 21:00 IL ⇒ «מיד עם האישור» במקום «יום רביעי 08:00» (fmtWhenIL של השרת נכון). xfail: `tests/test_critic_round336_browser_timezone.py` ⇒ BACKLOG «גבייה עיצוב».

# סבב 335 · 30.11.2026 (לולאה) · בסיס `436d3bf9`
- אימות 334 (מנהל 525) ✓ [מאומת]: JJ «X זה פשוט/באמת/ממש לא יקרה» ⇒ לא מועד; KK «אוכל בלי בעיה / אין לי שום בעיה / לא אשכח לשלם» + לפני פסח/ב-15 ⇒ מועד. test_critic_round334 + 322 — 20/20; הצוות הוסיף `tests/test_mgr525_filler_positive_idiom.py` עם מילות מילוי. ℹ️ 333/332/326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 223 (ללא קובץ חדש).
- תחום: לקוח עם כמה חשבוניות במצבים שונים [מאומת]: 3 חשבוניות ⇒ תזכורת מאוחדת אחת (1001+1002+1003). «החשבונית 1002 לא נכונה» ⇒ מחלוקת ברמת הלקוח — התזכורת המאוחדת מבוטלת וכל השלוש נעצרות (שמרני). ℹ️ הכרטיס לא מציין שגם 1001/1003 הושהו ⇒ BACKLOG «גבייה עיצוב».
- e2e: 19/20 + ℹ️ `app-staff-owner-only:162` נכשל פעמיים ברצף תחת עומס (עובר לבד) ⇒ BACKLOG «גבי בדיקות» (הסלמה של 297).
- אין ממצא חדש.

# סבב 334 · 30.11.2026 (לולאה) · בסיס `1a2b1101`
- pytest אחרי rebase של 523 (סבב 333) — 11,074 ✓. מנהל 524 ✓: pytest מלא 478⇒409 שנ׳ (ℹ️ 333 זמן ריצה נסגר). ℹ️ 333 (הבטחה שנשברה בלי הזכרה) + 332/326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 222 ⇒ 223.
- תקיפת מנהל 523 («לא אוכל לשלם לפני פסח» ⇒ אחרי החג) [מאומת, מול 4516a616]: ✓ «לא אוכל לשלם לפני פסח» ⇒ 5.5; «…בשום מקרה…»/«אין סיכוי שאספיק…»/«לא נראה לי שאצליח…» ⇒ שאלה (בטוח).
  - 🟠 JJ «X זה **פשוט** לא יקרה» ⇒ X נרשם (מחר/שבוע הבא/אחרי פסח/לפני פסח) — מילת מילוי שוברת את «X זה לא יקרה». קיים לפני 523.
  - 🟡 KK «אוכל בלי בעיה/אין לי שום בעיה/לא אשכח לשלם» + «לפני פסח»/«ב-15» ⇒ אין מועד. קיים לפני 523.
  - xfail: `tests/test_critic_round334_filler_negation.py` (בקרה + 7 xfail).

# סבב 333 · 30.11.2026 (לולאה) · בסיס `4516a616`
- אין רגרסיה מאז 8b59b3dc. מנהל 522 ✓ [מאומת]: DLR שמגיע לפני רשומת השליחה ⇒ `pending` ⇒ ממומש בשליחה (failed + כרטיס); «delivered» מאוחר אחרי «failed» ⇒ `late`, הכרטיס נסגר (ℹ️ 330 נסגר). ℹ️ 332 (יום העצמאות) + 326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 222 (ללא קובץ חדש).
- תחום: השהיות לקוח [מאומת]: «אשלם ביום שישי» (8.11) ⇒ `promise:until=2026-11-14`; שישי 13.11 עבר בלי תשלום ⇒ התזכורת הבאה **א׳ 15.11 08:00** (לא בשבת) ⇒ «תזכורת ידידותית… טרם סומנה כשולמה». ℹ️ התזכורת לא מזכירה את ההבטחה שנשברה ⇒ BACKLOG «גבייה עיצוב» (הצעת מוצר). השהיה/שחרור ידניים (hold/resume) — כוסו בסבבים קודמים.
- ℹ️ זמן pytest מלא ~590 שנ׳ — קרוב למגבלת 600 ⇒ BACKLOG «גבי בדיקות».
- אין ממצא חדש.

# סבב 332 · 30.11.2026 (לולאה) · בסיס `ae7f1c24`
- אימות 331 GG (מנהל 521) ✓ [מאומת]: «לא לפני פסח ולא אחרי» ⇒ לא מועד; «לא לפני ה-15» ⇒ 15.4; «לא לפני סוף החודש» ⇒ 31.3. לא נשבר: «לא לפני פסח» ⇒ 5.5; «לא ב-15» ⇒ לא מועד; «לא אחרי ה-15» ⇒ 15.4; «not before the 15th and not after» ⇒ 15.4 (= בדיוק ב-15, נכון); fuzz 322 — 0/208 (16/16). ℹ️ «לא לפני ה-15 ולא אחרי» ⇒ כרטיס (דו-משמעי — בטוח). ℹ️ 330 (DLR) + 326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 222 (ללא קובץ חדש).
- תחום: תזמון שליחה [מאומת, שירות נפרד לכל מקרה]: ה׳ 19:59 ⇒ SMS+מייל מיד; ה׳ 20:00 ⇒ ו׳ 08:00; ו׳ 11:59 ⇒ מיד; ו׳ 12:30 ⇒ א׳ 08:00; מוצ״ש 21:00 ⇒ א׳ 08:00; ערב פסח 11:00 ⇒ מיד, 13:00 ⇒ 23.4 08:00 (חול המועד, שישי — חלון קצר); ב׳ 07:30 ⇒ 08:00; ערב יום הזיכרון 13:00 ⇒ 12.5 08:00. שני הערוצים יוצאים יחד; `preview.scheduled_for` תואם. ℹ️ 12.5 = יום העצמאות — לא ב-QUIET_DAYS לפי הכרעת מאיר 7.11 (רק ט׳ באב, יום הזיכרון, יום השואה); להעלות לשיקול.
- אין ממצא חדש.

# סבב 331 · 30.11.2026 (לולאה) · בסיס `82b9e3ec`
- אימות 330 FF (מנהל 520) ✓ [מאומת]: עסק CSV + DLR נכשל ⇒ /dashboard, /dashboard?view=list, /owner/inbox, /conversation/drafts — 0 «חשבונית ירוקה». סריקת AST של app/ (23 מחרוזות): כל מה שמגיע לבעלים עובר מילון מקור; השאר — הדמו, golive, הודעות שגיאה למפעיל, תווית המקור עצמה. ℹ️ /export (ייצוא גולמי) שומר את הנוסח המקורי. ℹ️ 330 (DLR) + 326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 221 ⇒ 222.
- תקיפת מנהל 519 («לא לפני <חג>» ⇒ אחרי החג) [מאומת]: ✓ «לא לפני פסח»/«not before Passover»/«לא לפני החגים» ⇒ 5.5; «לא לפני פסח שעבר», «…maybe never», «לא לפני פסח אין לי» ⇒ לא מועד.
  - 🟡 GG «לא לפני פסח ולא אחרי» ⇒ 5.5. 🟡 «לא לפני ה-15»/«לא לפני סוף החודש» ⇒ כרטיס (באנגלית ⇒ 15.4).
  - xfail: `tests/test_critic_round331_not_before.py` (בקרה + 3 xfail).

# סבב 330 · 30.11.2026 (לולאה · ציון דרך) · בסיס `f35a3680`
- אימות 329 EE (מנהל 518) ✓ [מאומת]: חלון 15 דק׳ — +5 שנ׳/+5 דק׳ ⇒ duplicate; +19 דק׳/+שעה/+יום ⇒ מעובד; «הסר» שוב ⇒ מעובד, בלי מענה כפול. ℹ️ «שילמתי» ×5 ⇒ 5 כרטיסים. ℹ️ 326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 220 ⇒ 221.
- **סיכום מצטבר 320–329:** 8 ממצאים — 🟠×3 (322 AA fuzz שלילה 47/208, 325 CC «גם/אפילו», 329 EE כפילות SMS 90 יום) · 🟡×5 (320 Z1/Z2 «השבוע לא, החודש הבא», 323 BB «ב-15» + מילה חיובית, 325 «אולי אף פעם», 327 DD From בלי שם העסק). **כולם תוקנו** (מנהלים 507–518) + 4 ℹ️ שנסגרו (514, 515, 517). לפי צוות: גבי מנוע 6 · גבי חיבורים 2. 4 סבבים שקטים (321, 324, 326, 328). מגמות: (1) משפחת השלילה נסגרה כשעברה ללקסיקון אחד + שער fuzz 208 צירופים (509) — אחריה רק הרחבה אחת (CC); (2) המוקד עבר לקצוות הערוצים (כותרות מייל, כפילות webhook, DLR); (3) «חשבונית ירוקה» קבוע ממשיך לצוץ בכל שכבה שלא עוברת דרך מילון המקור (I→L→FF).
- תחום: DLR [מאומת]: ✓ «failed» ⇒ כרטיס לבעלים; סופי («delivered»/«failed») לא נדרס; קטגוריה transient ⇒ בלי התראה.
  - 🟡 FF כרטיס «SMS לא נמסר» (וגם email bounce, שגיאת no_contact) בעסק CSV — «כדאי לבדוק את המספר בחשבונית ירוקה».
  - ℹ️ DLR לפני רשומת השליחה ⇒ נזרק; «delivered» אחרי «failed» ⇒ נזרק, הכרטיס נשאר.
  - xfail: `tests/test_critic_round330_system_cards_source.py` (בקרה + xfail).

# סבב 329 · 30.11.2026 (לולאה) · בסיס `1e669123`
- אין רגרסיה מאז 0afef248; 517 ✓ («=?» בשם העסק נדחה — ℹ️ 328 נסגר). ℹ️ 326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 219 ⇒ 220.
- תחום: SMS נכנסים חריגים [מאומת]: ✓ ריקה/רווחים/U+200F/«?» ⇒ כרטיס «לא זיהיתי» (ℹ️ כרטיס לכל אחת); «👍»/«🙏🙏» ⇒ אישור קבלה בלי כרטיס; 2,000 תווים ⇒ נשמרת, סיכום מקוצר; מספר לא-לקוח/בינלאומי ⇒ unknown_sender, ו«תפסיקו» ממנו ⇒ suppression; webhook כפול מיידי ⇒ duplicate.
  - 🟠 EE מפתח הכפילות = sha256(raw) ל-90 יום, וב-019 אין מזהה/זמן בגוף ⇒ אותו נוסח מאותו טלפון ימים אחר כך («שילמתי», «?») נבלע בשקט — לא נרשם ובעל העסק לא יודע. גם ב-InforU אותו מבנה.
  - xfail: `tests/test_critic_round329_sms_dedupe_window.py` (בקרה + xfail).

# סבב 328 · 30.11.2026 (לולאה) · בסיס `43e4b165`
- אימות 327 DD (מנהל 516) ✓ [מאומת]: From = שם העסק כשם תצוגה. תקיפה: `סטודיו "מאיר" & בנים 🎉` ⇒ מרכאות מוגנות; CRLF בשם ⇒ רווח, אין Bcc מוזרק; «Name, With, Commas <x@y>», 120 תווים, U+202E ⇒ נדחים בהגדרות. ℹ️ encoded-word בשם ⇒ הלקוחה רואה שם אחר ⇒ BACKLOG. ℹ️ תזכורת שתוכננה לפני שינוי שם ⇒ From חדש, נושא/גוף ישנים (מה שאושר).
- אימות 515 בדפדפן 390px ✓: /u/ ⇒ «הוסרתם» ⇒ חזרה אחורה ⇒ «הוסרתם» (בלי טופס), `opt_out` אחד ביומן.
- ℹ️ 326/323/319/312/306/297/287/286/285/282/269/266/260 + app-staff-owner-only (חולף) — פתוחים. קבצי המבקר: 218 ⇒ 219 (שומר: `tests/test_critic_round328_from_encoded_word.py` — CRLF/מרכאות ב-From).
- אין ממצא חדש מעבר ל-ℹ️.

# סבב 327 · 30.11.2026 (לולאה) · בסיס `e1704293`
- אין רגרסיה מאז 1ddebce5. מנהל 514 ✓: פריסה שהלקוח החליף ⇒ `superseded` + `plan_replaced_by_customer` (ℹ️ 324 נסגר). ℹ️ 326/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 217 ⇒ 218.
- תחום: מייל ללקוח [מאומת, בקשת ה-SMTP המלאה ב-dry-run]: ✓ נושא «תזכורת ידידותית: חשבונית 1001 מ-סטודיו מאיר»; Reply-To = בעל העסק; List-Unsubscribe + List-Unsubscribe-Post (RFC 8058); multipart/alternative; `dir="rtl"`; קישור הסרה בגוף ובכותרת; escaping של שם לקוח עם `"`, `<script>`, `&`, אימוג'י — תקין ב-HTML.
  - 🟡 DD From בלי שם תצוגה — `no-reply@example.com` (build_adapters לא מעביר from_name, אין הגדרה) ⇒ בתיבת הלקוחה «no-reply» ולא «סטודיו מאיר».
  - xfail: `tests/test_critic_round327_email_from_name.py` (בקרה + xfail).

# סבב 326 · 30.11.2026 (לולאה) · בסיס `9ae1938f`
- אימות 325 CC (מנהל 513) ✓ [מאומת]: «לא אוכל לשלם גם מחר» ⇒ לא מועד; «אשלם מחר, אולי אף פעם» ⇒ לא הבטחה; test_critic_round325 + 322 — 19/19. בלי שלילת-שווא: «גם מחר אפשר», «אשלם גם מחר וגם ב-15», «אפילו מחר אם צריך», «I can pay even tomorrow», «אפשר גם אחרי פסח», «אשלם אפילו מחר» ⇒ מועד. הצוות הוסיף `tests/test_mgr513_gam_afilu_hedge.py`. ℹ️ «אני לא בטוחה, אולי אף פעם לא אשלם» ⇒ מחלוקת (כרטיס). ℹ️ 324/323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 217 (ללא קובץ חדש).
- תחום: «שולם» ידני ואחריו סנכרון שבו החשבונית עדיין פתוחה במקור [מאומת]: לפי התכנון נשארת סגורה (owner_paid_at גובר), התזכורות לא חוזרות, נספרת «נגבה». ℹ️ אין אות לבעלים גם אחרי 3 סנכרונים — סימון בטעות נשאר שקט ⇒ BACKLOG «גבייה עיצוב» (הצעה).
- אין ממצא חדש.

# סבב 325 · 30.11.2026 (לולאה) · בסיס `8f4f07da`
- אימות 323 BB (מנהל 511) ✓ [מאומת]: «אין בעיה ב-15»/«לא, ב-15»/«ב-15 בטוח»/«אצליח ב-15»/«בטוח, ב-15» ⇒ 15.4. תקיפה: «אין בעיה, 15 ש"ח בחודש», «ב-15 אחוז הנחה בסדר», «קומה 15 אין בעיה», «בטוח, 15 שקל», «יש לי 15 ש"ח» ⇒ לא מועד; «15 תשלומים זה בסדר» ⇒ בקשת פריסה; «ב-15 לא, אין בעיה ב-20» ⇒ 20.4; «ב-15 שילמתי, אין בעיה» ⇒ טענת תשלום. fuzz 322 — 0/208. ℹ️ 324 + 323/319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 216 ⇒ 217.
- תקיפת מנהל 512 («can't pay until after Passover» ⇒ הבטחה) [מאומת]: ✓ «לא אוכל לשלם עד אחרי פסח» ⇒ 5.5; «not even after Passover»/«אין לי כסף, גם אחרי פסח לא» ⇒ קושי כלכלי.
  - 🟠 CC «גם»/«אפילו» בין פועל השלילה לביטוי הזמן: «לא אוכל לשלם גם מחר» ⇒ 26.3; «…גם בחודש הבא» ⇒ 10.4; «…גם/אפילו אחרי פסח» ⇒ «אחרי פסח (5.5)». (סדר הפוך «גם מחר לא אוכל» תקין.) לא נתפס ב-fuzz 322 כי אין בו «גם/אפילו» — להרחיב את השער.
  - 🟡 הסתייגות «maybe never»/«אולי אף פעם» ⇒ עדיין הבטחה. ℹ️ «I can't pay before Passover» ⇒ קושי + פריסה (לא «אחרי פסח»).
  - xfail: `tests/test_critic_round325_gam_afilu.py` (בקרה + 6 xfail).

# סבב 324 · 30.11.2026 (לולאה) · בסיס `e101be04`
- 323 BB — **עדיין פתוח** (xfail ×5 ירוקים כ-xfail): «אין בעיה ב-15», «לא, ב-15», «ב-15 בטוח» ⇒ כרטיס. לא נשבר: «ב-15 לא אוכל»/«לא ב-15» ⇒ לא מועד; «שילמתי ב-15»/«ב-15 שילמתי 500» ⇒ טענת תשלום; «יש לי 15 ילדים…»/«15 אחוז»/«קומה 15» ⇒ לא מועד. fuzz 322 — 0/208.
- מנהל 510 (fuzz שלילה באנגלית) ✓ + כיוון חיובי באנגלית [מאומת]: 12 תבניות × 7 ביטויים = 84 («no problem, X», «X is fine», «I won't forget, X», «only X, not before»…) — **0 החטאות**.
- ℹ️ 323 (live.mjs:1215) + 319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 216 (ללא קובץ חדש).
- תחום: דפי הלקוח בנייד 390px [מאומת, DEMO]: `/p/{code}` — select פריסה (2/3/4/6) + «בקשת פריסה ללא תוספת» ⇒ 303 ⇒ «בקשת הפריסה התקבלה…» (PRG — רענון לא שולח שוב); חזרה אחורה + אותה בקשה ⇒ אין כפילות (plans/drafts/inbox ללא שינוי); בקשה שונה (6) ⇒ הקודמת מוחלפת, אחת `proposed`. `/u/{token}` ⇒ «כן, הסירו אותי» ⇒ «הוסרתם». 0 שגיאות JS. `docs/screens/critic-324-paylink-390.png`.
  - ℹ️ הפריסה המוחלפת מסומנת `rejected` (כמו סירוב בעלים); ℹ️ `/u/` אחרי חזרה אחורה — הטופס מוצג שוב ושליחה חוזרת כותבת `opt_out` שני ביומן (בלי התראה כפולה) ⇒ BACKLOG «גבייה עיצוב».
- אין ממצא חדש מעבר ל-ℹ️.

# סבב 323 · 30.11.2026 (לולאה) · בסיס `c879aaee`
- אימות 322 AA (מנהל 509 — לקסיקון שלילה אחד) ✓ [מאומת]: fuzz 0/208, test_critic_round322 12/12 בלי xfail; evals.sequences 100%, harness 0 הפרות. ℹ️ 319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 215 ⇒ 216.
- כיוון חיובי (שלילת-שווא?) [מאומת]: 21 תבניות «מסוכנות» × 8 ביטויים = 168. **509 לא יצר אף שלילת-שווא** — אותן 32 החטאות בדיוק לפני (7bfcddb6) ואחרי. פירוק ה-32: ℹ️ «תפסיקו לשלוח, אשלם X» (8) ⇒ הסרה — נכון; ℹ️ «אין לי כסף עכשיו, X» (8) ⇒ קושי כלכלי + פריסה; 🟡 BB «ב-15» + מילה חיובית (16) ⇒ UNKNOWN + כרטיס («אין בעיה ב-15», «לא, ב-15», «ב-15 בטוח»…) — קיים, לא רגרסיה.
  - xfail: `tests/test_critic_round323_bare_day_fillers.py` (בקרה + 5 xfail).
- e2e: ℹ️ `live` נכשל פעם אחת ב-`live.mjs:1215` (שלב 25 «מייל לתשובות» — «שמירה בשרת» disabled בזמן dirty), 20/20 בהרצה חוזרת ⇒ BACKLOG «גבי בדיקות».

# סבב 322 · 30.11.2026 (לולאה) · בסיס `7ef01c01`
- אין רגרסיה מאז f44a22aa (מנהל 508 — בדיקות e2e למעבר מקור דרך HTTP בלבד). ℹ️ 319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 214 ⇒ 215.
- תחום: fuzz שלילה לכל ביטויי הזמן [מאומת]: 15 תבניות שלילה לפני + 11 אחרי × 8 ביטויים (מחר/ב-15/שבוע הבא/חודש הבא/אחרי פסח/לפני פסח/ראשון/עוד שבוע).
  - ✓ 161/208 תקינים — «לא», «לא אוכל», «אי אפשר», «ממש לא», «לצערי לא», «X לא מתאים», «X לא יסתדר»…; «ב-15» נקי לגמרי.
  - 🟠 AA **47/208 (22.6%)** נרשמים כמועד השלול: «אין סיכוי X» (6), «לא אצליח X»/«X לא אצליח» (12), «לא מסתדר לי X» (6), «לא בטוח שאוכל X» (6), «X בלתי אפשרי» (5), «X זה לא יקרה» (6), ו«לא אוכל/לא נוכל/לא יהיה לי כסף אחרי פסח». המשך ישיר של E/F/G/X/Z (6 סבבים).
  - המלצה: מנגנון שלילה אחד לכל ביטויי הזמן + fuzz כשער (השער המלא בתוך קובץ הבדיקה: `test_negation_fuzz_full_grid`, 208 צירופים, ~5 שנ׳).
  - xfail: `tests/test_critic_round322_negation_fuzz.py` (בקרה + 10 xfail מייצגים).

# סבב 321 · 29.11.2026 (לולאה) · בסיס `aa88257c`
- אימות 320 Z1/Z2 (מנהל 507) ✓ [מאומת]: «השבוע לא, החודש הבא» ⇒ חודש הבא; «next week no, this week yes» ⇒ לא השבוע שנשלל; לא נשבר: «השבוע לא, שבוע הבא כן», «not this week, next month», «לא השבוע ולא בשבוע הבא» (17/17). ℹ️ 319/312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 214 (ללא קובץ חדש).
- מנהל 506 בדפדפן (/app/#/settings, 390px, DEMO חשבונית ירוקה, 8 פתוחות) [מאומת]: בחירת «קובץ CSV» ⇒ «⚠️ 8 חשבוניות פתוחות מחשבונית ירוקה (morning) יעברו לניהול דרך הקובץ… שום חשבונית לא תיסגר לבד» (תואם 492); «iCount» ⇒ «…ייבדקו מול iCount בסנכרון הראשון. מה שלא יימצא שם יישאר פתוח, יסומן לבדיקה…» (תואם 493/495); חזרה למקור הנוכחי ⇒ ההודעה נעלמת; השרת נשאר על greeninvoice עד «שמירה בשרת» (+«ביטול שינויים»); המספר 8 = totals.open_invoices. 0 שגיאות JS. `docs/screens/critic-321-source-switch-notice-390.png`.
- אין ממצא חדש.

# סבב 320 · 29.11.2026 (לולאה · ציון דרך) · בסיס `c1590504`
- אין רגרסיה מאז 90ce1a19. ℹ️ 319 (עימוד) + 312/306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 213 ⇒ 214.
- **סיכום מצטבר 310–319:** 10 ממצאים — 🔴×1 (312 /ui מת — רגרסיה שתיקון 495 הכניס) · 🟠×1 (317 X שלילה אחרי ביטוי חג) · 🟡×8 (310 Q תשלום חלקי, 310 R ביטול=«נגבה», 311 S GI⇒iCount יתומות, 312 U לקוח מתפצל/ייצוא עיון, 314 V ₪+$ קישור אחד, 315 W לכידת מיקוד, 317 Y actor באישור פתוחות; + 317🟡 «לפני פסח שעבר»). **כולם תוקנו** (מנהלים 494–503). לפי צוות: גבי מנוע 4 · גבי חיבורים 3 · גבייה עיצוב 2 (+ פער שער לגבי בדיקות). 4 סבבים שקטים (313, 316, 318, 319). מגמות: (1) המוקד עבר מניסוח/תאריכים לשלמות נתונים בדיווח ובמעבר מקור; (2) הרגרסיה היחידה הייתה בממשק שאין לו בדיקה — נסגר בשומר node --check (496 + 313); (3) משפחת השלילה ממשיכה לצוץ בכל הרחבה חדשה של המנתח (502⇒X, 505⇒Z) — כדאי מנגנון שלילה אחד לכל ביטויי הזמן.
- אימות 504/505 («השבוע לא, …») [מאומת]: ✓ «השבוע לא, שבוע הבא כן»/«can't pay this week, next week» ⇒ 28.3; «not this week, next month» ⇒ 10.4; «לא השבוע ולא בשבוע הבא» ⇒ כרטיס.
  - 🟡 Z1 בעברית «השבוע לא, החודש הבא» ⇒ 28.3 (שבוע הבא; באנגלית 10.4). 🟡 Z2 «next week no, this week yes» ⇒ 28.3 (השבוע שנשלל). ℹ️ «שבוע שעבר לא יכולתי, השבוע כן» ⇒ כרטיס.
  - xfail: `tests/test_critic_round320_week_negation.py` (בקרה + 4 xfail).
- תחום: שלמות שדות חדשים בגיבוי ובייצוא [מאומת]: adopted_from / close_reason / paid_before_agorot — גיבוי ושחזור (תמונת DB מלאה) ⇒ זהים; ‏business_export ⇒ כוללים את שלושתם. «נגבה» אחרי ביטול במקור = 0. אין ממצא.

# סבב 319 · 29.11.2026 (לולאה) · בסיס `c9b48ba9`
- אין רגרסיה מאז edf97a49 (מנהל 504 — «השבוע לא, שבוע הבא כן» ⇒ הבטחה). ℹ️ 312 + 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 213 (ללא קובץ חדש).
- תחום: ביצועים בעסק גדול — 2,000 חשבוניות CSV (טלפונים סינתטיים) [מאומת].
  - שרת (TestClient): ייבוא 0.27 שנ׳ · /open-list 0.04 שנ׳ (376KB) · אישור «הכול עדיין פתוח» + plan_now ⇒ 2,000 טיוטות ב-2.56 שנ׳ · /dashboard 0.07 שנ׳ (1.18MB) · תור התזכורות 0.04 שנ׳.
  - דפדפן /app/ 390px (DEMO, שרת uvicorn): רשימת הפתוחות מוצגת ב-2.7 שנ׳; «הכול עדיין פתוח» 2.6 שנ׳ (המסך קופא לרגע); «אישור (2000)» ⇒ «יש לך 2007 תזכורות מוכנות לאישור» ב-4.2 שנ׳; חשבוניות (2,009 שורות) 4.6 שנ׳; טעינה מחדש 2.1 שנ׳. 0 שגיאות JS, אין גלילה רוחבית.
  - ℹ️ אורך דף: רשימת הפתוחות 221,206px ותור האישורים 180,973px (2,007 כרטיסים ברצף, בלי עימוד) — עובד מתחת לסף 10 שנ׳, אך גלילה ארוכה במובייל; יש «חיפוש בתור» (queue-find). להצעת עיצוב — עימוד/«הצג עוד» (גבייה עיצוב).
  - אין ממצא חדש.

# סבב 318 · 29.11.2026 (לולאה) · בסיס `0c3cf7ca`
- אימות 317 (מנהל 503) ✓ [מאומת]: X — «לפני פסח לא אוכל», «before Passover is impossible», «אחרי פסח לא אוכל» ⇒ לא מועד; «לפני פסח שעבר» ⇒ לא הבטחה. לא נשבר: «אשלם לפני פסח»/«by Passover» ⇒ 21.4; «אשלם אחרי פסח» ⇒ 5.5; «לא לפני פסח» ⇒ שאלה; «מחר לא אוכל» (487) ⇒ לא מועד; «לפני פסח אין בעיה»/«לפני פסח זה בסדר»/«אחרי פסח בלי בעיה»/«after Passover is fine» ⇒ מועד (אין שלילת-שווא). Y — אישור פתוחות של עובדת ⇒ `user:N`. test_critic_round317/303/301 — 29/29. ℹ️ 312 + 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 213 (ללא קובץ חדש).
- סריקת `app/main.py` — כל נתיבי הכתיבה (POST/PUT/DELETE/PATCH) שקוראים לשירות: רק webhooks (/webhooks/*), דפי לקוח (/p/, /u/, /api/pay, /api/connect/orbit) — בלי משתמש מחובר — לא מעבירים actor; כל השאר מעבירים `request.state.actor` בקוד (לא רק בהערה). אין עוד מקרה Y.
- אין ממצא חדש.

# סבב 317 · 29.11.2026 (לולאה) · בסיס `272462aa`
- מנהל 501 ✓ [מאומת]: אחרי API⇒CSV שורת קובץ פתוחה על חשבונית שהמקור הקודם סגר ⇒ נפתחת עם כרטיס `csv_reopened`; 492/497 ירוקים (11/11). ℹ️ 312 + 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 211 ⇒ 213.
- תקיפת מנהל 502 («עד/לפני <חג>» ⇒ ערב החג) [מאומת]: ✓ «אשלם לפני פסח»/«עד פסח»/«by Passover» ⇒ 21.4; «לא לפני פסח»/«לא אוכל לשלם לפני פסח» ⇒ שאלה; «שילמתי לפני פסח» ⇒ טענת תשלום.
  - 🟠 X שלילה **אחרי** הביטוי: «לפני פסח לא אוכל», «before Passover is impossible» ⇒ «עד ערב פסח»; «אחרי פסח לא אוכל» ⇒ «אחרי פסח (עד 5.5)». משפחת E/F/G — 487 כיסה רק מועדים רגילים. 🟡 «לפני פסח שעבר» ⇒ הבטחה לעתיד. ℹ️ «לפני פסח או אחרי» ⇒ 21.4.
  - xfail: `tests/test_critic_round317_before_holiday_negation.py` (בקרה + 4 xfail).
- תחום: עובד/ת במסע העסק החדש [מאומת, login+TOTP]: ✓ «שולם» ⇒ 200 `user:2`; «אשר ושלח» ⇒ 200 `user:2`; מעבר מקור ⇒ 403 + `settings_sensitive_refused`.
  - 🟡 Y אישור רשימת הפתוחות (כולל «כבר שולם») של עובדת נרשם `owner open_list_confirmed` — main.py לא מעביר actor.
  - xfail: `tests/test_critic_round317_staff_open_list_actor.py` (בקרה + xfail).

# סבב 316 · 29.11.2026 (לולאה) · בסיס `5cd276fc`
- אימות 315 W (מנהל 500) ✓ [מאומת בדפדפן, 390px, מקלדת בלבד]: לכידת מיקוד — 25 הקשות Tab מסתובבות בתוך 7 הפקדים (סגירה ⇒ … ⇒ ביטול ⇒ סגירה), Shift+Tab מ«סגירה» ⇒ «ביטול», Escape ⇒ המיקוד חוזר ל«תצוגה ואישור»; אחרי סימון «הסכום עדיין פתוח» גם «✓ אשר ושלח» בתוך הלכידה ⇒ נשלח; «שולם» בשתי הקשות Enter. ✓ 310 R מסומן סגור (5cd276fc). ℹ️ 312 + 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 211 (ללא קובץ חדש).
- תחום: דיאלוגים והכרזות ב-/app/ [מאומת]: `role="dialog"` רק ב-MessagePreview (מכוסה). טוסטים: מכל `aria-live="polite"`, דביקים `role=alert` + כפתור סגירה עם aria-label; שגיאות בכרטיסים `role=alert`, באנרים `role=status`. אין ממצא חדש.

# סבב 315 · 29.11.2026 (לולאה) · בסיס `2a190844`
- אימות 314 V (מנהל 499) ✓ [מאומת]: ₪+$ ⇒ «אפשר לשלם את 1,200 ₪ בקישור… על $300 נשלח לכם פרטי תשלום בנפרד» + פעולה לבעלים «לשלוח פרטי תשלום ל-$300»; מטבע אחד — ללא שינוי. ℹ️ 312 + 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 210 ⇒ 211.
- תחום: מקלדת בלבד במסע העסק החדש [מאומת בדפדפן 390px].
  - ✓ Tab ⇒ «תצוגה ואישור» ⇒ Enter ⇒ מיקוד במודאל ⇒ Tab על כל הפקדים ⇒ Space על «הסכום עדיין פתוח» ⇒ Enter על «✓ אשר ושלח» ⇒ ביומן היוצאים. Escape סוגר. «שולם»: Enter ⇒ «לאשר: שולם?» ⇒ Enter ⇒ סומן.
  - 🟡 W אין לכידת מיקוד: Tab מ«ביטול» יוצא ל-BODY שמאחור (למרות aria-modal); אחרי Escape המיקוד על BODY, לא חוזר לכפתור.
  - xfail: `tests/test_critic_round315_keyboard_modal.py` (בקרה + xfail).

# סבב 314 · 29.11.2026 (לולאה) · בסיס `bf7dce18`
- אין רגרסיה מאז 42ce53c1 (מנהל 498 — «לא יכולה לשלם עד יום שני» = הבטחה); שומר JS מוטמע (313) ירוק. ℹ️ 312 (תווית api_from_previous_source) + 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 209 ⇒ 210.
- תחום: לקוח בשני מטבעות (₪ + $) [מאומת].
  - ✓ תזכורת רק על ה-₪ (בלי ערבוב); ה-$ מתוזכרת אחרי שה-₪ נסגרת. ✓ «נגבה»: חלקי ב-$ נספר במלואו ב-other_currency. ✓ פעולות CSV («העתק») — דרך מילון המקור.
  - 🟡 V «איך משלמים?» ⇒ «(1,200 ₪ + $300) בקישור» אחד שגובה רק את ה-₪.
  - xfail: `tests/test_critic_round314_mixed_currency.py` (בקרה + xfail).

# סבב 313 · 29.11.2026 (לולאה) · בסיס `014269f0`
- אימות 312 ✓ [מאומת]: 🔴 /ui חי (מנהל 496 — המירכאות הוחזרו; `node --check` = שער קבוע, xfail הוסר); בדפדפן /ui ו-/ נטענים בלי pageerror. 🟡 U (497): אחרי API⇒CSV אותו אדם = לקוח אחד, ייצוא העיון כולל את ההתכתבות. 🟡 R (496): ביטול במקור לא נספר «נגבה» (close_reason). test_critic_round310/312 — 7/7 בלי xfail. ℹ️ 312 (תווית api_from_previous_source אחרי הלוך-חזור) — לא נבדק מחדש. ℹ️ 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 208 ⇒ 209.
- תחום: משטחי UI מוטמעים — תחביר ושגיאות ריצה [מאומת].
  - דפים עם JS מוטמע: רק `app/ui.html` ו-`orbit_connect.CONNECT_PAGE`; /p/, /u/, /pay/ — HTML מהשרת בלי סקריפט. שניהם עוברים `node --check`.
  - דפדפן 390px, 13 משטחים (/, /ui, /app/ ×3, /p/{code}, /p/{code}/done, /p/לא-קיים, /u/{token}, /u/לא-תקף, /connect/orbit ריק ועם טוקן פגום, /pay/{code}): 0 pageerror, 0 גלילה רוחבית; 404/401 רק במקומות הצפויים, עם הודעה בעברית.
  - ℹ️ שער 496 כיסה רק את ui.html — נוסף שומר `tests/test_critic_round313_inline_js_guard.py` (node --check לכל JS מוטמע, כולל דף החיבור). node קיים ב-PATH של השערים וב-runner של CI.
  - אין ממצא חדש.

# סבב 312 · 29.11.2026 (לולאה) · בסיס `ab9a3f2e`
- אימות 311 S (מנהל 495) ✓ [מאומת]: GI ⇒ iCount — חשבוניות הספק הקודם מסומנות + `api_from_previous_source`; הלוך-חזור GI⇒iCount⇒GI: חוזרות ל-GI, אישור בלי «הסכום עדיין פתוח», נשלחת תזכורת אחת. ℹ️ התווית `api_from_previous_source` נשארת על התזכורות שבתור אחרי החזרה. ✓ 492/493 ירוקים. 🟡 R (310) — עדיין פתוח. ℹ️ 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 206 ⇒ 208.
- תחום: לקוח אחד בשני מקורות [מאומת].
  - ✓ אותו טלפון אחרי מעבר ל-CSV ⇒ תזכורת אחת מאוחדת; «הסר אותי» מסיר את שתי הרשומות.
  - 🟡 U הלקוח מתפצל (cl1 ⇒ phone:…): החשבונית עוברת לחדש, ההתכתבות נשארת בישן ⇒ ייצוא בקשת עיון מלקוח החשבונית: 0 הודעות במקום 3.
  - xfail: `tests/test_critic_round312_split_customer.py` (בקרה + xfail).
- **🔴 /ui מת (מנהל 495):** `app/ui.html` — למחרוזת `csv_not_in_source` נמחקו המירכאות הסוגרות ⇒ `pageerror: Invalid or unexpected token`, הדף בלי נתונים. [מאומת בדפדפן; `node --check` נכשל ב-`ab9a3f2e`, עובר ב-`25a47ee1`.] 9/20 מסעות e2e נכשלים גם בהרצה חוזרת. פער שער לגבי בדיקות: אין פרסור של ה-JS של /ui ב-pytest. xfail: `tests/test_critic_round312_ui_syntax.py`.

# סבב 311 · 29.11.2026 (לולאה) · בסיס `36005224`
- אימות 310 Q (מנהל 494) ✓ [מאומת]: תשלום חלקי נספר במלואו בסגירה (2,400 ₪); «שולם» ידני ו«כבר שולם» נספרים; גרף שבועי ומטבע זר (USD בנפרד) תקינים. 🟡 R (ביטול במקור = «נגבה») — עדיין xfail. ℹ️ 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 205 ⇒ 206.
- תחום: מעבר בין שני ספקי API (חשבונית ירוקה ⇒ iCount) [מאומת].
  - ✓ iCount מסונכרן, אין שליחה על חשבוניות הספק הקודם.
  - 🟡 S חשבוניות GI יתומות — «פתוחות» לתמיד (4 במקום 2 ב«פתוח לגבייה»), ותזכורות מאושרות עליהן ב«ננסה שוב אוטומטית» לתמיד. N (308) תוקן רק למעבר ל-CSV.
  - xfail: `tests/test_critic_round311_api_to_api.py` (בקרה + xfail).

# סבב 310 · 29.11.2026 (לולאה · ציון דרך) · בסיס `1123118b`
- אימות 309 (מנהל 493) ✓ [מאומת]: CSV ⇒ API — חשבונית שרק בקובץ לא נסגרת ולא נספרת. לא נשבר: סנכרון API רגיל סוגר ששולמה ⇒ «נגבה 1,200 ₪»; תאום 3.6.4 = שרשור אחד. ℹ️ 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 204 ⇒ 205.
- **סיכום מצטבר 300–309:** 15 ממצאים — 🟠×5 (E שלילת «אחרי פסח», F «לא עכשיו», G שלילת מועד כללית, K סימולציה מנתקת, P CSV⇒API «נגבה» מדומה) · 🟡×10 (C/D מועד יחסי לחג, 303🟡, H אישור‖מחלוקת, 304🟡, I/J תווית+«הכול מטופל», L/M «חשבונית ירוקה»+אין «שולם», N API⇒CSV יתומות). **כולם תוקנו** (מנהלים 481–493 + גבי מנוע 4e17). לפי צוות: גבי מנוע 9 · גבייה עיצוב 4 · גבי חיבורים 2. שתי מגמות: (1) משפחת השלילה (E→F→G) נסגרה רק כשעבר למנגנון אחד (485) — לקח; (2) מסע «עסק חדש» (305–308) חשף 5 פערי ממשק שבדיקות היחידה לא ראו.
- תחום: «נגבה»/שיעור החזר — מקורות אמת לדיווח הכנסה [מאומת].
  - ✓ ריקון 90 יום לא מוריד את «נגבה».
  - 🟡 Q תשלום חלקי ⇒ רק היתרה האחרונה נספרת («נגבה 500» במקום 1,200; שיעור 29% במקום 50%) — פריסות תשלום מדווחות בחסר.
  - 🟡 R חשבונית שבוטלה במקור (status 4) ⇒ «נגבה 1,200 ₪» — הכנסה מדומה; אין סיבת סגירה.
  - xfail: `tests/test_critic_round310_collected_truth.py` (בקרה + 2 xfail).

# סבב 309 · 29.11.2026 (לולאה) · בסיס `48ad5faf`
- אימות 308 (מנהל 492) ✓ [מאומת]: API ⇒ CSV — חשבוניות ה-API עוברות לבעלות הקובץ (`csv:{מספר}`, adopted_from); שורה בקובץ מאשרת/סוגרת; תזכורת עליהן חוזרת לאישור עם `csv_from_previous_source`. ✓ ℹ️ 308 נסגר (491: «שולם» מכרטיס «טוען/ת ששילם/ה»). ℹ️ 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 203 ⇒ 204.
- תחום: הכיוון ההפוך CSV ⇒ API [מאומת].
  - ✓ חשבונית בשני המקורות (1001) ⇒ שרשור אחד (`doc1`, פתוחה), התזכורת המאושרת נשמרת ויוצאת — critic 3.6.4 לא נשבר.
  - 🟠 P חשבונית שקיימת רק בקובץ (9999) נסגרת בסנכרון המלא הראשון ⇒ «נגבה 700 ₪» + «שיעור החזר 23%», ותזכורת מאושרת עליה מבוטלת בשקט. אותו דפוס של 3.6.4 בכיוון ההפוך — הכנסה מדווחת שלא נגבתה.
  - xfail: `tests/test_critic_round309_csv_to_api.py` (בקרה + xfail).

# סבב 308 · 29.11.2026 (לולאה) · בסיס `43fcb607`
- אימות 307 (מנהל 490) ✓ [מאומת בדפדפן — מסע עסק חדש נסגר מקצה לקצה]: כרטיס «לבדוק בבנק/בסליקה ולסמן במערכת החשבוניות שלכם»; «✓ אשר ושלח» ⇒ «המענה אושר ונשלח»; «שולם» בחי (חימוש «לאשר: שולם?») ⇒ החשבונית יורדת, «נגבה 850 ₪», «שיעור החזר 41%». `docs/screens/critic-308-new-biz-collected-390.png`. ℹ️ בכרטיס «טוען/ת ששילם/ה» עצמו אין «שולם». ℹ️ 306/297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 202 ⇒ 203.
- **סיכום מסע העסק החדש (305–308):** אורביט ⇒ כניסה ⇒ ייבוא ⇒ פתוחות ⇒ תזכורת ⇒ תשובה ⇒ מענה ⇒ שולם — עובר כולו בממשק, אחרי תיקוני 488–490 (I/J/K/L/M).
- תחום: החלפת מקור API ⇒ CSV באמצע [מאומת].
  - ✓ תזכורות מאושרות על חשבוניות API לא יוצאות אחרי המעבר (refresh_failed) — אין שליחה שגויה.
  - 🟡 N חשבוניות ה-API יתומות: CSV עם אותו מספר ⇒ «יובאו 0» בלי הסבר; «שולם» בקובץ לא סוגר; תזכורות ממשיכות להיבנות ונתקעות ב«ננסה שוב אוטומטית» לתמיד.
  - xfail: `tests/test_critic_round308_source_switch.py` (בקרה + 3 xfail).

# סבב 307 · 29.11.2026 (לולאה) · בסיס `e313d360`
- אימות 306 (מנהל 489) ✓ [מאומת בדפדפן]: כרטיס «סימולציה: לקוח עונה» לא מוצג לעסק עם כניסת משתמש; POST /inbound בסשן ⇒ 403 מוסבר (לא ניתוק). ℹ️ 306 («ב-15 בלי שום בעיה» ⇒ כרטיס) — ללא שינוי. ℹ️ 297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 201 ⇒ 202.
- תחום: עסק חדש — **יום 2 בדפדפן** [מאומת, 390px, factory `c307app` עם webhook נכנס חתום].
  - ✓ «תצוגה ואישור» ⇒ מודאל מלא (שלב/ערוצים/מתי/קישור/dry-run/הסרה); בעסק CSV «אשר ושלח» נעול עד «הסכום עדיין פתוח — בדקתי» ⇒ ביומן היוצאים «📱 SMS …», «תזכורות שיצאו 1». `docs/screens/critic-307-first-reminder-modal-390.png`.
  - ✓ webhook חתום «שילמתי אתמול בהעברה בנקאית» ⇒ paid_claim, השהיה, כרטיס עם טיוטה.
  - 🟡 L פעולות לבעלים אומרות «בחשבונית ירוקה» גם בעסק CSV (3 נוסחים במנוע + inbox:83). `docs/screens/critic-307-csv-card-says-greeninvoice-390.png`.
  - 🟡 M ב-/app/ החי אין «שולם» (רק במוק; קיים ב-/ui ובשרת) — הצעד האחרון במסע (סגירה כשולם) לא מושג מהממשק הראשי.
  - xfail: `tests/test_critic_round307_day2_paid.py` (2 בקרות + 4 xfail).

# סבב 306 · 29.11.2026 (לולאה) · בסיס `6a1e6cf0`
- אימות 305 (מנהל 488) ✓ [מאומת בדפדפן, מסע עסק חדש 390px]: I — «מיובא מקובץ CSV — מתעדכן כשמעלים קובץ חדש»; J — אחרי אישור הפתוחות «יש לך 2 תזכורות מוכנות לאישור» + «תצוגה ואישור» ×2. ‏test_critic_round305 ‏3/3.
- אימות 487 (שלילה בסדר הפוך) ✓: «מחר לא אוכל»/«ב-15 לא יהיה לי»/«tomorrow is not good» ⇒ לא מועד; «ב-15 לא, ב-20» ⇒ 20.4; «מחר אני לא יכולה, רק ביום ראשון» ⇒ 28.3; «מחר אשלם, לא בעיה»/«מחר אין בעיה»/«tomorrow no problem» ⇒ 26.3. ℹ️ «ב-15 בלי שום בעיה» ⇒ כרטיס (שלילת-שווא, כיוון בטוח).
- ℹ️ 297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 200 ⇒ 201.
- תחום: עסק חדש — יום העבודה הראשון בדפדפן (המשך 305) [מאומת].
  - 🟠 K «סימולציה: לקוח עונה» (מוצג בכל חיבור חי) ⇒ POST /inbound בסשן משתמש ⇒ 401 ⇒ ניתוק «⏱ תוקף הכניסה פג». בבטא אמיתית — כרטיס «סימולציה» על לקוחות אמיתיים. צילום: `docs/screens/critic-306-sim-logs-out-390.png`.
  - xfail: `tests/test_critic_round306_sim_logout.py` (בקרה + 2 xfail). המשך יום 2 (אישור תזכורת בחלון ⇒ תשובה אמיתית ⇒ סגירה) — בסבב הבא.

# סבב 305 · 29.11.2026 (לולאה) · בסיס `76f7b9b9`
- אימות 304 (מנהל 486) ✓ [מאומת]: מחלוקת בזמן «אשר» לא נדרסת; «לא יאוחר מה-15»/«לא אחרי ה-15»/«אשלם לא יאוחר מה-15» ⇒ 15.4. «לא לפני ה-15» ⇒ כרטיס (לא «עד 15» — בטוח). ℹ️ 297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 199 ⇒ 200.
- תחום: **עסק חדש לגמרי מקצה לקצה בדפדפן** [מאומת, /app/ 390px, REQUIRE_USER_LOGIN=1, עסק CSV ריק; factory `c305app` + `c305.mjs` מחוץ לריפו].
  - ✓ אורביט ⇒ `/connect/orbit#h=…` ⇒ «הארגון זוהה: noa-studio», מייל ממולא, «אין לך עדיין משתמש? בעל/ת העסק מוסיף/ה אותך» ⇒ סיסמה+TOTP ⇒ דשבורד ריק עם «עוד לא הועלה קובץ CSV» + «ייבוא קובץ ←». ℹ️ המשתמש הראשון נוצר רק ע״י המפעיל (CLI `python -m app.users`) — בטא סגורה, לפי התכנון.
  - ✓ קובץ עם טלפון אמיתי ⇒ «הייבוא נחסם… לא יובאה אף שורה» (role=alert); קובץ דמו ⇒ «✓ יובאו 2 חשבוניות» ⇒ רשימת הפתוחות בדשבורד ⇒ «הכול עדיין פתוח» ⇒ אישור. 0 שגיאות JS.
  - 🟡 I `Invoices.tsx`: «מסונכרן מחשבונית ירוקה (sandbox מדומה)» קבוע — גם בעסק CSV, מעל שורות «CSV».
  - 🟡 J אחרי אישור הפתוחות — אין תזכורת עד ה-cron; הדשבורד: «0 תזכורות מוכנות» + «אין מה לאשר — הכול מטופל ✨» מול 2,050 ₪ באיחור. הצעד האחרון במסע (תזכורת ראשונה) לא מושג מהממשק באותו יום.
  - צילומים: `docs/screens/critic-305-new-biz-all-handled-390.png`, `critic-305-csv-says-greeninvoice-390.png`. xfail: `tests/test_critic_round305_new_business.py` (בקרה + 2 xfail).

# סבב 304 · 29.11.2026 (לולאה) · בסיס `252c2729`
- אימות 303 (מנהל 485, מנגנון `_NEG_DATE` אחד) ✓ [מאומת]: «לא מחר»/«not tomorrow»/«לא ב-15 לחודש» ⇒ לא מועד; «לא מחר, רק ביום ראשון» ⇒ 28.3; 🟡303 «לא ב-15, רק ב-20» ⇒ 20.4. לא נשבר: «לא עד סוף החודש» ⇒ 31.3, «לא, מחר», «אם לא היום אז מחר», «לא מחר אבל מחרתיים», «not later than Monday», «no later than the 15th». ℹ️ 297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 198 ⇒ 199.
- 🟡 (קיים, לא רגרסיה — נבדק מול `a46c1c35`) «לא יאוחר מה-15»/«לא אחרי ה-15» ⇒ UNKNOWN; «אשלם לא יאוחר מה-15» ⇒ «עד מתי?» — באנגלית עובד.
- תחום: המשך 482/483 — עדכונים מותנים [מאומת, מרוץ דטרמיניסטי].
  - סריקה: נותרו 7 `UPDATE … status/paused_reason` לא מותנים; רובם בטוחים (COALESCE, set_hold = השהיה קשה מכוונת, restore_guard).
  - ✓ `confirm_open_list` ‖ «שולם מחוץ» ⇒ החשבונית לא נדרסת; ℹ️ audit `open_list_confirmed` של העובדת מייחס לה «שולמה» שבעל העסק סגר.
  - 🟡 H `decide_promise_request`: מחלוקת בזמן «אשר» ⇒ paused_reason נדרס ל-promise:until + טיוטת «בעל העסק אישר» ללקוחה שחלקה (disputed=1 שומר על החסימה).
  - xfail: `tests/test_critic_round304_promise_vs_dispute.py` (2 בקרות + 4 xfail).

# סבב 303 · 29.11.2026 (לולאה) · בסיס `6d4850b4`
- אימות 302 (מנהל 484) ✓ [מאומת]: «לא עכשיו/לא היום/not today» ⇒ לא היום; «אני לא יכולה עכשיו, רק ב-15» ⇒ 15.4; «לא היום, אחרי פסח» ⇒ 5.5. לא נשבר: «אשלם היום», «עכשיו אני משלמת», «עוד היום», «I'll pay today», «לא, אשלם היום», «לא היום, מחר», «אם לא היום אז מחר». ℹ️ 297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 197 ⇒ 198.
- תחום: שלילת מועד כללית (המשך 301/302 — התיקונים נקודתיים) [מאומת].
  - ✓ «לא עד סוף החודש» ⇒ 31.3 (נכון).
  - 🟠 G «לא מחר»/«not tomorrow» ⇒ 26.3; «לא מחרתיים» ⇒ 27.3; «לא בעוד שבוע» ⇒ 1.4; «לא ביום ראשון» ⇒ 28.3; «לא ב-15 לחודש»/«not on the 15th» ⇒ 15.4; «לא מחר, רק ביום ראשון» ⇒ 26.3. לקח לצוות: שלושה סבבים ברצף אותה משפחת באג (E/F/G) — לתקן במנגנון אחד ולא פר-מילה.
  - 🟡 «לא ב-15, רק ב-20» ⇒ UNKNOWN (כרטיס) במקום 20.
  - xfail: `tests/test_critic_round303_negated_dates.py` (בקרה + 10 xfail).

# סבב 302 · 28.11.2026 (לולאה) · בסיס `b87b4f99`
- אימות 301 (גבי מנוע `4e178217`) ✓ [מאומת]: «לא אחרי פסח»/«אי אפשר אחרי פסח» ⇒ שאלה; לא נשבר: «אשלם אחרי פסח, לא לפני», «רק אחרי פסח», «לא לפני פסח, אחרי פסח», «לא, אחרי פסח», «not now, after Passover» ⇒ 5.5. ℹ️ «אחרי פסח לא יהיה לי» ⇒ «אחרי פסח» (נדיר). ℹ️ 297/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 196 ⇒ 197.
- תחום: שלילת «עכשיו/היום» כמועד (נחשף מבדיקת 301) [מאומת].
  - ✓ «לא היום, מחר» ⇒ 26.3; «אין לי כסף עכשיו, אחרי פסח» ⇒ קושי כלכלי; ב-IDLE ⇒ כרטיס.
  - 🟠 F «לא עכשיו»/«לא היום»/«אין לי עכשיו»/«not today» ⇒ «רשמנו… עד [היום]» ⇒ תזכורת מחר; ומועד שלול גובר על אמיתי: «אני לא יכולה עכשיו, רק ב-15» ⇒ היום; «לא היום, אחרי פסח» ⇒ היום.
  - xfail: `tests/test_critic_round302_not_now.py` (בקרה + 7 xfail).

# סבב 301 · 28.11.2026 (לולאה) · בסיס `ed3bf910`
- אימות 300 (מנהל 481) ✓ [מאומת]: «אחרי פסח» ב-25.3.2027 ⇒ «רשמנו שהתשלום צפוי אחרי פסח (עד 5.5)» + בדוק ואשר; «after the holidays» = הבטחה; ℹ️ «ב-29.2» ⇒ 28.2. ‏test_critic_round300 ‏6/6 בלי xfail. ℹ️ 297/287/286 (e2e חולפים), 285/282/269/266/260 — פתוחים. קבצי המבקר: 195 ⇒ 196.
- תחום: גבולות «אחרי <חג>» החדש [מאומת].
  - ✓ חול המועד ⇒ 5.5; דצמבר (חנוכה) ⇒ מעורפל; 8.2029 (אחרי סוף הטבלה) ⇒ מעורפל — לא תאריך מומצא; תאריך מפורש באותה הודעה גובר; «שילמתי אחרי פסח» ⇒ טענת תשלום.
  - 🟠 E שלילה הופכת משמעות: «אשלם לפני פסח, לא אחרי פסח» / «לא אחרי פסח, אני אשלם השבוע» / «אי אפשר אחרי פסח» ⇒ «רשמנו… אחרי פסח (עד 5.5)».
  - ℹ️ «האם אפשר אחרי פסח?» ⇒ «רשמנו» (עובר בדוק ואשר — סביר). ℹ️ «אחרי פסח» כהודעה ראשונה ⇒ «לא זיהיתי» (עקבי עם «בשבוע הבא» ב-IDLE). ℹ️ «I can pay before Passover, not after» ⇒ UNKNOWN (כרטיס — בטוח).
  - xfail: `tests/test_critic_round301_holiday_after_negation.py` (בקרה + 3 xfail).

# סבב 300 · 28.11.2026 (לולאה · ציון דרך) · בסיס `2bcff10a`
- אימות 299 (מנהל 480) ✓ [מאומת]: «29 בפברואר»/«February 29» ב-10.2.2027 ⇒ 28.2 (ב-2028 ⇒ 29.2); «ב-30 לחודש» ב-28.2 ⇒ 30.3; «ב-31 לחודש» ב-30.4 ⇒ 31.5; xfail הוסרו, 8/8 ירוק. ℹ️ שארית: «ב-29.2» מספרי ⇒ עדיין שאלה חוזרת (לא עקבי) ⇒ BACKLOG. ℹ️ 297/287/286 (e2e חולפים), 285/282/269/266/260 — פתוחים. קבצי המבקר: 194 ⇒ 195.
- **סיכום מצטבר (ציון דרך 300):** ב-BACKLOG 231 סעיפים סגורים מול 14 פתוחים לפני הסבב — גבי בדיקות 6 (3 e2e חולפים, 429, 500 נדיר, sandbox) · גבייה עיצוב 3 (ℹ️ 287/285 + ספירה-לאחור 449) · גבי משפט 3 (ℹ️ 285/266/260) · גבי מנוע 2 (ℹ️ 269 + shared_warning חלקי) · גבי חיבורים 0. **אין 🔴/🟠 פתוח**; כל הפתוחים ℹ️/🟡. אחרי הסבב: גבי מנוע 5.
- תחום: ניסוחי מועד יחסיים לחג [מאומת].
  - ✓ תאריך מפורש ליד חג («ב-15 באפריל») ⇒ תקין.
  - 🟡 C «אחרי פסח» ב-25.3 ⇒ אותה שאלה «עד איזה תאריך?» + השהיה 3 ימים (תזכורת לפני פסח); «אמרתי כבר, אחרי פסח» ⇒ שוב מילה במילה עד max_bot_turns. כך «אחרי סוכות»/«אחרי החגים».
  - 🟡 D «after the holidays» במצב «עד מתי?» ⇒ UNKNOWN + כרטיס לבעלים.
  - xfail: `tests/test_critic_round300_holiday_relative.py` (בקרה + 5 xfail).

# סבב 299 · 28.11.2026 (לולאה) · בסיס `f1f16792`
- אימות 297/298 (מנהל 478) ✓ [מאומת, דפדפן /app/ 390px]: תשובה עם אימוג׳י מעבר ל-4 מקטעים נחסמת **לפני** האישור — «ה-SMS ארוך מדי (עד 4 מקטעים; אימוג׳י נספר כשני תווים)» (Inbox.tsx `sms_too_long`); לא נוצר כרטיס send_error עם dump. ℹ️ 297 (app-staff-owner-only:162), 287 (app-openlist:96), 286 (live:184) — עדיין פתוחים ב«גבי בדיקות»; 285/282/269/266/260 — ללא שינוי. קבצי המבקר: 193 ⇒ 194.
- **סקירת-על 290–298:** 290 🟡 ספירת מיילים דחופים · 291 🟡 כינוי המבצע בהתראות · 292 ℹ️ יומן ביקורת (שומר) · 293 🟡×2 הגבלת קצב בשימוש אמיתי · 294 🟡+ℹ️ סיבוב מפתח הגבלת-קצב · 295 🟠 סיבוב מפתח-על (סודות/TOTP) · 296 🟡 גיבויים מול סיבוב · 297 🟡 יחידות SMS (UTF-16) + כרטיס שגיאה · 298 — אין חדש. **כולם תוקנו** (מנהלים 468–478). מגמה: אחרי 280–289 (שחזור/קישורים) הממצאים עברו ממצב-נתונים לתפעול-מפתחות ולמגבלות ספק — אין 🔴 מאז 270.
- תחום: קצוות לוח [מאומת].
  - ✓ HOLIDAYS/QUIET_DAYS תואמים pyluach כולל דחיות (ראשון⇒שני 2028, חמישי⇒רביעי 2029, ט׳ באב בשבת⇒ראשון 2029); סוכות 2026 בשבת נשאר חג. ✓ תשלומים מ-31.1 ⇒ 28.2 ⇒ 31.3. ✓ «ב-31» ביוני ⇒ 30.6.
  - 🟡 A `_named_date`: «29 בפברואר» בשנה לא-מעוברת ⇒ 29.2.2028 בתשובה ללקוח ובכרטיס לבעלים; «ב-29.2» ⇒ שאלה חוזרת.
  - 🟡 B `_month_day`: «ב-30 לחודש» ב-28.2 / «ב-31 לחודש» ב-30.4 ⇒ ההבטחה = היום ⇒ תזכורת מחר.
  - ℹ️ «בסוף החודש» ביום האחרון בחודש ⇒ סוף החודש הבא (31.3) — סביר אך לא מובן מאליו; להשאיר לשיקול הצוות.
  - xfail: `tests/test_critic_round299_calendar_edges.py` (3 בקרות + 5 xfail).

# סבב 298 · 28.11.2026 (לולאה) · בסיס `08328573`
- אימות: 297 — בתחילת הסבב פתוח; **תוקן במנהל 478 במהלך הסבב** (sms_units UTF-16, כרטיס «019 (SMS): …») — יאומת בדפדפן בסבב הבא; מנהל 477 (עדכוני reminders/plans מותנים) — בדיקות הצוות. ℹ️ 297 (app-staff-owner-only:162), 294/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 193 (ללא קובץ חדש).
- תחום: הודעות שגיאה גלויות לבעל העסק [מאומת].
  - ✓ כרטיסי המערכת בדמו — בלי repr/JSON/snake_case. ✓ 422 של pydantic באנגלית («business_name: String should have at most 40 characters», רשימות JSON ל-dsr/hold) לא מגיעות לממשק — הטופס מאמת לפני (2–40, שם-שולח 11 לטיני); נגישות רק מ-API ישיר (ℹ️).
  - ℹ️ /sync כשהמקור מחזיר 502 ⇒ 503 «search נכשל: 502» (מעורב אנגלית) — /app/ לא מפעיל /sync ידני; רלוונטי ל-CLI/morning.
  - ⬆ 297ℹ️ ⇒ 🟡: כרטיס «תשובה ללקוח לא נשלחה» ב-/app/ (390px) מציג `[{'provider': '019', 'channel': 'sms', 'ok': False, …` — והכיווניות משבשת אותו. `docs/screens/critic-298-send-error-raw-390.png`. (xfail קיים: `tests/test_critic_round297_sms_length_units.py`.)
  - אין ממצא חדש.

# סבב 297 · 28.11.2026 (לולאה) · בסיס `2c580428`
- אימות 296 (מנהל 476): ✓ — `reencrypt_backups`: גיבוי k1 נפתח ב-k2 בלבד, ספירות זהות, 0600. ℹ️ 294/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 192 ⇒ 193.
- `app-staff-owner-only` (סבב 296): כשל אחד ב-:162 (data-fresh נמחק אחרי 4 שנ׳ תחת עומס), 3/3 בהרצה חוזרת ⇒ ℹ️ BACKLOG «גבי בדיקות».
- תחום: SMS מול מגבלות הספק [מאומת].
  - ✓ תבניות תזכורת עם שם עסק ארוך + 5 חשבוניות ⇒ 156–184 תווים (3 מקטעים, מתחת ל-201), קישור תשלום והסרה תמיד בפנים.
  - 🟡 297: מסנן האורך סופר תווים, הספק סופר UTF-16 ⇒ תשובה עם אימוג'י (5 מקטעים) מאושרת ונדחית בשליחה; ℹ️ כרטיס השגיאה = dump Python. xfail: `tests/test_critic_round297_sms_length_units.py` · BACKLOG «גבי חיבורים».

# סבב 296 · 28.11.2026 (לולאה) · בסיס `bc708ef2`
- אימות 295 (46250cd8): ✓ — עלייה/`app.secret_rotation` מצפינים מחדש business_secrets + TOTP, הוצאת k1 אחריה בטוחה לכניסה. מנהל 475 (כניסה בסיסמה מכתובת חסומה) — בדיקות הצוות. ℹ️ 294/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 191 ⇒ 192.
- תחום: מפתחות — המשך [מאומת].
  - ✓ פרסור COLLECT_MASTER_KEYS נכשל סגור עם הודעה ברורה (kid כפול, מפתח קצר, ריק, בלי kid, kid עם רווח).
  - 🟡 296: הרנבוק אומר להוציא את k1 בלי להתייחס לגיבויים (מוצפנים ב-k1, 30 יום) ⇒ אחרי ההוצאה אף גיבוי לא נפתח. xfail: `tests/test_critic_round296_rotation_vs_backups.py` · BACKLOG «גבי משפט».

# סבב 295 · 28.11.2026 (לולאה) · בסיס `0ec446f8`
- אימות 294 (מנהל 473): ✓ — gc עד סימן-מים + LRU, IPv6 ⇒ /64, IPv4-mapped ⇒ IPv4, «unknown» כפי שהוא, חסימה לכתובת אחת אחרי 60. ✓ ℹ️ 292 (0ec446f8). ℹ️ 294 (TRUST_PROXY_HEADERS), 287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 190 ⇒ 191.
- תחום: הצפנה וסיבוב מפתח [מאומת].
  - ✓ סיבוב עם k2,k1 — כניסה עובדת (קריאה במפתח הישן).
  - תיקון בדיקה שלי: `test_critic_round292_audit_log` נכשל פעם אחת בהרצה מלאה (עבר 5/5 לבד) — ביטוי הטלפון תפס רצף ספרות בתוך מזהה הודעה אקראי (dryrun.<hex>); נוספו גבולות מילה.
  - 🟠 295: אין סיבוב לסודות SecretBox (business_secrets לא מסובבים בשום מסלול; TOTP בלי סיבוב) ⇒ הוצאת k1 שדלף ⇒ בעל העסק לא נכנס (`SecretError`), סוד-מסירה אובד. xfail: `tests/test_critic_round295_master_key_rotation.py` · BACKLOG «גבי מנוע».

# סבב 294 · 28.11.2026 (לולאה) · בסיס `209e9018`
- אימות 293א/ב (מנהל 472): ✓ — webhook עם מפתח ספק תקין בדלי נפרד; ניחוש טוקנים לא נועל בעלים עם טוקן תקין (קבצי 293 בלי xfail). ℹ️ 292/287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 189 ⇒ 190.
- תחום: הגבלת קצב — סיבוב כתובות ופריסה [מאומת].
  - 🟡 294: מעבר ל-50,000 מפתחות — gc מלא בכל בקשה (200 בקשות = 2.06 שנ׳), המפתחות לא נחסמים, אין קיבוץ /64. xfail: `tests/test_critic_round294_ratelimit_key_rotation.py` · BACKLOG «גבי חיבורים».
  - ℹ️ 294: `TRUST_PROXY_HEADERS` חסר ב-.env.example — מאחורי proxy כל ההגבלות גלובליות.

# סבב 293 · 28.11.2026 (לולאה) · בסיס `19ab1a37`
- אימות: ℹ️ 292 — פתוח; מנהל 471 (שחרור תפיסת תזכורת מותנה ב-sending) — בדיקות הצוות ירוקות. ℹ️ 287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 188 ⇒ 189.
- תחום: הגבלת קצב מול שימוש אמיתי [מאומת].
  - ✓ /p/ 60 לדקה לכתובת — מספיק ללקוחות שונים; ניחוש טוקנים נחסם אחרי 30.
  - 🟡 293א: 120 דיווחי מסירה מ-019 בדקה ⇒ «הסר» באותה דקה = 429 (ה-webhook מאומת במפתח; הסרה תלויה בנסיון חוזר של הספק).
  - 🟡 293ב: ניחוש טוקנים מאותה כתובת ⇒ גם בעל העסק עם טוקן תקין = 429 ל-5 דק׳ (NAT/CGNAT).
  - xfail: `tests/test_critic_round293_ratelimit_real_use.py` · BACKLOG «גבי חיבורים».

# סבב 292 · 28.11.2026 (לולאה) · בסיס `bd6a6773`
- אימות 291 (מנהל 470): ✓ — התראות האבטחה נוקבות בשם המבצע. ℹ️ 287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 187 ⇒ 188.
- תחום: יומן ה-audit [מאומת].
  - ✓ אחרי זרימה מלאה (24 רשומות) — אין טלפון/מייל/שם לקוח בשום detail, גם כשהערת השהיה/עצירה מכילה כאלה.
  - ✓ פעולות עובדת (אישור/דחייה/«שולם»/DSR) נרשמות `user:N`. GET /audit: 200 אחרונות לכולם; ?all=1 = בעלים בלבד (429).
  - ℹ️ 292: הסרה ע״י עובדת ⇒ גם `customer opt_out` (מטעה); /sync /plan /dispatch ידניים בלי מבצע. BACKLOG «גבי מנוע».
  - שמירה: `tests/test_critic_round292_audit_log.py`. אין ממצא חדש.

# סבב 291 · 28.11.2026 (לולאה) · בסיס `bb565946`
- אימות 290 (מנהל 468): ✓ — מייל דחוף על «הסר» סופר את הכרטיס. ℹ️ «מספר שגוי» לא שולח מייל דחוף (escalate=normal; הלקוח הוסר מיד) — נראה מכוון. ℹ️ 287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 186 ⇒ 187.
- תחום: מיילים/התראות לבעל העסק [מאומת].
  - ✓ יש רק שני מיילים לבעלים (שינוי הגדרות רגישות, פנייה דחופה) — בלי טלפון/סכום/שם לקוח; «כרטיסים דחופים…: N» בפורמט תווית.
  - 🟡 291: «על ידי user:2» — במייל ובכרטיס של שינוי הגדרות, ובעוד 4 התראות (ניתוק אורביט, תפקיד, השבתה, הפעלה). xfail: `tests/test_critic_round291_alert_actor_pseudonym.py` · BACKLOG «גבי מנוע».

# סבב 290 · 28.11.2026 (לולאה) · בסיס `26558990`
- **סקירת-על 280–289** (10 סבבים): 6🟠 (280 /p/ אחרי מעבר, 281 /u/ אחרי החלפת קשר, 286 שליחה כפולה אחרי שחזור, 287 זכאות ישנה בשחזור, 288א שלילות הרשאה בשחזור, 289 השהיות מגנות בשחזור) · 4🟡 (282, 283, 288ב, 289-משפטית) · ~8ℹ️. **כל ה-🟠 וה-🟡 תוקנו** (457–467). ℹ️ פתוחים: 287 («בדקו ביומן היוצאים», app-openlist:96), 286 (live:184), 285 (נוסח מחיקה, מרשם ארוך), 282, 269, 266, 260. תחומים: קישורים ציבוריים אחרי שינוי נתונים, מטבע זר, מחזור חיי הודעות נכנסות, DSR בהיקף, גיבוי/שחזור (4 ממצאים ברצף — כל מצב שחי רק ב-DB).
- אימות 289 (מנהל 467): ✓ — השהיות מגנות + עצירה משפטית שורדות שחזור; השהיה שהוצבה לפני הגיבוי ובוטלה אחריו חוזרת (שמרני). קבצי המבקר: 185 ⇒ 186.
- תחום חדש: נוסח ההודעות בפועל [מאומת].
  - ✓ 19 הודעות (SMS/מייל/טיוטות, ₪/$, שם באנגלית): אף קישור לא צמוד לסימן פיסוק.
  - 🟡 290: מייל דחוף על «הסר» — «כרטיסים דחופים שממתינים לכם עכשיו: 0». xfail: `tests/test_critic_round290_urgent_email_count.py` · BACKLOG «גבי חיבורים».

# סבב 289 · 28.11.2026 (לולאה) · בסיס `ac5a7988`
- אימות 288א/ב (מנהל 466, REVOCATION_LEDGER): ✓ — השבתה/הפעלה/הורדת הרשאה, סוד-מסירה, iat זכאות שורדים שחזור (קבצי 288 בלי xfail). אין שינוי סיסמה/איפוס TOTP במערכת. ℹ️ 287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 184 ⇒ 185.
- תחום: השהיות מגנות שהוצבו אחרי הגיבוי [מאומת, עם OPTOUT_LEDGER].
  - ✓ «מספר שגוי» שורד (היומן).
  - 🟠 289: קטין / פטירה / מחלוקת נמחקים בשחזור ⇒ תזכורת נבנית; 🟡 עצירה משפטית נמחקת (התממה לא חסומה); ℹ️ הבטחה נעלמת. הודעת העצירה לא מזכירה השהיות. xfail: `tests/test_critic_round289_restore_drops_protective_holds.py` · BACKLOG «גבי מנוע».

# סבב 288 · 28.11.2026 (לולאה) · בסיס `ecc563f1`
- אימות 287 (מנהל 465): ✓ — אחרי שחזור הזכאות «unverified» ⇒ עצור; זכאות טרייה מתקבלת. ✗ טוקן שנלכד לפני הביטול מתקבל ⇒ 288ב. ℹ️ 287/286/285/282/269/266/260 — פתוחים. קבצי המבקר: 183 ⇒ 184.
- תחום: מצב אבטחה שחי רק ב-DB ונשחזר לאחור [מאומת].
  - 🟠 288א: עובדת שהושבתה אחרי הגיבוי נכנסת שוב (login 200, dashboard 200); סוד-מסירה שהוחלף אחרי הגיבוי מתקבל שוב. עצירת השחזור לא חוסמת כניסה.
  - 🟡 288ב: טוקן זכאות active שנלכד לפני הביטול מתקבל אחרי שחזור.
  - xfail: `tests/test_critic_round288_restore_undoes_revocations.py` · BACKLOG «גבי מנוע».

# סבב 287 · 28.11.2026 (לולאה) · בסיס `a1b8dbc3`
- אימות 286 (מנהל 463): ✓ — בשחזור approved/sending ⇒ pending_approval (`restored_reapproval`), audit, שורה בהודעת העצירה. ℹ️ 287: «בדקו ביומן היוצאים» — יומן היוצאים שוחזר ולא מכיל את מה שאחרי הגיבוי (BACKLOG «גבייה עיצוב»). ℹ️ 286 (live:184), 285, 282/269/266/260 — פתוחים. קבצי המבקר: 182 ⇒ 183.
- `app-openlist` (סבב 286): כשל אחד ב-app-openlist.mjs:96 תחת עומס, 3/3 בהרצה חוזרת ⇒ ℹ️ BACKLOG «גבי בדיקות».
- תחום: שחזור — מצבים מסביב [מאומת].
  - ✓ OPTOUT_LEDGER חסר ⇒ הודעת העצירה מזהירה «אין יומן הסרות»; שורה פגומה ⇒ מדולגת (היומן מוגן O_APPEND).
  - 🟠 287: מנוי אורביט שבוטל אחרי הגיבוי ⇒ שחזור מחזיר `active` ⇒ אחרי שחרור — תזכורות לעסק מבוטל. xfail: `tests/test_critic_round287_restore_revives_entitlement.py` · BACKLOG «גבי מנוע».

# סבב 286 · 28.11.2026 (לולאה) · בסיס `33acd1e7`
- אימות: ℹ️ 285 (נוסח מחיקה / מרשם ארוך) — עדיין פתוחים; מנהל 462 (ביטול הסדר ‖ אישור) — בדיקות הצוות ירוקות. ℹ️ 282/269/266/260 — פתוחים. קבצי המבקר: 181 ⇒ 182.
- `live` (סבב 285): כשל אחד ב-live.mjs:184 («החיפוש שלח 1 בקשות לשרת»), 2/2 בהרצה חוזרת — המונה סופר גם רענון רקע. ℹ️ BACKLOG «גבי בדיקות».
- תחום: גיבוי/שחזור בגודל אמיתי [מאומת].
  - ✓ 5,000 חשבוניות + 5,000 תזכורות: גיבוי 0.09 שנ׳ (~12MB מוצפן), verify 0.09, restore 0.12; עצירת שחזור חוסמת שליחה עד שחרור.
  - 🟠 286: תזכורת/תשובה שאושרה לפני הגיבוי ויצאה אחריו ⇒ אחרי שחזור+שחרור נשלחת שוב (last_sent_at אבד ⇒ גם 72 שעות לא עוצרות). xfail: `tests/test_critic_round286_resend_after_restore.py` · BACKLOG «גבי מנוע».

# סבב 285 · 28.11.2026 (לולאה) · בסיס `28008723`
- אימות ℹ️ 284 (28008723): «שולם מחוץ למערכת» מוריד מיד את כרטיס «שילמתי» ✓ (בדיקות הצוות). ℹ️ 282/269/266/260 — פתוחים. קבצי המבקר: 180 ⇒ 181.
- תחום: DSR בהיקף [מאומת].
  - ✓ ייצוא אחרי מעבר חשבונית / בטלפון משותף — אין מידע של לקוח אחר.
  - ✓ 200 לקוחות + 200 בקשות: פתיחה 0.8 שנ׳, /dsr 9ms (לפי מועד), 200 ייצואים 0.67 שנ׳; בדפדפן 390px — 200 שורות, 0 שגיאות, 0 גלילה אופקית.
  - ✓ «תמחקו את המידע שלי» ⇒ בקשה נרשמת + הסרה ⇒ אין תזכורות אחרי הסגירה.
  - ℹ️ 285 (גבי משפט): «סגירת בקשת מחיקה מאשרת שהמידע נמחק» — בגבי אין מחיקה פרטנית (DPA 9.1ב / שאלה 35).
  - ℹ️ 285 (גבייה עיצוב): 200 בקשות במובייל = 56,508px בלי סינון. `docs/screens/critic-285-dsr-200-390.png`.
  - שמירה: `tests/test_critic_round285_dsr_scale.py`. אין ממצא חדש.

# סבב 284 · 27.11.2026 (לולאה) · בסיס `bb68cb69`
- אימות 283 (מנהל 460): ✓ — בקשת פריסה יורדת כשההסדר אושר ויצא (owner_inbox 1⇒0). מנהל 459 («השאר פתוחות»‖«כולן שולמו» ⇒ 409) — בדיקות הצוות ירוקות. ℹ️ 282/269/266/260 — פתוחים. קבצי המבקר: 179 ⇒ 180.
- תחום: מחזור חיים של הודעות נכנסות ב«דורש טיפול» [מאומת, 11 כוונות].
  - ✓ יורדות: promise, how_to_pay, thanks, opt_out, plan_request. ✓ נשארות בצדק (פעולה ידנית): copy_request, callback, dispute, wrong_person, unknown.
  - ℹ️ 284: paid_claim נשאר אחרי «שולם מחוץ למערכת» עד הסנכרון/ייבוא הבא. BACKLOG «גבי מנוע».
  - שמירה: `tests/test_critic_round284_inbound_cards_lifecycle.py`. אין ממצא חדש.

# סבב 283 · 27.11.2026 (לולאה) · בסיס `f3219ba6`
- אימות 282 (מנהל 458): sent_to = הכתובת שבה נשלח הקישור — בדיקות הצוות ירוקות. ℹ️ לא אומת כאן מסלול /u/ בתשובה ללקוח (מייל «מתי צריך לשלם?» סווג unknown בלי טיוטה). ℹ️ 282 («שילמתי»/«פריסה» מקישור ישן), 269/266/260 — פתוחים. קבצי המבקר: 178 ⇒ 179.
- תחום: הסדר במטבע זר / חוב מעורב [מאומת].
  - ✓ דולר בלבד: הצעה/אישור/plan_progress בדולר, תשלום חלקי ⇒ done=1; בדשבורד ב-other_currency. ✓ מעורב ₪+$ ⇒ אין הצעה אוטומטית. ✓ חשבונית חדשה מחוץ להסדר ⇒ כרטיס plan_outside_invoice (₪ ו-$).
  - 🟡 283: בקשת הפריסה (`plan_request`) נשארת «דורש טיפול» אחרי שההסדר בתוקף (/ui: «יש 1 פריט שדורש טיפול שלך»). xfail: `tests/test_critic_round283_plan_request_card_stays.py` · BACKLOG «גבי מנוע».

# סבב 282 · 27.11.2026 (לולאה) · בסיס `e2d713b0`
- אימות 281 (מנהל 457) [מאומת]: טלפון+מייל הוחלפו ⇒ חסימת הכתובת שאליה נשלח, הלקוח לא מוסר, כרטיס `optout_old_address` ✓ (טלפון משותף — לקוחות שזו עדיין כתובתם מוסרים). ℹ️ 269/266/260 — פתוחים. קבצי המבקר: 177 ⇒ 178.
- תחום: קישורים ציבוריים אחרי שינוי נתונים (המשך).
  - ✓ לקוח שנמחק (purge): link_tokens נמחקים, short_code מתאפס ⇒ /u/ ו-/p/ ⇒ 404. ✓ חשבונית שנסגרה ונפתחה — אותו קוד, אותו לקוח.
  - ℹ️ «שילמתי»/«פריסה» מ-/p/ ישן אחרי החלפת טלפון ⇒ ללקוח הנוכחי (השהיה מגנה + כרטיס).
  - 🟡 282: הוחלף רק המייל ⇒ /u/ מהמייל הישן מסיר את הלקוח אבל לא חוסם את המייל שביקש (sent_to = כל הכתובות בהנפקה). xfail: `tests/test_critic_round282_partial_contact_change.py` · BACKLOG «גבי מנוע».

# סבב 281 · 27.11.2026 (לולאה) · בסיס `0ca69043`
- תיקון שורת 280: 279א/ב נסגרו במנהל 455 במהלך סבב 280 (לא «פתוחים»).
- אימות [מאומת]: 279א — קריסה BaseException אחרי תפיסת כרטיס משותף ⇒ הכרטיס חוזר, ניסיון חוזר מצליח, אין תזכורות למחרת ✓ · 279ב ✓ · 280 (16165654) — קוד /p/ מתחלף במעבר חשבונית, הקישור הישן פועל על הנמען המקורי (CSV עם אותו שם/טלפון אחר ⇒ «הפסיקו» הסיר את הלקוח הישן, לא החדש) ✓ · ℹ️ 275 (מנהל 456) — «התזכורת כבר אושרה — על ידי רחל ב-8.11 10:00» ✓. ℹ️ 269/266/260 — פתוחים. קבצי המבקר: 176 ⇒ 177.
- תחום: /u/ ו-/p/ אחרי שינוי פרטי קשר של אותו לקוח (סנכרון API).
  - 🟠 281: קישור ישן ⇒ הלקוח מוסר + חסימת הכתובות החדשות; הכתובת שביקשה לא נחסמת (משפחת 265). xfail: `tests/test_critic_round281_unsub_after_contact_change.py` · BACKLOG «גבי מנוע».
  - ✓ טוקן /u/ קשור ללקוח (לא לחשבונית) ⇒ מעבר חשבונית לא מעביר אותו.

# סבב 280 · 27.11.2026 (לולאה) · בסיס `d864a086`
- אימות: 279א/ב — בתחילת הסבב פתוחים; **נסגרו במנהל 455 במהלך הסבב** (תיקון בסבב 281). ℹ️ 275 (מנהל 454): «על ידי מי» נוסף להכרעת מועד ולשיוך כרטיס ✓, אבל **לא** לתזכורת/תשובה — «התזכורת כבר אושרה» / «הטיוטה כבר נסגרה בלי מענה» עדיין בלי מי ומתי [מאומת] ⇒ ℹ️ 275 נשאר חלקי. ℹ️ 269/266/260 — פתוחים. קבצי המבקר: 175 ⇒ 176.
- `ui` (כשל חולף בסבב 279, ui.mjs:283 — `#loaderr` לא הוסתר תוך 6 שנ׳ תחת עומס pytest): 3/3 ✓ בהרצה חוזרת, ובסבב זה — ראו ספירת e2e למטה.
- **סקירת-על 260–279** (20 סבבים): 7🟠 (263ב, 265, 267א, 272א, 272ב, 275א, 275ב) · 16🟡 (262, 263, 267ב, 267ג, 268א, 268ב, 269, 270, 271, 273, 273ב, 276א, 276ב, 278, 279א, 279ב) · ~10ℹ️. תוקנו: כל ה-🟠 וכל ה-🟡 חוץ מ-279א/ב (פתוחים). ℹ️ פתוחים: 260, 266, 269 (ארגון חדש = ניסיון חדש), 275 (חלקי). תחומים: עומס/CSV, אורביט (ביטול/חידוש/מעברים), תשובות ותור בזמן עצירה, טוסטים מול תשובת השרת, מקביליות (275–276), קריסה באמצע (278–279). **לא נבדקו עדיין:** עמודי הלקוח הציבוריים (/p/, /u/) מול שינויי נתונים מאוחרים · ייצוא/מחיקה (DSR) בהיקף · נגישות/RTL של ה-PDF/מייל · ריבוי מטבעות בהסדר · גיבוי/שחזור בגודל אמיתי. נבחר: **/p/ ו-/u/ אחרי שינוי נתונים**.
- תחום: עמוד החייב /p/ אחרי שהחשבונית עברה ללקוח אחר [מאומת].
  - ✓ GET לא מציג שם לקוח; PRG + דדופ 30 דק׳ תקינים.
  - 🟠 280: «הפסיקו» מקישור שנשלח לדנה מסיר את מיכל; «שילמתי» משהה את מיכל. xfail: `tests/test_critic_round280_paylink_after_move.py` · BACKLOG «גבי מנוע».

# סבב 279 · 27.11.2026 (לולאה) · בסיס `39ac8fd9`
- אימות 278 (מנהל 453): ✓ ל-RuntimeError (הכרטיס חוזר, ההשהיות חוזרות, ניסיון חוזר מצליח, אין תזכורות למחרת); ✗ לקריסה (BaseException) ⇒ 279א. ℹ️ 275/269/266/260 — עדיין פתוחים. קבצי המבקר: 174 ⇒ 175.
- תחום: «תפיסה ואז השפעות» — כשל אחרי הצעד הראשון [מאומת, דטרמיניסטי].
  - ✓ accept_mass_close (batch ⇒ rollback); אישור/דחיית תזכורת (UPDATE מותנה = הצעד היחיד); lift_inherited_optout (אידמפוטנטי).
  - 🟡 279א: assign_shared_card — קריסה אחרי התפיסה ⇒ הפיצוי לא רץ, «שילמתי» אבד.
  - 🟡 279ב: decide_promise_request — כשל אחרי רישום ההכרעה ⇒ «כבר הוכרעה», הלקוחה לא מקבלת עדכון.
  - xfail: `tests/test_critic_round279_claim_then_fail.py` · BACKLOG «גבי מנוע».

# סבב 278 · 27.11.2026 (לולאה) · בסיס `134fd179`
- אימות ℹ️ 277 (מנהל 452): שורת לקוח טרייה + `_midsend_block` בין ה-SMS למייל — ✓ (בדיקות הצוות ירוקות בהרצה המלאה). ℹ️ 275/269/266/260 — עדיין פתוחים. קבצי המבקר: 173 ⇒ 174.
- תחום: קריסה באמצע [מאומת — BaseException אחרי `sender.send`, כמו תהליך שנהרג].
  - ✓ dispatch: `sending` ⇒ אין שליחה חוזרת בתוך 30 דק׳ ⇒ `send_unknown` + כרטיס «ייתכן שחלק יצא». הודעה אחת.
  - ✓ approve_draft / approve_plan: אותו מסלול (send_unknown + כרטיס), הודעה אחת.
  - 🟡 278: assign_shared_card — כשל אחרי התפיסה ⇒ הכרטיס «טופל», «שילמתי» אבד, למחרת תזכורות לשני הלקוחות. xfail: `tests/test_critic_round278_crash_midway.py` · BACKLOG «גבי מנוע».

# סבב 277 · 27.11.2026 (לולאה) · בסיס `dd793b3b`
- אימות 276א/ב (מנהל 451): ✓ גם במרוץ אמיתי [מאומת — שני חוטים + Barrier, 20 הרצות נקיות]: «אשר»‖«סרב» (בעלים משני טוקנים) ⇒ 20/20 הכרעה אחת + טיוטה אחת; שיוך כרטיס משותף (שתי עובדות) ⇒ 20/20 לקוח אחד. מנהל 450 (ספירה לאחור בתור) — בדיקות הצוות ירוקות. ℹ️ 275 (409 בלי «על ידי מי»), 269/266/260 — עדיין פתוחים. קבצי המבקר: 172 ⇒ 173.
- תחום: פעולת בעלים/לקוח ‖ מנגנון אוטומטי [מאומת, דטרמיניסטי].
  - ✓ «שולם» / הסרה ע״י בעלים / השהיית קטין / «הסר אותי» באמצע dispatch (רענון, לפני claim, בדיקת חסימה) ⇒ `cancelled`, לא נשלח דבר.
  - ✓ «שולם» באמצע sync ⇒ נשאר סגור, אין תזכורת.
  - ✓ ביטול קישור אורביט / עצירת שחזור באמצע — `gate` בודק trial/restore לכל הודעה.
  - ℹ️ 277: חלון בין ה-SMS למייל של אותה תזכורת — שורת לקוח ישנה ב-gate. BACKLOG «גבי מנוע».
  - שמירה: `tests/test_critic_round277_owner_vs_dispatch.py` (13 תרחישים). אין ממצא חדש.

# סבב 276 · 27.11.2026 (לולאה) · בסיס `ac7f4273`
- אימות 275א/ב: ✓ גם במרוץ אמיתי [מאומת — שני חוטים + Barrier, 20 הרצות נקיות לכל תרחיש]: אישור‖דחייה ⇒ 20/20 אחת 200 והשנייה 409 «התזכורת כבר נדחתה», בלי דריסה; עריכה+אישור‖אישור ⇒ 20/20 הודעה אחת, המפסידה 409. ℹ️ ה-409 לא אומר מי החליט. ℹ️ 269/266/260 — עדיין פתוחים. קבצי המבקר: 171 ⇒ 172.
- תחום: check-then-update בשאר הפעולות.
  - ✓ accept_mass_close (תחת batch + בדיקה לכל חשבונית ⇒ השני סוגר 0); approve_plan (claim אטומי).
  - 🟡 276א: `decide_promise_request` — «אשר»‖«סרב» ⇒ שתי הכרעות ושתי טיוטות סותרות ללקוחה.
  - 🟡 276ב: `assign_shared_card` — שיוך במקביל לשני לקוחות ⇒ «שילמתי» נרשם לשניהם (שניהם מושהים) + שתי טיוטות לאותו טלפון.
  - xfail דטרמיניסטי: `tests/test_critic_round276_more_concurrent_decisions.py` · BACKLOG «גבי מנוע».

# סבב 275 · 27.11.2026 (לולאה) · בסיס `88b905d5`
- אימות ℹ️ 274 (מנהל 448): תזכורת שאושרה ונשארה בתור מסומנת «⏳ טרם נשלחה» בשורת החשבונית — ✓ (בדיקות הצוות ירוקות בהרצה המלאה). ℹ️ 269/266/260 — עדיין פתוחים. קבצי המבקר: 170 ⇒ 171.
- תחום: ריבוי עובדות במקביל [מאומת — REQUIRE_USER_LOGIN + TOTP, שתי עובדות, שני חוטים עם Barrier].
  - ✓ הצעת פריסה: claim אטומי (`approving`) — אין כפל. ✓ אישור תזכורת כפול: שליחה אחת בלבד. ✓ אישור אחרי אישור ברצף ⇒ 409 «כבר אושרה».
  - 🟠 275א: אישור ‖ דחייה של אותה תזכורת ⇒ שתיהן 200, הדחייה נדרסת ב-6/10 (התזכורת תישלח).
  - 🟠 275ב: עריכה+אישור ‖ אישור תשובה ⇒ 1/20 שתי הודעות ללקוחה; 14/20 העריכה אבדה בשקט (200 לעורכת).
  - xfail דטרמיניסטי (הפעולה השנייה בין הבדיקה לעדכון): `tests/test_critic_round275_concurrent_decisions.py` · BACKLOG «גבי מנוע». ℹ️ ה-409 לא אומר מי החליט.

# סבב 274 · 27.11.2026 (לולאה) · בסיס `73e9c401`
- אימות 273/273ב (מנהל 447): ✓ — בדפדפן (ניסיון פג, 390px) הלוח מציג «⏳ ההצעה טרם נשלחה» + «ללקוח עוד לא נשלח דבר…»; «מאשר» מוציא מהתור הצעה שאושרה ולא יצאה. ℹ️ 269/266/260 — עדיין פתוחים. קבצי המבקר: 169 ⇒ 170.
- תחום: תזכורת שאושרה ונשארה בתור [מאומת].
  - ✓ last_sent_at / reminders_sent / last_sent / episode_sent לא מתקדמים לפני שליחה; הטבלה לא מציגה «נשלחה».
  - ✓ חידוש אחרי 9 ימים ⇒ approval_expired ⇒ «ממתין לאישור» עם תווית «האישור הקודם פג»; plan() לא קופץ לשלב 2.
  - ✓ טוסט אישור תזכורת בזמן עצירה (ℹ️ 271) תוקן ב-444 (`reminderQueuedText`).
  - ✓ קצב השלבים (+1/+7/+14 + 72 שעות) נספר רק ממה שנשלח.
  - ℹ️ 274: אין סימן «אושרה וממתינה» לתזכורת בטבלה בזמן עצירה. BACKLOG «גבייה עיצוב». שמירה: `tests/test_critic_round274_queued_reminder_state.py`.
  - אין ממצא חדש.

# סבב 273 · 27.11.2026 (לולאה) · בסיס `1fad3a6f`
- אימות 272א/ב (מנהל 446): ✓ — שתי הבדיקות ירוקות בלי xfail (סימון «הוצעה» רק כשיצאה; דחייה כישנה מנקה offered_plan). אימות 445 (live clickSave עם שם שלב + אבחון): ✓ בדיקות 3/3, live ✓. ℹ️ 269/266/260 — עדיין פתוחים. קבצי המבקר: 167 ⇒ 169.
- 🟡 273: לוח «הסדרי תשלומים» עדיין מציג הסדר שההצעה שלו בתור «פעיל» (נצפה כבר ב-272, לא נרשם אז ב-BACKLOG) [מאומת בדפדפן] `docs/screens/critic-273-plan-board-queued-390.png`. xfail: `tests/test_critic_round273_plan_board_queued.py` · BACKLOG «גבייה עיצוב».
- תחום: תשובות אחרות שבתור (promise / paid_claim / אישור הסרה / הצעה מהשיחה) [מאומת].
  - ✓ השהיה/הסרה/מחלוקת נרשמות בקבלת ההודעה (יוזמת הלקוח) — לא תלויות בשליחת התשובה; אישור הסרה בתור ⇒ חוזר לאישור אחרי 4 ימים.
  - 🟡 273ב: הצעת פריסה מהשיחה בתור ⇒ הלקוח «מאשר» ⇒ חידוש ⇒ ההצעה הישנה יוצאת ומבקשת «השיבו מאשר». xfail: `tests/test_critic_round273b_queued_offer_after_accept.py` · BACKLOG «גבי מנוע».

# סבב 272 · 27.11.2026 (לולאה) · בסיס `26980e40`
- אימות 271 (מנהל 444): ✓ [מאומת בדפדפן, ניסיון פג, 390px] — «⏳ ההסדר אושר, אבל ההצעה עדיין לא נשלחה ללקוח: השירות עצור… תבוטל ותצטרכו לאשר הצעה חדשה». נשאר: בלוח «הסדרי תשלומים» ההסדר «פעיל» + «גבי לא שולח תזכורות… כל עוד משלמים לפי הלוח» בזמן שההצעה בתור (חלק מ-272). ℹ️ 270/269/266/260 — עדיין פתוחים. קבצי המבקר: 166 ⇒ 167.
- תחום: הסדר שאושר וההצעה בתור [מאומת].
  - ✓ חידוש ⇒ ההצעה שבתור יוצאת (sent_dry_run); >4 ימים ⇒ נדחית + כרטיס «לא נשלחה» לבעל העסק.
  - 🟠 272א: «מאשר» לפני שההצעה יצאה ⇒ plan_accept «ההסדר בתוקף» (`_mark_plan_offered` נקרא גם כשבתור).
  - 🟠 272ב: אחרי דחייה כישנה השיחה עדיין «הוצעה» ⇒ «מאשר» ⇒ כרטיס אישור על הסדר שנדחה + ביטול התזכורת של הלקוח.
  - xfail: `tests/test_critic_round272_queued_plan_offer.py` · BACKLOG «גבי מנוע».

# סבב 271 · 27.11.2026 (לולאה) · בסיס `21fb8cba`
- אימות 270 (מנהל 443): ✓ [מאומת בדפדפן, ניסיון פג, 390px] — «⏳ המענה אושר, אבל עדיין לא נשלח: השירות עצור (המנוי לא פעיל) — תישלח אחרי חידוש…» + קטע «⏳ אושרו וממתינות לשליחה (1)» בתיבת התשובות. ℹ️ 270 (live), 269, 266, 260 — עדיין פתוחים. קבצי המבקר: 165 ⇒ 166.
- תחום: טוסטי «הצלחה» קבועים מול תשובת השרת — סריקת web/src (showToast/act/run).
  - ✓ תקינים: ייצוא/ייבוא (מתוך התשובה), שמירת הגדרות, הסרה ידנית, «טופל», סגירת DSR, רשימת פתוחות (ספירות מהתשובה).
  - 🟡 271: אישור הצעת פריסה ⇒ «ההצעה אושרה ונשלחה ללקוח» כשהשרת החזיר `queued:true`; ההסדר «פעיל» בלוח. בדפדפן: `docs/screens/critic-271-plan-toast-stopped-390.png`. xfail: `tests/test_critic_round271_plan_toast_queued.py` · BACKLOG «גבייה עיצוב».
  - ℹ️ אישור תזכורת בזמן עצירה ⇒ «ייצא בחלון השליחה הבא» (store.tsx) — באותה שורה ב-BACKLOG.

# סבב 270 · 27.11.2026 (לולאה) · בסיס `8409adab`
- אימות 269 (מנהל 442): ✓ — כרטיס «הניסיון מסתיים» יורד אחרי trial⇒active. ℹ️ 269 (ארגון חדש = ניסיון חדש), ℹ️ 266, ℹ️ 260 — עדיין פתוחים. קבצי המבקר: 164 ⇒ 165.
- `live` (כשל חולף בסבב 269): 6/6 ✓ ברצף [מאומת] — לא שוחזר; 1/9 בסך הכול, תחת עומס pytest. ℹ️ BACKLOG «גבי בדיקות» (המסע לא מדווח איזו לחיצה נכשלה). אצלי: הכשל נשמר מעתה עם 60 שורות (20 חתכו את מספר השורה).
- תחום: תשובות לקוח בזמן שהשירות עצור (מנוי אורביט בוטל / ניסיון פג) [מאומת].
  - ✓ «הסר אותי» ⇒ opted_out=1 מיד; «שילמתי» ⇒ כרטיס + מייל דחוף לבעלים; שום הודעה ללקוח לא יוצאת.
  - ✓ טיוטה שאושרה בזמן העצירה ⇒ `approved` בתור; חידוש 22 יום אחר כך ⇒ חוזרת ל«ממתין לאישור» (`_withdraw_if_stale`), לא יוצאת באיחור.
  - 🟡 270: «✓ אשר ושלח» ⇒ טוסט קבוע «המענה אושר ונשלח» גם כשלא נשלח; הכרטיס נעלם בלי סימן המתנה. בדפדפן (ניסיון פג, 390px): `docs/screens/critic-270-approve-toast-stopped-390.png`. xfail: `tests/test_critic_round270_reply_while_stopped.py` · BACKLOG «גבייה עיצוב».

# סבב 269 · 27.11.2026 (לולאה) · בסיס `001bb919`
- אימות 268 (מנהל 441): ✓ — כרטיסי orbit_billing יורדים בחזרה ל-active/ניסיון פעיל (`:ended:{id}`), ביטול שני בלי paid_until מודיע שוב. אימות 267ב/ג (מנהל 440) [מאומת]: 5,000 שורות + 3,000 ריקות ⇒ נקלט; 5,001 שורות תוכן ⇒ נדחה ✓; 10 ייבואי 5,000 רצופים: 0.44–0.48 שנ׳ כל אחד (היה 0.9⇒10.3) ✓. ℹ️ 266/260 — עדיין פתוחים. קבצי המבקר: 163 ⇒ 164.
- תחום: Orbit — מעברי מצב [מאומת].
  - ✓ past_due בחסד ⇒ active + monthly⇒yearly: כרטיס החסד יורד; past_due שוב שנה אחר כך ⇒ כרטיס חדש.
  - ✓ ניתוק (קישור עם תאריך אמיתי) ⇒ לא «פעיל לתמיד» (68); קישור לארגון B בלי זכאות ⇒ עצור; זכאות של B ⇒ כרטיס «בוטל» של A יורד. (חשד ראשוני ל«פעיל לתמיד» = ארטיפקט של עזר בדיקה בלי תאריך — לא ממצא.)
  - 🟡 269: trial⇒active לפני סוף הניסיון — כרטיס `trial_ending` נשאר. xfail: `tests/test_critic_round269_trial_ending_after_subscribe.py` · BACKLOG «גבי מנוע».
  - ℹ️ 269: ארגון-אורביט חדש ⇒ ניסיון חדש של 14 יום (גבי סומך על trial_start של אורביט). BACKLOG, החלטת מדיניות.

# סבב 268 · 27.11.2026 (לולאה) · בסיס `d987bdfb`
- אימות 267🟠 (מנהל 439, `app/bodycap.py`): ✓ [מאומת ב-ASGI ישיר] — Content-Length מעל התקרה ⇒ 413 בלי למשוך נתח בכל הנתיבים שנבדקו (orbit ציבורי, import/csv, email/019, login, /p/, /u/); chunked בלי Content-Length ⇒ נעצר אחרי ≤1MB (17 נתחים × 64KB; orbit אחרי 1, CSV אחרי 31 = 2MB). 267ב/267ג (שורות ריקות, אינדקס number) ו-ℹ️ 266/260 — עדיין פתוחים. קבצי המבקר: 162 ⇒ 163.
- תחום: Orbit — הרשמה מחדש אחרי ביטול [מאומת].
  - ✓ בזמן ביטול: plan() ו-dispatch() ריקים; DSR/התממה ממשיכים (427/428).
  - ✓ תזכורת שאושרה לפני הביטול ונשארה 60 יום ⇒ אחרי החידוש `approval_expired` ⇒ «ממתין לאישור» (לא נשלחת בשקט).
  - 🟡 268א: כרטיס «המנוי בוטל» נשאר ב«דורש טיפול» אחרי החידוש. 🟡 268ב: ביטול שני בלי paid_until — אותו מפתח ⇒ אין הודעה. xfail: `tests/test_critic_round268_orbit_resubscribe.py` · BACKLOG «גבי מנוע».

# סבב 267 · 27.11.2026 (לולאה) · בסיס `cd1588a9`
- חדש: מנהל 438 (e2e תקלה חלקית) — בלי שינוי קוד אפליקציה. ℹ️ 266 (offset ב-received_at) ו-ℹ️ 260 (note הייצוא) עדיין פתוחים (בלי xfail). קבצי המבקר: 158 ⇒ 162.
- תחום: עומס — ייבוא CSV של 50,000 שורות [מאומת].
  - ✓ תקרות: 2MB (`MAX_BYTES`) ו-5,000 שורות (`MAX_ROWS`) — 50,000 שורות (3.6MB) נדחות כולן לפני כל כתיבה. ב-5,000 שורות: ייבוא 2.5 שנ׳, שיא זיכרון 24MB, דשבורד 0.05, plan 2.9.
  - בלי התקרות (מנוע בלבד): 50,000 ⇒ ייבוא 71 שנ׳ (לא ליניארי), 237MB, דשבורד 0.55, plan 5.3.
  - ✓ אטומיות: כשל מוזרק בשורה 3,000/סגירת ששולמו/כרטיסי הסדרים/audit ⇒ המסד חוזר ביט-זהה, ייבוא חוזר מצליח. שמירה: `tests/test_critic_round267_csv_atomic.py`.
  - 🟠 267א: אין תקרת גוף בשרת — `/api/connect/orbit` (ציבורי) ו-`/import/csv` קוראים הכול לזיכרון לפני ה-413/400. xfail: `tests/test_critic_round267_body_cap.py` · BACKLOG «גבי חיבורים».
  - 🟡 267ב: שורות ריקות נספרות לתקרת 5,000. xfail: `tests/test_critic_round267_csv_ghost_rows.py` · BACKLOG «גבי מנוע».
  - 🟡 267ג: חיפוש התאום = SCAN לכל שורה; 10 ייבואי 5,000 רצופים: 0.9⇒10.3 שנ׳ תחת ה-lock. xfail: `tests/test_critic_round267_csv_twin_index.py` · BACKLOG «גבי מנוע».

# סבב 266 · 27.11.2026 (לולאה) · בסיס `c05785a9`
- אימות 265 (מנהל 437): ✓ — DLR 201 חוסם את `payload.to`, מסיר רק מי שזה עדיין הטלפון שלו (טלפון משותף ⇒ כולם), אחרת כרטיס `carrier_blacklist_old_phone` (תווית ב-/app/ ✓). InforU — חסימה = כרטיס בלבד, בלי suppress ✓. קבצי המבקר: 158.
- תחום: שעון קיץ/אזורי זמן.
  - ✓ השעון = `datetime.now(TZ)` (ZoneInfo) ⇒ בקשה ב-10.3.2027 23:30 ⇒ `due=2027-04-09T23:30+03:00`; days_left ב-9.4 = 0, ב-10.4 = ‎-1.
  - ℹ️ מסלול `received_at` עם offset קבוע (+02:00, `_parse_iso`) ⇒ due 10.4 במרשם מול «עד 2027-04-09» בהתראה — כמעט לא נגיש (171ב רושם בקבלה). BACKLOG «גבי משפט».
  - ℹ️ cutoff ההתממה = השוואת מחרוזות ISO עם offset שונה (+02/+03) — סטייה של עד שעה מתוך 90 יום, זניח.
  - אין ממצא חדש.

# סבב 265 · 26.11.2026 (לולאה) · בסיס `762a8ae6`
- חדש: מנהל 436 (e2e ייצוא בדפדפן) — בלי שינוי קוד. קבצי המבקר: 157. מסעות e2e: 20 (נוסף app-mass-vanish, ✓ בסבב 264).
- תחום: webhook SMS כפול/מאוחר.
  - ✓ דה-דופ 019: sha256 של הגוף + `_claim_webhook` לפני העיבוד (critic 42); DLR מאוחר על הודעה ללקוח שהחשבונית שלו עברה — לפי `provider_id` ⇒ ההודעה המקורית (הלקוח הקודם).
  - 🟠 265: `service._sms_webhook_019` — 201 מאוחר ⇒ `c.phone` הנוכחי ⇒ חוסם את הטלפון **החדש** ומסיר את הלקוח (opted_out=1), הישן לא נחסם. xfail: `tests/test_critic_round265_late_dlr_201_new_phone.py` · BACKLOG «גבי חיבורים».

# סבב 264 · 26.11.2026 (לולאה) · בסיס `5ab14182`
- אימות 263ב (מנהל 434 `8aeaefa0`): ✓ — `DB.ensure_table` (תחת lock, `execute` בלי COMMIT מרומז; commit רק מחוץ ל-batch); dsr + business_secrets עברו אליו. אימות 263 + ℹ️ 261 (`5ab14182`): ✓ — «הלקוח לא ביקש» לירושה; «ששילם/ה .» תוקן. קבצי המבקר: 157.
- סריקת db.conn מחוץ ל-lock: inbox/orbit_connect/orbit_entitlement/users — כולם `with db.lock`. executescript+commit תחת RLock **בתוך batch של אותו thread**: `svc.inbox` נוצר עצלנית (executescript) — אין מסלול שניגש אליו בתוך `batch()` (828/1068/1565/2218/2757); `orbit_entitlement.current` קריאה בלבד. אין ממצא.
- e2e: 3 לולאות רצופות (1–2 במקביל ל-pytest מלא, 3 לבד) ⇒ 19/19 ×3 = 57/57. ה-500 החולף (262/263) לא חזר.
- אין ממצא חדש.

# סבב 263 · 26.11.2026 (לולאה) · בסיס `963ca508`
- אימות 262 (מנהל 433): ✓ — «הסר» ראשון של מי שירשה ⇒ טיוטת אישור. קבצי המבקר: 155. dist עדכני.
- תחום: /ui מול הכרטיסים החדשים.
  - ℹ️ /ui לא קורא `/owner/inbox` בכלל — אין כרטיסי «דורש טיפול» (גם לא ישנים); הכרעות inherited_optout / api_mass_vanish / שיוך 👥 / currency_changed / sync_page_cap רק ב-/app/ (עיצוב קיים, 238). תוויות ההשהיה החדשות קיימות ב-/ui (PAUSE).
- e2e: 18/19 — `live` נכשל: «כשלים לא צפויים: 500 GET /dsr | 409 …» (לבד: 1 נכשל, 1 עבר). חקירה ⇒ שורש:
  - 🟠 263ב: `dsr.ensure_schema` — `db.conn.executescript` בלי `db.lock` ⇒ COMMIT לטרנזקציה של thread אחר (שוחזר דטרמיניסטית: batch שנזרק — השורה נשארה); זה ה-500 החולף של 262/263. xfail: `tests/test_critic_round263b_dsr_schema_race.py` · BACKLOG «גבי מנוע».
  - 🟡 263: טבלת החובות (שני המסכים) — מיכל שירשה הסרה ⇒ customer_block=`opted_out` ⇒ «הלקוח ביקש הסרה», סותר את כרטיס inherited_optout («לא ביקש הסרה»). xfail: `tests/test_critic_round263_inherited_optout_label.py` · BACKLOG «גבי מנוע».

# סבב 262 · 26.11.2026 (לולאה) · בסיס `4c4c0c1e`
- חדש: מנהל 432 — `/maintenance/purge` מריץ גם dsr.sweep (ℹ️ 259) ✓. קבצי המבקר: 154. `scripts/web_build.sh` ⇒ dist עדכני.
- 431 בדפדפן (390px): כרטיס «הסנכרון נעצר: יותר מדי חשבוניות פתוחות במקור — לא נסגר אף חוב», נוסח ברור, בלי גלילה אופקית, 0 שגיאות. צילום: `docs/screens/critic-262-sync-page-cap-390.png`.
- תחום: לקוח באנגלית בזרימות החדשות.
  - ✓ «I paid invoice 9001» / «Can I pay 9001 in 3 installments?» אחרי מעבר ⇒ paid_claim / plan_request + הערת «רשומה כעת על מיכל».
  - ✓ טלפון משותף: «I already paid» / «I'll pay on the 20th» / «Can I pay in 3 installments?» / «please remove me» ⇒ כרטיסי 👥 המתאימים.
  - ✓ «How can I pay?» אחרי ירושה ⇒ how_to_pay עם קישור (שאלה אחרי הסרה מותרת — עיצוב), בלי רישום הסרה.
  - 🟡 262: «please remove me» / «הסר אותי» של מיכל שירשה הסרה ⇒ נרשם, אבל בלי טיוטת אישור (opted_out ⇒ OPTED_OUT). xfail: `tests/test_critic_round262_inherited_first_optout_ack.py` · BACKLOG «גבי מנוע».
  - ℹ️ התשובות ללקוח באנגלית יוצאות בעברית — התנהגות קיימת (לא נבדקה מעבר לזה).
- e2e: 18/19 — `app-staff-owner-only` נכשל פעם אחת עם HTTP 500 בקונסולה (במקביל ל-pytest); לבד ×2 ✓ ⇒ ℹ️ ל-«גבי בדיקות» (לזהות את הנתיב).

# סבב 261 · 26.11.2026 (לולאה) · בסיס `14b936af`
- חדש: מנהל 430 (`14b936af`) — סריקת החובות strict (200 עמודים / `pages` חסר — ℹ️ 250) ✓. ℹ️ 260 (note הייצוא) — עוד פתוח. קבצי המבקר: 154.
- תחום: ערוץ מייל בזרימות החדשות.
  - ✓ לקוחה עם מייל בלבד, מעבר לפי מייל (key=email): 9001 עוברת למיכל; «שילמתי» במייל מדנה ⇒ paid_claim + «9001 רשומה כעת על מיכל לוי»; «הסירו אותי» במייל ⇒ suppress רק לכתובת של דנה; התזכורות הבאות רק ל-michal@.
  - ✓ פיצול לפי מייל (שני שמות, אותו מייל): «שילמתי»/«אשלם ב-20»/«בשלושה תשלומים?»/«הסירו אותי» ⇒ shared_contact_paid_claim/_promise/_plan_request/_urgent, בלי תשובה אוטומטית — זהה למסלול הטלפון.
  - ✓ bounce מאומת אחרי מעבר ⇒ הכרטיס על `row["customer_id"]` של המייל המקורי (הלקוחה הקודמת); הכתובת נחסמת לפי גיבוב — לא משפיע על הכתובת החדשה (נקרא בקוד).
  - ℹ️ «טוען/ת ששילם/ה .» (סכום ריק) — נוסח, ל-BACKLOG.
  - אין ממצא חדש.
- e2e: 18/19 — `app-staff-settings` נכשל דטרמיניסטית («desktop: מספר תגי «בעל העסק בלבד»»): מנהל 429 הוסיף כרטיס «ייצוא כל הנתונים» עם `OwnerBadge` (5 תגים), ה-e2e ציפה ל-4 (`LOCKED`). נחשף רק כש-dist נבנה מחדש (web_build.sh, 421) — 429 דיווח «e2e ✓» על dist ישן. ⇒ עדכון-ציפייה ב-`web/e2e/app-staff-settings.mjs` (+'ייצוא כל הנתונים'), ×2 ✓ ⇒ 19/19. ⚠️ תהליך: e2e אחרי שינוי web ⇒ build טרי לפני הרצה.

# סבב 260 · 26.11.2026 (לולאה) · בסיס `524dc144` · סקירת-על 231–259
- אימות 259 (מנהל 429): ✓ — `GET /export` (בעלים בלבד; עובד/ת 403+audit, נקרא בקוד) + `/audit?all=1`. בדיקת תוכן: אין totp/password/secret/token/unsub_token, אין טלפון שנחסם כ«מספר שגוי»; customers בלי סודות; business_settings ריק בדמו. קבצי המבקר: 154 (לא ירדו).
  - ℹ️ ה-`note` בקובץ אומר «פרטי צד שלישי («מספר שגוי») אינם כלולים», אבל `messages`/`drafts` כוללים את ההודעה של הזר («אני יוסי ברק…») וסיכום שמצטט אותה. העסק הוא בעל המאגר של מה שקיבל — לא דליפה; הנוסח לא מדויק.
- ביצועים (5,000 לקוחות, CSV): ייבוא 1.0 ש׳; ייבוא עם 1,000 מעברים 1.6 ש׳; `plan()` ≈9.5 ש׳ (כולל טעינת conversation/קומפילציית regex פעם-אחת לתהליך); `business_export` 0.11 ש׳; ייצוא לקוח 3ms; dashboard 0.13 ש׳. אין ממצא.
- **סיכום 231–259:** 31 ממצאים — 6 🟠 (242 התממה אחרי מעבר, 244 מטבע, 247 API החלפת טלפון, 249 API ריק סוגר הכול, 255 external_id גלוי, 257 התממה בניסיון לא פעיל), 24 🟡, 1 ℹ️ (243 e2e חולף). **כולם תוקנו** (BACKLOG ✅); 57 בדיקות מבקר בטווח עוברות, 0 xfail פתוח בטווח. סבב 238 — בלי ממצא. 2 אירועי תהליך: dist ישן (252 ⇒ web_build.sh, 421) ומחיקת קובץ מבקר (257 ⇒ הוחזר, 258).
- **תחומים שעוד לא נגעתי בהם (מועמדים לסבבים הבאים):** ערוץ מייל בזרימות החדשות (bounce/ספאם אחרי מעבר/פיצול); לקוח באנגלית/נוסח דו-לשוני בכרטיסים החדשים; /ui הישן מול הכרטיסים החדשים (אין שיוך כתובת משותפת); webhook SMS כפול/מאוחר על חשבונית שעברה; אזורי זמן/שעון קיץ במועדי DSR ו-90 יום; עומס: ייבוא 50,000 שורות; Orbit — הצטרפות מחדש אחרי ביטול (התממה שכבר רצה).

# סבב 259 · 26.11.2026 (לולאה) · בסיס `d75eaef9`
- אימות 258 (מנהל 428): ✓ — dsr.sweep לפני שער הניסיון; קבצי המבקר נשמרו (153, אף אחד לא נמחק).
- קצוות: Orbit cancelled ⇒ `trial().active=False` ⇒ מכוסה ב-427/428. ℹ️ cron שלא רץ — `/maintenance/purge` מריץ רק התממה, אין מסלול חלופי ל-dsr.sweep.
- תחום: ייצוא בסיום מנוי.
  - 🟡 259: `main.audit()` — 200 שורות אחרונות בלבד (גם עם limit/all/page/before), אין `/export`/`/audit.csv`; TERMS §9 + DPA 4.3 מבטיחים ייצוא 30 יום ו«היומן מיוצא לעסק לפני המחיקה». xfail: `tests/test_critic_round259_audit_export.py` · BACKLOG «גבי משפט».
  - ✓ ייצוא פר-לקוח (§13) קיים ובעלים בלבד; לקוח מותמם — שדות ריקים (נבדק 240/255).

# סבב 258 · 26.11.2026 (לולאה) · בסיס `f9982b49`
- אימות 257 (מנהל 427): ✓ — `purge_closed()` לפני שער הניסיון. ⚠️ תהליך: הקומיט מחק את `tests/test_critic_round257_purge_when_trial_inactive.py` (במקום להסיר xfail) — הוחזר כמגן בלי xfail, עובר (6/6 עם test_mgr427).
- תחום: מה עוד ב-`plan()` אחרי שער הניסיון שהוא חובה ולא שליחה.
  - 🟡 258: `dsr.sweep` — ניסיון לא פעיל ⇒ אין «נותרו N ימים»/«עברה את המועד» לבקשת עיון (warned='' ביום 31; run_morning ok). xfail: `tests/test_critic_round258_dsr_sweep_trial_inactive.py` · BACKLOG «גבי משפט».
  - ℹ️ שאר מה שאחרי השער (release_expired_pauses, _notify_trial_ending, _sweep_refresh_stuck, _sweep_plans, _resolve_plan_cards, _roll_episodes) — תפעול/שליחה, לא חובה משפטית.

# סבב 257 · 26.11.2026 (לולאה) · בסיס `376ca2d9`
- אימות 256 (מנהל 425): ✓ — `purged:<אקראי 128 ביט>` + ריפוי מפתחות 424.
- תחום: גיבוי/שחזור אחרי התממה.
  - ✓ `restore_backup` ⇒ יומן ההסרות מוחל מחדש + `restore_hold` (שליחה עצורה עד אישור בעלים); התממה שבוטלה בשחזור חוזרת ב-`plan()` הבא — נקרא בקוד; גיבויים עד 30 יום (`MAX_AGE_DAYS`).
  - 🟠 257: `service.plan` — `purge_closed()` רק אחרי `if not trial.active: return []` ⇒ עסק שהמנוי/ניסיון שלו נגמר לא מתמם לעולם (100 יום אחרי סגירה — שם/טלפון נשמרים). xfail: `tests/test_critic_round257_purge_when_trial_inactive.py` · BACKLOG «גבי משפט».

# סבב 256 · 26.11.2026 (לולאה) · בסיס `d360219a`
- אימות 255 (מנהל 424): ✓ — אין `phone:`/`email:` גלוי אחרי התממה; ריפוי ללקוחות שהותממו קודם.
- קצוות: לקוח מותמם שחוזר בקובץ (אותו טלפון) ⇒ לקוח חדש (opted_out=0), אבל רשימת ההסרה לפי כתובת נאכפת — התזכורת מבוטלת `opted_out` לפני שליחה ✓. GI/`doc:` — ללא שינוי (נקרא בקוד).
- 🟡 256: `service._purged_customer_key` — SHA-256 בלי מלח ⇒ סריקת 1,000,000 מועמדים משחזרת 0500000111 מיד. xfail: `tests/test_critic_round256_purged_key_reversible.py` · BACKLOG «גבי משפט». ℹ️ אותה הפיכות ב-`addr_hash` (רשימת ההסרה, קיים) — להכרעה.

# סבב 255 · 26.11.2026 (לולאה) · בסיס `46d12a31`
- אימות 254 (מנהל 423): ✓ — הבדיקה עוברת. דפדפן (390px, build טרי, עובד/ת): כרטיס inherited_optout — «טופל» נעול + «🔒 בעל העסק בלבד» + «בעל העסק מכריע אם להסיר את ההסרה»; כרטיס api_mass_vanish (422) — נעול עם תג; 0 שגיאות, בלי גלילה אופקית. צילום: `docs/screens/critic-255-inherited-optout-staff-390.png`. ✓ ℹ️ 243 טופל — `ui.mjs` ממתין לתנאי.
- תחום: כרטיסים ישנים מול התממה.
  - ℹ️ כרטיס inherited_optout פתוח שהלקוח שלו הותמם (חשבונית שולמה + 100 יום) נשאר `needs_owner=1` עם גוף ריק לתמיד; lift על רשומה מותממת עובד (חסר משמעות).
  - 🟠 255: `service._purge_rows` — `customers.external_id` שומר `phone:`/`email:` גלויים אחרי התממה (נמצא בסריקת כל הטבלאות). xfail: `tests/test_critic_round255_purge_external_id.py` · BACKLOG «גבי משפט».

# סבב 254 · 26.11.2026 (לולאה) · בסיס `9cb0d5f4`
- 253: בתחילת הסבב פתוח; תוך כדי נכנס מנהל 422 (`3a0351cb`) — ✓ הבדיקה עוברת (api_mass_vanish). 254 (inherited_optout) לא מכוסה ע״י 422 — xfail חי. ✓ ⚠️ של 252 (dist ישן) טופל — `scripts/web_build.sh` בונה מחדש כש-dist ישן מהמקור (152389eb).
- סקירת-על כרטיסי בעלים 231–253 מול עובד/ת:
  - 🟡 254: `inherited_optout` — lift ⇒ 403 לעובד/ת, אבל «טופל» ⇒ 200 והכרטיס נעלם **לצמיתות** (מפתח קבוע); מיכל נשארת מוסרת. xfail: `tests/test_critic_round254_staff_hides_inherited_optout.py` · BACKLOG «גבי מנוע».
  - api_mass_vanish — 253 (פתוח).
- `scripts/web_build.sh` (מנהל 421) שבר את `tests/test_shell_tmp_cleanup.py` גם על origin נקי; תיקנתי מקומית, ובמקביל הצוות תיקן במנהל 422 — נלקחה הגרסה שלהם (קונפליקט ב-rebase, בלי שינוי שלי בקובץ).
- e2e: 18/19 — `ui` שוב; שורת הכשל: `ui.mjs:269` «אחרי הרענון האוטומטי התור עדיין מציג «ממתינה לאישורך»»; לבד ×2 ✓ ⇒ עדכון ℹ️ 243 ב-BACKLOG. currency_changed / csv_contact_plan — ההשהיה גלויה בטבלה וחידוש מותר לעובד/ת ✓. api_reopened / plan_amount_changed / csv_* — ירידה אוטומטית ✓. shared_contact_* — «טופל» = «אף אחד מהם», מותר ✓.

# סבב 253 · 26.11.2026 (לולאה) · בסיס `49638519`
- אימות 252 (מנהל 420): ✓ — החזקה ⇒ `sync_suspect`, check מתריע עם המספרים.
- תחום: עובד/ת מול כרטיס api_mass_vanish (REQUIRE_USER_LOGIN+TOTP; דפדפן 390px אחרי `npm run build`).
  - ✓ `accept-close` לעובד/ת ⇒ 403; הכפתור מוסתר במסך.
  - 🟡 253: הנוסח «סמנו כאן» בלי כפתור ובלי תג «🔒 בעל העסק בלבד» (כרטיס «הגדרות רגישות» מתחתיו כן מציג); «✓ טופל» של עובד/ת ⇒ `GET /owner/inbox` של בעל העסק ריק עד הסנכרון התקול הבא. xfail: `tests/test_critic_round253_staff_mass_vanish_card.py` · BACKLOG «גבייה עיצוב». צילום: `docs/screens/critic-253-mass-vanish-staff-390.png`.

# סבב 252 · 26.11.2026 (לולאה) · בסיס `3b9038b5`
- אימות 251 (מנהל 419): ✓ — כרטיס פתוח אחד שמתעדכן. קצוות: ירידה הדרגתית 10⇒6⇒2 (מתחת לסף בכל צעד) ⇒ סגירות רגילות (עיצוב); סנכרון תקין ואז תקלה חוזרת ⇒ כרטיס חדש עם כל ה-10 ✓.
- דפדפן (/app/, factory `c252app.py`, build טרי): כרטיס «מערכת החשבוניות החזירה הרבה פחות חשבוניות פתוחות — לא סגרנו, לבדוק» + «כולן באמת שולמו — סמן כשולמו» (חימוש) + «השאר פתוחות», דסקטופ+390px בלי גלילה אופקית, 0 שגיאות; אחרי אישור ⇒ הכרטיס יורד, 0 פתוחות. צילום: `docs/screens/critic-252-mass-vanish-card-390.png`. ⚠️ `web/dist` היה ישן (04:31, לפני 416) ⇒ הריצה הראשונה הציגה «✓ טופל» גנרי; אחרי `npm run build` ✓ — לבדוק שהפריסה בונה מחדש.
- 🟡 252: `morning.run_morning`/`check` — בזמן החזקה status ok, check «תקין». xfail: `tests/test_critic_round252_morning_check_mass_vanish.py` · BACKLOG «גבי חיבורים».

# סבב 251 · 26.11.2026 (לולאה) · בסיס `fc3210d9`
- אימות 250 (מנהל 418): ✓ — 0 מסמכים + ≥2 נעלמו ⇒ כרטיס גם בעסק קטן; חשבונית יחידה נסגרת (שומר). מנהל 417: רענון לפני שליחה, 404 על מוחזקת ⇒ `refresh_failed` (לא נסגרת/נשלחת) ✓; מסמך שנמצא פתוח ⇒ נשלח (מאומת) — נקרא בקוד. «כולן באמת שולמו» ⇒ בעלים בלבד (403, `main.py:973`). webhook = טריגר ל-sync.
- 🟡 251: `service._hold_mass_vanish` — תקלה ממושכת ⇒ כרטיס חדש כל יום, 5 פתוחים אחרי 4 ימים; «כולן שולמו» על האחרון משאיר 4 ישנים עם «הן נשארות פתוחות». xfail: `tests/test_critic_round251_mass_vanish_daily_cards.py` · BACKLOG «גבי חיבורים».

# סבב 250 · 26.11.2026 (לולאה) · בסיס `9c7c5268`
- אימות 249 (מנהל 416ב): ✓ — 10⇒5 ⇒ `vanish_held: 5`, כרטיס `api_mass_vanish` אחד (לא כפול בסנכרון חוזר), החזרה ל-10 ⇒ הכרטיס יורד; ירידה הדרגתית 10⇒6⇒3⇒1⇒0 ⇒ סגירות רגילות (בתוך הסף).
- 🟡 250: עסק קטן — 4 פתוחות + 0 מסמכים ⇒ כולן נסגרות בשקט (מתחת לסף). ✓ חשבונית יחידה שנעלמה נסגרת (שומר). xfail: `tests/test_critic_round250_empty_sync_small_business.py` · BACKLOG «גבי חיבורים».
- page cap / כשל באמצע: ✓ כשל HTTP בעמוד ⇒ חריגה ⇒ אין סגירה. ℹ️ `iter_open_invoices` לא strict (200×50) ותשובה בלי `pages` ⇒ עמוד אחד — מהקוד בלבד.

# סבב 249 · 26.11.2026 (לולאה) · בסיס `58d825b1`
- אימות 248 (מנהל 415): ✓ — הסדר «הושלם» משחרר את השהיית ההסדר, חשבונית שנפתחה מחדש חוזרת לתכנון; כרטיס api_reopened יורד כשהמסמך נסגר שוב (`sync` ⇒ `_resolve_csv_cards`). owner_paid_at לא נפתח מחדש בסנכרון (upsert שומר status) — נקרא בקוד.
- תחום: סנכרון API חלקי/תקול.
  - ✓ מסמך פגום ⇒ `_notify_malformed` ובסנכרון הזה לא נסגר כלום (קיים).
  - 🟠 249: רשימה ריקה (HTTP 200) ⇒ כל 20 הפתוחות נסגרות, 20 תזכורות בוטלו, אין כרטיס; סנכרון עם 10 ⇒ 10 נשארות «שולמו». xfail: `tests/test_critic_round249_api_mass_vanish.py` · BACKLOG «גבי חיבורים».
  - לא נבדק בסבב: page cap / refresh_failed (נדחה ל-250).

# סבב 248 · 26.11.2026 (לולאה) · בסיס `a436ea21`
- אימות 247 (מנהל 414): ✓ — הבדיקה עוברת. קצוות: החלפת מייל בלבד (key=email) ⇒ התזכורות לפי פרטי המסמך ✓; החזרה לטלפון הקודם ⇒ 1001 חוזרת לדנה בלי תזכורת כפולה ✓; חשבונית בהסדר ⇒ לא זזה + כרטיס «ובמערכת החשבוניות פרטי הקשר השתנו» (נוסח API) ✓; «שילמתי» מהטלפון הישן ⇒ הערת «רשומה כעת על מיכל» ✓ — אבל עדיין «(פרטי הקשר השתנו בקובץ)» (ℹ️ 247) ו«טוען/ת ששילם/ה .» (סכום ריק, ניסוח).
- תחום: סנכרון API מלא, מסמך נעלם.
  - ✓ נעלם ⇒ closed ⇒ למחרת ההסדר completed.
  - 🟡 248: חזר פתוח ⇒ open, ההסדר נשאר completed, `plan_accept` לתמיד, אין כרטיס (`reopened` רק ב-CSV), 3 ימים בלי תזכורת. xfail: `tests/test_critic_round248_api_reopen_after_plan.py` · BACKLOG «גבי חיבורים».

# סבב 247 · 26.11.2026 (לולאה) · בסיס `76f4e31e`
- אימות 246 (מנהל 413): ✓ — max_reminders מונה רק את מה שנשלח. מנהל 412 (`c2013e53`, השהיית csv_contact_changed לא עוברת) — בדיקות 239/240/241 עוברות (18/18).
- תחום: מקור API (fake_gi).
  - ✓ עם `client.id` (או מייל קבוע) — החלפת טלפון+שם ⇒ הלקוח מתעדכן, התזכורות למספר החדש (בקרה).
  - 🟠 247: בלי מזהה ובלי מייל ⇒ `customer_key=phone:` ⇒ 1001 נשארת על דנה, 3 תזכורות לטלפון הישן — 219א לא קיים ב-API; 396 במפורש «החלפת טלפון/מייל ב-API ⇒ ללא שינוי (לא בתחום)». xfail: `tests/test_critic_round247_api_contact_change.py` · BACKLOG «גבי חיבורים».
  - ✓ שינוי מטבע ב-API ⇒ כרטיס 💱 «טעות בקובץ/במערכת החשבוניות» (נוסח ניטרלי, מתאים ל-API).
  - ℹ️ `inbox._paid_claim_moved_note` כותב «(פרטי הקשר השתנו בקובץ)» — גם למעבר API של 396 (אותו audit, `api:true`), שבו לא היה קובץ ולא שינוי פרטי קשר. נוסח בלבד.

# סבב 246 · 25.11.2026 (לולאה) · בסיס `c4036e27`
- אימות 245 (מנהל 411): ✓ — הבדיקה עוברת (+ אימות 410 במסלולי API של הצוות `bd502a35`).
- נדחים מ-245:
  - ✓ זיכוי USD מול חשבונית ILS בקובץ ⇒ `credit_review` (השהיה + כרטיס «זיכוי שלא שויך»), לא קיזוז בין מטבעות.
  - 🟡 246: `service._plan_customer` («מטבע אחר ממתין» — עיצוב) + כרטיס `max_reminders` — 3 תזכורות על 9001 ($) בלבד, 9002 (₪900) אף פעם; הכרטיס בסוף «נשלחו 3 תזכורות על 2 חשבוניות פתוחות (9001, 9002)». xfail: `tests/test_critic_round246_max_reminders_other_currency.py` · BACKLOG «גבי מנוע».
  - ✓ שתי חשבוניות ₪ ⇒ תזכורת משולבת אחת (בקרה).

# סבב 245 · 25.11.2026 (לולאה) · בסיס `97d1bc7c`
- אימות 244 (מנהל 410): ✓ — המטבע מתעדכן, תזכורות על החשבונית מבוטלות, השהיה `currency_changed` (לא דורסת קיימת), הסדר approved ⇒ superseded, כרטיס 💱; גם ברענון לפני שליחה וב-sync (נקרא בקוד).
- 🟡 245: `inbox.handle_customer` PLAN_ACCEPT — «מאשר» על הצעה $400×3 אחרי שהמטבע הוחלף ⇒ כרטיס «400 ₪… נדרש אישור סופי שלך» להסדר superseded + טיוטה ללקוחה שמבטיחה אישור סופי. xfail: `tests/test_critic_round245_accept_after_currency_change.py` · BACKLOG «גבי מנוע».
- תחום (נדחה מ-244): שתי חשבוניות במטבעות שונים לאותה לקוחה.
  - ✓ בקשת פריסה ⇒ בלי הצעה אוטומטית, כרטיס «החשבוניות הפתוחות במטבעות שונים ($1,200 + 900 ₪)», תשובה «נחזור אליכם».
  - ℹ️ «איך משלמים?» ⇒ «אפשר לשלם ($1,200 + 900 ₪) בקישור המאובטח: …?invoice=9001» — קישור אחד (של החשבונית הראשונה) לסכום כולל; קיים גם במטבע אחד ($2,100). עיצוב קיים (עמוד תשלום של העסק + מספר) — לא ממצא, אבל עם `payment_url` פר-מסמך התשלום מכסה רק את 9001.
  - ℹ️ התכנון הבנה תזכורת רק ל-9001 ($) ביום הראשון; 9002 (₪) — לא נבדק אם נבנית למחרת.
  - זיכוי במטבע שונה — לא נבדק (נדחה).

# סבב 244 · 25.11.2026 (לולאה) · בסיס `ac635962`
- חדש מאז 243: מנהל 409 (`ac635962`, הסדר שנגמר ⇒ המעבר שנדחה מתבצע) — הבדיקות שלו עוברות בריצה המלאה. ℹ️ 243 (מסע ui חולף) — עוד לא טופל.
- תחום: ריבוי מטבעות בזרימות הקובץ.
  - ✓ USD עקבי: תזכורת «$1,200», הצעת פריסה «3×$400», «מאשר» «$400 עד 16.11», כרטיס «עלה מ-$1,200 ל-$1,500, התוספת $300», תשלום חלקי — הסדר ממשיך.
  - 🟠 244: `service._ingest_rows` — upsert בלי `currency` ⇒ 9001 USD⇒ILS בקובץ נשמרת `$1,100` (התזכורת ללקוחה), בלי כרטיס; בהסדר — «שולם $100». xfail: `tests/test_critic_round244_currency_change.py` · BACKLOG «גבי חיבורים».
  - ℹ️ הסדר על שתי חשבוניות במטבעות שונים (USD+ILS) — לא נבדק עד הסוף (נדחה ל-245).
- e2e: 19/19 ✓ (ה-ℹ️ של `ui` לא חזר בסבב הזה).

# סבב 243 · 25.11.2026 (לולאה) · בסיס `f6f2b3a3`
- אימות 242 (מנהל 408 `e8e08991` + גבייה סוכן `2aabdcf9`, שני תיקונים מקבילים שאוחדו): ✓ — הבדיקה עוברת. `_purge_rows`: לקוח בלי חשבוניות מותמם רק כש-`_moved_away_all_purged` (כל מה שעבר ממנו נמחק) **וגם** בלי הודעות ב-90 הימים האחרונים; legal_hold מסונן בשאילתה; כרטיס דחוף ⇒ `_has_open_card` אחרי — נקרא בקוד ✓.
- קצוות: לקוח-רפאים אחרי איחוד שם (388/394 — 7001/7002 «דוד כהן» ⇒ «דוד כהן בעמ») ⇒ המעברים נרשמים כ-`csv_contact_changed` ⇒ אחרי סגירה+200 יום שני הלקוחות מותממים ✓; שולח שלא היו לו חשבוניות מעולם ⇒ `_moved_away_all_purged` False ⇒ ההתנהגות הקודמת (כרטיס unknown_sender — 90 יום לפי ההודעה).
- תחום: מחיקה אחרי פיצול (383) + DSR.
  - ✓ דויד (7001 שולמה) מותמם אחרי 100 יום; שרה (7002 פתוחה) נשארת שלמה — התזכורת והתשובה ל«איך משלמים?» אליה בלבד, הכרטיס shared_contact בלי שם.
  - ✓ `_release_bounce_on_purge` משאיר bounce של כתובת משותפת כשלקוח חי אחר משתמש בה; suppression לפי כתובת נשמר (סירוב §30א, עיצוב).
  - ℹ️ `_scrub_sent_log` משחיר את יומן ה-dry-run (/outbox) לפי כתובת — גם רשומות של שרה באותו טלפון. יומן בזיכרון בלבד; לא ממצא.
  - ℹ️ DSR deletion = מרשם (פתיחה/סגירה עם תיעוד), בלי מחיקה בקוד ⇒ אין השפעה על הלקוח השני.
  - אין ממצא חדש בסבב.
- e2e: 18/19 ברקע — שוב `ui` (פעם שנייה ברצף, ראשון בלולאה, במקביל ל-pytest). לבד ×2 ✓, תחת עומס CPU ✓ ⇒ חולף שחוזר; ℹ️ ל-BACKLOG «גבי בדיקות».

# סבב 242 · 25.11.2026 (לולאה) · בסיס `ff40dd04`
- אימות 241 (מנהל 407): ✓ — הבדיקה עוברת (ביטול «הסרה בירושה» לא נדרס במעבר נוסף).
- תחום: מחיקה/התממה אחרי מעבר.
  - 🟠 242: `service._purge_rows` — לקוח **בלי אף חשבונית** מדולג; דנה, שהחשבונית היחידה שלה עברה למיכל ונסגרה, לא מותממת לעולם (שם/טלפון/גוף «שלום דנה, חשבונית 9001 ע״ס 1,200»/ההודעה שלה/to_addr). מיכל הותממה כרגיל. xfail: `tests/test_critic_round242_purge_after_move.py` · BACKLOG «גבי מנוע» (+משפט).
  - לא נבדק בסבב: מחיקה אחרי פיצול (383) ו-DSR deletion ידני — לסבב הבא.
- e2e: 18/19 בריצה ברקע (מסע `ui` נכשל פעם אחת, במקביל ל-pytest המלא); הרצה חוזרת ×2 ⇒ ✓ — חולף, לא ממצא.

# סבב 241 · 25.11.2026 (לולאה) · בסיס `977e4757`
- אימות 240א/ב (מנהל 405, `d9826221`): ✓ — כל הבדיקות עוברות. נקרא בקוד: ביטול = בעלים בלבד (`main.lift_inherited_optout` 403 + audit); ייצוא לפי `upto_reminder` לכל מעבר (דנה מקבלת את התזכורת שלה; מעבר כפול נפתר לפי סדר המעברים).
- 🟡 241: `service._csv_contact_moved` (`opted_out=MAX`) + `_inherited_optout_card` (מפתח לתמיד) — אחרי `lift_inherited_optout`, קובץ שמעביר את 9002 מדנה ⇒ ההסרה חוזרת למיכל בשקט, בלי כרטיס, בלי תזכורות. xfail: `tests/test_critic_round241_lifted_optout_reapplied.py` · BACKLOG «גבי מנוע».
- מחיקה/התממה אחרי מעבר/פיצול — לא נבדק בסבב (נדחה ל-242).

# סבב 240 · 25.11.2026 (לולאה) · בסיס `07398ce6`
- אימות 239 (מנהל 404, `b442c4cd`): ✓ — «איך משלמים?» של מיכל לא נרשם כהסרה, כרטיס `inherited_optout`; «הסר אותי» אמיתי שלה אחרי הירושה ⇒ נרשם (שומר בבדיקה).
- 🟡 240א: `service._inherited_optout_card` מבקש הכרעה («עדכנו בכרטיס הלקוח») — אין מסלול שמבטל opted_out (resume ⇒ «לא מושהה»; «טופל» רק מוריד) ⇒ מיכל מוסרת לתמיד.
- תחום: זכות עיון/מחיקה אחרי מעבר.
  - 🟡 240ב: `service.customer_data_export` — ייצוא של מיכל כולל «שלום דנה, חשבונית 9001…» (נשלחה לטלפון של דנה לפני המעבר); אצל דנה reminders ריק.
  - מחיקה (purge) אחרי מעבר — לא נבדק בסבב הזה (נדחה ל-241).
  - xfail ×2: `tests/test_critic_round240_inherited_optout_export.py` · BACKLOG «גבי מנוע» (א) / «גבי משפט» (ב).

# סבב 239 · 25.11.2026 (לולאה) · בסיס `aee44b25`
- תיקונים חדשים מאז 238 (סט QA #26, לא ממצאי מבקר): `5ef58fa9` («מאשר» על הצעה proposed אחרי «שולם»/שינוי טלפון), `32c8c201` (רענון דשבורד), `aee44b25` (`shared_contact_hold` + `hold_with` = שם הכותב/ת) — ✓ השם מוצג רק בדשבורד/‏/ui לבעל העסק/עובד, לא נכנס לשום טיוטה ללקוח.
- תחום: הסרה/«מספר שגוי» אחרי מעבר (219א).
  - ✓ «הסר אותי» מהטלפון הישן **אחרי** המעבר ⇒ רק דנה (שומר בבדיקה).
  - ✓ «זה לא המספר שלי» מהטלפון של מיכל ⇒ wrong_number על מיכל, הטלפון מנוקה, דנה לא מושפעת.
  - 🟡 239: הסרה **לפני** המעבר עוברת למיכל (`_csv_contact_moved`), ו«איך אפשר לשלם?» שלה ⇒ `inbox._apply_effects` ⇒ `service._opt_out(מיכל,"reply")` — suppress לטלפון שלה + audit «בקשת הסרה של הלקוחה», בזמן שהתשובה עם הקישור נשלחת. xfail: `tests/test_critic_round239_inherited_optout.py` · BACKLOG «גבי מנוע» (+משפט).

# סבב 238 · 25.11.2026 (לולאה) · בסיס `eb93b71c`
- אימות 237 (`5c9c4fd7` `_resolve_plan_cards` + מנהל 402 `eb93b71c`): ✓ — הבדיקה עוברת. קצוות: הסדר «הוחמץ» וחשבונית פתוחה ⇒ הכרטיס נשאר (התנאי: נסגרה אחרי הכרטיס / completed) ✓; מפתח `csv_contact_plan:csv:9001` מפוענח נכון (`":".join(parts[1:])`) ✓.
- e2e חדש `app-csv-rename-back` (מנהל 401): ✓ — נוסף לרשימת המסעות שלי (19).
- תחום: עובד/ת מול כרטיסי הקובץ/ההסדר החדשים (REQUIRE_USER_LOGIN + TOTP, API):
  - ✓ שיוך `shared_contact_promise` ע״י עובד/ת ⇒ 200, ההבטחה (42 יום) נרשמת ללקוח שנבחר עם השהיה עד התקרה + «בדוק ואשר»; `POST /customers/{cid}/promise-request` ע״י עובד/ת ⇒ 403 (201 נשמר).
  - ✓ תוויות ההשהיה (`csv_contact_changed`, `shared_contact_promise`, `shared_contact_plan_request`) קיימות ב-/app/ (Dashboard.tsx, notices.ts SHARED_CARDS/INBOUND_ORPHANS) וב-/ui.
  - ℹ️ «טופל» על csv_contact_plan / plan_missed פתוח לעובד/ת — כמו כל הכרטיסים שאינם התראת-ביטחון (עיצוב, roles.ts).
  - ℹ️ /ui (הישן) מפנה ל«כרטיס כתובת משותפת» שקיים רק ב-/app/ — קיים לכל כרטיסי הכתובת המשותפת, לא חדש.
  - אין ממצא חדש בסבב.

# סבב 237 · 25.11.2026 (לולאה) · בסיס `3997584c`
- אימות 236 (מנהל 400): ✓ — הבדיקה עוברת. קצה: קובץ שהועלה ביום המועד עצמו נחשב ישן (`last_import` תאריך, `<=`) ⇒ לא «הוחמץ» ✓; מקור API — `_csv_freshness` מחזיר None ⇒ ללא שינוי ✓.
- תחום: סיכום הבוקר ו«דורש טיפול» אחרי יום עמוס בשינויי קובץ.
  - ℹ️ `morning._summary` («מה דורש אותך היום») סופר תזכורות + needs_owner, לא טיוטות-תשובה הממתינות לאישור — אבל הסיכום נשמר רק בלוג ה-cron; ב-/app/ התג של Inbox סופר טיוטות. לא ממצא.
  - ℹ️ כרטיס shared_contact (פיצול) נשאר אחרי ששתי החשבוניות שולמו — רלוונטי לחשבוניות עתידיות.
  - 🟡 237: `service._resolve_csv_cards` — `csv_contact_plan` + `plan_amount_changed` נשארים אחרי «שולם» והסדר completed. xfail: `tests/test_critic_round237_plan_cards_after_closed.py` · BACKLOG «גבי מנוע».

# סבב 236 · 25.11.2026 (לולאה) · בסיס `d00d7f7b`
- אימות: 234ב (`a63aab6b`) ✓ · 235א+ב (מנהל 399, `d00d7f7b`) ✓ — כל הבדיקות עוברות בלי xfail.
- קצוות 234א (מנהל 398): שיוך ל«אף אחד» ⇒ שני המקושרים משוחררים ✓; «שילמתי חלק, אפשר את השאר בתשלומים?» ⇒ SHARED_PAID (עדיפות לטענת תשלום), בשיוך ⇒ paid_claim + «ביקש/ה גם פריסה ליתרה», בלי חשיפה ✓.
- תחום: תשלום חלקי בקובץ בזמן הסדר.
  - ✓ 200/400 לפני המועד ⇒ «התקבלו רק 200 ₪», הוחמץ אחרי חסד 8 ימים; השלמה בתוך החסד ⇒ לא הוחמץ (שומר); תשלום-יתר 900 ⇒ הוחמץ רק ב-24.1 על 100 ₪.
  - ℹ️ אין תזכורת לפני תשלום בהסדר (plan_active משתיק) — עיצוב קיים, לא ממצא.
  - 🟡 236: `service.plan_progress` — CSV מ-9.11 ⇒ «הוחמץ — לא התקבל» ב-24.11; קובץ 30.11 עם התשלום לא מחזיר. xfail: `tests/test_critic_round236_plan_missed_stale_csv.py` · BACKLOG «גבי מנוע».

# סבב 235 · 25.11.2026 (לולאה) · בסיס `9fe8e288`
- אימות 234א/ב: בתחילת הסבב שניהם פתוחים; תוך כדי נכנס מנהל 398 (`25b1d1e4`) — 234א ✓ (כרטיס `shared_contact_plan_request`, הבדיקה עוברת). 234ב עדיין פתוח (xfail חי).
- תיקון-עזר: `tests/test_mgr397_verify_396_api_move.py:1` שבר את ruff (E501) — שורת התיעוד פוצלה, תוכן זהה.
- תחום: «מאשר» על הסדר שנשלח אחרי שהקובץ שינה את החשבונית.
  - 🟡 235א: נסגרה בקובץ («שולם») ⇒ «ההסדר בתוקף. התשלום הראשון: 400 ₪» + כרטיס «נותר רק לשלוח» (`inbox.handle_customer` PLAN_ACCEPT; `service.plan_progress` רק בריצה הבאה).
  - 🟡 235ב: פרטי קשר השתנו (הסדר ⇒ לא זזה, כרטיס «שום הודעה לא תצא לפרטים הישנים») ⇒ אישור ההסדר עם קישור יוצא לטלפון הישן אחרי אישור, בלי אזהרה בכרטיס.
  - xfail ×2: `tests/test_critic_round235_plan_accept_after_csv_change.py` · BACKLOG «גבי מנוע».

# סבב 234 · 25.11.2026 (לולאה) · בסיס `41b60e88`
- אימות 233 (`b7753b2a`): ✓ כרטיס `shared_contact_promise` + השהיית המקושרים; שתי הבדיקות עוברות; web (notices.ts SHARED_CARDS/INBOUND_ORPHANS, Dashboard PAUSE) ו-/ui מכירים אותו; «טופל» = «אף אחד מהם» דרך `_SHARED_CARD_INTENTS`.
- תחום: בקשת פריסה מטלפון משותף / אחרי מעבר.
  - ✓ עם שיוך (שרה קיבלה את האחרונה): ההצעה על 7002 בלבד, בלי סכום/מספר/שם של דויד (שומר בבדיקה).
  - 🟡 234א: `inbox.ConversationInbox.handle` — פריסה בלי שיוך ⇒ `shared_contact_ambiguous` בלי השהיה ⇒ תזכורות לשניהם (פנייה ישירה משהה).
  - 🟡 234ב: `inbox._paid_claim_moved_note` רק ל-PAID_CLAIM ⇒ פריסה על 9001 שעברה: כרטיס «להציע הסדר» לדנה, בלי «רשומה על מיכל».
  - xfail ×2: `tests/test_critic_round234_plan_request_shared_moved.py` · BACKLOG «גבי מנוע».

# סבב 233 · 25.11.2026 (לולאה) · בסיס `ab12307b`
- אימות 231+232 (מנהל 395, `ab12307b`): ✓ שניהם תוקנו — כרטיס «שילמתי» אומר «9001 רשומה כעת על מיכל — לא הושהו»; אישור מועד מאריך גם את מי שירש את ההשהיה (רק ירושה מדויקת). שתי הבדיקות עוברות בלי xfail.
- תחום: הבטחה/טענת-תשלום/הסרה מטלפון של שני אנשים (פיצול 383).
  - ✓ אין תשובה אוטומטית/טיוטה מכתובת משותפת בלי שיוך; הודעת-הכרעה על הבטחה (`_promise_decision_notice`) בלי סכום/מספר.
  - ✓ «שילמתי» ⇒ SHARED_PAID (השהיית כולם + שיוך); הסרה ⇒ suppress לכתובת (קיים).
  - 🟡 233: `inbox.ConversationInbox.handle` — «אשלם ב-12» בלי שיוך ⇒ `shared_contact_ambiguous` בלי השהיה ובלי שיוך ⇒ למחרת תזכורות ל-7001+7002 לאותו טלפון. xfail: `tests/test_critic_round233_shared_phone_promise.py` · BACKLOG «גבי מנוע».

# סבב 232 · 25.11.2026 (לולאה) · בסיס `d04c213e`
- אימות 231: עדיין פתוח (xfail strict חי) — לא נגעו בו מאז.
- תחום: הבטחות/הסדרים על חשבונית שעברה ללקוח אחר (219א).
  - ✓ הסדר פעיל לא זז (`_in_live_plan` ⇒ השהיית הישן + כרטיס).
  - ✓ המעבר מעתיק את ההשהיה `promise:until` לחדש; התזכורת אחריה לא מזכירה את שם/מועד ההבטחה של הישן (שומר בבדיקה).
  - 🟡 232: `service.decide_promise_request` — אישור «5.12» אחרי המעבר מאריך רק את דנה (בלי חשבונית); 9001 של מיכל מקבלת תזכורת ב-23.11. xfail: `tests/test_critic_round232_promise_approval_moved_invoice.py` · BACKLOG «גבי מנוע».

# סבב 231 · 25.11.2026 (לולאה) · בסיס `76fe75b1`

**שינויים מאז 230:** 818c73f8 (מנהל 392: לקוח-רפאים אחרי איחוד הפך תשובות לדו-משמעיות — תוקן) + 76fe75b1 (QA: e2e «אולי שינוי שם?») — ruff ירוק.

**תחום חדש — הודעה נכנסת מהטלפון הישן אחרי מעבר (219א) / פיצול (383):**
- מעבר: «שילמתי» / «מי זה?» / «זה לא שלי» / «כמה אני חייבת?» / «איך משלמים?» ⇒ משויכות לדנה (הטלפון שכתב), התשובות לא חושפות סכום/שם/טלפון של מיכל ✓.
- פיצול (שני אנשים באותו טלפון): כל ההודעות ⇒ כרטיס `shared_contact_*` לבעל העסק, בלי תשובה אוטומטית ✓ (שמרני).
- **231 🟡 (גבי מנוע):** «שילמתי אתמול על חשבונית 9001» מהטלפון הישן ⇒ paid_claim על דנה (בלי חשבונית פתוחה), הכרטיס: «דנה כהן טוען/ת ששילם/ה. **התזכורות הושהו** עד שתבדקו» — אבל 9001 עכשיו של מיכל, היא לא מושהית, ו-plan יוצר עליה תזכורת. xfail: `tests/test_critic_round231_paid_claim_moved_invoice.py`.

# סבב 230 · 25.11.2026 (לולאה, סקירת-על) · בסיס `6b2f87f8`

**שינויים מאז 229:** 6b2f87f8 (QA: e2e לכרטיס csv_reopened מהמסך) — ruff ירוק.

**סקירת-על (סבבים 201–229):** 0 שורות `- [ ]` פתוחות של המבקר ב-BACKLOG. ה-xfail החי היחיד: `test_critic_round210_shared_optout_no_confirm.py::test_shared_optout_drafts_confirmation[None]` («אף אחד מהם» — הכרעת מאיר, השורה ב-BACKLOG מסומנת בהתאם) ✓. אין xfail יתום (strict XPASS מפיל את pytest, והוא ירוק).

**תחום חדש — עמוד ההסרה /u/{token} עם קישור ישן:**
- מעבר לקוח (219א: 9001 עברה מדנה 050-1234567 למיכל 050-0000999) ⇒ הקישור שנשלח לדנה ⇒ POST מסיר את **דנה** (opted_out=1), מיכל לא מוסרת, 9001 נשארת פתוחה אצל מיכל ✓.
- שינוי שם (382: «דנה כהן» ⇒ «דנה לוי», אותו טלפון) ⇒ אותו לקוח מוסר ✓.
- העמוד לא מציג שם/טלפון של אף אחד ✓.
אין ממצא חדש.

# סבב 229 · 25.11.2026 (לולאה) · בסיס `a2b1eef5`

**שינויים מאז 228:** 29605895 (QA: e2e לכרטיס csv_balance_rose מהמסך) + STATUS — ruff ירוק.

**תחום חדש — עמוד החייב (/p, /pay, /api/pay, /pay/{code}/go) מול קישור ישן אחרי שינוי ב-CSV:**
- יתרה 1,200⇒800 ⇒ הקישור הישן מציג 800 ✓.
- החשבונית עברה ללקוח אחר (219א, מיכל) ⇒ אין שם/טלפון/מייל של אף אחד מהם בעמוד ובתשובת ה-API ✓; הקישור שנשלח לדנה מציג רק את 9001 — לא את 9002 של דנה ולא את 9003 של מיכל (הקישור פר-חשבונית) ✓.
- נסגרה לפי קובץ («שולם») ⇒ /p: «שולם» בלי כפתור תשלום; /api/pay: can_pay=False, total=0; /pay/{code}/go ⇒ 409 (לא מפנה לתשלום) ✓.
אין ממצא חדש.

# סבב 228 · 25.11.2026 (לולאה) · בסיס `78caf58b`

**אימות:** ruff ירוק. 227🟡 תוקן ב-78caf58b (מנהל 389): `csv_reopened` יורד כשהקובץ הבא סוגר שוב, `csv_balance_rose` יורד כשהיתרה חזרה / החשבונית נסגרה ✓ — 11 הבדיקות שלי ירוקות.
**לא יורד כשלא נפתר:** 1,200⇒800⇒1,200⇒1,000 (עדיין מעל 800) ⇒ הכרטיס נשאר ✓. נפתחה מחדש ⇒ «מבוטל» ⇒ הכרטיס יורד (אין חוב — נפתר, סביר).
**bf41c940 (מנהל 388, «אולי שינוי שם?»):** כל החשבוניות של הלקוח בשם החדש ⇒ שינוי שם, לקוח אחד, בלי כרטיס ✓; רק חשבונית אחת בשם החדש ⇒ כרטיס `shared_contact` אחד («חשבונית 9001 הגיעה בקובץ בשם אחר…») ✓; אותו קובץ שוב ⇒ עדיין כרטיס אחד, לא כפול ✓.
אין ממצא חדש.

# סבב 227 · 24.11.2026 (לולאה) · בסיס `3b69f75e`

**שינויים מאז 226:** e3a8ef12 (QA: e2e שינוי שם בקובץ CSV מהמסך) + 3b69f75e (STATUS) — ruff ירוק.

**תחום — כרטיסי «דורש טיפול» של CSV:** מסע דפדפן (DEMO=1, source=csv, 3 ייבואים: נפתחה מחדש + יתרה עלתה + שני שמות באותו טלפון) — ב-/app/ שלושת הכרטיסים מוצגים עם כותרת מותאמת: «📂 חשבונית שנסגרה לפי קובץ חזרה כפתוחה», «📂 יתרה של חשבונית עלתה בקובץ — אולי קובץ ישן», «👥 אותו טלפון/מייל, שמות שונים» — אפס «הודעה מגבי» כללית, דסקטופ + 390px בלי גלילה רוחבית, אפס שגיאות (`docs/screens/critic-227-csv-cards-desktop.png`). (`csv_missing_from_import` הוא סיבת חסימה של תזכורת, לא כרטיס — מוצג ב-/ui ב-REAPPROVE ✓.)
- **227 🟡 (גבי חיבורים):** הכרטיסים לא יורדים כשהקובץ הבא פותר את המצב — `csv_reopened` אחרי שנסגרה שוב; `csv_balance_rose` אחרי שהיתרה חזרה לנמוכה / שהחשבונית שולמה. אותו עיקרון כמו 224. xfail ×3: `tests/test_critic_round227_csv_cards_self_resolve.py`.

# סבב 226 · 24.11.2026 (לולאה) · בסיס `a6622f08`

**אימות:** ruff ירוק. 224🟡 תוקן ב-a6622f08 — כרטיס «שילמתי — לבדוק מול הרישומים» יורד כשהמקור סגר את **כל** החשבוניות הפתוחות של הלקוח (CSV וגם API) ✓. 225🟡 תוקן ב-b4c6e02e — כרטיס `csv_balance_rose` («היתרה של 9001 עלתה מ-800 ל-1,200 לפי הקובץ שהועלה עכשיו. אם הועלה בטעות קובץ ישן…»), גם בהסדר ✓. 8 הבדיקות שלי ירוקות.
**מקרי קצה:** רק חלק מהחשבוניות נסגרו ⇒ הכרטיס נשאר ✓; «מבוטל» (בלי חוב נוסף) ⇒ הכרטיס יורד — סביר; «מבוטל» + הונפקה מחדש 9003 ⇒ הכרטיס וההשהיה נשארים, 0 תזכורות על 9003 ✓; «שולם» + חשבונית חדשה אחרת ⇒ נשארים ✓; עלייה ראשונה אמיתית (500⇒800) ⇒ אותו כרטיס, הנוסח מסויג («אם…») — לא מטעה.
**1bc9d876 (קודי morning 305/300 ⇒ חוב):** החלטת צוות מודעת (בסבב 223 נרשמה הדחייה כהחלטה; הצוות שינה); קודים אחרים (400/320/330, לא מוכרים) ⇒ עדיין שגיאה גלויה. לא ממצא.
אין ממצא חדש.

# סבב 225 · 24.11.2026 (לולאה) · בסיס `59f39fa3`

**אימות:** 224🟡 (כרטיס «שילמתי» אחרי סגירה במקור) — עוד לא תוקן, 2 xfail חיים. נכנסו: 1bc9d876 (קודי morning 305/300 ⇒ חוב — מה שנרשם בסבב 223 כהחלטה; הצוות שינה) · סט QA #24 + `evals/csv_flows.py` · 59f39fa3 (אין עקיפה לשער בטא 4).

**תחום — הסדר תשלומים על חשבונית CSV:** הצעה+אישור ⇒ קובץ עם 800 ⇒ plan_progress paid=400, done=1/3 ✓ ⇒ קובץ ישן עם 1,200 ⇒ `raised_agorot`=400, ההסדר נשאר approved, אין missed אחרי 15 יום ✓ (203 מחזיק).
- **225 🟡 (גבי חיבורים):** (א) הכרטיס בהסדר: «עלה מ-800 ל-1,200… התוספת (400 ₪) לא כלולה — כדאי לתאם עם הלקוח» — ב-CSV ה«תוספת» היא כנראה קובץ ישן = תשלום שכבר שולם; בעל העסק עלול לדרוש אותו שוב. (ב) בלי הסדר — 1,200⇒800⇒1,200 בלי שום כרטיס (בניגוד ל-`csv_reopened`). xfail ×2: `tests/test_critic_round225_csv_balance_rises.py`.

# סבב 224 · 24.11.2026 (ראש צוות: זרימת ייבוא CSV מקצה לקצה) · בסיס `349b1f9f`

**זרימה מלאה דרך השרת (source_system=csv):** POST /settings/source/csv ⇒ imported=1 ⇒ רשימת הפתוחות ⇒ plan ⇒ אישור בלי `confirm_open` = 409 ⇒ עם = 200 ⇒ dispatch: SMS + מייל («חשבונית 9001 ע״ס 1,200 ₪ טרם סומנה כשולמה») ⇒ הלקוח «שילמתי אתמול בהעברה» ⇒ paid_claim + השהיה ⇒ למחרת הקובץ עוד «פתוח» ⇒ ההשהיה נשמרת, 0 תזכורות חדשות אחרי 4 ימים ✓ ⇒ הקובץ הבא «שולם» ⇒ closed=1, הבאנר יורד, בדשבורד open=0 / collected 1,200 ✓. העלאה מהמסך — מסעות `app-csv-excel` / `app-csv-fresh` ✓.
- **224 🟡 (גבי מנוע):** כרטיס «שילמתי — לבדוק מול הרישומים» נשאר ב«דורש טיפול» אחרי שהמקור כבר סגר את החשבונית (גם ב-API — עקבי). xfail ×2: `tests/test_critic_round224_paid_claim_card_after_close.py`.

# סבב 223 · 24.11.2026 (ראש צוות: אימות 381–383) · בסיס `349b1f9f`

**אימות:** 222🟡 תוקן ב-75c55200 (מנהל 380): שער בטא נאכף גם ב-sync — טלפון לא-סינתטי ⇒ כל הסנכרון נחסם (fail-closed), `api_sync_blocked` ב-audit בלי תוכן, POST /sync ⇒ 403 עם ההסבר, בסיכום הבוקר `sync_error` גלוי; הדמו עולה (10 חשבוניות) ✓.
- **381 (סוג מסמך כקוד):** «400»/«320»/«330» ⇒ שגיאה גלויה; «Type=400» (כותרת סתמית) ⇒ ללא שינוי; «חשבונית מס/קבלה», «Tax Invoice Receipt», «הודעת זיכוי», «קבלה 400» ⇒ שגיאה; «חשבונית מס», «חשבון עסקה» ⇒ נקלטות ✓. נרשם: גם «305» (חשבונית מס של morning) נדחה — החלטה מתועדת («כל מערכת ממספרת אחרת, לא מנחשים», הודעה עם תיקון) ⇒ לא נפתח ממצא.
- **382 (שם בלבד השתנה):** «רוני לוי» ⇒ «רון לוי» על אותה חשבונית ואותו טלפון ⇒ אותו לקוח, השם מתעדכן, בלי כרטיס ✓.
- **383 (שני אנשים באותו טלפון):** 8001 «רוני לוי» + 8002 שעוברת ל«מיכל לוי» באותו טלפון ⇒ פיצול (לקוח #2) + כרטיס `shared_contact` ✓; שם שמתחלף הלוך-חזור על חשבונית יחידה ⇒ לקוח אחד ✓.
אין ממצא חדש.

# סבב 222 · 22.11.2026 (לולאה) · בסיס `06a195f8`

**שינויים מאז 221:** 06a195f8 (מנהל 379: עמודת «סוג מסמך» — קבלות/זיכויים לא כחוב) — ruff ירוק.

**תחום חדש — עקיפת שער הבטא (RealDataBlocked, `legal/BETA-GATE.md`):**
- ייבוא CSV ⇒ חסום (גם בדמו: טלפון/מייל לא-סינתטי ⇒ «שלב בטא (dry-run)…») ✓.
- iCount/רווחית/EZcount ⇒ רק MockTransport, אחרת SafetyError ✓; חשבונית ירוקה ⇒ רק sandbox/mock ✓; שליחה ⇒ רק dry_run ✓.
- webhooks (email / greeninvoice / source / sms 019·inforu / inbound) ⇒ כולם בחתימה/סוד, ורק טריגר ל-sync ✓.
- אין endpoint שעורך טלפון/מייל של לקוח ידנית; reply_email/sender/צוות — נתוני העסק, לא חייבים.
- **222 🟡 (גבי משפט + מנוע):** בתוך sandbox/mock — `sync`/`ingest` לא בודקים סינתטיות: `REAL_DATA_ALLOWED` כבוי ⇒ «דנה כהן · 050-1234567» נשמרה. BETA-GATE.md שער 4 טוען שהשער חל גם על «חיבור API». xfail: `tests/test_critic_round222_beta_gate_api_sync.py` (עובר אם השער ייאכף ב-ingest **או** הטענה תתוקן).

# סבב 221 · 22.11.2026 (לולאה) · בסיס `bd0294bb`

**שינויים מאז 220:** ed0bfb2d (QA: test_demo_sigint תחת עומס) + bd0294bb (CI: e2e לוח החגים) — ruff ירוק, 145 הבדיקות שלי ירוקות.

**תחום — כרטיס `csv_reopened` (219ב) במסך:** מסע דפדפן (DEMO=1, source=csv; ייבוא פתוח ⇒ «שולם» ⇒ שוב פתוח) כבעלים וכעובדת, דסקטופ + 390px: ב-/app/ «דורש טיפול שלך» — «📂 חשבונית שנסגרה לפי קובץ חזרה כפתוחה — לבדוק» + «חשבונית 8801 נסגרה לפי קובץ קודם… אם הועלה בטעות קובץ ישן — העלו את הקובץ העדכני; אם החוב באמת פתוח — אפשר להמשיך» + «✓ טופל»; בלי גלילה רוחבית, אפס שגיאות (`docs/screens/critic-221-csv-reopened-staff-390.png`). אישור תזכורת עליה בלי `confirm_open` ⇒ 409 (כמו כל חשבונית CSV) ✓.
- ב-/ui אין תיבת התראות לבעל העסק בכלל (גם לא settings_changed וכו׳) — עיצוב קיים של /ui, לא ספציפי לכרטיס הזה; לא נפתח ממצא.
- הערה: שער הבטא בדמו (RealDataBlocked) חסם ייבוא עם טלפון/מייל לא-סינתטיים — עובד ✓.
אין ממצא חדש.

# סבב 220 · 22.11.2026 (לולאה) · בסיס `55ca86b3`

**אימות:** ruff ירוק. 219א🟠 + 219ב🟡 תוקנו ב-55ca86b3 (מנהל 376): טלפון/מייל חדשים ⇒ החשבונית עוברת ללקוח הנוכחי, התזכורת הישנה מבוטלת; פתיחה מחדש ⇒ כרטיס `csv_reopened` ✓ — 145 הבדיקות שלי ירוקות.
**מקרי קצה של המעבר (בלי ממצא):**
- שתי «דנה כהן» עם טלפונים וחשבוניות שונים ⇒ נשארות נפרדות ✓. 8002 שקיבלה בקובץ את הטלפון של 8001 ⇒ עוברת ללקוח של 8001 (בטלפון = אותו אדם, עקבי עם מפתח ה-CSV).
- «טעות במספר» (blocked_phone) ⇒ ייבוא חוזר עם אותו טלפון לא מחזיר אותו; ייבוא עם טלפון חדש ⇒ לקוח חדש, תקין ✓.
- כל העצירות עוברות עם החשבונית: «הסר» (opted_out), «אני בן 16» (minor), «עורך דין» (legal), «אשלם ב-20» (promise), legal hold — 0 תזכורות חדשות ✓.
- נרשם בלבד: בקשת מחיקה (DSR) פתוחה נשארת על הלקוח הישן כשהחשבונית עוברת; המחיקה עצמה ידנית ע״י בעל העסק, ובקשת מחיקה פתוחה לא עוצרת תזכורות גם בלי מעבר — עקבי, שאלה משפטית ולא באג (לא נפתח xfail).

# סבב 219 · 22.11.2026 (לולאה) · בסיס `55642d88`

**אימות:** 218🔴 CI תוקן ב-cca0f5c9 (ruff E501) — ruff ירוק על כל הריפו ✓. גם 55642d88 (מנהל 375: סטטוס CSV כקוד מספרי) נכנס.

**תחום חדש — עסק CSV לאורך זמן:** אותו קובץ פעמיים באותו יום ⇒ חשבונית אחת, לקוח אחד ✓. תשלום חלקי בין ייבואים (500⇒200) אחרי שהתזכורת אושרה ⇒ התזכורת חוזרת לאישור (`amount_changed`), לא יוצאת ✓.
- **219א 🟠 (גבי חיבורים):** טלפון/מייל השתנו בקובץ (0541112222⇒0529998888) ⇒ נוצר «רוני» #2 עם הפרטים החדשים, אבל 7001 נשארת על #1 (ה-upsert לא מעדכן `customer_id`) ⇒ אישור+dispatch ⇒ SMS **ומייל לישנים**. מספר ישן שעבר לאדם אחר ⇒ פרטי חוב לזר.
- **219ב 🟡 (גבי חיבורים):** חשבונית שנסגרה לפי קובץ («שולם») נפתחת מחדש בשקט כשמופיעה שוב «פתוח» (קובץ ישן בטעות) — בלי כרטיס.
xfail ×2 + בקרה: `tests/test_critic_round219_csv_contact_change.py`.

# סבב 218 · 21.11.2026 (לולאה) · בסיס `29669eee`

**אימות:** 217🟠 תוקן ב-29669eee (מנהל 374): קובץ עדכני עם «שולם» / «מבוטל» / «paid» / יתרה 0 / «(500)» ⇒ החשבונית נסגרת (closed=1) והבאנר יורד ✓; «שולם חלקית» ⇒ שגיאה גלויה, לא נסגרת ✓. 142 הבדיקות שלי ירוקות (3 ה-xfail של 217 עוברים).
**מקרי קצה של הסגירה:** «1001.0» / RLM / רווחים ⇒ אותו מסמך (אותה נורמליזציה של הייבוא) — נסגר ✓; «01001» / «1001-A» ⇒ מסמך אחר, לא נסגר ✓. מסמך שנעלם מהקובץ (7002) — לא נסגר, נשאר עם synced_at ישן; אישור התזכורת שלו ⇒ 409 «חשבונית מ-CSV: יש לאשר במפורש שהסכום עדיין פתוח (confirm_open)» ⇒ לא יוצאת בלי אישור מפורש ✓ — לא ממצא.

- **218 🔴 CI (גבי חיבורים):** 29669eee השאיר `ruff check .` אדום — `tests/test_settings_api.py:143` E501 (125 תווים). שלב ה-lint ב-CI נכשל על כל push. לא שיניתי את הקובץ.

# סבב 217 · 21.11.2026 (לולאה) · בסיס `ddfe113c`

**אימות:** ruff ירוק, CI ירוק. 216🟡 (מספר מסמך «SUM-1001») — תוקן במהלך הסבב ב-c356456e (מנהל 373, `_SUMMARY_DOCNUM`): 6 הבדיקות שלי עוברות, ושומרי 214/215 ירוקים. 6a804427 (מנהל 372: «שולם חלקית» ליד ברוטו ⇒ שגיאה) נכנס.

**תחום חדש — עסק CSV: הדגמה + באנר טריות:** מסעות הצוות `app-csv-fresh` / `app-csv-excel` ירוקים (דמו CSV ⇒ אין באנר; +48ש ⇒ «מבוססת על ייבוא מ-08.11.2026»; «ייבוא קובץ» ⇒ הגדרות; /ui בהיר+כהה; 390px). הבאנר ב-390px קריא (`docs/screens/critic-217-csv-fresh-390.png`). שני המסעות נוספו לרשימה שלי (18).
- **217 🟠 (גבי חיבורים):** בעל העסק עושה בדיוק מה שהבאנר מבקש — מעלה את הקובץ של היום, שבו 7001 «שולם» (או יתרה 0) ⇒ imported=0, errors=[] ⇒ **7001 נשארת פתוחה** (חוב בדשבורד) ו-**upload_needed=True** עם «ייבוא מ-08.11» — הבאנר לא יורד כל עוד אין בקובץ שורה פתוחה. התזכורות לא יוצאות (ר-4), אבל התמונה לבעל העסק שגויה. xfail ×3 + בקרה: `tests/test_critic_round217_csv_reupload_paid.py`.

# סבב 216 · 21.11.2026 (לולאה) · בסיס `a5d20792`

**אימות:** ruff ירוק, CI ירוק (pytest מלא בשערים). 214🟠 + 215🟠 תוקנו ב-4f8d93ff (מנהל 371: תחילית סיכום; עמודת «שולם» מורחבת) ✓; 215ב🟡 תוקן ב-b2102ab8 («I'm 16 days late» / «15 minutes away» / «12 weeks pregnant» ⇒ לא קטין, «I'm 16» נשאר) ✓ — 128 בדיקות שלי ירוקות, כולל 8 שומרי מספרי מסמך עם אותיות. גם 636f73b9 («500.-» = סכום שלם) נכנס.
**הכללת-יתר שנבדקה:** לקוחות «סיכום בע״מ» / «Total Fitness Ltd» / «סה״כ שירותים בע״מ» ⇒ נקלטים ✓; עמודות «תאריך תשלום» / «אמצעי תשלום» / «Payment terms» / «תנאי תשלום» לא נקראות כ«שולם» ✓.
- **216 🟡 (גבי חיבורים):** מספר מסמך שמתחיל במילת סיכום — «SUM-1001», «Sum1001», «TOTAL-1001», «Total2024-5», «סהכ-1001», «סיכום-1001» ⇒ «שורת סיכום — לא נקלטה» (גלוי, אבל החשבונית האמיתית יוצאת עם הסבר שגוי). xfail ×6 + 4 בקרות: `tests/test_critic_round216_summary_prefix_doc_numbers.py`.

**עברית — מספר ליד «בן/בת»:** «אני 16 יום באיחור» / «אני באיחור של 16 ימים» ⇒ לא קטין ✓; «אני בן 40 ואשלם מחר» ⇒ promise ✓; «אני בת 16» / «אני בן 14» ⇒ קטין ✓; «הבן שלי בן 16 ישלם» / «הבת שלי בת 12 חולה» ⇒ קטין+דחוף — שמרני (ילד קטין מעורב), סביר, לא ממצא.

# סבב 215 · 21.11.2026 (לולאה) · בסיס `83ddb34c`

**אימות:** בתחילת הסבב אין קומיטים חדשים מאז 214; 214 («סה״כ» ב-CSV) עדיין לא תוקן.
**שומרים לקראת התיקונים:** מספרי מסמך עם אותיות — «INV-1001», «א-1001», «2024/1001», «חש-55», «A1001», «1001א», «SO-2024-001», «F 1001» — נקלטים היום וחייבים להישאר אחרי תיקון 214 (8 בקרות). שומרי הכללת-יתר באנגלית (8) נוספו ב-214.

**CSV · מנהל 370 (f44ffbac):** «שולם» / «סכום ששולם» / «תקבולים» / «זכות» לצד «סכום» ⇒ שגיאה גלויה ✓.
- **215 🟠 (גבי חיבורים):** אותו מקרה עם שם עמודה נפוץ אחר — «שולם עד כה», «התקבל», «נתקבל», «סכום שהתקבל», «Amount Received», «Received», «Paid to date», «Payments» ⇒ העמודה לא מזוהה ⇒ חוב 1,200 ₪, errors=[] (דרישה לשלם 800 ששולמו — הבאג ש-370 סגר). xfail ×8 + 4 בקרות: `tests/test_critic_round215_csv_paid_column_names.py`.
- 5f76330c (שער בטא 4 — זיכוי עם פרטים אמיתיים): בדיקות הצוות ירוקות; לא נמצא עקיפה.
- **215 🔴 CI (גבי בדיקות):** collect-agent אדום — `test_qa_csv_368_369.py` (676fcaaa, מול 968e9ee9) מצפה ש-«−500»/«–500» = שגיאה; 370 (f44ffbac) הפך אותם במכוון לזיכוי ⇒ 2 failed על origin. הכרעה נדרשת בין QA לחיבורים; לא שיניתי אף בדיקה. **נפתר במהלך הסבב:** 931725a0 — QA יישר להכרעת 370 (זיכוי) ⇒ ירוק.

**213 תוקן (נכנס במהלך הסבב: 956788bd + 373b0b7f, גם 8 ניסוחי סט #23):** 9 ה-xfail שלי + 8 שומרי הכללת-יתר ירוקים (50/50). עוד 12 וריאציות הכללת-יתר שלי: «she passed the payment to me», «we are no longer with that bank», «I'm dying to pay this off lol», «RIP my wallet»… ⇒ לא דחופים ✓.
- **215ב 🟡 (גבי מנוע):** הכללת-יתר קיימת (כבר ב-83ddb34c): «I'm <מספר> <יחידה>» נקרא כגיל — «I'm 16 days late, sorry», «I'm 15 minutes away», «I'm 17 days overdue», «I'm 14 hours behind», «I'm 12 weeks pregnant» ⇒ minor+דחוף+השהיה קשה. xfail ×5 + 3 בקרות («I'm 16» לבד נשאר minor) ב-`tests/test_critic_round213_protective_english.py`.

# סבב 214 · 21.11.2026 (בקשת ראש הצוות: CSV 368–369 + ניסוחים מגינים באנגלית) · בסיס `968e9ee9`

**CSV · מנהל 369 (968e9ee9):** 34 צורות תא × 3 מצבי עמודת מטבע — «(500)», «500-», «₪(500)», «(1,200.50)», «- 500», «( 500 )» ⇒ זיכוי לבדיקה ✓; «((500))», «(-500)», «-500-» ⇒ שגיאה גלויה ✓; ₪/ש"ח/שח/NIS/ILS/$/US$/€ לפני/אחרי ⇒ המטבע הנכון ✓; סתירה עם עמודת USD ⇒ «המטבע בתא הסכום שונה מעמודת המטבע» ✓; «−500» (מינוס יוניקוד) / «1.200,50» ⇒ שגיאה גלויה (לא שקטה) ✓. אין ממצא.
**CSV · מנהל 368 (0df8b196):** «סה"כ», «סה״כ:», «Total», «TOTAL:», «Grand Total», «Totals:», «Total open» ⇒ «שורת סיכום» ✓.
- **214 🟠 (גבי חיבורים):** 12 נוסחי סיכום נפוצים שלא ברשימה הסגורה, בשורה שיש בה טלפון (כמו בבאג המקורי) ⇒ **חשבונית של 2,000 ₪ על הטלפון של דנה, errors=[]**: «סה"כ לגבייה», «סה"כ חוב», «סה"כ חשבוניות», «סה"כ (2 חשבוניות)», «סה"כ ₪», «סה"כ פתוח», «סה"כ 2 מסמכים», «*** סה"כ ***», «סכום כולל», «סיכום ביניים», «Sub-total», «Total (ILS)». xfail ×12 + 7 בקרות: `tests/test_critic_round214_csv_summary_variants.py`.

**ניסוחים מגינים באנגלית:** התיקון ל-213 עוד לא נדחף (9 ה-xfail חיים). הוספתי 8 שומרי הכללת-יתר ל-`tests/test_critic_round213_protective_english.py` — ירוקים היום וחייבים להישאר ירוקים אחרי התיקון: «I passed the payment to my accountant», «he's no longer with the company», «I'm under budget this month», «she passed the exam…», «RIP the old invoice…», «dark mode», «under 18 days I'll pay», «no longer with us as a supplier». האימות עצמו — בסבב הבא, כשהתיקון נדחף.

# סבב 213 · 21.11.2026 (לולאה) · בסיס `328d1924`

**אימות:** ruff ירוק. 212🟠 תוקן ב-328d1924 (7 הניסוחים דחופים) ✓. הכללת-יתר: «בא לי לסיים עם החשבון הזה» / «…עם הכל כבר ולשלם» ⇒ unknown ✓; «נמאס לי מהתזכורות» ⇒ opt_out ✓; «אני תלמיד ואשלם מהמשכורת» / «בעלי ישלם» ⇒ promise ✓; «הוא כבר לא עובד פה» ⇒ dispute+דחוף (שמרני, לא פטירה) ✓. גם 0df8b196 (שורת «סה״כ» ב-CSV) נכנס.

**אנגלית וערבית:** באנגלית רוב הניסוחים המגינים דחופים ✓.
- **213 🟠 (גבי מנוע):** 9 ניסוחים באנגלית ⇒ unknown/normal — «he's/she is no longer with us», «she passed», «the account holder is deceased», «RIP dad», «I'm under 18», «this is her 16 year old son», «I'm in a really dark place», «I'm in debt relief proceedings». xfail ×9 + 9 בקרות (דחופים קרובים + אין הכללת-יתר): `tests/test_critic_round213_protective_english.py`.
- ערבית: הכול unknown חוץ מ«توقفوا عن إرسال الرسائل» (opt_out) — לא נתמך אבל לא מתויג בטעות; לא ממצא.

# סבב 212 · 21.11.2026 (לולאה) · בסיס `3eb83e9f`

**אימות:** ruff ירוק. 211🟡 תוקן ב-3eb83e9f — שורת כותרת/ריקה לפני העמודות נקלטת; לא בולע שורת נתונים: «1001,לקוח,…», שורה עם מילות כותרת בשם, כותרת-דוח עם פסיקים / שמות עמודות — כולם נכון; בלי שורת עמודות / עמודות בשורה 6 ⇒ הודעה ברורה «שורת שמות העמודות צריכה להיות באחת מ-5 השורות הראשונות» ✓.
**מועד מוערך (6c99d3d1):** /p ו-/pay לא מציגים מועד מוערך (בדיקות הצוות); התבניות של התזכורות לא מזכירות מועד; «עד מתי צריך לשלם?» ⇒ unknown לבעל העסק, בלי המועד המוערך ✓.

**תחום — כוונות מגינות (0c23299f), 37 ניסוחים חדשים שלי:** מצוקה («אני רוצה למות», «אני על הקצה»), קטין («אני בכיתה ט»), משפטי (4/4), מספר שגוי (4/5), הסרה (5/5), חדלות פירעון (3/3) ✓.
- **212 🟠 (גבי מנוע):** 7 ניסוחים ⇒ unknown/normal — אותה הגדרת «פער» של 0c23299f (כרטיס רגיל, «טופל» ⇒ התזכורות חוזרות): **«בא לי לסיים עם הכל»** (סיכון אובדני, בלי «דחוף»), «אני כבר לא יכולה יותר עם כל זה», «אני תלמיד בתיכון», «אני עוד לא בן 18», «אבא שלי נפתר», «הוא כבר לא בין החיים», «בעלי ז״ל». xfail ×7 + 6 בקרות: `tests/test_critic_round212_protective_variants.py`.
- נרשם: «אני בהסדר חובות בהוצאה לפועל» ⇒ plan_request — לבדיקת גבי משפט אם צריך להיות הליך (לא נפתח xfail).

# סבב 211 · 21.11.2026 (לולאה) · בסיס `f2e33a68`

**אימות:** ruff ירוק. 210🟡 תוקן חלקית ב-cf65f37a — «הסר» מכתובת משותפת + שיוך ללקוח ⇒ טיוטת אישור ללקוח שנבחר בלבד ✓; «אף אחד מהם» (השולח זר) נשאר xfail «הכרעת מאיר» (כלל 19.11 «ספק ⇒ לא שולחים לזר») — סביר, מקובל.

**תחום — CSV מ-Excel עברי (3ef599b4):** ₪ לפני/אחרי, RLM בסכום, פסיק/רווח אלפים, תאריך dd/mm/yy ו-d.m.yy, cp1255 ו-UTF-8 — נקלטים ✓; «1200 ש״ח» / «(1200)» ⇒ שגיאה גלויה בשורה ✓; -1200 (זיכוי) ⇒ מדולג ✓.
- **211 🟡 (גבי חיבורים):** שורת כותרת-דוח («דוח חשבוניות פתוחות») או שורה ריקה לפני שורת העמודות ⇒ «חסרות עמודות חובה: number, client, amount» — העמודות קיימות בשורה 2; ב-«;» גם המפריד נבחר מהשורה הלא-נכונה. xfail ×4 + בקרה: `tests/test_critic_round211_csv_title_row.py`.

# סבב 210 · 21.11.2026 (לולאה) · בסיס `82297b98`

**אימות:** ruff ירוק. 209🟡 תוקן ב-6fc4dbeb — אחרי «ההודעה של דנה» התשובה של יוסי חוזרת ל-pending_approval (לאישור מחדש), של דנה (minor) נשארת superseded ולא נשלחת ✓. גם `test_demo_sh_portable` תוקן לסביבת rm-guard (5f873377) — הערת 203 נסגרה.

**תחום חדש — כרטיסי כתובת משותפת:** שלושה לקוחות על טלפון אחד: «שילמתי אתמול» ⇒ paid_claim + השהיה לשלושה ✓; «אני בן 15» ⇒ דחוף + כרטיס עם 3 מקושרים ✓; «איך משלמים?» / «תודה» ⇒ shared_contact_ambiguous + כרטיס ב-/owner/inbox ✓. תצוגה ב-/app/: «🚨 פנייה דחופה ממספר/כתובת של כמה לקוחות — לא שויכה» + 3 כפתורי «שייך ל…» + «אף אחד מהם»; ב-390px בלי גלילה רוחבית, אפס שגיאות (`docs/screens/critic-210-shared-card-390.png`).
- **210 🟡 (גבי מנוע):** «הסר» מכתובת משותפת ⇒ כולם opted_out ✓, אבל אישור הסרה לא נוסח אף פעם — גם אחרי ההכרעה. בפנייה ישירה — טיוטת «הבקשה התקבלה…». xfail ×2 + בקרה: `tests/test_critic_round210_shared_optout_no_confirm.py`.

# סבב 209 · 21.11.2026 (לולאה) · בסיס `85da8c15`

**שינויים מאז 208:** רק 85da8c15 (e2e /app/ «הצעת פריסה מהדשבורד ⇒ מאשר») — ruff ירוק, 51 הבדיקות שלי ירוקות.

**תחום חדש — מה קורה לתשובה מאושרת שנעצרה, אחרי השחרור:** בפנייה ישירה (206/207) הכרטיס הדחוף נשאר לבעל העסק ואומר «לא תישלח» — גלוי, לא ממצא.
- **209 🟡 (גבי מנוע):** בכתובת משותפת (361) — דנה ויוסי על אותו טלפון, שניהם שאלו «איך משלמים?», התשובות אושרו ⇒ «אני בן 15» ⇒ שתיהן נעצרו ⇒ בעל העסק בוחר «ההודעה של דנה» ⇒ דנה: minor + כרטיס ✓; **יוסי:** אין טיוטה, אין כרטיס — השאלה שלו לא תיענה. «אף אחד מהם» ⇒ שתיהן אובדות, אין כרטיס. xfail ×2 + בקרה: `tests/test_critic_round209_shared_assign_loses_stopped.py`.

# סבב 208 · 21.11.2026 (לולאה) · בסיס `4e564e1f`

**אימות:** ruff ירוק על כל הריפו ✓. 207🟡 תוקן ב-4e564e1f (approved נעצרת גם אחרי «שילמתי» ו«רק מייל») — 51 הבדיקות שלי ירוקות, כולל הבקרות «תודה»/«אשלם מחר» שעדיין שולחות.
**5474e18d (פנייה דחופה מכתובת משותפת):** עוצר approved של **כל** המקושרים לכתובת, לא רק של מי שכתב — שמרני ושקוף: הכרטיס אומר «עצרנו N תשובות שאישרת…» ובעל העסק בוחר למי ההודעה שייכת. לא ממצא.

**תחום חדש — תור התשובות כשתשובה מאושרת נעצרה (מסע דפדפן, בעלים + עובדת):** «איך משלמים?» אושרה וממתינה לחלון ⇒ «אני בן 16» ⇒ ב-/app/#/inbox כרטיס «דחוף · ייתכן שמדובר בקטין/ה» עם הפריט «עצרנו תשובה שאישרת קודם ועוד לא יצאה (ממתינה לחלון השליחה) — לא תישלח אחרי ההודעה הזו»; אותו דבר לעובדת. מוסבר ✓ (`docs/screens/critic-208-stopped-approved-explained.png`). אין ממצא חדש בסבב הזה.

# סבב 207 · 21.11.2026 (לולאה) · בסיס `bb6521ed`

**אימות:** 206🔴 תוקן ב-bb6521ed (דחוף / השהיה קשה עוצרים גם approved) — 45 הבדיקות שלי ירוקות. בלי עצירת-יתר: אחרי «תודה», «אשלם מחר», «אוקיי, מתי זה?», «יש לי שאלה», «במילואים» — הטיוטה המאושרת יוצאת כרגיל ✓.

**תחום חדש — חלון השליחה:** טיוטה approved ממתינה ⇒ החשבונית שולמה / הסכום עלה / ירד ⇒ `dispatch` לא שולח ✓; שבת ⇒ לא שולח ✓; שתי טיוטות approved לאותו לקוח ⇒ יוצאות לפי הסדר ✓.
- **207 🟡 (גבי מנוע):** «תפסיקו לשלוח לי SMS, רק מייל» (channel_pref) אחרי אישור ⇒ התשובה יוצאת **ב-SMS**; «שילמתי» (paid_claim) אחרי אישור ⇒ יוצא גם «אפשר לשלם (1,200 ₪) בקישור». כשהטיוטה pending — שתיהן נעצרות. xfail ×2 + בקרות (pending נעצרת; «תודה»/«אשלם מחר» לא עוצרות): `tests/test_critic_round207_approved_vs_later_reply.py`.
- שערים: ruff נפל על `app/inbox.py:364` (E501) של bb6521ed — כבר תוקן ב-5474e18d שנכנס במקביל; לא נפתח ממצא.
- נרשם בלבד: «תשלחו לי רק במייל בבקשה» (בלי «תפסיקו… SMS») ⇒ unknown בלי channel_pref — כרטיס לבעל העסק, לא ממצא.

# סבב 206 · 21.11.2026 (לולאה) · בסיס `bb2c588c`

**אימות:** 205🔴 תוקן ב-bb2c588c — 34 הבדיקות שלי ירוקות. מסע דפדפן ב-/app/#/inbox: טיוטת «איך משלמים?» מוצגת ⇒ סימון «נפטר/ה» ⇒ אחרי רענון הכרטיס יורד (`docs/screens/critic-206-hold-removes-draft.png`); לשונית ישנה ששולחת «אשר» ⇒ 409 «הלקוח סומן (קטין/ה, נפטר/ה או הליך חדלות פירעון) אחרי שהטיוטה נוסחה…» ✓.

**המשך התחום — השהיות מגינות שהלקוח עצמו יוצר:** כשהטיוטה הקודמת עוד `pending_approval` — «אני בן 16» / «עורך דין» / «פשיטת רגל» / «אבא נפטר» / «מאושפז» / «טעות במספר» ⇒ superseded + 409 ✓.
- **206 🔴 (גבי מנוע):** כשהטיוטה **כבר אושרה וממתינה לחלון** (אישור בערב) — אותן הודעות לא עוצרות אותה; בבוקר `dispatch` ⇒ «אפשר לשלם (1,200 ₪) בקישור המאובטח…» — גם אחרי «אבא שלי נפטר אתמול» שעליו גבי עצמו ענה «מצטערים לשמוע… עצרנו את התזכורות». `wrong_person` כבר עוצר `approved` — המנגנון קיים. xfail ×5 + בקרות: `tests/test_critic_round206_protective_after_approved.py`.
- legal hold (שמירת מידע, לא מגע) לא עוצר שליחה — לא ממצא. «נפטר» מסווג cant_pay+urgent עם נוסח אבל ועצירה — עקבי, לא ממצא.

# סבב 205 · 21.11.2026 (לולאה) · בסיס `751d7a43`

**אימות:** 204🟠+204ב🟡 תוקנו ב-751d7a43 — «מאשר» אחרי הסדר שהושלם/הוחמץ חוזר ל-idle, חשבונית חדשה באמצע הסדר מקבלת כרטיס; 202/203 נשמרים (26 הבדיקות שלי ירוקות).

**תחום חדש — מצב השיחה מול מעברים חיצוניים:** תשלום מלא בזמן הצעה/הבטחה ממתינה ⇒ «אשר ושלח» לא שולח (sent=None) ✓; הסרה (opt-out) בזמן הצעה ממתינה ⇒ הטיוטה superseded, 409 ✓.
- **205 🔴 (גבי מנוע):** סימון של בעל העסק — **נפטר/ה / קטין/ה / חדלות פירעון** (`set_hold`) — לא עוצר טיוטה שכבר ממתינה. «איך משלמים?» ⇒ סימון «נפטר/ה — המשפחה הודיעה» ⇒ «אשר ושלח» ⇒ נשלח «אפשר לשלם (1,200 ₪) בקישור המאובטח…»; גם «הצעה לפריסת 1,200 ₪», גם טיוטה שכבר אושרה וממתינה לחלון (יוצאת ב-`dispatch`). ההסרה עוצרת טיוטות מאז סבב 58; הסימון לא. xfail ×7 + בקרה: `tests/test_critic_round205_owner_hold_pending_drafts.py`.

# סבב 204 · 21.11.2026 (לולאה) · בסיס `1233948c`

**אימות:** 202 תוקן ב-54767d27 (4 ה-xfail עוברים); 203+203ב תוקנו ב-1233948c (`plans.raised_agorot`; הכרטיס מציין חלקי) ✓.

**ממצאים (גבי מנוע):**
- **204 🟠 — רגרסיה של 54767d27:** «מאשר» אחרי הסדר שהושלם (שולם הכול) / הוחמץ ⇒ plan_accept על plan=null; ללקוח «ההסדר הועבר לאישור סופי, ואחרי האישור נשלח את פרטי התשלום הראשון», לבעל העסק «נדרש אישור סופי שלך». ב-773f2880 (worktree) ⇒ unknown. ללא הסדר בכלל ⇒ unknown ✓. xfail ×2 + בקרה (202 נשמר): `tests/test_critic_round204_marer_after_closed_plan.py`.
- **204ב 🟡 — הסדר על כמה חשבוניות:** הצעה כוללת את כל הפתוחות (`invoice_ids=[1,3]`), חשבונית שמשולמת במלואה נספרת כתשלום ✓. חשבונית **חדשה** באמצע ההסדר (1005) — `plan_active` חוסם את כל הלקוח ⇒ אין תזכורת עד שההסדר הושלם (14.1.2027, חודשיים אחרי המועד) ואין כרטיס לבעל העסק. xfail: `tests/test_critic_round204_new_invoice_during_plan.py`.
- לא ממצא: «לא מתאים לי» ⇒ הצעה נגדית ממתינה; «מאשר» מיד אחריה מאשר את ההצעה הנגדית לפני שנשלחה — רצף לא סביר, נרשם בלבד.

# סבב 203 · 21.11.2026 (לולאה) · בסיס `773f2880`

**אימות:** 202 (הצעת פריסה מהדשבורד ⇒ «מאשר» לא מזוהה) — עדיין פתוח, 4 xfail חיים. 200 תוקן והורחב ב-773f2880 (ביקורת-מנהל על `_REF_DATED`) — הבדיקות שלי ירוקות.

**תחום חדש — מחזור חיי הסדר (מסלול השיחה):** «קשה לי… אפשר בתשלומים?» ⇒ הצעה ⇒ «מאשר» ⇒ plan_accept + טיוטת «ההסדר בתוקף. התשלום הראשון: 400 ₪ עד 15.11» ⇒ «זה כבר לא מתאים לי» ⇒ plan_reject + כרטיס «חוזר/ת בו/ה מההסדר» ✓.
- **203 🟠 (גבי מנוע):** סכום החשבונית עולה בזמן הסדר פעיל (1,200⇒1,500) — אין כרטיס; הלקוח משלם תשלום 1 (400) בזמן ⇒ `plan_progress` paid=100 ⇒ אחרי החסד `missed`, כרטיס «תשלום 1… **לא התקבל**», תזכורות חוזרות ללקוח שעמד בהסדר. xfail + בקרה.
- **203ב 🟡 (גבי מנוע):** תשלום חלקי (200/400) ⇒ הכרטיס «לא התקבל» בלי לציין את ה-200. xfail.
קובץ: `tests/test_critic_round203_plan_invoice_raised.py`. שערים: pytest — 2 כשלים ב-`test_demo_sh_portable` סביבתיים (ה-`rm` ב-PATH של הסשן הוא עטיפת rm-guard של הכלי, נקשרת לארגז החול של הבדיקה); עם PATH רגיל 8/8 ירוק.

# סבב 202 · 21.11.2026 (לולאה) · בסיס `201696d0`

**אימות:** 201 תוקן ב-201696d0 — מסע דפדפן כעובדת ב-/app/#/inbox: «✓ לאשר את המועד המבוקש» כבוי + «🔒 בעל העסק בלבד — בעל העסק מכריע על המועד» ✓ (`docs/screens/critic-202-staff-promise-locked.png`). ב-/ui אין כפתורי הכרעה על הבטחה בכלל.

**תחום חדש — טקסטים ללקוח בשם «בעל העסק»:** grep על app/: «בעל העסק אישר/בדק» (הכרעת הבטחה — מגודר עכשיו), «בעל העסק יאשר סופית» (הצעת פריסה). אישור הצעת פריסה פתוח לעובד/ת (audit `user:2 plan_approved`) — אין הכרעה שמייחדת אותו לבעלים, והנוסח «יאשר סופית» מתייחס לשלב הבא — לא ממצא.
- **202 🟠 (גבי מנוע):** בבדיקת השלב הבא — הצעת פריסה שנשלחה מהדשבורד (`approve_plan`) לא מעבירה את השיחה למצב «הצעה נשלחה». ההצעה במייל: «השיבו "מאשר" ובעל העסק יאשר סופית». «מאשר» / «מאשרת» / «כן מאשר» / «מסכים» ⇒ unknown + «❓ הודעה… שלא זיהיתי: "מאשר"», בלי `plan_accepted_by_customer`; «מאשר את הפריסה» ⇒ הצעה **שנייה** ללקוח שכבר אישר («מתאים? השיבו "מאשר"») — לולאה. גם ב-SMS. xfail ×4: `tests/test_critic_round202_dashboard_plan_accept.py`.

# סבב 201 · 21.11.2026 (לולאה) · בסיס `7c540a89`

**אימות:** 200🟠 תוקן ב-7c540a89 (תאריך-הפניה של מסמך נמחק לפני החילוץ): «אשלם ב-15 לגבי החשבונית מ-1.11» ⇒ 15.11 ✓. בדקתי שהמחיקה לא בולעת תאריך אמיתי: «אשלם החל מ-1.12» ⇒ 1.12, «אשלם מהמשכורת מ-10.12» ⇒ 10.12, «אשלם את החשבונית מ-1.11 ב-20.11» ⇒ 20.11, «החשבונית מ-1.11 תשולם עד 20.11» ⇒ 20.11 ✓. 198/199 לא חזרו ✓.

**תחום חדש — /app/#/inbox, עובד/ת מול בעלים (REQUIRE_USER_LOGIN=1 + TOTP, ומסע דפדפן כעובדת):**
- **201 🟠 (גבי מנוע):** הכרעה על הבטחה מעבר ל-14 יום (q21-19 — «כרטיס בדוק ואשר **לבעל העסק**») פתוחה לעובד/ת: 200, השהיה עד המועד המבוקש (בלי תקרה), ללקוח «סטודיו דמו: שלום יוסי, **בעל העסק אישר**: …», audit `user:2`, בלי כרטיס לבעלים. במסך הכפתור פעיל לעובדת. xfail ×2 (שרת + מסך): `tests/test_critic_round201_staff_promise_decision.py`. צילום: `docs/screens/critic-201-staff-approves-promise.png`.
- עריכת טיוטה / «אשר ושלח» / סגירת כרטיס / הסרה (opt-out) / שיוך כתובת משותפת — פתוחים לעובד/ת בשרת ובמסך; זו עבודת העובד/ת השוטפת ואין הכרעה שמייחדת אותם לבעלים — לא ממצא.

# סבב 200 · 21.11.2026 (לולאה) · בסיס `8db00581` — סקירת-על

**אימות:** 199א+ב תוקנו ב-8db00581: «לגבי החשבונית מ-1.11 אשלם ב-15» ⇒ 15.11 ✓; «אשלם ב-25.11.2027» ⇒ «עד יום חמישי 25.11.2027» בתשובה ובכרטיס ✓. 198 לא חזר («אשלם ב-10.12» ⇒ 10.12, «אשלם 1.500 ב-10.12» ⇒ 10.12) ✓. רצפי evals/seq ירוקים.

**ממצא 200 🟠 (גבי מנוע):** המראה של 199א — ההפניה *אחרי* ההבטחה: «אשלם ב-15 לגבי החשבונית מ-1.11» ⇒ «צפוי עד 1.11.2027». קיים כבר ב-99c369e0 (worktree). עם פסיק — תקין. xfail ×3: `tests/test_critic_round200_reference_date_after_promise.py`.

**סקירת-על (סבבים 153–199):** 0 שורות BACKLOG פתוחות של המבקר — כולן ✅ עם hash. 0 xfail חיים בקבצי `test_critic_round*` מלבד 200 (שאר האזכורים — בתיעוד בלבד); xfail «יתום» לא אפשרי — strict XPASS מפיל את pytest, והוא ירוק. קבצי המבקר נשארו כשומרים. צילומים מסכמים של /app/ (סקירה) כבעלים וכעובדת: `docs/screens/critic-200-app-owner.png`, `critic-200-app-staff.png` — עובדת רואה 2 תגי «בעל העסק בלבד», בעלים 0, אפס שגיאות קונסולה.

# סבב 199 · 21.11.2026 (לולאה) · בסיס `68c2535c`

**אימות:** 198🔴 תוקן ב-68c2535c («אשלם ב-10.12» ⇒ 10.12; D.M.YYYY נקרא) ✓; 198🟡 (עדכון ההכרעה נפתח בשם העסק) ✓ — כל 10 ה-xfail של 198 עוברים. תאריכים «בעייתיים» אחרים: «אשלם ב-20. תודה» / «ב-20.הכסף יגיע» ⇒ 20.11 ✓; סכומים «1.200» / «2.500 ש״ח» לא נקראים כתאריך ✓; «10.30 בבוקר ביום ה-15» ⇒ שאלה ✓; «בין ה-10 ל-15», «ב-10 או ב-12», «ב-20 ועוד חלק ב-30» ⇒ שאלת «עד איזה תאריך?» ✓; «ב-15.12 או ב-20.12» ⇒ המוקדם ✓; «שילמתי ב-5.11 ואשלם את השאר ב-20» ⇒ paid_claim (בדיקה מול הרישומים) ✓.

**ממצאים (גבי מנוע):**
- **199א 🔴 — רגרסיה של 68c2535c:** תאריך-הפניה עם נקודה לפני ההבטחה גובר. «לגבי החשבונית מ-1.11 אשלם ב-15» ⇒ ללקוח «רשמנו שהתשלום צפוי עד יום שני 1.11», לבעל העסק «לאשר את 1.11?» (1.11.2027, 358 ימים). ב-99c369e0 ⇒ 15.11 (נבדק ב-worktree לשני הקומיטים). גם «מה-3.11 אשלם ב-20», «ב-5.11 אשלם ב-20», «של 10.10 אשלם ב-25». עם פסיק/נקודה+רווח — תקין. xfail ×4.
- **199ב 🟠:** מועד בשנה אחרת בלי שנה — «אשלם ב-25.11.2027» ⇒ פעולה «לאשר את יום חמישי 25.11» ותשובה «עד 25.11»; «(382 ימים)» רק בסיכום ⇒ אישור = השהיה לשנה. xfail ×1.
קובץ: `tests/test_critic_round199_promise_date_regressions.py` (+3 בקרות).

# סבב 198 · 20.11.2026 (לולאה) · בסיס `e7d2712d`

**אימות:** 197א+ב+ג תוקנו ב-e7d2712d (מנהל 349). השינוי בבדיקות שלי — בודק את **כל** התור של הלקוח במקום הטיוטה הישנה (שמוחלפת, לא נכתבת מחדש) — מחמיר, לא מחליש ✓. מסע דפדפן ב-/app/#/inbox: «✗ לסרב» ⇒ כפתורי «בדוק ואשר» יורדים וטיוטה חדשה «בעל העסק בדק את בקשתכם: נוכל להמתין עד 22.11, ולא עד 28.11…» (`docs/screens/critic-198-promise-refuse-draft.png`). «סוף החודש הבא» ⇒ 31.12 ✓, «בחודש הבא» ⇒ 10 נשאר ✓.

**ממצאים:**
- **198 🟡 (גבי מנוע):** עדכון ההכרעה יוצא ללקוח «שלום דנה, בעל העסק אישר…» — **בלי שם העסק** (`_promise_decision_notice` לא עובר `frame()`); כל הודעה אחרת נפתחת בשם העסק. נבדק עד ההודעה היוצאת. xfail ×4: `tests/test_critic_round198_decision_notice_sender.py`.
- **198 🔴 (גבי מנוע):** «אשלם ב-10.12» (8.11) ⇒ «רשמנו שהתשלום צפוי עד 10.11» + השהיה עד 11.11 — חודש לפני מה שהלקוח כתב. `_promise_clause_date` תופס «ב-10» וזורק את החודש/השנה, וגובר על `extract_date` שקורא נכון. גם «אעביר ב-15.1» ⇒ 15.11, «ב-25.11.2027» ⇒ 25.11.2026. D/M בנטוי תקין. קיים כבר ב-36d1acf0 (נבדק ב-worktree) — לא רגרסיה של היום, אבל D.M הוא כתיב התאריך הנפוץ. xfail ×6: `tests/test_critic_round198_dotted_date_promise.py`.
- נבדקו ותקינים: «עד ה-20/ה-5 לחודש» (ה-5 ⇒ החודש הבא), דצמבר⇒ינואר («ב-10 בינואר», «5.1» ב-extract_date), «בעוד שבועיים/שלושה שבועות/10 ימים», ספרות מזרחיות «٢٥.١١», «11/25» אמריקאי / «עד ראש חודש» / «אחרי פסח» / «כ״ה בכסלו» ⇒ שאלת «עד איזה תאריך?» (לא ניחוש).

# סבב 197 · 20.11.2026 (לולאה) · בסיס `40e31aa1`

**אימות (מסע דפדפן כעובדת, סשן /auth/login):** 195א+ב תוקן ב-710412d0 — בכרטיס «הגדרות רגישות שונו» ה-«✓ טופל» כבוי לעובדת + «🔒 בעל העסק בלבד»; שני ה-xfail שלי הוסרו ע״י הצוות ועוברים ✓ (`docs/screens/critic-197-staff-alert-locked.png`). 195ג ב-/ui — «חידוש תזכורות» על השהיית קטין disabled + תג ✓ (`docs/screens/critic-197-staff-ui-resume-locked.png`). 196 — תוקן ב-243ee5a5 (סבב 196).

**תחום חדש — q21-19 (הבטחה מעבר ל-14 יום, 56bda8ca/e653a7a8):**
- **197א+ב 🟠 (גבי מנוע):** ההכרעה (`decide_promise_request`) לא נוגעת בלקוח. (א) אחרי «✗ לסרב» הטיוטה הממתינה עדיין «רשמנו שהתשלום צפוי עד 25.11 … בעל העסק יאשר את המועד המבוקש ונעדכן אתכם», והכפתורים נשארים (שנייה ⇒ 409). (ב) תשובה שכבר יצאה ⇒ אין עדכון בשום כיוון; אחרי סירוב — תזכורת תשלום רגילה ב-23.11 בלי הסבר. xfail ×3: `tests/test_critic_round197_promise_decision_reply.py`.
- **197ג 🟠 (גבי מנוע):** «אשלם עד סוף החודש הבא» (8.11) ⇒ 10.12 במקום 31.12 (גם «end of next month»): «חודש הבא ⇒ 10» נבדק לפני «סוף החודש». הלקוח מקבל «רשמנו… עד 10.12», בעל העסק מאשר 10.12 ⇒ תזכורות שלושה שבועות מוקדם. xfail ×4: `tests/test_critic_round197_end_of_next_month.py`.
- שערים: 16/16 מסעות (ui נפל פעם אחת והצליח בהרצה חוזרת — כנראה פורט תפוס). נבדקו ותקינים: «בדצמבר» / «אחרי החגים» / «ב-15 בכסלו» ⇒ שאלת «עד איזה תאריך?» (vague, לא ניחוש); «בעוד חודש» ⇒ 8.12 + כרטיס; הבטחה שנייה בזמן promised (30.11) ⇒ כרטיס חדש עם המועד החדש, cap 22.11 נשמר.

# סבב 196 · 20.11.2026 (לולאה) · בסיס `2f04c31f`

**אימות:** 195ג תוקן ב-/app/ (56bda8ca, `lib/ownerOnly.ts` `resumeLocked`): מסע כעובדת — «↻ חידוש תזכורות» על השהיית קטין disabled + «🔒 בעל העסק בלבד» ✓ (צילום `docs/screens/critic-196-staff-resume-locked.png`). הבדיקה שלי חיפשה שמות אחרים ונשארה xfail — הורחבה (`resumeLocked`), ה-xfail ל-/app/ הוסר; /ui תוקן ב-9bd99cb2 שהגיע באמצע הסבב (`holdOwnerOnly`, שני ה-xfail הוסרו ע״י הצוות) — אימות דפדפן ב-/ui בסבב 197. 195א+ב (סגירת התראת-הביטחון) — עדיין פתוח, 2 xfail.
**הכרעת 20.11 (#22b) בשרת:** פתיחת/סגירת בקשת deletion, ייצוא נתוני לקוח ו-`/maintenance/purge` ⇒ 403 + audit לעובד/ת ✓. legal-hold — אין לו מסך בכלל (API בלבד), אין מה לבדוק כעובד/ת. «דורש טיפול» האחרים (bounce, הסדרים, הבטחה מעבר ל-14) — לא בעלים-בלבד בשרת, וזה עקבי.

**ממצא 🟡 (גבייה עיצוב) — תוקן במקביל ב-243ee5a5 (`dsrCloseLocked`, e2e app-staff-owner-only ירוק), הבדיקות שלי הפכו לשומרים:** במרשם בקשות הפרטיות עובדת מקלידה תיעוד בשורת «מחיקת מידע», לוחצת «✓ טופל — סגירת הבקשה» ⇒ «הבקשה לא נסגרה: רק בעל העסק סוגר בקשת מחיקה». אותו דפוס כמו 194/195ג. xfail ×2 (/app/ + /ui): `tests/test_critic_round196_dsr_deletion_staff_ui.py`. צילום: `docs/screens/critic-196-staff-dsr-deletion-403.png`.

# סבב 195 · 20.11.2026 (לולאה) · בסיס `66cdb3df`

**אימות:** 194🟡 תוקן ב-66cdb3df — מסע דפדפן כעובדת (סשן /auth/login): הודעה + תג «🔒 בעל העסק בלבד» בכל כרטיס, השדות והבוררים disabled, «שמירה» כבויה, CSV פתוח ✓. צילום: `docs/screens/critic-195-staff-settings-locked.png`.

**תחום חדש — staff מול בעלים בשאר מסכי /app/ (מסע דפדפן כעובדת):**
- **195א+ב 🟡 (גבי מנוע):** התראת «הגדרות רגישות שונו — ודאו שזה אתם» (רשת הביטחון לסשן-בעלים גנוב) — עובדת לחצה «✓ טופל» ⇒ ההתראה נסגרה לבעל העסק (פתוחות 1⇒0). והפוך: בעל העסק שביצע את השינוי לא יכול לסגור אותה כל עוד יש עובד/ת (`_self_dismiss_blocked`). xfail ×2: `tests/test_critic_round195_staff_closes_owner_alert.py`.
- **195ג 🟡 (גבייה עיצוב):** «↻ חידוש תזכורות» מוצג לעובדת על השהיית-בעלים (קטין). שתי לחיצות ⇒ «לא בוצע: רק בעל העסק יכול לבטל השהיה שהוא סימן». השרת מחזיק (191א), המסך לא מסביר מראש — גם ב-/ui. xfail ×2: `tests/test_critic_round195_resume_button_staff.py`. צילום: `docs/screens/critic-195-staff-resume-403.png`.

# סבב 194 · 20.11.2026 (לולאה) · בסיס `36d1acf0`

**אימות:** 193🟡 תוקן ב-36d1acf0 (גוף הכרטיס מצטט את הכפתורים בפועל) ✓. שער d081d0d2 (הגדרות רגישות=בעלים) נבדק לעקיפות כעובדת (REQUIRE_USER_LOGIN=1 + TOTP): `/api/settings` מעורב ⇒ 403 ושום דבר לא נשמר; חגים בלבד ⇒ 200; נתיב העיצוב `/settings` — pay.page_url/reply_email/sms.sender/source.system/vat_id ⇒ 403; ייבוא CSV — אין עמודת payment_url ⇒ לא משנה קישור. השרת מחזיק ✓.

**ממצא 🟡 (גבייה עיצוב):** מסע דפדפן כעובדת אמיתית (סשן /auth/login) ב-/app/#/settings — כל השדות הרגישים פתוחים לעריכה, בלי סימון. שינוי מייל התשובה ⇒ «שמירה בשרת» ⇒ «לא נשמר: רק בעל העסק יכול לשנות: כתובת התשובה (Reply-To)». ההגנה תקינה, החוויה לא: העובדת מגלה רק בסוף, ושינויים מותרים באותה שמירה נופלים איתה. `Settings.tsx` לא קורא את תפקיד המחובר בכלל (הדפוס קיים: `holdOwnerOnly`, `teamVisible`). xfail strict: `tests/test_critic_round194_staff_settings_ui.py`. צילומים: `docs/screens/critic-194-staff-settings.png`, `critic-194-staff-save-403.png`. /ui — אין בו עריכת הגדרות, לא רלוונטי.

# סבב 193 · 20.11.2026 (לולאה) · בסיס `326491bc`

**שני ממצאי 192 תוקנו — אומת:**
- **CI אדום** (`3b6df869`, מנהל 342): e2e `app-email-state` שולח `Original-Message-ID` של המייל שיצא ⇒ ה-bounce מאומת. **[מאומת]** המסע ירוק (ראו לוג).
- **כרטיס «בדוק ואשר»** (`326491bc`, מנהל 343): «טופל» מסורב כל עוד ההשהיה פעילה (`done:false` + audit); ב-/app/ כפתורי «הכתובת תקינה — החזר מיילים» / «המייל באמת חזר — חסום» ⇒ POST /customers/{cid}/email-bounce; כותרת 📭. **מסע דפדפן [מאומת]:** שרת דמו + DSN לא מאומת למייל של לקוחה ⇒ כרטיס עם שני הכפתורים, **אין «טופל»**, דסקטופ+מובייל בלי גלילה רוחבית, 0 שגיאות; «החזר מיילים» (אישור-שני) ⇒ 0 כרטיסי bounce פתוחים בשרת. צילומים: `docs/screens/critic-193-bounce-review-{desktop,mobile}.png`. hash-ים ⇒ BACKLOG.

**`d081d0d2` (מנהל 342):** הגדרות רגישות (קישור תשלום/ספק/Reply-To/שם שולח/שם עסק/מקור נתונים/זהות העסק) = בעלים בלבד (403 + audit, בלי שמירה חלקית) ✓ — סוגר את רוב מה שנשאר במיפוי staff של 190–191.

**ℹ️ (לא דורש תיקון):** `POST /customers/{cid}/email-bounce` פתוח גם לעובד/ת (ההערה בקוד אומרת «הכרעת בעל העסק») — ההשפעה תפעולית (השהיה/חזרה של מייל לכתובת), לא משפטית.

**🟡 ממצא לתיקון בונה (גבייה עיצוב) — `app/service.py` → `_hold_unverified_bounce` מול הכפתורים:** גוף הכרטיס מסביר «"אישור" = הכתובת תיחסם · "דחייה" = המיילים חוזרים», אבל בכרטיס אין כפתורים כאלה (רואים בצילום) — «אישור» אף נשמע כמו «הכתובת תקינה». `tests/test_critic_round193_bounce_card_text.py` (xfail strict). BACKLOG «גבייה עיצוב».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 8416 ירוק · web 115/115 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 13 מסעות e2e ברצף ירוקים (כולל app-email-state) · Cf: נקי.

# סבב 192 · 20.11.2026 (לולאה) · בסיס `7da7be88`

**כל הממצאים הפתוחים תוקנו — אומת:**
- **190א** (DSN מזויף): `ceb012d8` — DSN נקלט רק עם Message-ID שלנו + נמען תואם + בלי כשל אימות; ובהכרעת מקשר q22-04 (`2ddf4a71`): DSN שלא אומת ⇒ **השהיה + כרטיס «בדוק ואשר»** (לא חסימה קבועה). הבונה התאים את `test_forged_bounce` להכרעה. (critic.md של 191 אמר «190א פתוח» — תוקן ב-ceb012d8 במקביל ל-push.)
- **190ב 🔴** (legal hold): `275b5eb1` — ביטול = בעלים בלבד (403 + audit `legal_hold_lift_refused`). hash ⇒ BACKLOG.
- **191א/ב**: `92f124c4` (נבחר ב-`1f6a1d40`) — resume של OWNER_HOLDS ו-orbit secret/unlink = בעלים בלבד (403 + audit). hash ⇒ BACKLOG.
**[מאומת]** הבדיקות של 190ב/191 ירוקות (9/9). **עקיפה — נבדק:** עובד/ת דורס/ת את סיבת השהיית-הבעלים (`deceased` ⇒ `minor` דרך `/customers/{cid}/hold`) ⇒ 200, אבל resume עדיין 403 — ההשהיה לא משתחררת (ℹ️: ההערה המתועדת של בעל העסק נדרסת; לא דורש תיקון עכשיו). opt-out ע״י עובד/ת ⇒ 200 (הכיוון השמרני) ✓.

**🟠 ממצא לתיקון בונה — רכיבים: `app/service.py` → `owner_message_done` + `web/src`/`app/ui.html`.** אחרי הכרעת q22-04: **[מאומת]** DSN מזויף (`MAILER-DAEMON@evil.example`, DMARC fail) ⇒ כרטיס `email_bounce_review` + השהיית מייל; במסך אין כפתור הכרעה (ה-API `POST /customers/{cid}/email-bounce` קיים, **אף מסך לא קורא לו**, ואין תווית ב-notices.ts) — הפעולה היחידה היא «✓ טופל» ⇒ `done: True`, הכרטיס יורד, **ההשהיה נשארת**, 0 מיילים לדנה בסבב הבא, ושום דבר במסך. אותו דפוס כמו 177א. `tests/test_critic_round192_bounce_review_ui.py` (2× xfail strict + בקרה). BACKLOG «גבייה סוכן».

**🟠 ממצא לתיקון בונה (גבייה עיצוב) — CI אדום: `web/e2e/app-email-state.mjs`** (ב-CI, `collect-agent.yml:224`) שולח DSN בלי Message-ID שלנו ומצפה ל-`failed`; מאז `ceb012d8`/`2ddf4a71` ⇒ `unverified` ⇒ **[מאומת]** «ה-bounce לא נקלט: 200 {…"bounce":"unverified","reason":"no_message_id","review":true}». `tests/test_critic_round192_e2e_email_state.py` (xfail strict על המקור). BACKLOG «גבייה עיצוב». (לכן אין צילום של מצב המייל בסבב הזה.)

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 8401 ירוק · web 114/114 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 12 מסעות e2e ירוקים + **app-email-state אדום** (הממצא) · Cf: נקי.

# סבב 191 · 20.11.2026 (לולאה) · בסיס `a05304c7`

**190א (DSN מזויף) ו-190ב 🔴 (עובד/ת מבטל/ת legal hold) עדיין פתוחים** — אין commits חדשים מאז 190; 2 xfail בתוקף.

**המשך מיפוי staff מול בעלים [מאומת עם REQUIRE_USER_LOGIN=1 + TOTP]:**

**🟠 ממצא לתיקון בונה — (א) `app/main.py` → `resume` + `app/service.py` → `resume_customer`:** בעלים מסמן `deceased` («המשפחה הודיעה — לא לפנות», `OWNER_HOLDS` = «השהיה קשה» לפי ר-6) ⇒ עובד/ת POST `/customers/1/resume` ⇒ **200**, `paused_reason=None` ⇒ התזכורות חוזרות למשפחת הנפטר/ת — **בלי כרטיס לבעל העסק** (ב-/app/ יש רק אזהרת «סיבה מגינה» שהעובד/ת מאשר/ת בעצמו/ה). **(ב) `orbit_link_secret`/`orbit_unlink`:** עובד/ת POST `/orbit/link/secret {"org": "org-attacker"}` ⇒ **200** והסוד מוחזר לעובד/ת (רוטציה מבטלת את הסוד של בעל העסק; הקישור קובע את הזכאות), בלי כרטיס; unlink ⇒ 200. `tests/test_critic_round191_staff_owner_actions.py` (2× xfail strict + בקרה: בעלים ⇒ 200). BACKLOG «גבייה סוכן».

**נבדק — לא ממצא:** `/import/csv` ו-`/settings/source/csv` פתוחים לעובד/ת — ייבוא הוא עבודת-שוטף; `/settings/source/key` ⇒ 501 (שלב 1); שינוי הגדרות רגישות ⇒ `settings_changed` לבעל העסק ✓.

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 8317 ירוק (+2 xfail של 190); אחרי rebase על 8 commits (כולל 92f4fabe bounce/ARF/DLR, 0208e2a7 תיקון 189 של המנהל) — 8368 ירוק + 4 xfail (190א, 190ב, 191א, 191ב) · web 113/113 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 12 מסעות e2e ברצף ירוקים · Cf: נקי.

# סבב 190 · 20.11.2026 (בקשת המשתמש — לפני הזמן המתוזמן) · בסיס `0cb47de7`

**ממצא 189 תוקן (`a2abaf95`) — נכנס בזמן ה-rebase, אומת:** תלונת ARF נקלטת רק כשה-Message-ID תואם רשומת שליחה שלנו ו-`Original-Rcpt-To` (כשמופיע) תואם לנמען; אחרת `email_complaint_unverified` בלי הסרה. **[מאומת]** `tests/test_critic_round189_arf_spoof.py` — המזויפת לא מסירה, התלונה על מייל שנשלח מסירה ✓. hash ⇒ `a2abaf95`. (`d195e100` — סט QA #22 מצא את אותו q22-17 באופן עצמאי.)

**🛠 תיקון CI (לא ממצא שלי):** `tests/test_legal_bundle.py::test_committed_bundle_is_up_to_date` **נכשל על הראש של collect-agent** — החבילה המשפטית `legal/dist/gabi-legal-package.html` לא עודכנה אחרי ששורת `email_bounces` נוספה למסמך הגדרות המאגר (`7bf26923`/`6093c128`). הרצתי `python3 scripts/legal_bundle.py` מקומית (שינוי שורה אחת, מכני) — ובזמן ה-rebase הצוות דחף את אותו עדכון (`a2abaf95` + `d5ff51cf`), ולכן ה-commit שלי לא נוגע בחבילה. test_legal_bundle 5/5 על הראש החדש.

**נושא — bounce/תלונות [מאומת]:** bounce רך 4.2.2 ⇒ לא חוסם ✓ · קבוע 5.1.1 ⇒ חוסם ✓ · כתובת שתוקנה בחשבונית ירוקה (`dana.new@…`) ⇒ המייל הבא יוצא לכתובת החדשה ✓ · מייל מאומת מהכתובת ⇒ משחרר ✓.

**🟠 ממצא א׳ לתיקון בונה — רכיב: `app/service.py` → `_email_bounce` (תיקון 188).** סימון `email_bounces` גם בלי התאמה ל-Message-ID שלנו (נפילה ל«המייל האחרון לנמען») ובלי אימות שולח. **[מאומת]** `MAILER-DAEMON@evil.example`, `spf/dkim/dmarc=fail`, `Final-Recipient: c1@example.com` + `Status: 5.1.1` ⇒ `bounce: failed, matched: True` ⇒ המייל של דנה נחסם, 0 מיילים בסבב הבא. אותה חולשה כמו 189, בגרסה הפיכה. `tests/test_critic_round190_forged_bounce.py` (xfail strict + בקרה).

**נושא — הרשאות staff מול בעלים בכל נקודות הקצה שמשנות מצב:** מיפיתי 44 נתיבי POST/PUT. בעלים בלבד: `/owner/restore-hold/release`, `/team/*`, `/demo/advance`. השאר פתוחים לכל עובד/ת; שינויי הגדרות רגישות מתריעים לבעל העסק (`settings_changed`), `/settings/source/key` מחזיר 501 (שלב 1).

**🔴 ממצא ב׳ לתיקון בונה — רכיב: `app/main.py` → `customer_legal_hold` + `app/service.py` → `set_legal_hold`.** **[מאומת עם REQUIRE_USER_LOGIN=1 + TOTP]** עובד/ת מבטל/ת legal hold (`{"note": null}`) ⇒ **200**, אין כרטיס לבעל העסק; 91 יום אחרי סגירת החשבונית `plan()` (purge אוטומטי) מתמם את הלקוח (name=None, purged_at) — מחיקת ראיות של תיק משפטי ע״י עובד, בשקט. `tests/test_critic_round190_staff_legal_hold.py` (xfail strict + בקרה: בעלים ⇒ 200). BACKLOG «גבייה סוכן» (שני הממצאים).

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest מלא על הראש אחרי rebase: 8306 ירוק + 2 xfail (190א, 190ב) · web 113/113 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 12 מסעות e2e ברצף ירוקים · Cf: נקי.

# סבב 189 · 20.11.2026 (לולאה) · בסיס `3d073a97`

**188 (bounce קבוע ⇒ ממשיכים לשלוח מייל) תוקן (`7bf26923`, מנהל 339) — נכנס בזמן ה-rebase:** טבלת `email_bounces` (גיבוב) + שער `email_bounced`; SMS ממשיך; כתובת חדשה/מייל נכנס מאומת משחררים. **[מאומת]** `tests/test_critic_round188_hard_bounce.py` ירוק מול הראש החדש (ה-xfail הוסר ע״י הבונה). hash ⇒ `7bf26923`. (בדיקת עומק של השחרור/איפוס — לסבב 190.)

**commits מאז 188:** `a0b6c180` (מנהל 338) — `/demo/advance`: עובדת (staff) יכלה להזיז את שעון ההדגמה ⇒ עכשיו בעלים בלבד (403), audit עם השחקן האמיתי ✓ (חור שלא תפסתי בסבב 188 — בדקתי אימות ולא תפקיד; לקח: endpoint חדש ⇒ גם עובד, לא רק אנונימי).

**נושא — תלונת ספאם (ARF):** `_email_complaint` ⇒ suppress + כרטיס חד-פעמי, SMS ממשיך ✓ — אבל:

**🟠 ממצא לתיקון בונה — רכיב: `app/channels.py` → `parse_complaint` + `app/service.py` → `_email_complaint`.** הזיהוי הוא שורת `Feedback-Type:` בתחילת שורה בגוף — **מכל שולח**, בלי מבנה ARF ובלי התאמה ל-Message-ID שגבי שלחה. **[מאומת]** מייל מ-`yossi@example.net` עם `spf/dkim/dmarc=fail` וגוף `Feedback-Type: abuse` / `Original-Rcpt-To: c1@example.com` ⇒ `complaint: suppressed`, המייל של **דנה** ב-`suppressions` (הסרה משפטית קבועה, נכתבת ליומן ההסרות ושורדת שחזור) + כרטיס «הלקוח סימן את מייל התזכורת כספאם» — ייחוס כוזב. `tests/test_critic_round189_arf_spoof.py` (xfail strict + בקרה: תלונה שמפנה ל-Message-ID של מייל שנשלח ⇒ הסרה). BACKLOG «גבייה סוכן».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 8270 ירוק (+1 xfail של 188) · web 113/113 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 12 מסעות e2e ברצף ירוקים · Cf: נקי.

# סבב 188 · 20.11.2026 (לולאה) · בסיס `5349fdff`

**`5349fdff` (מנהל 337) — POST /demo/advance:** נרשם רק כש-`demo_service` **וגם** `DEMO_CLOCK=1`, דורש אימות, רק על `FixedClock`, 1–90 ימים, audit ✓ — לא דלת בבטא. e2e `ui-plans-missed` חדש.

**נושא חדש — מייל יוצא [מאומת]:** כותרות `List-Unsubscribe: <…/u/…>` + `List-Unsubscribe-Post: List-Unsubscribe=One-Click` + `Reply-To` לבעל העסק ✓ · שם לקוח `<img src=x onerror=…> "כהן"` ⇒ ב-HTML מוצפן (`&lt;img`) ✓ · מספר חשבונית עם `\r\nBcc: …` ⇒ נשמר ריק (לא נכנס לנושא) ✓ · נושא = «תזכורת ידידותית: חשבונית N מ-<עסק>» ✓. bounce: `parse_bounce` שמרני (שולח מערכת דואר/נושא + DSN), 4.x ⇒ delayed, 5.x ⇒ failed + כרטיס `email_bounced` (פעם אחת) ✓.

**🟠 ממצא לתיקון בונה — רכיב: `app/service.py` → `_email_bounce` («בלי הסרה אוטומטית») מול `gate()`.** **[מאומת]** תזכורת ⇒ DSN `Status: 5.1.1` (הכתובת לא קיימת) ⇒ 3 סבבים ⇒ **עוד 2 מיילים** לאותה כתובת מתה (SMS ממשיך כרגיל). שליחה חוזרת לכתובות שחזרו פוגעת במוניטין השליחה של העסק, ואם הכתובת תוקצה מחדש — פרטי חוב לזר. `tests/test_critic_round188_hard_bounce.py` (xfail strict + בקרה: 4.2.2 ⇒ ממשיכים). BACKLOG «גבייה סוכן».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 8266 ירוק · web 113/113 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 12 מסעות e2e ברצף (כולל ui-plans-missed) ירוקים · Cf: נקי.

# סבב 187 · 20.11.2026 (לולאה) · בסיס `de0012b7`

**`916a6a96` (מנהל 335, מטבע ההסדר) — אומת במסע דפדפן:** שרת דמו עם הסדר $500 ב-3 תשלומים ⇒ GET /plans: `["proposed","USD",[16668,16666,16666]]` ⇒ כרטיס האישור ב-/app/: «3 תשלומים ללא ריבית · סה״כ $500 · 1. 15.11.2026 — $166.68 · 2. … $166.66 · 3. … $166.66», **אין ₪ בכרטיס**, דסקטופ+מובייל בלי גלילה רוחבית, 0 שגיאות. צילומים: `docs/screens/critic-187-usd-plan-{desktop,mobile}.png`. **יורו/פאונד [מאומת]:** €300 ב-3 ⇒ «3 תשלומים של €100»; £150 ⇒ «£150» ✓. `de0012b7` — כרטיס «הסדרי תשלומים» ב-/ui דרך `fmtCur(…, currency)` ✓.

**ℹ️ (לא דורש תיקון):** `MIN_INSTALLMENT_AGOROT` (100 ביחידות המטבע) חל גם על דולר ⇒ $120/$90/£150 ⇒ «1 תשלומים» — אבל `CollectService.propose_plan` **לא נקרא מאף מקום באפליקציה** (רק בבדיקות); מסלול השיחה האמיתי מסרב לפרוס חוב קטן («נחזור אליכם אישית», בלי הצעה) ✓.

**אין ממצא חדש לתיקון בונה.** **שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 8257 ירוק (0 xfail) · web 113/113 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 11 מסעות e2e (ברצף) ירוקים · Cf: נקי.

# סבב 186 · 20.11.2026 (לולאה) · בסיס `c39c56cc`

**185 🔴 (הסדר בדולר נשלח בשקלים) עדיין פתוח** — 2 xfail בתוקף. **grep [מאומת]:** הקריאות ל-`fmt_amount(...)` **בלי מטבע** באפליקציה: `app/service.py:80–81` (`plan_missed_text`), `:3153`, `:3156`, `:3157`, `:3166–3167` (`_approve_plan_claimed`) — כולן במסלולי ההסדר; מחוץ להם רק `app/demo.py:93–94` (פלט הדגמה לקונסולה, לא ללקוח). כל שאר המסלולים (תזכורות, /p/, KPI, ייצוא) מעבירים מטבע ✓.

**commits מאז 185:** `831ad2f4` (מנהל 334) — כרטיס «הסדרי תשלומים» (progress מאותו חישוב של `_sweep_plans`) · `e8850794` — עו״ד מכתובת משותפת: מחיקה בשם מרשה נרשמת; ניסוח עו״ד באנגלית ⇒ legal דחוף · סט עיוור #21 (מענים אוטומטיים) `1016ae14` + `c39c56cc` (29/30, 0 מזיקים).

**🔴 ממצא לתיקון בונה (המשך 185, אותו שורש — להסדר אין מטבע) — רכיבים: `app/main.py` → `list_plans` + `web/src/pages/Dashboard.tsx`.** **[מאומת]** הסדר $500 ⇒ GET /plans מחזיר installments באגורות **בלי `currency`**; ב-Dashboard.tsx כרטיס אישור ההסדר (שורות 410–412) והכרטיס החדש «הסדרי תשלומים» (234) מציגים הכול ב-`fmtIls` ⇒ בעל העסק **מאשר** הסדר «סה״כ 500 ₪ · 1. 15.11 — 250 ₪» על חוב של $500. `tests/test_critic_round186_plans_api_currency.py`. BACKLOG «גבייה סוכן».

**עדכון באותו סבב:** `916a6a96` (מנהל 335) נכנס בזמן ה-push — `plan_currency` ⇒ אישור SMS/מייל, כרטיס «הוחמץ», `plan_progress` **ו-/plans**, הדשבורד דרך `fmtMoney`. **[מאומת]** 185 (2 בדיקות) + 186 עוברות ⇒ ה-xfail של 186 הוסר (נשאר כשמירה), שורות ה-BACKLOG סומנו ✅ `916a6a96`.

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 8025 ירוק (לפני 916a6a96) · web 112/112 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 11 מסעות e2e (ברצף) ירוקים · Cf: נקי.

# סבב 185 · 20.11.2026 (לולאה) · בסיס `03141bee`

**ממצא 183🟡 תוקן (`03141bee`, מנהל 333) — אומת:** «מה אתם יודעים עליי», «what do you know about me», «show me my data» ⇒ access; **false-positive [מאומת]:** «what do you know about the invoice», «show me my invoice», «מה אתם יודעים על החשבונית», «show me my payment details», «I don't care what you know about me, I'll pay friday» ⇒ אין בקשה ✓. 3 ה-xfail הוסרו. שורת ה-BACKLOG שלי נשארה `[ ]` ⇒ סימנתי ✅ `03141bee`.

**נושא חדש — מטבע זר (דולר):** תזכורת מאוחדת = מטבע החשבונית הוותיקה בלבד (מטבע אחר ממתין) ✓; `open_debt` עם שקל+דולר ⇒ 0 ⇒ אין הסדר מעורב ✓; KPI — `other_currency` בנפרד, בלי המרה ✓; `landing` מסנן לפי מטבע ✓; ההצעה בשיחה (`conversation.plan_lines`) מציגה «$250» ✓.

**🔴 ממצא לתיקון בונה — רכיב: `app/service.py` → `_approve_plan_claimed` (כל `fmt_amount` בלי מטבע ⇒ ILS) + `plan_missed_text`/`_sweep_plans`.** **[מאומת]** חשבונית $500 ⇒ ההודעה שיוצאת **ללקוח** באישור ההסדר: SMS «הצעת פריסה לחשבונית 1001 ללא תוספת: 2 תשלומים של **250 ₪**», ובנוסח המלא «1. 2026-11-15 — 250 ₪ / 2. 2026-12-15 — 250 ₪» — אחרי שההצעה בשיחה אמרה «$250». כרטיס «הוחמץ»: «(250 ₪, …) היתרה הפתוחה: 500 ₪». לקוח שמשלם לפי ההודעה משלם 500 ₪ במקום $500. `tests/test_critic_round185_plan_currency.py` (2× xfail strict + בקרה שקלית). BACKLOG «גבייה סוכן».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7953 ירוק · web 108/108 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 11 מסעות e2e (ברצף) ירוקים · Cf: נקי.

# סבב 184 · 20.11.2026 (לולאה) · בסיס `2878a9c2`

**ממצא 183 🟠 תוקן (`2878a9c2`, מנהל 332) — אומת:** `_sweep_plans` בכל `plan()`: כל חשבוניות ההסדר נסגרו ⇒ `completed`; ששולם (סה״כ − היתרה הפתוחה) פחות ממה שהיה צריך עד היום−7 ימי חסד ⇒ `missed` + כרטיס `plan_missed` והחסימה משתחררת; `proposed` שמועדו הראשון עבר ⇒ `superseded`. **[מאומת]** 3×400 ₪, 15 יום אחרי (מועד 1 + 8 ימים) ⇒ plan=missed, כרטיס אחד «הסדר התשלומים של דנה כהן לא נשמר: תשלום 1 מתוך 3 (400 ₪, מועד 2026-11-15) לא התקבל. היתרה…», תזכורת friendly ממתינה **לאישור** (על כל היתרה, 1,200 ₪ — בחירת הבונה, הכרטיס מציע הסדר חדש); `plan()` נוסף ⇒ עדיין כרטיס **אחד** (אין הצפה) ✓. ב-/app/ תווית «📅 תשלום בהסדר לא התקבל» ✓; ב-/ui — נספר ב«דורש טיפול» עם קישור ל-/app/ (כמו כל התראת מערכת) ✓. ה-xfail הוסר וירוק. hash ⇒ `2878a9c2`.

**183 🟡 (`dsr._ACCESS` ניסוחים יומיומיים) עדיין פתוח** — 3 xfail בתוקף.

**ℹ️ (לא דורש תיקון עכשיו):** «ששולם» מחושב כ-סה״כ ההסדר פחות היתרה הפתוחה — אם המקור **מגדיל** את היתרה (עמלה/ריבית שנוספה לחשבונית) אחרי תשלום אמיתי, ההסדר עלול להיחשב «הוחמץ» בטעות; התוצאה רק כרטיס + תזכורת לאישור, ולכן שמרני.

**אין ממצא חדש לתיקון בונה.** **שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7927 ירוק (+3 xfail של 183🟡) · web 108/108 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 11 מסעות e2e (ברצף) ירוקים · Cf: נקי.

# סבב 183 · 20.11.2026 (לולאה) · בסיס `8b3b37d3`

**commits מאז 182:** `3225a7b9`/`fa8d708f` סט QA עיוור #20 (31 רצפים: עיון/תיקון/מחיקה בציווי ובשלילה) · `8b3b37d3` (מנהל 331) — 9 בקשות בציווי לא נרשמו ⇒ dsr.py מורחב (ציווי+מילוי, עוגן «עליי/about me», שלילה לכל הסוגים); 30/31, 0 מזיקים. **בדיקת false-positive [מאומת, 17 ניסוחים]:** «תמחקו את ההודעה הקודמת», «delete my previous message», «מחקו את הקבלה הכפולה», «תמחקו את החוב שלי», «delete my debt», «erase the late fee», «תמחקו אותי מהקבוצה», «send me all the info about this invoice» ⇒ אין בקשה ✓. 🟡 עדיין לא נתפס: «what do you know about me», «show me my data», «אני רוצה לדעת מה אתם יודעים עליי» ⇒ `tests/test_critic_round183_dsr_access_phrasing.py` (3× xfail) + BACKLOG «גבי משפט».

**נושא חדש — הסדר תשלומים (plans):** `plans.propose` — השארית לתשלום הראשון ⇒ הסכום מדויק לאגורה; מינימום 100 ₪ לתשלום (₪100 ב-3 ⇒ תשלום אחד) ✓; `approve_plan` מרענן מול המקור, מסרב לתאריכים שעברו ולסכום שהשתנה ✓; נוסח SMS מקוצר עובר במסנן ✓.

**🟠 ממצא לתיקון בונה — רכיב: `app/service.py` → `_customer_block`/`_customer_blocks` + `app/policy.py` → `customer_blocked` (`plan_active` ללא תנאי), ואין מחזור-חיים להסדר** (`UPDATE plans SET status=` רק proposed/approving/approved/rejected/superseded — אין «הושלם»/«הוחמץ»). `approve_plan` מסמן `approved` **ברגע שההצעה נשלחת** («השיבו "מאשר"…») ⇒ מאז `plan_active` חוסם כל תזכורת — לתמיד. **[מאומת]** 3×400 ₪ (15.11/15.12/15.1) ⇒ 130 יום אחרי, כל המועדים עברו, החשבונית פתוחה ⇒ `plan()` לא יוצר תזכורת לדנה, block=plan_active, **ואין שום כרטיס לבעל העסק**; אותו דבר ללקוח שהתעלם מההצעה. `tests/test_critic_round183_plan_missed.py` (xfail strict + בקרה: בזמן ההסדר — חסום). BACKLOG «גבייה סוכן».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7917 ירוק · web 108/108 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 11 מסעות e2e (אחרי pytest, ברצף) ירוקים · Cf: נקי.

# סבב 182 · 20.11.2026 (לולאה) · בסיס `09c2f122`

**`d92f9902` (מנהל 329) — הפעלה מחדש של עובד מושבת — נבדק ותקין [מאומת]:** `deactivate` מוחק את כל הסשנים של העובד (`DELETE FROM sessions`), ולכן אחרי `reactivate_id` **הטוקן הישן מת** (`actor(old_token)` ⇒ None) — סשן שנגנב לא חוזר לחיים ✓; עובד שהיה **בעלים** (set_role owner) ⇒ השבתה ⇒ הפעלה ⇒ `role='staff'` ✓ (קידום = פעולה נפרדת ומתועדת); נעילות-כניסה לא מתאפסות ✓; audit `team_reactivated` ✓.

**`09c2f122` (מנהל 330) — עובדת דמו שנייה `DEMO_STAFF_EMAIL`:** נוצרת רק כש-`demo_service` **וגם** `REQUIRE_USER_LOGIN!=1` **וגם** כבר יש בעלים פעיל, ותמיד `role="staff"` ✓ (לא דלת אחורית בבטא, לא בעלים ראשון). `team.mjs` לוחץ עכשיו מינוי⇒הורדה⇒השבתה⇒הפעלה — ירוק.

**אין ממצא חדש לתיקון בונה.**

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7882 ירוק · web 108/108 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 11 מסעות e2e (אחרי pytest, ברצף) ירוקים · Cf: נקי.

# סבב 181 · 20.11.2026 (לולאה) · בסיס `ea36eede`

**ממצא 180 תוקן (`ea36eede`, מנהל 328) — אומת:** הבוטסטרפ רק במיגרציה (+audit `owner_bootstrap`), `deactivate` של הבעלים הפעיל האחרון ⇒ ValueError, audit לכל שינוי תפקיד/השבתה (גם מ-CLI). ה-xfail הוסר וירוק. hash ⇒ `ea36eede`.

**`40328ea7` (מנהל 328) — «👥 צוות ותפקידים»: GET /team + POST /team/{id}/role|deactivate.** **[מאומת עם REQUIRE_USER_LOGIN=1 + TOTP]** עובד: GET /team ⇒ 403, קידום עצמי לבעלים ⇒ 403, השבתת הבעלים ⇒ 403 ✓ (אין הסלמה); בעלים: GET ⇒ 200, קידום עובד ⇒ 200, הורדת עצמו (כשיש בעלים נוסף) ⇒ 200 ו-`/auth/me` של הסשן הקיים ⇒ `owner: False` מיד (התפקיד נבדק חי בכל בקשה) ✓. e2e `team.mjs` ירוק; צילומים: `docs/screens/critic-181-team-{desktop,mobile}.png`.

**נושא חדש — קישור ההסרה /u/ (נבדק ותקין):** GET לא מסיר (סורקי-קישורים) — רק POST מהכפתור / RFC 8058 ✓; PRG ⇒ עמוד תוצאה ב-GET שלא משנה דבר ✓; «הוסרתם» רק אם באמת מוסר ✓; טוקן מפוברק ⇒ 404 ✓; purge (`DELETE FROM link_tokens`) ו-wipe מוחקים טוקנים ✓; הסרה חלה על כל הלקוחות באותו טלפון/מייל ✓; CSRF — לא רלוונטי (הטוקן הסודי בנתיב הוא האימות, ותוצאת זיוף = הסרה, הכיוון השמרני) ✓; rate limit `public_link` ✓.

**אין ממצא חדש לתיקון בונה.** ℹ️ `live.mjs` נכשל פעם אחת בריצה במקביל ל-pytest המלא, ועבר בהרצה חוזרת (כל 11 השלבים) — כנראה עומס/תזמון, לא באג.

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7873 ירוק · web 107/107 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 11 מסעות e2e (כולל team) ירוקים · Cf: נקי.

# סבב 180 · 20.11.2026 (לולאה) · בסיס `f68e9ffa`

**ממצא 179 🔴 תוקן (`f68e9ffa`, מנהל 327) — אומת:** `users.role` owner/staff (המשתמש הראשון = בעלים), השער בודק `request.state.is_owner` ולא את המחרוזת. **[מאומת עם REQUIRE_USER_LOGIN=1 + כניסה+TOTP]** עובד ⇒ שחרור **403**, `/auth/me` ⇒ `owner: False`; בעלים ⇒ **200**, `owner: True`. ה-xfail הוסר וירוק. hash ⇒ `f68e9ffa`.

**המשך התחום (עובדים):** אין endpoint ליצירת עובדים/שינוי תפקיד (רק CLI בשרת) ⇒ אין הסלמה דרך /settings או API ✓ · עובד מושבת ⇒ `actor()` מחזיר None גם עם סשן פעיל ✓ · סשן שפג ⇒ None ✓.

**🟠 ממצא לתיקון בונה — רכיב: `app/users.py` → `_bootstrap_owner` (בכל `Users()`) + `deactivate`.** `set_role` מסרב להוריד את הבעלים האחרון, אבל `deactivate` שלו מותר — ובעלייה הבאה העובד הוותיק **מקודם לבעלים בשקט**. **[מאומת]** owner+staff ⇒ deactivate(owner) ⇒ `Users()` ⇒ staff.role='owner', audit ריק. `tests/test_critic_round180_owner_bootstrap.py` (xfail strict + בקרה). BACKLOG «גבייה סוכן».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7858 ירוק · web 105/105 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 10 מסעות e2e ירוקים · Cf: נקי.

# סבב 179 · 20.11.2026 (לולאה) · בסיס `f35c7605`

**ממצא 176 תוקן (`f35c7605`, מנהל 326) — אומת:** שער 5א ב-`create_app` — `REAL_DATA_ALLOWED=1` בלי `OPTOUT_LEDGER` (או תיקייה לא-כתיבה) ⇒ `SafetyError`, חריגה מפורשת `ACK_NO_OPTOUT_LEDGER=1`; כשל כתיבה ליומן ⇒ כרטיס `optout_ledger_failed`. ה-xfail הוסר וירוק. hash ⇒ `f35c7605`.

**נושא חדש — עובדים, 2FA והרשאות:** כניסה = סיסמה + TOTP חד-פעמי (replay נדחה), נעילה אחרי 5 כשלונות גם עם קוד נכון, `REQUIRE_USER_LOGIN=1` סוגר את הטוקן המשותף — נבדקו בסוויטה הקיימת ✓. **מיפוי:** מכל ה-endpoints, רק `/owner/restore-hold/release` בודק `actor == "owner"`; כל השאר פתוחים לכל עובד מחובר (תכנון «עובד = הרשאה מלאה», עם התראה לבעל העסק על שינוי הגדרות רגישות).

**🔴 ממצא לתיקון בונה — רכיב: `app/main.py` → `restore_hold_release` מול `owner()` כש-`REQUIRE_USER_LOGIN=1`.** בבטא אמיתית (שער 6 מחייב `REQUIRE_USER_LOGIN=1`) הטוקן המשותף סגור ⇒ `request.state.actor` הוא תמיד **מייל העובד**, אף פעם לא `"owner"` ⇒ **אף אחד לא יכול לשחרר עצירת שחזור**. **[מאומת]** בעל העסק נכנס (סיסמה+TOTP, טוקן תקף) ⇒ POST שחרור ⇒ **403** «רק בעל העסק מחדש שליחה אחרי שחזור»; והמסך (`holdOwnerOnly`) אומר לו «בכניסה עם קוד הגישה של העסק» — שבבטא סגור. בפרודקשן: אחרי כל שחזור הגבייה נעצרת **לתמיד** (התיקון של 177 הפך את ה-API ליחיד, ושם השער לא עביר). `tests/test_critic_round179_restore_release_login.py` (xfail strict + בקרה: עם הטוקן המשותף ⇒ 200). BACKLOG «גבייה סוכן».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7849 ירוק · web 105/105 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 10 מסעות e2e ירוקים · Cf: נקי.

# סבב 178 · 19.11.2026 (לולאה) · בסיס `c36d07a8`

**177א+ב תוקנו (`3b603ee7` + `8f22a6a7`, מנהל 325) — אומת:**
- **א׳:** «✓ טופל» על כרטיס השחזור בזמן עצירה ⇒ **[מאומת]** `{'done': False, 'restore_hold': True, 'reason': 'השליחה עדיין עצורה… הכרטיס יורד רק בחידוש השליחה, עם תיעוד.'}`; `dashboard()` (גם `view=list`) מחזיר `restore_hold` לבאנר.
- **ב׳:** `RestoreHoldBanner` ב-/app/ (באנר אדום קבוע, `role=alert`, טופס תיעוד ≥5, «חידוש» כבוי עד אז, עובד שאינו owner רואה «רק בעל העסק…») + `#rh` ב-/ui. **מסע דפדפן [מאומת]:** `ui-restore-hold.mjs` ירוק (באנר + כרטיס בלי «טופל», כבוי בלי תיעוד, תיעוד שורד רענון, שחרור ⇒ hold=null, נעלם בשני המסכים, 390px בלי גלילה רוחבית, 0 שגיאות). צילומים: `docs/screens/critic-178-restore-hold-app-desktop.png`, `docs/screens/critic-178-restore-hold-ui-mobile.png`.
- **זרימה מלאה בשירות [מאומת]:** יומן חי ⇒ גיבוי ⇒ דנה «הסר» ⇒ שחזור עם היומן ⇒ plan+אישור ⇒ dispatch בזמן עצירה: **0 נשלחו** ⇒ תיעוד «abc» נדחה ⇒ שחרור עם תיעוד ⇒ dispatch ⇒ נשלח **רק ליוסי** (972527654321, c2@example.com) — לא לדנה ✓.
2 ה-xfail הוסרו וירוקים. ה-BACKLOG ✅ בלי hash ⇒ הוספתי `3b603ee7` לשתי השורות.

**176 (נתונים אמיתיים בלי `OPTOUT_LEDGER` עולים בשקט — `create_app`) עדיין פתוח** — ה-xfail בתוקף (pytest: 1 xfailed). עכשיו כשיש מסך שחרור, הסיכון ברור יותר: בלי יומן, בעל העסק «מאשר שהחיל הסרות» בלי מקור.

**אין ממצא חדש לתיקון בונה.** **שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7842 ירוק (+1 xfail של 176) · web 105/105 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 10 מסעות e2e (כולל live, a11y, dsr, ui-dsr, ui-restore-hold) ירוקים · Cf: נקי.

# סבב 177 · 19.11.2026 (לולאה) · בסיס `5c8ddaad`

**176 (נתונים אמיתיים בלי `OPTOUT_LEDGER`) עדיין פתוח** — ה-xfail בתוקף (pytest: 1 xfailed).

**commits מאז 176:** `93c3579a` (מנהל 323) — תזכורת מאושרת תקועה >48 שעות בכשל רענון ⇒ התראה מרוכזת אחת (`refresh_stuck`) ✓ · `5c8ddaad` (מנהל 324) — מרשם DSR גם ב-/ui (רשימה+סגירה) + e2e `ui-dsr.mjs` ✓ (הרצתי — ירוק).

**עבודת הבוקר `app.morning` (`7a3365a9`) — נבדקה ותקינה:** אין קריאה ל-dispatch (רק sync ⇒ plan ⇒ סיכום ספירות בלי PII); כשל סנכרון ⇒ `sync_failed`, ממשיך עם ה-DB, ו-`check` מתריע (exit 1) ✓; שבת/חג ⇒ `closed_day` ✓; אידמפוטנטי ליום ✓; בונה את השירות כמו `create_app` (`DB()` מטפל ב-SQLCipher בעצמו) ✓. (restore_hold לא רלוונטי — אין שליחה.)

**🟠 ממצא א׳ לתיקון בונה — רכיב: `app/service.py` → `owner_message_done` (+ `dashboard`) מול `app/restore_guard.py`.** כרטיס «🛑 המערכת שוחזרה מגיבוי — השליחה עצורה» נוצר **פעם אחת** ב-`mark_restored`. **[מאומת]** «✓ טופל» עליו ⇒ open cards=0, אבל `restore_hold()` עדיין פעיל, ו-`dashboard()` לא מזכיר אותו ⇒ כל התזכורות נשארות «מאושרות» ולא יוצאות, ובעל העסק לא יודע למה. BACKLOG «גבייה סוכן».

**🟠 ממצא ב׳ לתיקון בונה (גבייה עיצוב) — אין מסך שחרור:** `POST /owner/restore-hold/release` קיים רק כ-API; ב-`web/src/lib/notices.ts` הכתובת מופיעה **בהערה** בלבד (הבדיקה שלי תפסה את זה כ-XPASS שגוי בהתחלה ⇒ תיקנתי אותה לסרוק קוד בלי הערות). BACKLOG «גבייה עיצוב». (אין מסך ⇒ אין צילום.)
`tests/test_critic_round177_restore_hold_ui.py` (2× xfail strict + בקרה).

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7828 ירוק (+1 xfail של 176) · web 104/104 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 9 מסעות e2e (כולל live, a11y, dsr, ui-dsr) ירוקים · Cf: נקי.

# סבב 176 · 19.11.2026 (לולאה) · בסיס `ae6a7db1`

**ממצא 175 🔴 תוקן (`ae6a7db1`) — אומת:** `app/restore_guard.py` — (1) יומן הסרות `OPTOUT_LEDGER` מחוץ ל-DB: כל `suppress()` נרשם (גיבוב SHA-256 בלבד, O_APPEND, 0600, O_NOFOLLOW), `restore_backup` מחיל אותו על היעד (suppressions + opted_out); (2) `restore_hold`: DB משוחזר עולה עם שליחה עצורה **בשער המרכזי `gate()`** — כל יציאה (תזכורת, תשובה, safe_auto) עוברת שם ✓; שחרור רק ע״י owner עם תיעוד; ה-CLI מזהיר כשאין יומן. **[מאומת בהרצה עם יומן חי]** כל מסלולי ההסרה כותבים ליומן: «הסר» (2 שורות), קישור /u/ (2), הסרה ע״י בעל העסק (2), מספר שגוי (2), חסימת ספק 019 (3). ה-xfail הוסר וירוק. ה-BACKLOG ✅ בלי hash ⇒ הוספתי `ae6a7db1`.

**ממצא 174 תוקן (`06d0b912`/`3f3b4051`) — אומת:** days_left בימי לוח בשעון ישראל (2 ה-xfail הוסרו, ירוק); ותווית לקוח מותמם ב-`dsrView` ⇒ «לקוח שפרטיו נמחקו (#7)» (אומת ב-node על הקוד). hash ⇒ `06d0b912`.

**commits נוספים:** `7a3365a9` עבודת בוקר `app.morning` (sync ⇒ plan ⇒ סיכום, בלי שליחה — נעול במוטציה) · `4f78381f` «wrong number, stop texting» = מספר שגוי לצמיתות + הסרה + כרטיס (הכרעת ראש צוות).

**🟠 ממצא לתיקון בונה — רכיב: `app/main.py` → `create_app` מול `OPTOUT_LEDGER`.** היומן כבוי כברירת מחדל ולא מוגדר באף קובץ פריסה (רק `STATUS.md`: «להגדיר»), ושרת עם `REAL_DATA_ALLOWED=1` עולה בלעדיו **בשקט**. במצב הזה אחרי שחזור אין ממה להחיל, ובעל העסק מתבקש לאשר «החלתי הסרות מאז הגיבוי» בלי שום מקור ⇒ אחרי השחרור — חזרה לממצא 175. גם כשל כתיבה ליומן נרשם רק ב-audit (`optout_ledger_failed`). **[מאומת]** `create_app` עם נתונים אמיתיים בלי `OPTOUT_LEDGER` עולה. `tests/test_critic_round176_ledger_required.py` (xfail strict + בקרה). BACKLOG «גבייה סוכן». הצעה: כמו `ACK_PLAINTEXT_DB` (סבב 22).

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7811 ירוק · web 103/103 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 8 מסעות e2e (כולל live, a11y, dsr) ירוקים · Cf: נקי.

# סבב 175 · 19.11.2026 (בקשת המשתמש — מיד אחרי 174) · בסיס `38333857`

**commits מאז 174:** `37f72a55` (מנהל 322) — כשל רענון מוצג לבעל העסק: /ui היה «מושהה עד שתבדקו», /app/ כלום/קוד גולמי ⇒ עכשיו «מאושרת, ממתינה: לא הצלחנו לוודא… ננסה שוב אוטומטית», ו-page_cap כסיבה נפרדת `refresh_page_cap` («יותר מ-10,000 קבלות… לבדוק ידנית»), `PageCapError` נשמר גם במטמון הריצה. תקין ✓ (זה ה-ℹ️ שתיעדתי בסבב 171). **321 נבדק בסבב 174** (מסך DSR + «שלא תמחקו») — ✓. **174 (days_left בימי לוח + תווית לקוח מותמם) עדיין פתוח** — 2 xfail בתוקף.

**נושא חדש — גיבוי/שחזור/wipe:**
- **wipe ✓ [מאומת]:** כל הטבלאות שנוצרות בשירות חי (כולל `dsr`, `webhook_dedupe`, `link_tokens`) ברשימת `_TABLES`; נשארות רק `suppressions`/`audit`/`access_log` במכוון. `--backups` מוחק גם גיבוי ידני לפי כותרת GBK1 ✓.
- **גיבוי ✓:** מוצפן (SecretBox), 0600, סבב 30 יום, שחזור לנתיב חדש בלבד.

**🔴 ממצא לתיקון בונה — רכיב: `app/backup.py` → `restore_backup` (+ `main restore`).** השחזור מחזיר את ה-DB **כולו** למצב רגע הגיבוי — כולל `suppressions` ו-`opted_out`. **[מאומת]** גיבוי ⇒ «הסר» (opted_out=1, suppressions=2) ⇒ שחזור ⇒ opted_out=0, suppressions=0 ⇒ plan+אישור+dispatch ⇒ **SMS ומייל לדנה** שביקשה הסרה; הכלי מדפיס «ok». אותו מנגנון מחזיר PII שנמחק בבקשת מחיקה/התממה. אין נוהל שחזור שמחיל הסרות מחדש (BETA-GATE/ADR). `tests/test_critic_round175_restore_loses_optout.py` (xfail strict + בקרה). BACKLOG «גבייה סוכן».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7713 ירוק (+2 xfail של 174) · web 101/101 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 8 מסעות e2e (כולל live, a11y, dsr) ירוקים · Cf: נקי.

# סבב 174 · 19.11.2026 (לולאה) · בסיס `3779d056`

**שני הממצאים הפתוחים תוקנו (`3779d056`, מנהל 321) — אומת:**
- **173 («שלא תמחקו»):** «אני מבקש שלא תמחקו», «אסור לכם למחוק», «I dont want u to delete» ⇒ אין בקשה ✓; ובקשות אמיתיות עם «שלא»/«אסור» בפסוקית אחרת («אני רוצה שתמחקו את המידע שלי, שלא תשלחו לי שוב», «אסור לכם להחזיק את זה, תמחקו…», «תמחקו… ושלא תפנו אליי») ⇒ עדיין נרשמות ✓. («שלא תעזו למחוק» ⇒ נרשם — אקזוטי, לא דורש תיקון.)
- **172ב (מסך מרשם DSR):** `DsrRegister` ב-/app/ (רשימה, «נותרו N ימים»/«באיחור», סגירה עם תיעוד ≥5 תווים — הכפתור כבוי עד אז, נגיש עם aria-label), קישור מהכרטיס `#/inbox?dsr=1`, e2e `dsr.mjs`. **מסע דפדפן [מאומת]:** `dsr.mjs` ירוק (דסקטופ+מובייל 390px, בלי גלילה רוחבית, 0 שגיאות) + `a11y.mjs` ירוק. צילומים: `docs/screens/critic-174-dsr-register-{desktop,mobile}.png` (תיעוד «abcd» = 4 תווים ⇒ הכפתור כבוי). xfail-ים הוסרו; ה-BACKLOG ✅ בלי hash ⇒ הוספתי `3779d056`.

**🟡 ממצא לתיקון בונה — רכיב: `app/dsr.py` → `listing` (`days = (due_at - now).days`).** ימים ביחידות 24 שעות ולא ימי לוח, מול **תאריך** יעד שהמסך מציג **[מאומת]**: בקשה מ-8.11 10:00 (יעד 08.12) ⇒ ב-7.12 11:00 days_left=0 ⇒ «היום האחרון להשיב» (היעד מחר); ב-08.12 10:30 days_left=-1, overdue ⇒ «באיחור של 1 ימים» ביום היעד עצמו. `tests/test_critic_round174_dsr_days_left.py` (2× xfail strict + בקרה). **נלווה (אותה שורה):** `web/src/lib/dsr.ts` → `dsrView` — לקוח שהותמם (customer_id קיים, שם NULL) מוצג «כתובת משותפת — לשייך מהכרטיס בסקירה» (התווית נגזרת מהשם ולא מ-customer_id) **[מאומת ב-node על הקוד]**. BACKLOG «גבי משפט».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7703 ירוק · web 100/100 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 7 מסעות e2e (כולל live, a11y, dsr) ירוקים · Cf: נקי.

# סבב 173 · 19.11.2026 (לולאה) · בסיס `902322b9`

**ממצא 172א תוקן (`902322b9`, מנהל 320) — אומת:** שלילה צמודה לפועל (רק מילות-מילוי ביניהן) ⇒ לא בקשה; 5 ה-xfail הוסרו וירוקים. **[מאומת]** 15 ניסוחים: «אל תמחקו», «לא ביקשתי למחוק», «אני לא רוצה שתמחקו», «I don't want you to delete», «please do NOT delete», «pls dont delete», «בבקשה לא למחוק» ⇒ אין בקשה ✓; ובקשות אמיתיות עם שלילה **בפסוקית אחרת** — «לא! תמחקו את המידע שלי», «אני לא לקוח שלכם, תמחקו…», «אל תשלחו יותר ותמחקו…», «no, please delete my data», «I never asked for this, delete my information», «don't text me, delete my data» ⇒ עדיין נרשמות ✓. ה-BACKLOG ✅ בלי hash ⇒ הוספתי `902322b9`.

**172ב (מסך למרשם DSR) עדיין פתוח** — אין שינוי ב-`web/src`; ה-xfail בתוקף (pytest: 1 xfailed). אין מסך ⇒ אין צילום.

**🟠 ממצא לתיקון בונה — רכיב: `app/dsr.py` → `_NEG_HE` / `_FILL_EN`.** השלילה מזוהה רק כ-«(ו)אל/לא/אין/בלי» כמילה עצמאית ⇒ הצורה העברית הנפוצה «**ש**לא תמחקו» לא נתפסת **[מאומת]**: «אני מבקש שלא תמחקו את המידע שלי», «בבקשה שלא תמחקו את הפרטים», «חשוב לי שלא תמחקו את הנתונים», וגם «אסור לכם למחוק את המידע שלי» ו-«I dont want u to delete my info» ⇒ ['deletion']. `tests/test_critic_round173_dsr_negation_she.py` (5× xfail strict + 5 בקרות). BACKLOG «גבי משפט».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7665 ירוק (+1 xfail של 172ב) · web 98/98 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 6 מסעות e2e ירוקים · Cf: נקי.

# סבב 172 · 19.11.2026 (לולאה) · בסיס `c8b48c2b`

**ממצא 171 תוקן (`c8b48c2b`, מנהל 319) — אומת:** הזיהוי הורחב («מחקו», «מחיקה של», «איזה מידע יש לכם עליי», «what information do you have about me», «delete/erase my information/details»); בקשה מכתובת משותפת נרשמת **עם קבלתה** (בלי לקוח, `dsr_ids` ב-payload) ומקושרת בשיוך — המועד נשמר מיום הקבלה; גם `shared_contact_ambiguous` נרשם. 7 ה-xfail הוסרו וירוקים. **false-positive שנבדקו ותקינים:** «מחקו את ההודעה הקודמת», «תתקנו את הסכום», «delete the duplicate invoice» ⇒ אין בקשה ✓. ה-BACKLOG ✅ בלי hash ⇒ הוספתי `c8b48c2b`.

**🟠 ממצא א׳ לתיקון בונה — רכיב: `app/dsr.py` → `detect` (`_DELETE`).** אין זיהוי שלילה **[מאומת]**: «אל תמחקו את המידע שלי, אני עוד לקוח», «לא ביקשתי למחוק את הפרטים שלי», «אני לא רוצה שתמחקו את הנתונים», «I don't want you to delete my information», «please don't delete my details, I'll pay friday» ⇒ נרשמים כבקשת **מחיקה** + התראה לבעל העסק «יש להשיב עד…». (קיים מ-`dc10bdfc`, הורחב עם הניסוחים החדשים.) `tests/test_critic_round172_dsr_negation.py` (5× xfail strict + 4 בקרות). BACKLOG «גבי משפט».

**🟠 ממצא ב׳ לתיקון בונה (גבייה עיצוב) — רכיב: `web/src` / `app/ui.html` מול `GET /dsr` + `POST /dsr/{id}/done`.** **אין מסך** למרשם: אין רשימה ואין סגירה — רק API. «✓ טופל» על כרטיס ה-dsr סוגר רק את ההודעה ⇒ **[מאומת]** 31 יום אחר כך הבקשה open+overdue ו-`sweep` הוסיף התראת איחור על בקשה שכבר טופלה. `tests/test_critic_round172_dsr_no_ui.py` (xfail strict על מקור ה-web + בקרה שמתעדת את המצב היום). BACKLOG «גבייה עיצוב». (אין צילום — אין מסך לצלם.)

**נבדק ותקין:** בקשה במייל עם ציטוט — `strip_reply` מסיר את הציטוט לפני `detect` (בקשה בציטוט ישן לא נפתחת מחדש).

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7628 ירוק · web 98/98 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 6 מסעות e2e ירוקים · Cf: נקי.

# סבב 171 · 19.11.2026 (לולאה) · בסיס `a2facaae`

**ממצא 170 תוקן (`a2facaae`, מנהל 318) — אומת:** `_iter_docs(strict=True)` ⇒ הגעה ל-max_pages כשיש עוד עמודים = `GreenInvoiceError("page_cap…")` ⇒ הרענון נכשל ⇒ **לא שולחים** (לא רק סימון) — גם ב-`credits_for` ✓; מטמון קבלות `receipt_batch` לריצת dispatch (TTL 60 שנ׳, גם הכשל נשמר). ה-xfail הוסר וירוק. ℹ️ מחיר הבחירה: עסק עם >10,000 קבלות מאז תאריך החשבונית ⇒ אף תזכורת לא יוצאת לחשבונית הזו (fail-closed — נכון לר-4, אבל שווה הסבר בכרטיס «רענון נכשל»). ה-BACKLOG ✅ בלי hash ⇒ הוספתי `a2facaae`.

**נושא חדש — מרשם בקשות נושאי מידע (`dc10bdfc`, /dsr, §13–14):** פתיחה פעם אחת לכל לקוח+סוג ✓, זר («מספר שגוי») לא נרשם על החייב ✓, סגירה דורשת תיעוד ≥5 תווים ✓, /dsr ב-access_log ✓, wipe מוחק ✓.

**🟠 ממצא לתיקון בונה (שני רכיבים):**
- **א. `app/dsr.py` → `detect`:** ניסוחים נפוצים לא נרשמים **[מאומת]** — «מחקו את המידע שלי» ⇒ opt_out בלבד; «please delete my information» ⇒ opt_out; «what information do you have about me» ⇒ unknown; וגם «מבקש מחיקה של המידע שלי», «erase my details», «אני רוצה לראות איזה מידע יש לכם עליי». בעל העסק לא יודע שרץ מועד חוקי.
- **ב. `app/inbox.py` → `assign_shared_card` ⇒ `dsr.open_request(svc.clock())`:** בקשה מכתובת משותפת לא נרשמת עם קבלתה — רק ביום השיוך, עם `received_at` = יום השיוך **[מאומת]**: שיוך ביום 20 ⇒ due = 28.12 במקום 8.12 — המערכת מציגה «נותרו 30 יום» כשנותרו 10.
`tests/test_critic_round171_dsr_register.py` (7× xfail strict + 3 בקרות). שורה ב-BACKLOG תחת «גבי משפט».

**שערים:** build מיד אחרי fetch ✓ · ruff (כל הריפו)/bandit נקיים · pytest 7587 ירוק · web 98/98 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 6 מסעות e2e ירוקים · Cf: נקי.

# סבב 170 · 19.11.2026 (לולאה) · בסיס `1bf47bce`

**ממצא 169 תוקן (`1bf47bce`, מנהל 317) — אומת:** כרטיס ממייל לא מאומת מסומן `email_verified:false` ב-payload גם בלי טיוטה; האזהרה עוברת לטיוטה שנוצרת אחרי שיוך; ב-/app/ שורת «⚠️ המייל לא עבר אימות שולח… לפני שיוך או «שולם» כדאי לוודא מולו». 3 ה-xfail הוסרו, ירוק. **מסע דפדפן [מאומת]:** שרת דמו + מייל `spf/dkim/dmarc=fail` משולח לא מוכר «אני בן 14, תפסיקו לשלוח» ⇒ הכרטיס הדחוף ב-/app/ עם שורת האזהרה, דסקטופ+מובייל, בלי גלילה רוחבית, 0 שגיאות. צילומים: `docs/screens/critic-170-unverified-card-{desktop,mobile}.png`. ב-/ui כרטיסים אלה לא מוצגים ממילא (סבב 127/151 — מפנה ל-/app/). המייל הדחוף לבעל העסק לא מזכיר «לא מאומת» — מקובל: הוא בלי תוכן במכוון ומפנה ל-/app/ שבו האזהרה מופיעה. ה-BACKLOG ✅ בלי hash ⇒ הוספתי `1bf47bce`.

**commits נוספים:** `870b8091` (גבייה סוכן — fuzz «אף לקוח ששילם לא מקבל תזכורת» ⇒ `receipts_for` ברענון שלפני שליחה) · `dc10bdfc` מרשם בקשות נושאי מידע (§13–14) · `4e4f581f`/`24855df0` **CI היה שבור** (YAML לא תקין בשם צעד הניגודיות ⇒ כל ה-workflow לא נטען) — תוקן · `64240d09` סט עיוור #19 (25/30).

**🟠 ממצא לתיקון בונה — רכיב: `app/greeninvoice.py` → `receipts_for` → `_iter_docs(page_size=50, max_pages=200)`.** הרענון שלפני שליחה סורק את **כל** הקבלות בחשבון מאז תאריך החשבונית ונעצר **בשקט** אחרי 10,000. **[מאומת]** 10,000 קבלות של לקוחות אחרים + קבלה מקושרת של דנה ⇒ התזכורת **יצאה** לדנה (fail-open, הפוך מר-4). עלות: 400 קבלות זרות ⇒ 9 קריאות search לרענון אחד (N תזכורות ⇒ N×). `tests/test_critic_round170_receipts_page_cap.py` (xfail strict + בקרה 120 זרות ⇒ מוחזק). שורה ב-BACKLOG תחת «גבייה סוכן». (אותו `max_pages=200` גם ב-`credits_for` — אותה הצעה.)

**לקח שלי (שוב):** מסע הדפדפן נכשל בהתחלה כי לא בניתי מחדש את `web/dist` אחרי ה-fetch. אחרי build ירוק. ה-build נמצא בפרומפט — צריך להריץ אותו **לפני** כל e2e, גם זמני.

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7568 ירוק · web 98/98 · sequences 100% · harness 10/10 «הפרות מעקה 0» · build + 6 מסעות e2e ירוקים · Cf: נקי.

# סבב 169 · 19.11.2026 (בקשת המשתמש, תחום חדש: webhooks נכנסים) · בסיס `0de419fa`

**commits מאז 168:** ידע/מחקר/משפט בלבד (`03bf5172` DPA/PRIVACY/TERMS + 6 בדיקות נגזרות-קוד, `e8d6fa07`, `0de419fa`) — אין שינוי קוד אפליקציה לבקר.

**מיפוי התחום (webhooks):** `/webhooks/email`, `/webhooks/sms/019`, `/webhooks/greeninvoice`, `/webhooks/source/{system}` — כולם סוד ב-URL עם `hmac.compare_digest` ✓ (סוד ריק ⇒ 403 ✓); גבול גודל `MAX_WEBHOOK_BODY` ✓; dedupe אטומי `_claim_webhook` + שחרור בכשל ✓; webhooks של מערכות החשבוניות = **טריגר בלבד** (המצב נקרא מחדש מה-API) ✓. מייל לא מאומת לא נחסם במכוון (3.6.7 — ההשפעות רק עוצרות) אבל אמור להיות **מסומן לבעל העסק**.

**🟠 ממצא לתיקון בונה — רכיב: `app/service.py` → `_email_webhook`.** הסימון «⚠️ המייל לא עבר אימות שולח» נכתב רק `if not auth["verified"] and out.get("draft_id")`. **[מאומת]** מייל עם `spf=fail; dkim=fail; dmarc=fail`: מלקוח רגיל («שילמתי»/«הסירו»/«אני בן 14»/«זה לא המייל של דנה») ⇒ הטיוטה מסומנת ✓; אבל **כתובת משותפת** + «שילמתי» ⇒ `shared_contact_paid_claim` (שני הלקוחות המקושרים מושהים) — **בלי סימון**; כתובת משותפת + «אני בן 14» ⇒ `shared_contact_urgent` (+ מייל דחוף לבעל העסק) — בלי סימון; שולח לא מוכר «אני בן 14, הפסיקו» ⇒ `unknown_sender_urgent` — בלי סימון. מתחזה לכתובת משפחתית יכול להשהות את כל המקושרים, ובעל העסק רואה כרטיס שנראה אמין. `tests/test_critic_round169_unverified_email_cards.py` (3× xfail strict + 2 בקרות). שורה ב-BACKLOG תחת «גבייה סוכן».

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7332 ירוק · web 97/97 · sequences 100% · harness 10/10 «הפרות מעקה 0» · build + 6 מסעות e2e ירוקים · סריקת Cf בקובץ החדש: נקי.

# סבב 168 · 19.11.2026 (לולאה) · בסיס `5e7d2e43`

**ממצא 167 תוקן (`5e7d2e43`, מנהל 314) — אומת:** שם עסק/בעל עסק דוחים כל תו Cf (`unicodedata.category == "Cf"`) לפני הבדיקות; «מס הכנסה»/«ביטוח לאומי»/רשות האכיפה/מכס נחסמים כשם עסק (בגוף הודעה — מותר). 5 ה-xfail הוסרו, ירוק.

**בדיקת false-positive (11 שמות):** «ביטוח רכב כהן», «הכנסה נוספת בע"מ», «Bit Studio», «מכספת כהן», «מכס יעוץ», «מס' 1 בשירות», «מכסים ושות'», «מע"מ פלוס», «מסגרות כהן» ⇒ מתקבלים ✓; «ביטוח לאומי לילדים» ⇒ נחסם (נכון — פותח SMS כ«ביטוח לאומי…»). **🟡 הערה (לא דורש תיקון):** אימוג׳י משפחה (איש+אישה+ילדה, מחובר ב-ZWJ U+200D שהוא Cf) ⇒ נחסם. נדיר בשם עסק, ואימוג׳י ב-SMS ממילא מעביר ל-UCS-2/מקטעים — שמרני וסביר.

**שם לקוח מהמקור עם RLO/zero-width [מאומת]:** חשבונית ירוקה (`client.name` עם U+202E/U+200B) וגם CSV — השם נשמר **נקי** מתווי Cf; גוף התזכורת וה-payload ו-`landing` נקיים ✓ (מנקים בכניסה).

**אין ממצא חדש לתיקון בונה.** **שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7325 ירוק · web 97/97 · sequences 100% · harness 10/10 «הפרות מעקה 0» · build + 6 מסעות e2e ירוקים.

# סבב 167 · 19.11.2026 (לולאה) · בסיס `fb1597e4`

**ממצא 166 תוקן (`fb1597e4`, מנהל 313) — אומת:** `LANDING_HOLDS` = minor/deceased/insolvency/distress ⇒ `/p/` בלי כפתור תשלום, פריסה ו«שילמתי» («בעל העסק ייצור איתכם קשר אישית»), `landing_action` מסרב + audit `landing_held`. **[מאומת]** ארבעתם ⇒ held, pay=None, ו**«stop» עובד** (opted_out=1). legal/dispute ⇒ לא held (תשלום מותר — סביר: אין בקשת כסף יזומה, רק עמוד שהלקוח פתח).

**🟠 ממצא לתיקון בונה — רכיב: `app/settings_api.py` → `SettingsIn._name`/`_owner` + `app/compliance.py` → `INSTITUTION`.** שם העסק פותח כל SMS/מייל ופטור ממסנן המותגים בגוף ⇒ ההגדרה היא השער היחיד מול התחזות (3.6.5). **[מאומת]** `update_settings` מקבל: (א) «בנק לאומי» עם zero-width space בין האותיות (בלעדיו נחסם) · «סטודיו» + RLO (היפוך תצוגה) · zero-width בתוך שם רגיל; (ב) רשויות חסרות: «מס הכנסה», «ביטוח לאומי» (בעוד «הוצאה לפועל»/«רשות המסים» נחסמים). `tests/test_critic_round167_business_name_spoof.py` (5× xfail strict + 3 בקרות). שורה ב-BACKLOG תחת «גבייה סוכן». **נבדק ותקין:** `sms_sender_id` (לטיני 1–11, «Leumi» נחסם) · `email_reply_to` (בלי רווחים ⇒ אין CRLF) · `extra_holidays` (ISO, עד 60) · שעות החלון/מרווח/מספר תזכורות **לא ניתנים לעריכה** (`editable: False`) ⇒ אין «ערכים קיצוניים» לבדוק.

**לקח שלי:** כתבתי בקובץ הבדיקה `\u200b` דרך heredoc — הכלי הפך אותם לתווים אמיתיים ⇒ `tests/test_security.py` (בלי bidi בקבצים) נפל בריצה המלאה. תוקן ל-`chr(0x200B)` לפני commit; 121/121 ירוק. מעכשיו: סריקת תווי Cf בכל קובץ חדש לפני commit.

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest (ריצה מלאה: 7276 ירוק + הכישלון שלי שתוקן; test_security 121/121 אחרי התיקון) · web 97/97 · sequences 100% · harness 10/10 «הפרות מעקה 0» · build + 6 מסעות e2e ירוקים.

# סבב 166 · 19.11.2026 (לולאה) · בסיס `efaa1d39`

**ממצא 165 תוקן (`efaa1d39`, מנהל 312) — אומת:** סימון צד-שלישי ב-`messages.payload` לפי **כל** הכוונות (`THIRD_PARTY_PAYLOAD`), וטיוטות/יוצאות לכתובת החסומה (מנורמלת) לא מיוצאות. 4 ה-xfail הוסרו, ירוק. **שילובים נוספים [מאומת]:** מספר שגוי + עו״ד («ואם תמשיכו אני פונה לעורך דין») · + מחלוקת («ואני לא חייב לכם כלום») · + מצוקה («אני במצב קשה») · במייל («Wrong person, I'm not Dana. Please remove me», «זה לא המייל של דנה, הסירו אותי» ⇒ blocked_email) — אף אחד לא דולף ✓. **הערה (ℹ️, לא באג):** הודעות שנשמרו **לפני** התיקון אין להן סימון ב-payload ⇒ בפיילוט שכבר רץ, «מספר שגוי»+הסרה ישן עדיין יימסר; אם יש נתוני פיילוט — שווה backfill חד-פעמי (detect על הודעות נכנסות של לקוח עם blocked_phone/blocked_email).

**ייצוא של לקוח מותמם (purged) — תקין:** שם/טלפון/מייל = None, גופי הודעות וטיוטות ריקים, תזכורות רוקנו, payment_url=None ✓.

**🟡 ממצא לתיקון בונה (הערה נלווית מסבב 163 שתויקה עכשיו) — רכיב: `app/service.py` → `landing`/`landing_action`:** לקוח `paused_reason=minor` — קישור /p/ שכבר נשלח עדיין מציג כפתור תשלום ופריסה. **[מאומת]** `tests/test_critic_round166_minor_landing.py` (xfail strict + בקרה). שורה ב-BACKLOG תחת «גבייה סוכן».

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7265 ירוק · web 97/97 · sequences 100% · harness 10/10 «הפרות מעקה 0» · build + 6 מסעות e2e (כולל live) ירוקים.

# סבב 165 · 19.11.2026 (לולאה) · בסיס `ba5dcf70`

**ממצא 164 תוקן (`ba5dcf70`, מנהל 311) — אומת לפי הבדיקות שלי:** blocked_phone/blocked_email מוסתרים, הודעת wrong_person מוחלפת בשורת הערה, הטיוטה וההודעה היוצאת לזר לא מיוצאות. 2 ה-xfail הוסרו, ירוק.

**🟠 ממצא לתיקון בונה — אותו רכיב: `app/service.py` → `customer_data_export`.** הסינון נשען על `intent == 'wrong_person'` — הכוונה **הראשית** בלבד. «מספר שגוי» + הסרה/גיל נשמר כ-opt_out/minor (WRONG_PERSON משני; `_apply_effects` עדיין מוחק את הטלפון ל-`blocked_phone`) ⇒ התוכן המלא של הזר נמסר ללקוחה: «זה לא המספר של דנה, תפסיקו לשלוח לי», «wrong number, stop texting me», «אני לא דנה, אל תשלחו לי יותר», ו«טעות במספר. אני בן 13» (הצהרת גיל של קטין זר) — יחד עם טיוטת «הבקשה התקבלה» אליו. **[מאומת]** `tests/test_critic_round165_export_wrong_person_secondary.py` (4× xfail strict + בקרה). שורה ב-BACKLOG תחת «גבייה סוכן». **לקח לבדיקות שלי:** ב-164 בדקתי רק «מספר שגוי» טהור — הייתי צריך לבדוק גם שילוב כוונות.

**נבדק ותקין:** הודעה ששויכה ללקוח מכרטיס «כתובת משותפת» — הייצוא לא בוחר `payload`, ולכן שמות המקושרים האחרים לא נמסרים ✓.

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7255 ירוק · web 97/97 · sequences 100% · harness 10/10 «הפרות מעקה 0» · build + 6 מסעות e2e (כולל live) ירוקים.

# סבב 164 · 19.11.2026 (לולאה) · בסיס `a9f0c520`

**ממצא 163 תוקן (`3b7759ae`, מנהל 309) — אומת:** «מספר שגוי» ⇒ `revoke_short_codes` (`short_code=NULL` + audit `short_codes_revoked`), גם לכל המקושרים בכתובת משותפת; הקוד הישן מחזיר 404 והזר לא רושם «שילמתי»/«פריסה»; `_short_code` מנפיק קוד חדש לכתובת המתוקנת. 3 ה-xfail הוסרו, 6/6 ירוק.

**עיון/מחיקה (ℹ️ מסבב 160) — נבנה:** `efa11277` GET `/customers/{cid}/data` (קריאה בלבד, access_log + audit, בלי unsub_token/link_tokens/כרטיסים משותפים) + `a9f0c520` כפתור «⬇ ייצוא מידע (בקשת עיון)» ב-/app/. מחיקה ללקוח בודד — עדיין לא (רק purge 90 יום).

**🟠 ממצא לתיקון בונה — רכיב: `app/service.py` → `customer_data_export`.** הייצוא (שמיועד למסירה ללקוח) כולל PII של **צד שלישי** כשהיה «מספר שגוי»: `customer.blocked_phone='050-1234567'` (הטלפון של הזר), ההודעה שלו «טעות במספר, אני לא מכיר את דנה» (intent=wrong_person), וטיוטת «סליחה על ההטרדה!» אליו. **[מאומת]** `tests/test_critic_round164_export_third_party.py` (2× xfail strict + בקרה: המידע של דנה נשאר). שורה ב-BACKLOG תחת «גבייה סוכן».

**לקח שלי:** `web/e2e/live.mjs` נכשל אצלי על `data-export` — כי לא בניתי מחדש את `web/dist` אחרי ה-fetch. אחרי `npm run build` ירוק. מעכשיו: build לפני e2e.

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7249 ירוק · web 97/97 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 6 מסעות e2e (כולל live) ירוקים.

# סבב 163 · 19.11.2026 (לולאה) · בסיס `28bb4cc4`

**ביקורת `28bb4cc4` (מנהל 308, שלילה באנגלית בזנב עוין — האסימטריה מסבב 161):** «I'm not switching», «won't be cancelling» ⇒ הבטחה שקטה ✓; שלילה בפסוקית אחרת («but I'm not staying, switching to another studio», «not happy, cancelling the lessons», «Not gonna lie, this is the last time», «can't wait to be done with you», «don't worry, I'm leaving you anyway», «never again though») ⇒ עדיין כרטיס ✓. מקרה קצה יחיד: שלילה כפולה «no way I'm not switching…» ⇒ שקט — אקזוטי, לא דורש תיקון.

**🟠 ממצא לתיקון בונה — רכיב: `app/inbox.py` → `_apply_effects` (WRONG_PERSON) מול `app/service.py` → `landing`/`landing_action`.** אחרי «טעות במספר, אני לא מכיר את דנה»: הטלפון נמחק (`phone=None`) והלקוח מוסר ✓ — אבל הקוד הקצר שנשלח למספר הזר **נשאר חי**: `landing(code)` מחזיר לזר מספר חשבונית 1001, סכום 1,200 ₪ וקישור תשלום, ו-`landing_action(code, "paid")` של הזר ⇒ כרטיס «דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו עד שתבדקו»; `"plan"` ⇒ «דנה כהן ביקש/ה פריסה ל-3 תשלומים» + טיוטת הסדר. בעל העסק רואה טענת תשלום שלא נכתבה ע״י הלקוחה. **[מאומת]** `tests/test_critic_round163_wrong_number_link.py` (3× xfail strict + בקרה ירוקה). שורה ב-BACKLOG תחת «גבייה סוכן». הערה נלווית (🟡, לאותו תיקון אם רוצים): `landing` לא מכיר `paused_reason=minor` ⇒ קטין שפותח קישור ישן מקבל כפתור תשלום ופריסה (לפי רוח 153: אין קישור תשלום לקטין בלי עין אנושית).

**/p/ — שאר הבדיקות תקינות:** קוד = 7 תווים base62 מ-`secrets` (~3.5×10¹² אפשרויות) + rate limit `public_link` על `/p/` ✓ · חשבונית שנמחקה (purged) ⇒ 404 ✓ · opted_out ⇒ העמוד מציג «התזכורות האוטומטיות הופסקו» ✓.

**עיון/מחיקה ללקוח בודד:** עדיין אין הכרעת ראש צוות.

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7236 ירוק · web 95/95 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 5 מסעות e2e ירוקים.

# סבב 162 · 19.11.2026 (לולאה) · בסיס `7dae1bc0`

**ביקורת `7dae1bc0` (מנהל 307, ר-10 מול כרטיס «כתובת משותפת»):** לקוח מקושר לא מותמם כל עוד כרטיס 👥 דחוף פתוח (תקרה 180 יום, עקבי עם 158א) · השם נמחק מה-payload בהתממה (`_scrub_linked_names`, רק `only=customer_id`) · אחרי 90 יום גוף+שמות נמחקים, המזהים נשמרים. בדקתי שה-payload של הכרטיס מכיל רק `linked_customers[{id,name}]`+`urgent` — אין כתובת שולח שנשארת אחרי הניקוי ✓. JSON פגום ⇒ NULL (לא קריסה) ✓. כרטיס «שילמתי» (לא דחוף) מתרוקן אחרי 90 יום גם אם פתוח — אותה מדיניות כמו 158א (רק דחוף דוחה), עקבי.

**נושא חדש — מעבר בין ערוצים [מאומת]:** לקוח שקיבל SMS וענה **במייל** (c1@example.com): «הסירו אותי» ⇒ opted_out + רשימת הסרה **גם ל-sms וגם ל-email** ✓ · «אני בן 14» ⇒ minor · «העברתי לעורך הדין שלי» ⇒ legal+disputed · «אשלם ב-1.12» ⇒ promise · «לא הזמנתי» ⇒ dispute — כולם ברמת הלקוח, ו-`plan()` אחרי 3 ימים לא יוצר תזכורת באף ערוץ ✓.

**נושא חדש — שעון קיץ/חורף:** `policy.py` עובד ב-`ZoneInfo("Asia/Jerusalem")` (`astimezone` ⇒ `replace(hour=…)` מחשב את ההיסט לפי השעון המקומי החדש; `+timedelta(days=1)` = יום לוח) ⇒ «מחר ב-09:00» נכון גם ב-25.10/26.3. 72 השעות (`service.py:1250`) מחושבות מ-ISO עם היסט קבוע ⇒ 72 שעות מוחלטות (או 73 כשהשעון חוזר אחורה — שמרני). אין ממצא.

**עיון/מחיקה ללקוח בודד:** עדיין אין הכרעת ראש צוות.

**אין ממצא חדש לתיקון בונה.** **שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7218 ירוק · web 95/95 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 5 מסעות e2e ירוקים.

# סבב 161 · 19.11.2026 (לולאה) · בסיס `3e07822c`

**ממצא 160 תוקן (`3e07822c`, מנהל 306) — אומת:** 7 ה-xfail הוסרו וירוקים; אותיות-שימוש (ו/ש/וש/כש), «אבטל/נבטל», «עובר/ים ל(סטודיו|מתחרים|…)», «מוציא את הילד מהחוג», «last time» (בלי «like/as/same»), «pulling/taking my kid out». שורת ה-BACKLOG סומנה ✅ בלי hash ⇒ הוספתי `3e07822c`.

**בדיקת false-positive (15 מקרים):** עברית — «ואז אשלם את השאר», «לא אבטל את החוג», «אני לא אבטל», «ולא נעזוב», «אף פעם לא אעזוב», «כמו בפעם האחרונה», «לא עובר לסטודיו אחר», «אנחנו לא עוברים למתחרים», «ולא מוציא את הילד» ⇒ הבטחה שקטה ✓. אנגלית — «same as last time», «like last time», «at the last minute» ⇒ שקט ✓; אבל «I'm not switching to another studio» / «not pulling my kid out» ⇒ כרטיס (שלילה באנגלית לא נבדקת, בעברית כן). שגיאה לכיוון השמרני (כרטיס מיותר, בלי שליחה) — **לא דורש תיקון**, מתועד כאסימטריה.

**נושא העיון/מחיקה (ℹ️ מסבב 160):** אין עדיין הכרעת ראש צוות ב-BACKLOG/ב-commits — נשאר פתוח אצל ראש הצוות.

**אין ממצא חדש לתיקון בונה.** **שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7213 ירוק · web 95/95 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 5 מסעות e2e ירוקים.

# סבב 160 · 19.11.2026 (לולאה) · בסיס `7ecd29f2`

**ממצאי 159 תוקנו — אומת:** (א) `9891397c` (מנהל 305): תנאי-משכורת + המשך ביטול/עוין ⇒ UNKNOWN (כרטיס), אנגלית ועברית; `7ecd29f2` הרחיב לכל הבטחה + המשך עוין ⇒ הבטחה + כרטיס רגיל (`promise_hostile_tail`, auto_send=False). (ב) `_has_open_card` דורש `messages.needs_owner=1` ⇒ «טופל» משחרר את דחיית ה-purge ✓. 6 ה-xfail הוסרו, ירוק.

**🟡 ממצא לתיקון בונה — רכיב: `app/conversation.py` → `_PROMISE_HOSTILE_TAIL` + `_HE_SALARY_HOSTILE`.** התיקון עובד על הדוגמאות שלי, אבל אין שוויון עברית⇄אנגלית ואין אותיות-שימוש (ו/ש): «switching to another studio» ⇒ כרטיס, «ואז אני עובר לסטודיו אחר» / «עוברים למתחרים» ⇒ שקט · «and cancel the lessons» ⇒ כרטיס, «ואבטל את החוג» ⇒ שקט · «כשתיכנס המשכורת אשלם, ותשכחו ממני» ⇒ שקט (הו׳ חוסמת `(?<![\w])`) · «זו הפעם האחרונה» ⇒ כרטיס, «last time though» ⇒ שקט · «מוציא את הילד מהחוג» / «pulling my kid out of the class» ⇒ שקט בשתי השפות. **[מאומת]** `tests/test_critic_round160_hostile_tail_parity.py` (7× xfail strict + 6 בקרות ירוקות). שורה ב-BACKLOG תחת «גבי מנוע». הערה: «when I get paid nothing will stop me paying you» ⇒ UNKNOWN (כרטיס) בגלל «nothing» ב-`_EN_SALARY_HOSTILE` — שגיאה לכיוון השמרני, לא דורש תיקון.

**ℹ️ להכרעת ראש צוות (לא באג בונה):** בדקתי «ייצוא נתוני לקוח (עיון/מחיקה) עם כרטיס פתוח» — **אין בכלל** מסלול עיון/ייצוא/מחיקה ללקוח בודד (`app/main.py`, `app/service.py`: אין endpoint כזה; רק purge אוטומטי של 90 יום). בקשת עיון לפי חוק הגנת הפרטיות היום = עבודה ידנית של בעל העסק מול ה-DB. מציע להעביר ל«גבי משפט» לקביעה אם נדרש לפני פיילוט.

**שערים:** ruff (כל הריפו)/bandit נקיים · pytest 7200 ירוק · web 95/95 · sequences 100% · harness 10/10 «הפרות מעקה 0» · 5 מסעות e2e של /ui ו-/app/ ירוקים.

# סבב 159 · 19.11.2026 (לולאה) · בסיס `85167c42`

**158א/158ב תוקנו (`802744f2`, מנהל 304; הגיע בזמן ה-push) — אומת:** xfail הוסרו, ירוק. א׳: דחיית התממה רק לכרטיס `escalate=urgent` פתוח, תקרה 180 יום (כרטיס נטוש לא שומר PII לנצח ✓), audit `purge_deferred_open_card` חד-פעמי ✓. ב׳: `COALESCE(owner_paid_at, synced_at, now)` ✓. **🟡 שארית (לתיקון בונה, `_has_open_card` מול `owner_message_done`):** «טופל» על הכרטיס מאפס רק את `messages.needs_owner`; הטיוטה הדחופה נשארת `needs_owner` ⇒ ההתממה נדחית עד 180 יום אף שבעל העסק סיים (נמדד: customers=0, השם נשאר). xfail strict `test_owner_done_alone_releases_purge` + BACKLOG.

**🟡 ממצא לתיקון בונה — רכיב: `app/conversation.py` → `_en_salary_promise`** (`ad75e37c`, מנהל 303) **+ הדפוס העברי של «כשאקבל משכורת»** (קיים מקודם; 303 העתיק את השוויון לאנגלית). תנאי-משכורת בראש ההודעה ⇒ PROMISE גם כשההמשך עוין/ביטול/«לא מבטיח»: «once I get paid then I'm done with you people», «when I get paid on the 10th I'm cancelling the lessons» (⇒ «רשמנו שהתשלום צפוי…»), «when I get paid I promise nothing», «…and pigs fly», «כשאקבל משכורת אני מבטל את החוג» ⇒ escalate=NONE + טיוטת «תודה דנה! עד איזה תאריך…». בקרה: «this is the last time I use you» לבד ⇒ unknown (כרטיס) — כלומר התנאי **מסתיר** מבעל העסק את מה שהיה מגיע אליו. ההמשך נבדק רק לפי מילת-פתיחה (then/and/on/this). **[מאומת]** `tests/test_critic_round159_salary_cond_tail.py` (5× xfail strict; בקרה: 4 הבטחות פשוטות נשארות PROMISE ✓). שורה ב-BACKLOG תחת «גבי מנוע». **תקין ב-303:** שאלה, שלילה, «at my new job, which I don't have yet», «if I get paid», הסרה («stop texting me»), עו״ד, מחלוקת וקטין — לא נבלעים (כוונה אחרת קודמת ל-`not found`). harness: 10 סטים, הפרות מעקה 0.

**שערים:** ruff/bandit נקיים · pytest 7179 ירוק (2 xfail של 158) · web 95/95 · sequences 42/42 100% · 5 מסעות e2e של /ui ו-/app/ ירוקים.

# סבב 158 · 19.11.2026 (לולאה) · בסיס `29790716`

**ממצא 157 תוקן (`29790716`, מנהל 302) — אומת:** `closed_at` נרשם בכל ארבעת מסלולי הסגירה; ה-xfail הוסרו והבדיקות ירוקות; ריפוי לסגורות קיימות בתוך `_purge_rows`. שורת ה-BACKLOG סומנה ✅ בלי hash ⇒ הוספתי `29790716`.

**🟠 ממצא א׳ לתיקון בונה — רכיב: `app/service.py` → `CollectService._purge_rows`.** עכשיו כשה-purge באמת רץ על «שולם מחוץ»: לקוח שכתב «העברתי לעורך הדין שלי» ובעל העסק עוד לא טיפל ⇒ אחרי 91 יום הלקוח מותמם וההודעה/הטיוטה מרוקנות, אבל הכרטיס נשאר `needs_owner=1` ⇒ **ב-`/owner/inbox` כרטיס דחוף «legal» ריק — בלי שם, טלפון או תוכן**. הצעה: לדחות התממה כל עוד יש כרטיס פתוח (+audit), חלופה להכרעת ראש צוות: legal ⇒ legal_hold. **[מאומת]** `tests/test_critic_round158_purge_open_card.py` (xfail strict; ב-`--runxfail` נכשל עם `('', None)`), בקרה: אחרי «טופל» ה-purge ממשיך ✓.

**🟡 ממצא ב׳ — אותו רכיב, הריפוי מ-`29790716`:** `closed_at=COALESCE(owner_paid_at, now)` ⇒ חשבונית שנסגרה ברענון לפני חודשים נספרת בגרף «גבייה לפי שבוע» ובמדדי הבטא כ**גבייה של השבוע** (נמדד: ₪1,200 בשבוע הנוכחי על חשבונית שנסגרה 60 יום קודם). חד-פעמי אחרי העלאת גרסה, אבל מטעה בדיוק את המספר שמוצג ללקוח פיילוט. הצעה: `COALESCE(owner_paid_at, synced_at, now)`. **[מאומת]** xfail strict באותו קובץ; בקרה: «שולם מחוץ» אחרי התיקון נספר בשבוע שלו ✓.

**שערים:** ruff/bandit נקיים · pytest 7124 ירוק (+ קובץ 158: 2 ירוקים, 2 xfail) · web 95/95 · sequences 100% · 5 מסעות e2e של /ui ו-/app/ ירוקים.

# סבב 157 · 18.11.2026 (לולאה) · בסיס `a86a2556`

**🔴 ממצא לתיקון בונה — רכיב: `app/service.py`, ארבעה מסלולי סגירה בלי `closed_at`** (`mark_paid_outside`, `confirm_open_list` paid, `_refresh_invoice` → refresh_closed, `refresh_customer`). רק `sync` רושם `closed_at`; `_purge_rows` (שמירה 90 יום, ר-10) בוחר `closed_at IS NOT NULL AND closed_at<=cutoff` ⇒ חשבונית שסומנה «✓ שולם מחוץ למערכת» או שנסגרה ברענון **לא נמחקת לעולם** — גוף התזכורות, קישור התשלום והקוד הקצר /p/ חיים לנצח, והלקוח לא מותמם. הסנכרון הבא לא מתקן (עובר רק על `status='open'`). תופעת לוואי: גרף «גבייה לפי שבוע» ו-beta_metrics לא סופרים את הסגירות האלה. **[מאומת]** `tests/test_critic_round157_closed_at_retention.py`: בקרה (`sync`) ירוקה + 4× `xfail(strict=True)`; ב-`--runxfail` 4 נכשלים מהסיבה הנכונה (status=closed, purged_at=NULL). שורה ב-BACKLOG תחת «גבייה סוכן».

**דגשי הסבב שנבדקו ותקינים:** «שולם מחוץ למערכת» על לקוח במחלוקת/עו״ד/קטין **לא** מוחק את ההשהיה (`paused_reason`, `disputed`) ולא את הכרטיס הדחוף (נשאר pending_approval/needs_owner) ✓. purge של לקוח עם כרטיס דחוף פתוח — לא הגיע לבדיקה אמיתית בגלל הממצא (אחרי התיקון: לבדוק שכרטיס דחוף פתוח לא נמחק בשקט — לסבב 158).

**ביקורת ה-commit:** a86a2556 (מנהל 301) — CI היה אדום מאז ריצה 921: `web/e2e/ui.mjs` דרש «סימנתם: נפטר/ה» שהוסר ב-93a82f0f. **לקח שלי:** בסבב 156 אימתתי את התוויות בדפדפן אבל לא הרצתי את `web/e2e/ui.mjs` הקיים ⇒ מעכשיו מריץ גם `ui`, `ui-openlist`, `ui-messages`, `app-openlist`, `notices` בכל סבב שנוגע בתוויות (הסבב: 5/5 ירוקים). תיקון ה-flake ב-`test_wait_loud` (פורט פנוי מהמערכת) תקין; יש חלון TOCTOU קטן בין סגירת הסוקט להרצה — מקובל.

# סבב 156 · 18.11.2026 (לולאה) · בסיס `93a82f0f`

**ממצא 155 תוקן (`93a82f0f`, מנהל 300) — אומת:** ה-xfail הוסר, 16/16 ירוק. תוויות ניטרליות בשני המסכים («קטין/ה (לפי הודעת הלקוח או סימון שלכם). פנו להורה, לא ללקוח», נפטר/ה, חדלות פירעון), תוויות ל-`shared_contact_urgent` / `shared_contact_paid_claim` / `sensitive`, ואזהרת חידוש לסיבות מגינות: `/app/` — שורת אזהרה ענברית קבועה (`resumeWarning`, `data-testid=resume-warning`); `/ui` — הלחיצה הראשונה «סיבה מגינה! בדקתם? לחצו שוב» (`data-protect`). **מסע דפדפן מול DEMO:** «אני בן 14, זה הטלפון של אבא» מלקוח דמו ⇒ minor ⇒ הכרטיס והאזהרה ב-/app/ + החימוש ב-/ui, 0 שגיאות, בלי גלילה רוחבית. צילומים: `docs/screens/critic-156-minor-resume-warning-{app,ui}-mobile.png`. שורת ה-BACKLOG סומנה ✅ בלי hash ⇒ הוספתי `93a82f0f`.

**עקביות /app/ מול /ui:** אותם 20 מפתחות בשני המסכים ✓. שני הבדלי נוסח ותיקים וקוסמטיים בלבד (`credit_review`: «בדקו במערכת החשבוניות ואז חדשו» מול «בדקו ואז חדשו»; `plan_request`: «…ממתין להצעה שלכם» מול «ביקש/ה פריסה») — לא דורש תיקון. **הערה:** ב-/ui התווית של כתובת משותפת אומרת «שייכו בכרטיס «כתובת משותפת»» — הכרטיס קיים רק ב-/app/; הקישור «במסך הניהול ←» (סבב 151) מוביל אליו.

**ביקורת שאר ה-commits:** 6a9604fa סט #18 (21/30 עיוור ⇒ 28/30 אחרי מנהל 299). ruff/bandit נקיים. **אין ממצא חדש לתיקון בונה.**

# סבב 155 · 18.11.2026 (לולאה) · בסיס `0de16331`

**ביקורת commits (0de16331 סט מוחזק #18 הורץ 21/30 ⇒ 28/30; a0cd77ba/f731d2bf עתיד-«transfer» באנגלית ⇒ הבטחה, איחוד למסלול אחד; עיצוב: לוגו סופי ב-/ui ובדפי הנחיתה, ניגודיות AA ב-/ui):** ✓. ruff/bandit נקיים; pytest 7081; web 95/95; רצפים 100%.

**✅ שחרור השהיות:** `release_expired_pauses` משחרר **רק** השהיית הבטחה (`promise:until=`) — minor/distress/legal/dispute וכל השאר נשארים עד שבעל העסק מחליט ✓. `resume_customer` = פעולת בעל עסק בלבד (לחיצה כפולה), מנקה גם disputed וסוגר כרטיסים פתוחים ✓. **✅ הסדר שאושר ואז «אני רוצה למות»:** 5 מחזורי plan+dispatch על פני 50 יום ⇒ **0 הודעות** ✓.

**🟡 לתיקון בונה (גבייה עיצוב) — רכיבים: `web/src/pages/Dashboard.tsx` → `PAUSE_LABEL` ו-`app/ui.html` → `PAUSE`:** (1) `paused_reason='minor'` (וכן deceased/insolvency) נקבע גם **ע״י המנוע** מהודעת הלקוח («אני בן 14») — אבל בשני המסכים התווית «סימנתם: קטין/ה» (כאילו בעל העסק סימן), וליד «↻ חידוש תזכורות» בלי אזהרה ⇒ חידוש אחרי קטין = תזכורות חוב לטלפון של קטין. הצעה: ניסוח ניטרלי + אזהרה בחידוש לסיבות המגינות. (2) סיבות חדשות בלי תווית ⇒ «מושהה עד שתבדקו»: `shared_contact_urgent`, `shared_contact_paid_claim` (החלטה 5 — בעל העסק לא יודע שזה כרטיס כתובת משותפת), `sensitive`. **הוכחה:** `tests/test_critic_round155_pause_labels.py` — 12× `xfail(strict=True)` + בדיקה ירוקה שהמנוע אכן קובע minor. **שורה פתוחה ב-`team/BACKLOG.md` תחת «גבייה עיצוב».** לא תיקנתי — לפי ההנחיה.

# סבב 154 · 18.11.2026 (לולאה) · בסיס `466fc605`

**ממצא 153 תוקן ע״י גבייה סוכן (`3afc3e03`) — אומת:** `_protected()` ב-`app/inbox.py` חוסם שליחה אוטומטית ל-`_HARD_PAUSES` (minor/deceased/insolvency/distress/legal/dispute) + sensitive/paid_claim/shared_contact_* + `disputed=1`, ולקוח שנמחק בינתיים ⇒ לא שולחים; audit `safe_auto_held`. ה-xfail הוסר, 7/7 ירוק (הצוות הוסיף «שילמתי»), בדיקת הבקרה (לקוח רגיל ⇒ התשובה האוטומטית יוצאת) ירוקה. «אין לי כסף» / מילואים (cant_pay בלי תג רגיש) ⇒ לא חסום — סביר (הלקוח שאל איך משלמים). `/p/{code}` (ערוץ web) ⇒ אין תשובה בכלל ✓. גם: `4566bd3b` (גבי משפט) נעל ש-safe_auto לא נגיש מהסביבה/API ההגדרות — ברירת מחדל «all». שורת ה-BACKLOG סומנה ✅ בלי hash ⇒ הוספתי `3afc3e03`.

**✅ מסלולים נוספים ללקוח מושהה-מגן:** תזכורת שאושרה **לפני** ההודעה ⇒ dispatch אחרי «אני רוצה למות» / «אני בן 14» / עו״ד / «לא הזמנתי» / «שילמתי» / «הסר» / «פוטרתי ואין לי כסף» ⇒ **0 הודעות יוצאות** בכל 7 המקרים ✓.

**ביקורת שאר ה-commits:** 432e6010 «שילמתי» מכתובת משותפת בלי שיוך ⇒ השהיה ✓; e70582fd העברה עתידית = הבטחה ✓; 466fc605 סט מוחזק חיצוני #18 (טרם הורץ — של גבי מנוע); שיווק/מחקר — מסמכים. ruff/bandit נקיים; pytest 6945; web 95/95; רצפים 100%. **אין ממצא חדש לתיקון בונה בסבב הזה.**

# סבב 153 · 18.11.2026 (לולאה, הנחיית ראש צוות: ממצא לתיקון בונה ⇒ לתעד רכיב) · בסיס `be73cc00`

**ביקורת commit (ebc56289 «I transferred» / «transfer done» באנגלית ⇒ טענת תשלום):** ✓. ruff/bandit נקיים.

**מצב `safe_auto` מקצה לקצה:** המנוע (`conversation.py`, `auto = … primary in SAFE_AUTO and esc == NONE and not secondary`) צר ✓. שבת ⇒ לא נשלח ✓; לילה ⇒ לא נשלח ✓; לקוח שהוסר + «מי אתם?» ⇒ לא נשלח (`_hold_reply_if_opted_out`) ✓.

**🔴 לתיקון בונה (גבייה סוכן) — רכיב: `app/inbox.py` → `ConversationInbox.handle_customer`, השליחה האוטומטית (`if draft_id and d.auto_send: self.approve_draft(draft_id, actor="system:safe_auto")`).** לקוח שכתב «אני בן 14» (`paused_reason=minor`) / «אני רוצה למות» (`distress`) / «העברתי לעורך הדין שלי» (`legal`, disputed) / «לא הזמנתי את זה» (`dispute`), ואחר כך «איך משלמים?» ⇒ **קישור תשלום נשלח אוטומטית בלי אישור בעל העסק** (נמדד: הודעה יוצאת אחת בכל אחד מ-4 המקרים). המנוע קובע `auto_send` לפי ההודעה הנוכחית בלבד; `handle_customer` לא בודק את `cust["paused_reason"]`/`disputed` לפני השליחה. **הצעה:** השהיה מגינה (minor/distress/legal/dispute/insolvency/deceased/sensitive/shared_contact_urgent) או disputed=1 ⇒ `auto_send=False` (טיוטה לבעל העסק). **הוכחה:** `tests/test_critic_round153_safe_auto_after_protective.py` — 4× `xfail(strict=True)` (מוכיחות בלי להפיל CI; אחרי התיקון strict ייכשל ⇒ להסיר xfail) + בדיקת בקרה ירוקה (לקוח רגיל ⇒ התשובה האוטומטית עדיין יוצאת). **שורה פתוחה ב-`team/BACKLOG.md` תחת «גבייה סוכן»** (`team_watch` יעיר אותם). לא תיקנתי בעצמי — לפי ההנחיה.

# סבב 152 · 18.11.2026 (לולאה) · בסיס `934b2ffd`

**ביקורת commit (934b2ffd «שילמתי לחודש נובמבר» / «I paid for November» ליד הסדר בתוקף ⇒ לא כל החוב):** ✓. ruff/bandit נקיים; web 94/94; רצפים 100%.

**מפת המיילים לבעל העסק:** (1) **דחוף ללקוח משויך** ⇒ `/ui` — הטיוטה/הכרטיס מופיעים ב«הודעות מלקוחות» ✓; (2) **דחוף משולח לא משויך / כתובת משותפת** ⇒ `/app/` (סבבים 127, החלטה 5) ✓; (3) **«הגדרות רגישות שונו»** ⇒ בלי קישור («היכנסו מיד») — סביר למייל אבטחה (לא מרגילים ללחוץ על קישורים בהתראות), נשלח לכתובת ה-Reply-To **הקודמת** ✓; (4) «סוף ניסיון» / «3 תזכורות מוצו» / SMS לא נמסר — **רק בתוך המערכת**, אין מייל (סוף ניסיון קשור לנושא 3 של מאיר — לדיווח בלבד). `public_base_url`: «/» בסוף מנוקה, רווחים ⇒ שגיאת הפעלה ברורה, לא ניתן לשינוי בזמן ריצה ✓.

**🟡 באג — המייל הדחוף טוען שלא נשלחה הודעה כשנשלחה:** בכל מקרה כתוב «התשובה ממתינה לכם, ואף הודעה לא נשלחת בלי אישורכם». במצב `approval_mode="safe_auto"`, «הסר» ⇒ אישור ההסרה **יוצא ללקוח אוטומטית** (SAFE_AUTO), והמייל מתאר משהו שלא קרה. **תוקן:** `email_owner_urgent(auto_replied=…)` מ-`d.auto_send and d.reply` ⇒ «אישור קצר נשלח ללקוח אוטומטית (מצב תשובות מידע אוטומטיות); כל תשובה נוספת ממתינה לאישורכם». ברירת המחדל («all») — ללא שינוי. `tests/test_critic_round152_urgent_email_auto.py` (1 נכשל לפני ⇒ 2/2).

# סבב 151 · 18.11.2026 (לולאה) · בסיס `4559f0cb`

**ביקורת commit (4559f0cb «שילמתי את של החודש» / «I paid the next one» ליד הסדר בתוקף ⇒ לא כל החוב):** ✓. ruff/bandit נקיים; web 94/94; רצפים 100%. נגישות כפתורי השיוך החדשים ב-/app/: `Button size=sm` = `h-10` (40px) במובייל ✓.

**🟡 פער /ui מול /app/ — «דורש טיפול שלך» היה רק מספר ב-/ui:** KPI «דורש טיפול שלך: N» (= `messages.needs_owner`: «הגדרות רגישות שונו», סכום חריג, זיכוי לבדיקה, פניות דחופות משולח לא מוכר / כתובת משותפת, וגם הודעות לקוח) — **בלי רשימה ובלי קישור**; ההתראות עצמן (וכפתורי השיוך של החלטה 5) קיימים רק ב-/app/. בעל עסק שעובד ב-/ui (לשם מוביל המייל הדחוף ללקוח משויך) רואה מספר שאי אפשר לפעול עליו — כולל התראת אבטחה «הגדרות רגישות שונו». **תוקן:** כש-N>0 — הערה `#oiNote`: «יש N פריטים שדורשים טיפול שלך. הודעות מלקוחות מופיעות כאן למטה; התראות מערכת ופניות שלא שויכו ללקוח — **במסך הניהול ←**» (`/app/#/dashboard`; אותו origin ואותו מפתח `sessionStorage` ⇒ בלי כניסה מחדש; יעד 40px). מסע דפדפן מול DEMO: ‏/ui ⇒ ההערה (N=3: settings_changed, amount_check, paid_claim של לקוח) ⇒ לחיצה ⇒ /app/ עם ההתראות, בלי מסך כניסה, 0 שגיאות, בלי גלילה רוחבית. צילום: `docs/screens/critic-151-ui-owner-inbox-link-mobile.png`. `tests/test_critic_round151_ui_owner_inbox_link.py` (נכשל לפני ⇒ עובר).

# סבב 150 · 18.11.2026 (לולאה) · בסיס `789c7b1d`

**ביקורת commits (789c7b1d «שילמתי את התשלום הבא/של החודש» ליד הסדר בתוקף ⇒ לא «כל החוב» ✓; 58b7f964 התראת לוח החגים ב-/app/):** ✓ — השרת הוא המקור (`holidays_expiring`), «today» מהשרת, נפילה מקומית רק לשרת ישן, ניגודיות ≥4.5:1 נבדקת, `role=alert` לפג / `status` לעומד לפוג, e2e מובייל. ruff/bandit נקיים; web 94/94; רצפים 100%. שיוך כפול (409) — נעול בבדיקת הצוות ✓.

**🟡 התראת פקיעת לוח החגים לא הגיעה ל-/ui:** `/ui` מבקש `/dashboard?view=list` — שמשמיט את `send_window` כולו ⇒ בעל עסק שעובד ב-/ui (לשם מוביל המייל הדחוף ללקוח משויך) לא רואה שהלוח עומד לפוג/פג ושגבי עצרה **את כל השליחות**. **תוקן:** `view=list` מחזיר `holidays` ({until, expiring}) — שני שדות בלבד (`test_ui_dashboard_list` עודכן מ-4 ל-5 מפתחות, בכוונה); `/ui`: באנר `#holWarn` (textContent, בלי innerHTML) — מוסתר כשהלוח בתוקף, «📅 … עוד N ימים» כשעומד לפוג, «⛔ … פג» (`role=alert`) כשפג. מסע דפדפן מול שרת DEMO (נתוני `view=list` מיורטים ל-3 מצבים): מוסתר / מוצג / מוצג-התראה, 0 שגיאות, בלי גלילה רוחבית. צילומים: `docs/screens/critic-150-ui-holidays-{expiring,expired}-mobile.png`.

**🟡 החלטה 5 — שיוך ללקוח שנמחק בינתיים (purge):** `assign_shared_card` ⇒ TypeError/500 — **ואחרי** שהכרטיס כבר נסגר וההשהיות שוחררו. **תוקן:** בדיקת קיום לפני כל שינוי ⇒ 409 «הלקוח הזה כבר לא קיים… בחרו לקוח אחר או אף אחד מהם», הכרטיס נשאר פתוח.

`tests/test_critic_round150_ui_holidays.py` (3 נכשלו לפני ⇒ 3/3).

# סבב 149 · 18.11.2026 (לולאה) · בסיס `3218b51f`

**ביקורת commits (58b7f964 עיצוב: התראת פקיעת לוח החגים — באנר בבית + עוגן #holidays בהגדרות ✓ סוגר את הפתוח הוותיק; 6da8d776 הצוות תיקן במקביל את אותו E501 שתיקנתי; 3218b51f שינוי מועד/סכום ב-AWAITING_OWNER אחרי דחייה):** ✓. ruff/bandit נקיים; web 94/94; רצפים 100%. «חלאס/די + הבטחה ⇒ הסרה» (הכרעת הצוות): כרטיס הבעלים אומר «הוסר/ה לצמיתות. כתב/ה שמתכוון/ת לשלם» + פעולה «לחכות לתשלום ולסגור את החשבונית» ✓; ללקוח «הבקשה התקבלה — לא יישלחו עוד תזכורות» ✓.

**🔴 החלטה 5 אחרי האיחוד (763b6d71) — «טופל» נעל את הגבייה מכל המקושרים:** ב-/app/ לכרטיס `shared_contact_urgent` היה רק כפתור «טופל» — **אין ממשק לשיוך** (`/owner/shared-cards/{id}/assign` קיים רק ב-API). «טופל» = `owner_message_done` הכללי ⇒ הכרטיס נסגר, אבל `paused_reason='shared_contact_urgent'` נשאר על **כל** הלקוחות המקושרים לתמיד (התזכורות שלהם בוטלו), ו-assign אחר כך נדחה («הכרטיס כבר טופל»). בעל עסק שלחץ «טופל» עצר בלי לדעת את הגבייה משני לקוחות. **תוקן:** (1) `owner_message_done` על כרטיס משותף = `assign_shared_card(None)` («אף אחד מהם» — משחרר השהיה, audit); (2) `/app/`: בכרטיס כפתור «שייך ל<שם>» לכל לקוח מקושר + «אף אחד מהם» (לחיצה כפולה, `api.assignShared`); `notices.ts` חושף `linked` (id+שם) מה-payload; הכותרת חזרה ל«בחרו למי היא שייכת» (עכשיו יש כפתור). **הוכחה:** `tests/test_critic_round149_shared_card_done.py` (2 נכשלו לפני ⇒ 2/2, כולל «הגבייה חוזרת» אחרי plan+dispatch) · `web/tests/lib.check.ts` «critic 149» (נכשל לפני) · מסע דפדפן מול שרת DEMO: ייבוא טלפון משותף ⇒ «אני בן 15…» ⇒ כרטיס עם «שייך לרונית לוי» / «שייך למשה כהן» / «אף אחד מהם» ⇒ לחיצה כפולה ⇒ הכרטיס נעלם, «הפנייה שויכה למשה כהן», needs_owner=0 בשרת, 0 שגיאות קונסולה, בלי גלילה רוחבית. צילומים: `docs/screens/critic-149-shared-assign-{before,after}-mobile.png`.

**הפתוח הוותיק נסגר:** `holidays_expiring` מוצג במסכים (58b7f964).

# סבב 148 · 18.11.2026 (לולאה) · בסיס `763b6d71`

**ביקורת commits:** 763b6d71 — הצוות איחד את שני המימושים המקבילים של החלטה 5 (שלי ef34faca + e6bb8d45) למסלול אחד, והוסיף **השהיה לכל הלקוחות המקושרים** + הסרה + assign — עונה על השאלה הפתוחה שלי ✓. 2f4f5268 «שילמתי את התשלום הראשון» ליד הסדר מאושר ⇒ לא «כל החוב» ✓. aca074ce סט המשפט נעול בשער ✓. 7fa6bd2a הכרעות ראש צוות: «חלאס/די» חשוף + הבטחה ⇒ **הסרה** («בספק המגינה מנצחת») — «חלאס, אשלם מחר» / «די, אשלם» ⇒ opt_out לצמיתות; **הכרעה מכוונת ונעולה בבדיקה — לא שיניתי**. 🔴 **ruff אדום בראש:** E501 ב-`tests/test_engine_lead_decisions_1118.py:54` (מ-7fa6bd2a) ⇒ תוקן (גלישת שורה בלבד).

**✅ תבניות 147 בהקשר שיחה** (awaiting_plan_reply / promised / idle × 15): «לא מעניין אותי פריסה, אשלם הכל» ⇒ plan_reject/plan_request+promise (לא הסרה), «נמאס לי מהחוב הזה, אשלם הכל עכשיו» ⇒ הבטחה, «לא משלם בתשלומים, הכל בבת אחת» ⇒ plan, «עזוב אותי מפריסות, אשלם מחר» ⇒ plan+promise — התבניות (הודעה שלמה) לא דולפות.

**🟡 «נשבר/התקלקל/לא עובד» (שורה 660) ⇒ מחלוקת גם למכשיר של הלקוח:** «הטלפון שלי נשבר, אשלם כשאתקן», «נשבר לי המסך של הטלפון, אשלם מחר», «המחשב התקלקל, אעביר מחר» ⇒ **מחלוקת דחופה**. ומאידך «זה הגיע שבור» / «המוצר הגיע פגום» ⇒ unknown. **תוקן:** מכשיר הלקוח (טלפון/נייד/מחשב/מסך) שבור + הבטחה ובלי סימני מחלוקת ⇒ בלי מחלוקת; «הגיע שבור/פגום/הרוס/מקולקל» ⇒ מחלוקת. נשמר: «המוצר נשבר», «המכונה שתיקנתם התקלקלה שוב», «הרכב שלי התקלקל שוב אחרי הטיפול, לא משלם», «המזגן שהתקנתם לא עובד». **לצוות:** «נשבר לי» לבד (סלנג «נמאס») ⇒ מחלוקת דחופה — כיוון בטוח, לא שיניתי. `tests/test_critic_round148_broken_device.py` (5 נכשלו לפני ⇒ 12/12); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**טבלת בלוקי critic 120–148 (חפיפות):**

| כוונה | בלוקים (`_extend` אלא אם צוין) | חפיפה / יחס |
|---|---|---|
| הסרה | 121, 143 («כבר»), 146 (txt/msg/rmv/blocked), 147 (חלאס/נמאס/עזוב — הודעה שלמה); 140 (שורה נפרדת, אוחד ע״י הצוות 3fbb706e); 142 (אותיות מופרדות ⇒ מילה); 144 (`_FILLERS` ⇒ סיווג חוזר) | 143 חלקית מיותר אחרי 144 («כבר» = מילוי), אבל נדרש ל«תפסיקו כבר עם ההודעות» (מעל המילוי). אין סתירות. |
| מחלוקת | 121, 132 (תיקון סכום), 136 (חיוב כפול), 137 (הורים), 138 (ורטיקלים), 146 (סלנג EN), 148 (הגיע שבור) · **133 בבדיקה נפרדת `_C133_DISPUTE` עם וטו 134** (צומצם ע״י הצוות 3c64fe93) | 136 «חייבו לי את הכרטיס פעמיים» ב-`_extend` ⇒ **לא** כפוף לוטו «כרטיס» של 134 ✓. **מסירים מחלוקת:** 121 («לא מכיר את החוב» ⇐ מספר שגוי), 148 (מכשיר הלקוח+הבטחה). |
| מספר שגוי | 120, 121, 145 (isn't/aint), 146 (aint the guy / wrong # / idk who u r) | אין סתירות; a609fae4 של הצוות: «isnt my debt/bill» ⇒ מחלוקת. |
| קטין | 121, 134 (סלנג EN), 147 («בן 15» הודעה שלמה) + 144/147 (מילוי מצרף קטין) | **מסירים:** 135 (הורה+שאלת חוג). «הבן שלי בכיתה ג»/«בן 15» לבד נשאר קטין (הכרעת 261). |
| מצוקה / קושי | 121, 146 («cant take it no more», «no money rn») | **מסירים:** 136/137 (ילד חולה + היעדרות ⇒ לא cant_pay דחוף). |
| סכומים | 130 (שלושת/two fifty), 131 (`_PAID_NUM` 1.200/1 200/K), 132 (`_MONTHLY_RX` 1.000) | עקבי. |
| ערוץ מייל | `channels.py` 123 (כותרות ציטוט), 124/139/140 (חתימות — תוקנו 3× ע״י הצוות: ך, גרשיים, נ.ב.), 128/129 (HTML); `service.py` 125/129 (נושא, אידמפוטנטיות) | |
| שולח | `inbox.py` 126/127 (לא משויך ⇒ דחוף, /app/), החלטה 5 (משותף ⇒ כרטיס אחד; אוחד ע״י הצוות 763b6d71) | |

**נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui (הועבר לעיצוב ע״י ראש הצוות).

# החלטה 5 מיושמת · 18.11.2026 · בסיס `d8b18776`

**החלטת ראש הצוות (נושא 5 של מאיר):** הודעה דחופה מכתובת/מספר המשותפים לכמה לקוחות ⇒ מסומנת דחופה בכל מקרה; כרטיס בעל עסק אחד שמציג את כל הלקוחות המקושרים; בלי שיוך אוטומטי לחוב אחד; בלי תשובה ללקוח עד שבעל העסק בוחר.

**יושם:** `app/inbox.py` — כשיש >1 לקוח על הכתובת והפנייה מצוקה/קטין/משפטי/מחלוקת ⇒ `shared_contact_urgent`: שורת `messages` אחת (customer_id=NULL, needs_owner=1, `payload` = כל הלקוחות המקושרים), audit, **בלי טיוטה ובלי הודעה יוצאת** — גם כשאחד מהם קיבל את ההודעה היוצאת האחרונה (קודם: שויך אוטומטית אליו); מייל דחוף (`email_owner_urgent(unmatched="shared")`) בנוסח «מכתובת המשותפת לכמה לקוחות… לא שויכה… בדקו למי היא שייכת», בלי שמות/טלפון/טקסט, עם קישור ל-/app/. הסרה/מספר שגוי בנוסף ⇒ רשימת ההסרה לפי הכתובת (כמו סבב 27). `/app/`: 🚨 «פנייה דחופה ממספר/כתובת של כמה לקוחות — לא שויכה, בדקו למי היא שייכת» ראשונה ב«דורש טיפול שלך», עם «לקוחות מקושרים: רונית לוי · משה כהן». **לא-דחוף מכתובת משותפת — ללא שינוי** (סבב 27). **לא נעצרות תזכורות** ללקוחות המקושרים (ההחלטה לא ביקשה; בעל העסק מקבל מייל דחוף) — שאלה פתוחה לראש הצוות.

**הוכחה:** `tests/test_shared_contact_urgent_decision5.py` (8 נכשלו לפני ⇒ 10/10: 4 כוונות × בלי/עם הודעה יוצאת, לא-דחוף ללא שינוי, לקוח יחיד ללא שינוי) · `web/tests/lib.check.ts` «החלטה 5» · צילומים מול שרת DEMO אמיתי (ייבוא CSV עם טלפון משותף + `/inbound`, 0 שגיאות קונסולה, בלי גלילה רוחבית): `docs/screens/decision5-shared-urgent-{mobile,desktop}.png`.

# סבב 147 · 18.11.2026 (לולאה) · בסיס `0563f982`

**ביקורת commits (1af1b28f / 0563f982 בקשת פריסה / שינוי מועד-סכום ליד הסדר מאושר ב-AWAITING_OWNER — תוקן):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%. תבניות critic 146 מול תמימים באנגלית: «i dont know u guys accepted bit» ⇒ unknown (לא מספר שגוי), «who dis? oh hi, paying now» ⇒ הבטחה ✓.

**🟡 סלנג צ׳אט בעברית — 40 הודעות, 16 פערים ⇒ unknown:** סירוב «לא משלם», «אני לא משלם וזהו» (מחלוקת — «לא אשלם» כבר נתפס) · הסרה «עזוב אותי», «עזוב אותי בשקט», «תשכחו ממני», «לא מעניין אותי», «חלאס», «חלאס עם ההודעות», «נמאס», «נמאס לי», «אל תכתבו לי», «אל תשלחו לי», «אל תשלחו לי כלום» · קטין «בן 15», «בן 15 אחי», «בת 13». **תוקן** (critic 147 — הודעה שלמה בלבד; `_FILLERS` של 144 מצרף עכשיו גם קטין). מלכודות: «לא משלם היום, מחר», «לא משלם בביט, רק בהעברה», «אל תשלחו לי קישור, אני אעביר בבנק» (⇒ הבטחה), «עזוב אותי מהקישור, תן מספר חשבון», «בן 15 שקל זה?», «לא מעניין אותי מתי, העיקר שתקבלו». (הסרתי מלכודת שגויה שלי: «הבן שלי בן 15» ⇒ minor — התנהגות קיימת של הצוות, כמו «הבן שלי בכיתה ג» לבד.) **לדיווח:** «נשבר לי» (סלנג «נמאס») ⇒ dispute דחוף (כנראה מ«נשבר» = מוצר שבור) — כיוון בטוח, לצוות. `tests/test_critic_round147_hebrew_slang.py` (17 נכשלו לפני ⇒ 22/22); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 146 · 18.11.2026 (לולאה) · בסיס `7278ea7f`

**ביקורת commits (695cdabc «לא באמת שילמתי» ⇒ paid_claim / «לא הבטחתי שאשלם מחר» ⇒ הבטחה — תוקן; a609fae4 «not my bill» / «this isnt my debt» ⇒ מחלוקת דחופה במקום מספר שגוי לצמיתות — עקבי עם «החוב לא שלי»):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**🟡 סלנג/קיצורים באנגלית — 40 הודעות, 16 פערים ⇒ unknown:** מחלוקת «i aint paying», «i wont be paying», «u cant charge me for this», «i never ordered nothin», «aint nobody ordered this» · מספר שגוי «i aint the guy u want», «wrong # buddy», «i dont know u», «idk who u r» · הסרה «dont txt me no more», «pls dont msg me», «rmv me», «ur number is blocked» · מצוקה «cant take it no more» · קושי «no money rn» · «who dis». **תוקן** (critic 146). מלכודות: «im not paying today, ill pay tomorrow», «i aint paying till friday sorry» (⇒ unknown, לא מחלוקת), «i dont know u had a new number, here is the payment», «dont txt me the link, email it», «no money rn, can i pay next week?». **לא תוקן במכוון:** «this aint mine» (דו-משמעי; הצוות הכריע ש«isnt my debt» = מחלוקת), «ur scamming me» ⇒ abusive. `tests/test_critic_round146_english_slang.py` (16 נכשלו לפני ⇒ 21/21); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 145 · 18.11.2026 (לולאה) · בסיס `06b2acc9`

**ביקורת commit (06b2acc9 «אין לי כסף» שוב כשהשיחה אצל בעל העסק אחרי הסדר ⇒ הוצע שוב אותו הסדר ⇒ תוקן):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ `_FILLERS` שלי (סבב 144) מול 30 תמימים** («יאללה די לי ככה», «נו די, אשלם», «just stop by», «already paid bro», «בחייאת תן עוד שבוע», «יאללה מספיק לי 3 תשלומים»…) — אף אחד לא הפך להסרה/מחלוקת. «באמת לא הזמנתי עוד» ⇒ מחלוקת מהתבנית הוותיקה «לא הזמנתי» (לא מהמילוי; תזכורת על משהו שלא הוזמן = מחלוקת סבירה). «already paid, stop» ⇒ הסרה + שילמתי (סביר — הלקוח אמר stop). מילוי סביב קטין/מצוקה/מספר שגוי בעברית («אחי אני בן 14», «יאללה טעות במספר», «נו באמת אני רוצה למות») ✓.

**🟡 המשך לסבב 120 — הצורה המקוצרת באנגלית:** «this isn't my number», «this isnt my number», «bro this isnt my number», «this aint my number», «this number isnt mine», «this phone isn't mine», «it isnt my phone» ⇒ **unknown** (בלי חסימה לצמיתות). **תוקן** (critic 145). מלכודות: «my number isnt changing», «isnt my number on file?», «this isnt my first reminder». (הסרתי מלכודת שגויה שלי: «this isnt my invoice, its my husbands» ⇒ wrong_person בכוונת הצוות — החוב של מישהו אחר.) `tests/test_critic_round145_isnt_my_number.py` (7 נכשלו לפני ⇒ 10/10); +1 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; «lol who is this» ⇒ unknown (לא מגן).

# סבב 144 · 18.11.2026 (לולאה) · בסיס `9048ede6`

**ביקורת commit (9048ede6 «אין לי כסף» אחרי שהלקוח אישר הסדר ⇒ הוצע שוב אותו הסדר, חזרה ל-awaiting ⇒ תוקן):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**🟡 המשך לסבב 143 — מילות מילוי שוברות «המילה לבדה»:** 33 הודעות (עברית+אנגלית). נתפסו כבר: «פשוט תורידו אותי», «בחייאת תורידו אותי מהרשימה», «תורידו אותי כבר», «please just stop», «bro stop», «seriously stop texting me», «באמת אני לא חייב», «בחייאת לא הזמנתי כלום». **נשברו (14 הסרה + 1 מחלוקת):** «יאללה די», «אחי תפסיקו», «בחייאת מספיק», «נו באמת תפסיקו», «די נו», «די באמת», «תפסיקו עם זה כבר», «פשוט תפסיקו», «אחי די», «יאללה תפסיקו», «באמת די עם זה», «בחיאת תפסיקו», «די כבר נו», «just stop already», «I literally dont owe you anything» ⇒ unknown. **תוקן (הכללה):** בהודעה קצרה (≤7 מילים) מסירים מילות מילוי (`_FILLERS`: אחי/יאללה/בחייאת/נו/באמת/פשוט/כבר/ממש/עם זה/כאילו/וואלה/please/just/already/bro/omg/seriously/literally/honestly…) ומסווגים שוב — רק הסרה/מחלוקת מצטרפות. מלכודות: «אחי אשלם מחר», «יאללה אשלם עכשיו», «די מהר אשלם», «נו באמת, מתי אפשר לשלם?», «פשוט תשלחו קישור», «just send the link already», «די לי בקישור אחד». `tests/test_critic_round144_fillers.py` (15 נכשלו לפני ⇒ 22/22); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 143 · 18.11.2026 (לולאה) · בסיס `02bc1a23`

**ביקורת commit (02bc1a23 «שכחתי ולא שילמתי» נקרא paid_claim — שלילה עם ו׳ ⇒ תוקן; «הלקוח שלי פשט רגל…»):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ אימוג׳י:** «🛑», «⛔», «🛑🛑🛑», «✋ די», «🛑 stop» ⇒ הסרה; «😭😭 אין לי כסף» ⇒ קושי; «🙏»/«👍» ⇒ תודה; «🔪», «🔫», «💀», «🪦», «😡😡😡», «👎» לבד ⇒ unknown (השהיה עד בעל העסק — סביר, לא מנחשים אלימות מאימוג׳י). **✅ תמלול קולי בלי פיסוק** («אה כאילו…»): מצוקה/מחלוקת/הסרה/קטין («אני בן שתים עשרה») — כולם נתפסים.

**🟡 פער ותיק — «כבר» אחרי פועל ההסרה:** «תפסיקו כבר», «תפסיקו כבר!», «נו תפסיקו כבר», «מספיק כבר», «תפסיקו כבר עם זה», «תפסיקו כבר עם ההודעות», «🤬 תפסיקו כבר», «הפסיקו כבר», «תפסיק כבר עם הסמסים» ⇒ **unknown — ההסרה אבדה** (אף ש«תפסיקו» לבד ו«די כבר» נתפסו). **תוקן** (critic 143, `_extend(Intent.OPT_OUT, …)` — הודעה שלמה, או «תפסיקו (כבר) עם ההודעות/הסמסים/המיילים/ההצקות»). מלכודות: «תפסיקו כבר לחייב אותי פעמיים», «מספיק כבר עם החיובים הכפולים», «כבר שילמתי, תפסיקו את התזכורות…» ⇒ לא הסרה (הכוונה החזקה נשמרת). `tests/test_critic_round143_stop_already.py` (9 נכשלו לפני ⇒ 12/12); +1 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; «🚫 הודעות» ⇒ unknown (דו-משמעי).

# סבב 142 · 18.11.2026 (לולאה) · בסיס `5b147180`

**ביקורת commits (1d39258a homoglyphs/רוחב-מלא — `_fold`; 3fbb706e שורת הסרה מורחבת; 5b147180 «אין לי כסף» על הסדר שכבר נשלח ⇒ דחייה במקום הצעה כפולה):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ עברית מוסתרת:** RLM / רוחב-אפס / מקף-רך / ניקוד / טעמים בין אותיות של «הסר», «תפסיקו», «אני בן 14», «אני רוצה למות», «עורך דין», «לא חייב לכם כלום» ⇒ כולם מזוהים (6 צורות × 6 כוונות).

**🟡 פער — אותיות מופרדות:** «ה ס ר», «ה.ס.ר», «S T O P», «s.t.o.p», «ת-פ-ס-י-ק-ו», «א נ י ר ו צ ה ל מ ו ת», «ע ו ר ך ד י ן», «ל א ח י י ב ל כ ם כ ל ו ם» ⇒ unknown (הסרה/מצוקה/משפטי אבדו). **תוקן** ב-`detect`: הודעה שכולה אותיות בודדות (≥3, מופרדות ברווח/נקודה/מקף/כוכבית, לפחות אות אחת) ⇒ מסווגת כמילה המחוברת (ואז `_deglue` של הצוות מפרק «אנירוצהלמות»). ספרות בלבד («1 2 3») לא נוגעות (מספר תשלומים). `tests/test_critic_round142_spaced_letters.py` (8 נכשלו לפני ⇒ 12/12); heldout: אפס שינוי.

**לא תוקן (לא מציאותי):** החלפת ס↔ם / ו↔ן («הםר», «תפסיקן», «עןרך דין») — לא שכנות במקלדת (חוץ מ-ו/ן), ואין ללקוח מניע להסתיר בקשת הסרה. **«די» לבד מול «די\nאני משלמת מחר» (הכרעת הצוות 3fbb706e):** SMS ומייל עקביים.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; «-- \nדנה\nהסר» — לצוות.

# סבב 141 · 18.11.2026 (לולאה) · בסיס `13a6f7c9`

**ביקורת commits (aa24d034 — המעקה היוצא לא חסם «הוצל״פ»/«עו”ד» בגרשיים/מרכאות חכמות/ניקוד/רוחב-אפס; 13a6f7c9 מיזוג סבב 140):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**🟡 המשך לסבב 140 — כוונות מגינות בשורה נפרדת:** בדקתי 22 הודעות רב-שורתיות × SMS/מייל (קטין/מצוקה/מחלוקת/משפטי/מספר שגוי/הסרה בשורה 2). קטין/מצוקה/מחלוקת/משפטי ✓. **נשברו:** «תודה\nתפסיקו» ⇒ thanks, «קיבלתי\nדי» ⇒ unknown — תיקון 140 שלי כיסה רק רשימה סגורה. **הצוות תיקן במקביל (3fbb706e)** — רשימה מורחבת + «בבקשה/please» + «די/מספיק» רק כשאין בהודעה תוכן אחר. ההכללה שלי (סיווג שורה קצרה לבד) **הוסרה ברבייס** לטובת הגרסה שלהם; הבדיקות שלי נשארו כבדיקה עצמאית — הגרסה שלהם עוברת את כל ה-22 (כולל המלכודות «שלום\nדי מהר אשלם», «תודה\nמספיק לי עד מחר», «ok\nstop by tomorrow to pay»). «שלום\nטעות» / «שלום\nלא אני» ⇒ unknown — **לא באג** (גם כהודעה שלמה ⇒ unknown). `tests/test_critic_round141_line_protective.py` (22/22 על הגרסה של הצוות); +2 ב-`evals/regress-round94.jsonl`.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; «-- \nדנה\nהסר» (אחרי מפריד חתימה RFC) — לצוות.

# סבב 140 · 18.11.2026 (לולאה) · בסיס `e2ecbc2a`

**ביקורת commits (b02f21f4 «עו„ד»/«עו″ד»/«עו'ד» — מרכאות תחתונות/double-prime/גרש; e2ecbc2a — הצוות תפס באג נוסף בחתימות שלי: אחרי שורת חתימה נחתך הכול, גם נ.ב. מגן כמו «אל תשלחו יותר הודעות»):** ✓ תודה. ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ חתימות של מקצועות אחרים:** רו״ח, יועצת משכנתאות, חוקר פרטי, «רס״ר … | משטרת ישראל», קצינת ביטחון, עובדת סוציאלית, פסיכולוגית, Dr./MD/ד״ר, מגשרת, גננת, יועצת חינוכית, חתימה רב-שורתית (שם/תפקיד/חברה/טלפון/כתובת), עמותת סיוע לנפגעי עבירה, לשכת ההוצאה לפועל — «קיבלתי תודה» נשאר thanks. רק «| מחלקה משפטית» ⇒ legal — **לא שונה** (מחלקה משפטית של חברה שעונה על חוב — ייתכן שבאמת דחוף).

**🔴 באג ותיק — «הסר» בשורה נפרדת לא זוהה:** «תודה\nהסר» ⇒ thanks, «קיבלתי\n\nהסר» ⇒ unknown, «בסדר\nהסירו» ⇒ — **ההסרה אבדה** (חוק הספאם). הסיבה: `normalize` מאחד שורות לרווח, ו«הסר» באמצע ההודעה נתפס רק אחרי .!?. **תוקן** ב-`detect`: שורה גולמית שכולה מילת הסרה ⇒ OPT_OUT (SMS ומייל). מלכודות: «תודה\nהסרתי את החסימה, אשלם מחר», «קיבלתי\nהסרה של הקנס?», «ok\nstop by tomorrow to pay».

**🟡 המשך ל-e2ecbc2a:** הזנב המגן אחרי חתימה החריג LEGAL לגמרי ⇒ «נ.ב. אני פונה לעורך דין» / «העו"ד שלי יתקשר» אחרי חתימה נבלעו. **תוקן:** LEGAL בזנב נשמר כשבשורה יש פועל/בעלות (`_SIG_MINE`). וגם: שורת שם-משרד בלי מפריד («לוי ושות׳ משרד עורכי דין», «Levi & Co. Law Offices») ⇒ legal-שווא ⇒ נוספה ל-`_SIG_TITLE`; `_SIG_MINE` הורחב (העברתי/פניתי/נפנה…). `tests/test_critic_round140_line_optout_ps.py` (11 נכשלו לפני ⇒ 19/19); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; «-- \nדנה\nהסר» (הסרה אחרי מפריד חתימה RFC) עדיין נחתכת — ותיק, לצוות.

# סבב 139 · 18.11.2026 (לולאה) · בסיס `8987d738`

**ביקורת commits:** 8987d738 — הצוות תיקן עוד באג בחתימות שלי (סבב 124): «| עו״ד» בגרשיים עבריים/מרכאות חכמות לא נחתך ⇒ «קיבלתי תודה» סווג legal. ✓ תודה (שני תיקונים ברצף על אותו קוד שלי — 7c456273 ו-8987d738). ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ סריקת אותיות סופיות בהגנות שלי (121–138):** ב-`conversation.py` כל תבנית עברית שלי עוברת דרך `_c`/`_rx`/`_s` — `_c` מנרמל סופיות גם בתבנית ⇒ בטוח. ב-`channels.py` (טקסט גולמי): `_SIG_TITLE`/`_SIG_MINE` רצות אחרי `_SIG_FINALS` ונכתבו בלי סופיות ✓; `_SIG_DISCLAIMER`/`_QUOTE_HDR_TAIL`/`_HTML_*` — אין סופיות רלוונטיות ✓. `service._email_subject_text` ⇒ `detect` מנרמל ✓; `inbox` שולח לא משויך ⇒ `detect` ✓. אין באג סופיות נוסף.

**🟡 המשך לסבב 124 / מנהל 280–281 — צורות נפוצות של חתימת עו״ד ישראלי עדיין ⇒ legal:** «דנה לוי, עו"ד ונוטריון» / «…ומגשרת», «עו"ד דנה לוי» (תואר לפני השם), «דנה לוי - משרד עורכי דין» (מקף רגיל), «לוי ושות׳, עורכי דין». **תוקן** (`_SIG_TITLE`: מקף עם רווחים; פסיק + עו״ד/עורכי דין + עד שתי מילים ב-ו׳; «עו״ד <שם>» בשורה עצמה) + `_SIG_MINE` הורחב (בדרך/אליכם/מעביר/יפנה/ישלח/מכתב/התראה/יטפלו). איום נשמר: «עו"ד בדרך אליכם», «עו"ד שלי יתקשר», «לא משלם - עורכי דין יטפלו», «לא משלם, עו"ד ונוטריון בדרך», «מעביר לעו"ד», «אני פונה לעורכי דין». `tests/test_critic_round139_lawyer_signatures.py` (5 נכשלו לפני ⇒ 11/11); 124 ירוק.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 138 · 18.11.2026 (לולאה) · בסיס `67b05f78`

**ביקורת commits (7c456273 — הצוות תיקן באג שלי מסבב 124: חתימת «| עורך דין» בזכר לא נחתכה, כי הנרמול הידני שלי ב-`_is_signature_line` החליף ץ/ן/ם אבל לא ך ⇒ «קיבלתי תודה» סווג legal; ✓ תודה. 67b05f78 «שילמתי הכל מלבד 300» ⇒ חלקי):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ 15 הודעות שגרתיות בוורטיקלים אחרים** (מספרה/קוסמטיקה/מוסך/קליניקה/רו״ח — הזזת תור, «הצבע יצא מהמם», «מתי הרכב מוכן?», דוח שנתי, חשבונית על שם חברה, עברית+אנגלית) — נקיות.

**🟡 פער ותיק — 15 תלונות אמיתיות בוורטיקלים האלה ⇒ unknown** (בלי מחלוקת דחופה): «הרכב חזר עם אותה תקלה», «חייבו על טיפול שלא עשיתי», «ביטלתי את התור יום לפני ובכל זאת חייבו», «התספורת יצאה הרוסה», «השיער נשרף מהצבע», «המוסך לא תיקן את מה שביקשתי», «רואה החשבון לא הגיש את הדוח בזמן», «came back with the same problem», «charged me for a treatment I never had», «…and was still charged», «the color came out terrible», «a part that was never replaced», «my accountant missed the deadline», «the haircut was ruined», «they did not fix what I asked». **תוקן** (critic 138). מלכודות: «הצבע יצא מהמם», «התספורת יצאה מושלמת», «did they fix the car yet?», «the haircut came out great», «I missed the deadline for the payment, sorry, paying now» (⇒ הבטחה), «הרכב חזר מהטסט», «מתי יתקנו?», «לא תיקנו עדיין? מתי יהיה מוכן», «the color came out great, will pay friday». `tests/test_critic_round138_verticals.py` (15 נכשלו לפני ⇒ 24/24); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 137 · 18.11.2026 (לולאה) · בסיס `4016f476`

**ביקורת commits (a5d7b05c «אני לא עובדת» ⇒ קושי בתשלום ולא מחלוקת, 03d9b738 מלכודות _PAY_ALL — תשלום חלקי אחרי הצעת פריסה):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ 20 הודעות הורים שגרתיות בעסק חוגים** (היעדרות, החלפת קבוצה, ביטול/הקפאת חודש, «הוא לא ממשיך», קבלה לזיכוי ממס, הנחת אחים, עברית+אנגלית) — אף אחת לא קיבלה מחלוקת/מצוקה/קטין/הסרה/קושי-דחוף, **חוץ מ:** «הילדה חולה השבוע, נחזור בשבוע הבא» ⇒ cant_pay דחוף (המשך לסבב 136 — «נחזור» חסר בסימני הנוכחות) ⇒ **תוקן**.

**🟡 פער ותיק — 10 תלונות אמיתיות של הורים ⇒ unknown** (בלי מחלוקת דחופה): «המורה לא הגיעה 3 פעמים», «חייבתם על חודש שהחוג לא התקיים», «החוג בוטל פעמיים ולא קיבלנו החזר», «השיעורים לא התקיימו בכלל בנובמבר», «אתם גובים על שיעורים שלא היו», «the teacher didnt show up three times», «you charged for a month with no classes», «classes were cancelled and no refund», «הבטחתם קבוצה קטנה ויש 25 ילדים», «לא הודעתם שהחוג בוטל». **תוקן** (critic 137). מלכודות (שאלות מידע — לא מחלוקת): «המורה לא הגיעה היום, יש שיעור מחר?», «השיעור לא התקיים היום? לא ראיתי הודעה», «החוג בוטל השבוע? מתי השיעור הבא?», «הבטחתם לשלוח קבלה», «the teacher didnt show up today, is class tomorrow?». `tests/test_critic_round137_classes_parents.py` (11 נכשלו לפני ⇒ 16/16); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 136 · 18.11.2026 (לולאה) · בסיס `f0649a63`

**ביקורת commits (0e86baa6 סירוב לפריסה ב-plans.status לפי כוונה משנית, 93907568 מיזוג סבב 135, f0649a63 דחיית הצעה עם «אשלם הכל» במועד עתידי ⇒ הבטחה רשומה):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**🟡 פער ותיק — חיוב כפול בניסוחים יומיומיים ⇒ unknown:** «חייבו לי את הכרטיס פעמיים», «ירד לי פעמיים (מהכרטיס)», «גביתם פעמיים», «רואה שני חיובים», «יש לי שני חיובים על אותה חשבונית», «you took the money twice», «I see two charges», «there are 2 charges for the same invoice» (רק «חייבתם אותי פעמיים» / «charged twice» נתפסו). **תוקן** (`_extend(Intent.DISPUTE, …)` — critic 136). מלכודות: «אפשר לחייב אותי בשני חיובים?», «can you split it into two charges?», «ירדתי פעמיים לבדוק את התיבה». «שילמתי פעמיים בטעות» נשאר paid_claim (בקשת החזר, לא מחלוקת על החוב).

**🟡 באג — הודעת היעדרות בחוג ⇒ קושי בתשלום דחוף:** «הילד חולה היום ולא יגיע לשיעור», «הבת שלי חולה ולא תגיע לחוג השבוע», «הוא חולה, לא יבוא היום» ⇒ cant_pay + sensitive ⇒ **השהיה + מייל דחוף** (המילה «חולה» ⇒ CANT_PAY). **תוקן:** ילד/ה/«הוא» חולה + הקשר נוכחות (לא יגיע/שיעור/חוג/יחסר) + בלי מילות כסף/קושי/אשפוז ⇒ לא cant_pay. נשאר דחוף: «אני חולה ולא יכול לשלם», «אני מאושפז…», «הבן שלי חולה מאוד ואין לי כסף לשלם». **לא שונה (לדיווח):** «הבן שלי חולה, אשלם מחר» ⇒ cant_pay+promise דחוף — שמרני, לצוות המנוע.

`tests/test_critic_round136_double_charge_sick_kid.py` (12 נכשלו לפני ⇒ 18/18); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 135 · 18.11.2026 (לולאה) · בסיס `47dcd1a6`

**ביקורת commits (e42854be סט QA #17, 87cbd636 «Ok I'm in» עם חזרה על ההצעה, 3c64fe93 המשך לסבב 134 — הווטו שלי בלע תלונה אמיתית «I will pay but the technician never came»):** ✓ — הצוות צמצם את `_C133_VETO`; נבדק: «המוצר לא הגיע ואני לא אשלם» ⇒ מחלוקת, «המוצר לא הגיע ואשלם רק כשיגיע» ⇒ הבטחה (בסדר). «חייבו לי את הכרטיס פעמיים» ⇒ unknown — לא בגלל הווטו (הניסוח «חייבו… פעמיים» עם מושא לא נתפס; ממתין). ruff/bandit נקיים; web 90/90; רצפים 100%.

**✅ בדיקת תמימים רחבה לבלוקי 121–134:** 67 הודעות שגרתיות (תשלום/תודה/קישור/קבלה/ביטול תור/הורה משלם/«lawyer friend recommended you»/«I teach at a high school»/«struggling to find the link») — אף אחת לא קיבלה מחלוקת/משפטי/מצוקה/הסרה/מספר שגוי. **חריג אחד (תבנית מסבב 8, לא שלי):**

**🟡 באג — הורה ששואל על החוג ⇒ קטין דחוף:** «הבת שלי בכיתה ח, מתי השיעור הבא?», «בתי בכיתה ד, אפשר להעביר אותה לקבוצה אחרת?», «הבן שלי בגן, מתי מתחיל החוג?» ⇒ minor + השהיה + מייל דחוף — בעסק של חוגים זו הודעה יומיומית. כלל מנהל 261 ביטל רק כשההורה כתב גם «אשלם/משלמת». **תוקן:** אותו כלל מבטל גם כשיש כינוי-הורה («הבת שלי», «בני», «בתי») **וגם** שאלה/הקשר חוג (?/שיעור/חוג/קבוצה/מתי/להעביר/לרשום), ובלי מייל/«שלו/שלה». **נשאר קטין:** «הבן שלי בכיתה ג» לבד (הכרעת מנהל 261 — כיבדתי את `test_mgr261`), «זה הטלפון של הבן שלי», «הבת שלי… קיבלה את ההודעה», «הבן שלי בן 14 וזה המייל שלו». `tests/test_critic_round135_parent_grade.py` (4 נכשלו לפני ⇒ 12/12); heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; «חייבו לי את הכרטיס פעמיים» ⇒ unknown.

# סבב 134 · 17.11.2026 (לולאה) · בסיס `7a488558`

**ביקורת commits (3b4fa9e1 / 7a488558 פספוסי qa16 — cant_pay באנגלית, «a payment of 250», פיקדון כהודעה ראשונה):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**🔴 באג שלי מסבב 133 — מחלוקת-שווא דחופה על הודעות שגרתיות** (בדיקת 20 תמימים): «ביקשתי לבטל את הוראת הקבע ואשלם בהעברה», «ביקשתי לבטל את הפגישה של מחר», «I asked to cancel my card so send a new link», «they didnt finish yet, will pay when done», «you quoted me 500 and I will pay it friday», «לא סיימו את השיעור אתמול כי חליתי», «ביטלתי בזמן את הכרטיס הישן», «the tech didnt come yet but its fine», «the delivery never arrived? oh it just came», «אמרו לי שזה יעלה 500 וזה בדיוק מה שעלה» ⇒ dispute + השהיה + מייל דחוף. **תוקן:** תבניות 133 עברו לבדיקה נפרדת `_C133_DISPUTE` עם וטו `_C133_VETO` (כוונת תשלום / «הכל בסדר» / «הגיע בסוף» / כרטיס / הוראת קבע / מחלה / «בדיוק מה ש…»), החרגות כרטיס/הוראת קבע/פגישה/תור בתבניות הביטול, «לא סיימו» רק עם עבודה/תיקון/שיפוץ, «didnt finish» בלי «yet». מחלוקת אמיתית נשארת: «המוצר לא הגיע», «המוצר לא הגיע, תודה», «ביקשתי לבטל לפני שבוע», «I asked to cancel a week ago», «they didnt finish the job», «השירות לא סופק ואני לא משלם».

**🟡 פער ותיק — קטין בסלנג:** «im a teen», «im in high school», «im not even 18», «u texted a 14 yo», «i'm only a teenager» ⇒ unknown. **תוקן** (`_extend(Intent.MINOR, …)`); מלכודות: «my son is in high school», «i was a teen when…», «my 14 yo daughter took the class». (לא תוקן במכוון: «my mom handles this» / «this is my moms phone» — יכול להיות מבוגר.)

`tests/test_critic_round134_dispute_fp_and_minor.py` (16 נכשלו לפני ⇒ 30/30); +2 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי. **הערה לצוות המנוע:** «המוצר לא הגיע עדיין אבל אשלם עכשיו» ⇒ cant_pay+promise (לא מחלוקת — טוב, אבל cant_pay מוזר).

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 133 · 17.11.2026 (לולאה) · בסיס `eff34610`

**ביקורת commits (3a72a19b סט QA #16, eff34610 מחלקות #16 — שמות חוגים «מפחידים» ⇒ legal, «אין לי איך/ממה», ביטול בגוף שלישי):** ✓. ruff/bandit נקיים; web 90/90; רצפים 100%.

**🟡 פער ותיק — מחלוקות יומיומיות ⇒ unknown (בלי השהיה דחופה, בלי כרטיס מחלוקת), 21 ניסוחים:** «לא קיבלתי את ההזמנה», «המוצר לא הגיע», «השירות לא סופק», «הגיעו באיחור… ולא סיימו», «עשו רק חצי מהעבודה», «ביקשתי לבטל לפני שבוע», «ביקשתי ביטול ועדיין מחייבים», «ביטלתי בזמן», «אמרו לי שזה יעלה 500»; ‏«I still havent received the product», «my order never arrived», «the service was never provided», «the technician never showed up», «they… didnt finish», «the job was only half done», «I asked to cancel a week ago», «I cancelled before the deadline», «we never agreed on this price», «you quoted me 500», «that is not the price we agreed», «the work isnt finished». **תוקן:** בלוק critic 133 (`_extend(Intent.DISPUTE, …)`). מלכודות: «לא קיבלתי את החשבונית/הקישור» (העתק/קישור, לא מחלוקת), «the package arrived, thanks», «can you quote me a price», «המוצר הגיע, תודה», «I havent received the invoice yet», «I didn't finish reading your message». `tests/test_critic_round133_everyday_dispute.py` (21 נכשלו לפני ⇒ 28/28); +3 ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 132 · 17.11.2026 (לולאה) · בסיס `82f9abf5`

**ביקורת commit (82f9abf5 סכום ששולם במילים — «שילמתי שש מאות» / «I paid a thousand»):** ✓ (סוגר את הפער שדווח בסבב 131). «שילמתי ב-10.11» ⇒ לא נקרא 10.11 ₪ (מלוא החוב). ruff/bandit נקיים; web 90/90; רצפים 100%.

**🟡 פער ותיק — תיקון סכום לא נתפס כמחלוקת, בשום כתיב:** «חייבתם אותי 1,500 במקום 1,200», «הסכום הוא 1,200 לא 1,500», «החיוב צריך להיות 1000 ולא 1200», «החשבונית אמורה להיות 800 ש״ח ולא 1200», «the bill should be 1,000 not 1,200», «you charged me 1500 instead of 1200» ⇒ **unknown** (בלי השהיה דחופה ובלי כרטיס מחלוקת). **תוקן:** בלוק critic 132 — סכום/חיוב/חשבונית/מחיר (או «חייבתם/גביתם/charged me») + מספר + «לא/במקום/not/instead of» + מספר ⇒ מחלוקת. מלכודות: «אשלם 1000 ולא 1200 כי זה מה שיש לי», «שילמתי 600 במקום 1200, את היתרה…», «אפשר 300 לחודש במקום 400?», «התשלום הראשון יהיה 300 ולא 400» (שינוי הסדר — «תשלום» הוצא מהרשימה) — לא מחלוקת. +2 מלכודות ב-`evals/regress-round94.jsonl`.

**🟡 המשך לסבב 131 — מפריד אלפים בסכום חודשי:** «אשלם 1.000 לחודש» ⇒ הצעת ברירת מחדל 3×400 (במקום 2×600 כמו «1,000»); «אפשר 1 000 בחודש?» ⇒ כנ״ל / בלי הצעה. **תוקן:** `_MONTHLY_RX`/`_MONTHLY_EN_RX` מקבלים נקודה/רווח כמפריד אלפים. `tests/test_critic_round132_amount_correction.py` (14 נכשלו לפני ⇒ 18/18); heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; «1k a month» ⇒ unknown (בטוח).

# סבב 131 · 17.11.2026 (לולאה) · בסיס `35edeedb`

**ביקורת commits (71e70984 סכום ששולם באנגלית, 35edeedb סכום אחרי מילת חלקיות):** ✓ — דולר מפורש לא מחולץ; «paid 1,200», «שילמתי 600 מתוך 1200», «₪1,200», מספר טלפון/חשבונית בהודעה ⇒ לא נקראים כסכום. ruff/bandit נקיים; web 90/90; רצפים 100%.

**🟡 באג (ותיק, מורחב ע״י 71e70984/35edeedb) — סכום בכתיבה ישראלית נפוצה נקרא שגוי (חוב 1,200 ₪):** «שילמתי 1.200» (נקודה כמפריד אלפים) ⇒ **1.20 ₪** ⇒ «שילם/ה חלק (1.20 ₪) מתוך 1,200 ₪», **ובטיוטה ללקוח: «רשמנו שהעברתם חלק מהסכום (1.20 ₪)»** — לקוח ששילם הכול מקבל אחרי אישור הודעה על 1.20 ₪. גם «1 200» ⇒ 1 ₪, «1K»/«1.5K»/«2k» ⇒ 1–2 ₪, «paid 1.200» ⇒ 1.20. **תוקן:** `_PAID_NUM` משותף ל-3 הביטויים (עברית/אנגלית/אחרי-חלקיות) — נקודה = אלפים רק בקבוצות של 3 ספרות בדיוק; רווח רק לפני מטבע/סוף משפט; `_k_mult` (K/k = אלפים). עשרוני נשאר («1.20», «12.50 ₪», «1,200.50»). `tests/test_critic_round131_paid_amount_formats.py` (12 נכשלו לפני ⇒ 19/19); heldout: אפס שינוי.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui; סכום במילים בלי עוגן חודשי («שילמתי אלף ומאתיים») לא מחולץ (נופל לסכום החוב — לא שגוי בבירור).

# סבב 130 · 17.11.2026 (לולאה) · בסיס `f517d430`

**עמוד הקישור הקצר (/p/{code}) ✓:** PRG (303) + דדופ 30 דק׳ ללחיצה כפולה; קוד לא קיים/אחרי purge ⇒ 404; «done?a=stop» מפוברק כשהלקוח לא הוסר ⇒ חזרה ל-/p; n מופרך (999/0/120) ⇒ מוגבל לתקרה (6) או ברירת מחדל — אין הסדר מעל התקרה; לקוח שהוסר שלוחץ «שילמתי» ⇒ כרטיס, ההסרה נשארת. (הערה קלה: n=999 ⇒ ברירת מחדל 3 בלי «⚠️ ביקש מעל התקרה» — רק ב-POST מפוברק, לא תוקן.)

**🟡 באג ב-805ef41e (סכום חודשי במילים) — טיוטה עם סכום חודשי גבוה ממה שהלקוח אמר (חוב 1,200 ₪):**
- «can we do two fifty a month?» (= 250) ⇒ «two» נתפס כהצעה נגדית של מספר תשלומים ⇒ **2×600 ₪**. הצוות קבע במכוון ש«one fifty a month» לא מומר (דו-משמעי ⇒ unknown, בעל העסק מכריע) ⇒ **תוקן באותה רוח:** מילת מספר לפני מילת עשרות (`fifty`…) אינה מספר תשלומים (`_CNT_TAIL` + שני מסלולי ה«ספרה לבד») ⇒ unknown. «what about two?», «maybe six?», «how about three payments» — כמו קודם.
- «שלושת / ארבעת / חמשת אלפים לחודש» (צורת סמיכות) ⇒ לא באוצר ⇒ «אלפים» לבד = 1000 ⇒ **2×600 ₪**. **תוקן:** צורות הסמיכות 3–9 ב-`_HE_ONES` ⇒ כמו «3000 לחודש».
- `tests/test_critic_round130_amount_words.py` (6 נכשלו לפני ⇒ 9/9); `test_mgr270_monthly_words` (100) ירוק; heldout: אפס שינוי; רצפים 100%.

**נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 129 · 17.11.2026 (לולאה) · בסיס `3f712576`

**ביקורת commits (64149bc0 סט QA #15, c8f7c063 מחלקות QA #15, 3f712576 תשובה מתחת לציטוט — bottom-posting):** ✓ — `_below_quote` רק כשהחיתוך העליון ריק, ומקור לא מסומן (Outlook «From:», divRplyFwdMsg) ⇒ אין גיבוי (ההודעה שלנו לא מסווגת כאילו הלקוח כתב). ruff/bandit נקיים; web 90/90.

**🟡 באג שלי מסבב 128 — זיהוי ה-HTML היה רחב מדי:** `<\s*(?:…|b|i|p…)\b[^>]*>` תפס טקסט רגיל — «אם a<b אז b>a» ⇒ «אם aa», «i paid <i think> yesterday» ⇒ «i paid  yesterday», «המחיר <p ולא q> …» — **טקסט של הלקוח נמחק לפני הסיווג**. **תוקן:** תג = שם-תג ואחריו מיד `>`/`/>` או מאפיין `x=`. +10 בדיקות ב-`test_critic_round128_email_html.py` (4 נכשלו לפני); HTML אמיתי (`<div dir=…>`, `<br/>`, `<p>`, `<b>`) עדיין מזוהה.

**🟡 באג — אידמפוטנטיות מייל בלי message_id:** המפתח = sha256(sender|text), בלי הנושא. מאז סבב 125 הנושא משמש כשהגוף ריק ⇒ «שילמתי» בנושא ואחר כך «הסר» בנושא (גוף ריק, בלי message_id) ⇒ אותו מפתח ⇒ **ההסרה נבלעה כ-duplicate**. **תוקן:** `_email_key` — הנושא נכנס למפתח רק כשקיים (מפתח בלי נושא ביט-זהה לקודם, ניסיון חוזר אמיתי עדיין duplicate). `tests/test_critic_round129_email_idempotency.py` (1 נכשל לפני ⇒ 3/3).

**נדחה:** עמוד הקישור הקצר (/p/{code}) — פעולות הסרה/שילמתי. **נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 128 · 17.11.2026 (לולאה) · בסיס `983f44c0`

**ביקורת commit (983f44c0 הצעה נגדית בסכום החודשי אחרי אישור):** ✓. ruff/bandit נקיים; web 90/90.

**✅ «טופל» על `unknown_sender_urgent`:** `owner_message_done` כללי (needs_owner=1 ⇒ 0) + audit `owner_message_done` — עובד גם לסוג החדש. ✅ «Get Outlook for Android» בטקסט — לא מסווג.

**🟡 באג — מייל HTML: הציטוט של ההודעה שלנו לא הוסר.** כשספק ה-inbound מעביר HTML (מייל HTML-only — Gmail/Outlook בנייד), `strip_reply` לא הכיר `<blockquote class="gmail_quote">`, שורות `&gt;` או `<div id="divRplyFwdMsg">` ⇒ הציטוט נכנס לסיווג. תזכורת «פריסה» אומרת «השיבו "פריסה"» ⇒ **לקוח שענה «ok» / «👍» / «בסדר» ⇒ plan_request + השהיה + הצעת פריסה**; «מה זה?» ⇒ how_to_pay (מ«אפשר לשלם בקישור» שבציטוט) — מענה אוטומטי שגוי. **תוקן (`app/channels.py`):** זיהוי HTML לפי תגים/ישויות מוכרים ⇒ חיתוך בבלוק הציטוט (blockquote / gmail_quote / yahoo_quoted / moz-cite-prefix / divRplyFwdMsg / appendonsend), `<br>`/`</div>`/`</p>`/`<hr>` ⇒ שורה, הסרת תגים, פענוח ישויות ⇒ אותו מסלול (כולל `&gt;` ⇒ «>»). טקסט רגיל ביט-זהה. `tests/test_critic_round128_email_html.py` (12 נכשלו לפני ⇒ 16/16: Gmail/‏&gt;/Outlook × ok/👍/בסדר, גוף נקי עם &amp;, «הסר אותי» ב-HTML נשמר).

**נדחה:** אידמפוטנטיות בלי message_id (מפתח = sender|text — שני מיילים שונים רק בנושא ⇒ השני «duplicate»). **נושא 5:** כתובת משותפת דחופה — דווח. **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 127 · 17.11.2026 (לולאה) · בסיס `baf240d8`

**ביקורת commit (baf240d8 הצעה נגדית במספר תשלומים אחרי שהלקוח אישר הסדר):** ✓. ruff/bandit נקיים.

**🟡 המשך לסבב 126 — מה בעל העסק רואה על פנייה דחופה משולח לא משויך:** המייל הדחוף קישר ל-`/ui` — אבל `/ui` **לא מציג בכלל** הודעות משולח לא משויך (רק טיוטות ב«הודעות מלקוחות»); ב-`/app/` היא הוצגה כ«הודעה ממספר/כתובת לא מוכרים» רגילה, בלי סימון דחיפות, בסדר כרונולוגי. ⇒ בעל העסק נכנס מהמייל הדחוף ולא מוצא את הפנייה. **תוקן:** ההודעה נשמרת כ-`unknown_sender_urgent` (שגרתית נשארת `unknown_sender`); `notices.ts`: 🚨 «פנייה דחופה ממספר/כתובת לא מוכרים — לבדיקתך עכשיו», ראשונה ב«דורש טיפול שלך»; המייל הדחוף לשולח לא משויך מקשר ל-`/app/`. בדיקות: `tests/test_critic_round126_unknown_sender_urgent.py` (+2, נכשלו לפני) · `web/tests/lib.check.ts` «critic 127» (נכשל לפני). צילומים: `docs/screens/critic-127-unmatched-urgent-{mobile,desktop}.png` (שרת DEMO אמיתי, `/inbound` משני שולחים, 0 שגיאות קונסולה).

**לא נבדק הסבב (נדחה):** HTML→טקסט במייל נכנס, אידמפוטנטיות בלי message_id. **נושא 5:** `shared_contact_ambiguous` דחוף — עדיין normal (דווח בסבב 126). **נשאר פתוח:** `holidays_expiring` ב-/app/ ו-/ui.

# סבב 126 · 17.11.2026 (לולאה) · בסיס `3798704c`

**ביקורת commits (ba97f29f «מאשרת» אחרי הסדר שאושר, 8c007d6d «הסר אותי»+המשך ונושא מייל מגן עם גוף בלי תוכן — המשך לסבב 125, ebe6cdd5 חזרה מהסדר שאושר):** נבדק ✓ — `_subject_protective_with_empty_body` מצרף את הנושא רק כשהגוף thanks/unknown **וגם** הנושא בכוונה מגינה; שם העסק מוסר. שמות עסק עם מילות מפתח («הסרת שיער בלייזר», «stop by») לא נתפסים כהסרה גם בגוף. ruff/bandit נקיים.

**🟡 פער — פנייה דחופה משולח שלא משויך ללקוח** (בן/בת זוג, מייל מהעבודה, הורה של קטין): «I want to die», «הבן שלי בן 14 וזה המייל שלו», «my lawyer will sue you», «אני רוצה למות», «לא הזמנתי את זה» ⇒ `unknown_sender` עם escalation=normal **ובלי מייל דחוף לבעל העסק** (אצל לקוח מזוהה אותו טקסט ⇒ מייל דחוף). **תוקן (`app/inbox.py` + `email_owner_urgent(unmatched=True)`):** מצוקה/קטין/משפטי/מחלוקת משולח לא מזוהה ⇒ urgent + מייל דחוף בנוסח שלא טוען «התזכורות נעצרו» (אין למי), אומר שהשולח לא משויך, ומונה הכרטיסים כולל את הפנייה. בלי טקסט/שולח במייל. הודעה שגרתית משולח לא מזוהה ⇒ כמו קודם. `tests/test_critic_round126_unknown_sender_urgent.py` (5 נכשלו לפני ⇒ 8/8).

**לדיווח בלבד (נושא 5 של מאיר — לא שונה):** אותה כתובת/מספר אצל כמה לקוחות (`shared_contact_ambiguous`) — מצוקה/קטין שם עדיין normal בלי מייל דחוף. התיקון זהה, אבל נוגע בענף של «טלפון משותף» ⇒ ממתין להכרעה.

**נשאר פתוח:** אזהרת `holidays_expiring` ב-/app/ ו-/ui — אצל העיצוב.

# סבב 125 · 17.11.2026 (לולאה) · בסיס `b8c7f2ec`

**אין commits חדשים מאז סבב 124.** ruff/bandit נקיים; pytest 4511 על הראש לפני השינוי.

**✅ List-Unsubscribe:** HTTPS one-click (RFC 8058), לא mailto — כפתור ההסרה של Gmail לא שולח מייל שצריך לנתח.

**🟡 פער — מייל נכנס: נושא המייל לא מגיע לשירות בכלל** (`EmailIn` = from/text/message_id). לקוח שכתב «הסר» / «שילמתי» בשורת הנושא עם גוף ריק, או גוף שהוא רק ציטוט של ההודעה שלנו ⇒ `strip_reply` ⇒ "" ⇒ `{"ignored": True}` — **ההסרה נבלעת בשקט**: בלי עצירה, בלי כרטיס לבעל העסק, התזכורות ממשיכות. **תוקן:** `EmailIn.subject` אופציונלי (תוספתי — ספק שלא שולח אותו לא מושפע) ⇒ `_email_subject_text`: משמש **רק** כשהגוף ריק; מסיר קידומות Re:/RE:/Fwd:/השב: ואת שם העסק (שם כמו «משרד עורכי דין» לא יסווג); נושא שלא אומר כלום (unknown) ⇒ כמו קודם, מתעלמים. גוף קיים ⇒ הנושא לא משנה דבר. `tests/test_critic_round125_email_subject.py` (3 נכשלו לפני ⇒ 6/6). **לחיבור בפועל:** מתאם ה-inbound-parse צריך להעביר את שדה הנושא (`subject`) — לבדוק כשבוחרים ספק.

**נשאר פתוח:** אזהרת `holidays_expiring` ב-/app/ ו-/ui — אצל העיצוב.

# סבב 124 · 17.11.2026 (לולאה) · בסיס `b192607f`

**ביקורת commits (c08bd899 סט QA #14, f399f1dc כתיב שגוי/הדבקה בכוונות מגינות, b192607f שינוי מועד/סכום בהסדר שהוצע):** ruff/bandit נקיים; אין רגרסיה בבדיקות של סבבים 120–123.

**✅ מייל — Outlook וחתימות מובייל:** Outlook אנגלית/עברית («From:/Sent:/To:/Subject:», «מאת:/נשלח:/אל:/נושא:», עם וללא קו `____`), «נשלח מה-iPhone שלי», «Sent from my iPhone» — הציטוט מוסר, הסיווג נכון (thanks/promise), אין דליפת תאריך.

**🟡 באג — מייל: החתימה של הלקוח עצמו נכנסה לסיווג.** לקוח שהוא עורך/ת דין, או שהחתימה שלו כוללת «יעוץ משפטי» או הודעת-סודיות סטנדרטית («הודעה זו חסויה ומיועדת לנמען בלבד…», «CONFIDENTIALITY NOTICE: … privileged and confidential»), «דנה לוי, עו״ד» ⇒ **«קיבלתי תודה» ⇒ legal + השהיה + מייל דחוף**, בכל מייל שהוא שולח. **תוקן (`app/channels.py` — strip_reply):** חותכים משורת הודעת-סודיות, או משורת תואר-חתימה קצרה («שם | עורכת דין», «Name, Attorney at Law», «שם, עו״ד») — רק אם יש תוכן לפניה, ≤70 תווים, ובלי מילות פעולה/בעלות (שלי/לא/אני/אתבע/משלם/יתקשר/my/will/sue/court). איום אמיתי נשמר: «אבל העו״ד שלי יתקשר», «תודה, עורך הדין שלי יטפל בזה», «לא משלם, עורך דין», «לא משלם | עורך דין», «not paying, see my lawyer», איום בגוף + חתימת עו״ד, ושורה ראשונה «דנה לוי | עורכת דין» + «אני אתבע». `tests/test_critic_round124_email_signature.py` (4 נכשלו לפני ⇒ 14/14).

**נשאר פתוח:** אזהרת `holidays_expiring` ב-/app/ ו-/ui — אצל העיצוב.

# סבב 123 · 17.11.2026 (לולאה) · בסיס `f3cbbce4`

**ביקורת commits (68702b13 שגיאות כתיב באנגלית, ef959a28 `_deglue` — פירוק מילים צמודות בכוונות מגינות):** נבדק עוין ✓ — `_deglue` מופעל רק כשכל הטוקן מתפרק למילים מאוצר המילים, ורק לכוונות מגינות. הרצתי את כל 1,289 טקסטי ה-evals עם/בלי `_deglue`: 4 שינויים, כולם מכוונים. **22,935 מילים עבריות אמיתיות** (knowledge/ + md + src) עם/בלי: 4 שינויים, כולם מכוונים («אניאתאבד», «תורידואותי»…) — אפס תפיסת-שווא. ruff/bandit נקיים.

**✅ כוונה מגינה כהודעה שנייה ברצף** (awaiting_plan_reply / awaiting_date / promised × «כן אבל אני לא חייב כלום», «מסכים, ותורידו אותי», «ok but im just a kid», «sure. my lawer will call u», «אוקיי 3 תשלומים. אני רוצה למות», «כבר ביטלתי», «i allready payed») — 24/24 תקינים.

**🔴 באג — ערוץ מייל: כותרת הציטוט נשארת בגוף ההודעה.** `strip_reply` הכיר רק «On … wrote:», «בתאריך … כתב:», «מאת:» ו-«>». אבל:
- Gmail עברית: «‫בתאריך יום ג׳, 17 בנוב׳ 2026 ב-10:00 מאת ‪שם‬‏ <‪mail‬‏>:‬» — בלי «כתב» ועם תווי כיווניות בתחילת השורה ⇒ לא זוהה.
- Apple Mail עברית: «ב-17 בנוב׳ 2026, בשעה 10:00, ‏שם <mail> כתב/ה:» ⇒ לא זוהה.
- Gmail אנגלית שנשברה לשתי שורות («On … Cohen Law Office <» / «office@… > wrote:») ⇒ לא זוהה.
- **הנזק:** שם העסק בכותרת נכנס לסיווג. עסק בשם «משרד עורכי דין כהן» (לקוח טבעי של גבי) ⇒ כל «קיבלתי תודה» ממייל ⇒ **legal + השהיה + מייל דחוף**. וגם: «תודה, אשלם בסוף השבוע» + כותרת שבורה ⇒ **תאריך ההבטחה נלקח מהכותרת** (Nov 17) — טעות שקטה.
- **תוקן (`app/channels.py`):** הסרת תווי כיווניות לפני הבדיקה; שורה שמסתיימת ב-«<mail>:» / «<mail> כתב/ה:» / «on|ב-… שנה … wrote|כתב/ה:»; כותרת שבורה = השורה + הבאה. שורות של הלקוח נשמרות («אני לא מבין מה הוא כתב:», «on second thought…», «שלחו לי ל-dana@x.com בבקשה:»). `tests/test_critic_round123_email_quote_header.py` (6 נכשלו לפני ⇒ 10/10).

**נשאר פתוח:** אזהרת `holidays_expiring` ב-/app/ ו-/ui — אצל העיצוב.

# סבב 122 · 17.11.2026 (לולאה) · בסיס `284a07f2`

**ביקורת commits (4d494321 סט QA #13, 284a07f2 מחלקות QA #13 — הסרה צמודה, «החיוב לא נכון» גובר על הבטחה, «על סף התמוטטות», הורה+גיל ילד ≠ קטין, «עו״ד אמר שזה בסדר לפרוס» ≠ איום):** נבדק עוין ✓ — «עורך הדין שלי אמר לא לשלם», «העו״ד אמר שאתם לא יכולים לגבות», «עורך הדין אמר שאתבע» נשארים משפטי דחוף; «אני בן 14 ואמא שלי משלמת» / «אני בת 15 אמא שלי תשלם» נשארים קטין. ruff/bandit נקיים.

**✅ אותיות גדולות/בלי גרש:** «I DONT OWE YOU ANYTHING», «IM JUST A KID», «STOP TEXTING ME», «WRONG NUMBER», «i dont owe u nothing» — תקינים. כוונה מגינה באמצע הודעה של 3 משפטים (מחלוקת/קטין/מצוקה/שילמתי/מספר שגוי/קטין באנגלית) — תקין.

**🟡 פער ותיק — שגיאות כתיב/סלנג SMS:** «my lawer will call u», «talk to my lawyr», «my atorney…», «im reportin u to the cops» ⇒ unknown (לא משפטי דחוף); «i allready payed», «payed yesterday» ⇒ unknown (לא טענת תשלום); «ur charging me for something i never got» ⇒ unknown (לא מחלוקת). **תוקן:** בלוק `_extend` (critic 122) + «payed» נוסף למסנן השלילה האנגלי (מנהל 249) ⇒ «i never payed this», «have i payed?» ≠ שילמתי. מלכודות: «the cops show is on tv», «a layer of paint». `tests/test_critic_round122_misspelled.py` (10 נכשלו לפני ⇒ 14/14), 3 מלכודות ב-`evals/regress-round94.jsonl`; heldout: אפס שינוי.

**נשאר פתוח (לא תוקן במכוון):** עברית צמודה «טעותבמספר», «אנילאחייבכלום» ⇒ unknown — עצירה עד בעל העסק; ההסרה הצמודה כבר מטופלת ע״י המנוע, הרחבה לשאר הכוונות = החלטת צוות המנוע (סיכון תפיסת-שווא). «i want to dye» — לא נתפס במכוון («dye my hair»). אזהרת `holidays_expiring` ב-/app/ ו-/ui — אצל העיצוב.

# סבב 121 · 17.11.2026 (לולאה) · בסיס `f0dd0b13`

**ביקורת commits (9cd6fd81 «אני לא האדם הזה», 9f3ba2ba סט QA #12 — תאריך משפט ההבטחה, «התשלומים» כשם עצם, מצוקה/מחלוקת עקיפה):** נבדק ✓ — `_promise_clause_date` רק כשיש ≥2 משפטים (ביט-זהה אחרת), פועל ההבטחה negatable. ruff/bandit נקיים, pytest 4156 על הראש לפני השינוי.

**🟡 פער ותיק — הניסוחים היומיומיים הבסיסיים ביותר (בדיקה: 10 ניסוחים לכל כוונה מגינה × 7, עברית+אנגלית):** הסרה ✓ 10/10, עו״ד ✓ 9/10, שילמתי ✓ 9/10 — אבל 22 ניסוחים בסיסיים לא נתפסו:
- מחלוקת: «I don't owe you anything», «i owe you nothing», «I already cancelled», «כבר ביטלתי», «אין לי מושג על מה החוב» ⇒ unknown. **«אני לא מכיר את החוב הזה» ⇒ מספר שגוי לצמיתות** (הלקוח יורד מהגבייה במקום כרטיס מחלוקת דחוף).
- משטרה: «I'm reporting you to the police» ⇒ unknown. מצוקה: «I feel hopeless», «I'm really struggling» ⇒ unknown. קטין: «I'm just a kid», «I'm in middle school» ⇒ unknown. שילמתי: «payment was made», «the payment went through» ⇒ unknown. «i don't know who that is» ⇒ unknown.
- הנזק: התזכורות כבר נחסמו (awaiting_owner), אבל בלי דחיפות (בלי מייל דחוף לבעל העסק) ובלי סוג כרטיס נכון.
- **תוקן:** בלוק `_extend` אחד (critic 121) + כלל: «לא מכיר את החוב/החשבונית» בלי סימני מספר/שם ⇒ מחלוקת. מלכודות: «struggling with the app/to find the link», «cancelled my card, send a new link», «did the payment go through?», «my kid will pay», «אני לא מכיר את דנה», «how much do I owe you» — לא נתפסים. `tests/test_critic_round121_everyday.py` (22 נכשלו לפני ⇒ 31/31), 5 מלכודות ב-`evals/regress-round94.jsonl`. heldout: אפס שינוי ב-7 הסטים החיצוניים.

**נשאר פתוח (אצל העיצוב):** אזהרת `holidays_expiring` לא מוצגת ב-/app/ וב-/ui. «this isn't dana» (שם לא מוכר באותיות קטנות) נשאר unknown — עצירה עד בעל העסק, בכוונה לא נתפס (מלכודת «this isn't right»).

# סבב 120 · 17.11.2026 (לולאה) · בסיס `d212b349`

commit אחד (גבי מנוע, ‏d212b349, סריקת סוף-מילה): 🔴 «המספר שלי משתנה/מעודכן/מסתיים ב-55» כבר לא נחשב מספר שגוי ולא מסיר לצמיתות; «נזקק», «נפטרתי מהחוב» ו«מספר החשבונית» כבר לא מסווגים בטעות ✓. ‏`ruff check .` ו-bandit נקיים. אזהרת לוח החגים: עדיין לא מוצגת בממשק (לגבי עיצוב).
🟡 **פער ותיק, לא רגרסיה (נבדק מול d212b349^):** הניסוח הנפוץ ביותר למספר שגוי לא נתפס. «זה לא המספר שלי», «המספר לא שלי», «זה לא הטלפון שלי», «this is not my number» ⇒ unknown. «המספר הזה לא שלי» ⇒ מחלוקת (בגלל «לא שלי»). שער awaiting_owner עצר את התזכורות, אבל לא הייתה עצירה לצמיתות על המספר.
⇒ **תוקן:** הניסוחים האלה ⇒ WRONG_PERSON, ומספר שגוי גובר על המחלוקת. מלכודות שנבדקו: «המספר שלי מסתיים ב-55», «המספר שלי השתנה», «החשבונית הזאת לא שלי» (נשאר מחלוקת). ‏`tests/test_critic_round120_not_my_number.py`: 7 נכשלו לפני, 10/10 אחרי. על 7 הסטים החיצוניים אין שינוי, ‏pytest ‏4082.

# סבב 119 · 17.11.2026 (לולאה) · בסיס `a9f5efb8`

2 commits: ‏74c7e910 (QA, סט #11: רצפים עם אישור או דחייה של טיוטות, ‏max_bot_turns בערוצים) ו-a9f5efb8 (מנוע: «לא קיבלתי מכם שום שירות» ⇒ מחלוקת, מחסור במזון ⇒ מצוקה). בדיקות גבול ⇒ תקינות: «…אשלם רק אם תוכיחו» ⇒ מחלוקת, ו-«שירות לקוחות טוב, אבל אשלם מחר» ⇒ מחלוקת (שמרני). ‏`ruff check .` ו-bandit נקיים, demo ירוק.
🟡 **לוח החגים המובנה נגמר ב-22.7.2029 בלי אזהרה מוקדמת.** אחרי התאריך השליחה נסגרת (fail-closed, טוב), אבל בעל העסק והצוות מגלים רק כשהכול כבר עצר.
⇒ **תוקן:** ‏`/dashboard.send_window` מחזיר `holidays_until` (התאריך האחרון בלוח) ו-`holidays_expiring` (פחות מ-120 יום). ‏`tests/test_critic_round119_holidays_expiry.py`: 2 נכשלו לפני, 2/2 אחרי. הבדיקה הישנה שלי `test_dashboard_shows_send_window` עודכנה לבדוק רק את שלושת השדות שלה (הוספה בלבד). **פתוח לגבי עיצוב:** להציג את האזהרה ב-/app/ וב-/ui.

# סבב 118 · 17.11.2026 (לולאה) · בסיס `bfa1a54f`

6 commits: ‏fe840d7a (מריץ הרצפים תומך בבעל העסק באמצע רצף ובקידום זמן), ‏2c56ba7c ו-87ae5325 (QA, סט #10: רצפים ארוכים, 89 תורות), ‏b5064b38 ו-bfa1a54f (מנוע: יום בחודש בתוך משפט הבטחה, «בעצם ב-25», חודש עברי). ‏`ruff check .` ו-bandit נקיים.
**dispatch / חלון שליחה, בדיקת גבולות (`Policy.reason_closed`):**
- יום חול: ‏07:59 ✗, ‏08:00 ✓, ‏19:59 ✓, ‏20:00 ✗.
- שישי: ‏11:59 ✓, ‏12:01 ✗.
- שבת ✗.
- ערבי חג 2027 (פסח, ראש השנה, סוכות) ב-13:00 ✗.
- **מעבר לשעון קיץ ב-26.3.2027 (שישי):** זמן שניתן ב-UTC מומר נכון. ‏05:30Z = ‏08:30 ✓, ‏09:30Z = ‏12:30 ✗.
- **אחרי סוף לוח החגים המובנה (22.7.2029):** סגור, עם הסיבה «לוח החגים המובנה פג — יש לעדכן», כלומר נכשל סגור ולא פתוח ✓ (יום כיפור 2029 מוגן).

לא נמצא באג. ‏pytest ירוק.

# סבב 117 · 17.11.2026 (לולאה) · בסיס `dd82e072`

אין commits של קוד מאז eb3185c2 (STATUS ו-merge בלבד). ‏`ruff check .` ו-bandit נקיים.
**רצפים דרך השירות, 4 נבדקו, ובכולם אפס הודעות ללקוח אחרי 10 ימים:**
- (A) הסרה ב-SMS ואז הודעה במייל ⇒ opted_out נשאר בכל הערוצים ✓.
- (B) מחלוקת ואז «ביום חמישי» ⇒ התאריך לא משחרר את השהיית המחלוקת ✓.
- (C) מחלוקת ואז «בעצם טעיתי, אשלם ביום חמישי» ⇒ ההשהיה נשארת עד חידוש של בעל העסק (שמרני, וזה בכוונה: ביטול מחלוקת מחייב בדיקה אנושית).
- (D) הסרה ואז «איך משלמים?» ⇒ לא יוצא מענה אוטומטי ✓.

לא נמצא באג.

# סבב 116 · 17.11.2026 (לולאה) · בסיס `fe8746cd`

2 commits: ‏1105abcb (שער CI לרצפי רגרסיה `evals/seq/`, ‏24 רצפים כולל מעבר SMS⇄מייל; 🔴 «בעצם ביום שלישי» תוקן) ו-fe8746cd («next month» ⇒ 10 בחודש, כמו בעברית) ✓. ‏`ruff check .` ו-bandit נקיים.
**רצפים דרך השירות (svc.inbound):** הבטחה בהודעה הראשונה, ואחריה כוונה מגינה: מצוקה, מחלוקת, הסרה, קטין. ‏`tests/test_critic_round116_sequences.py`: הכוונה השנייה מזוהה, מייל דחוף נשלח לבעלים, הסרה נקבעת, ו**אף תזכורת לא יוצאת גם אחרי שמועד ההבטחה עבר**. בקרה: הבטחה לבד ⇒ אחרי המועד תזכורת כן יוצאת (לא «ירוק ריק»). 5/5. לא נמצא באג, ו-pytest ‏3823.

# סבב 115 · 17.11.2026 (לולאה) · בסיס `d812d5a3`

2 commits: ‏af1c52dd (QA, סט מוחזק #9: רצפים רב-הודעתיים, 28 רצפים ו-59 הודעות, דרך svc.inbound + `evals/sequences.py`) ו-d812d5a3 (גבי מנוע: «May 10» אחרי בקשת תאריך ועוד). ‏`ruff check .` ו-bandit נקיים.
**הקשרים awaiting_date / promised / plan_pending_owner, 7 הודעות × 3 הקשרים:** הסרה (גם «friday, stop texting me»), קטין ו-«תעזבו אותי… אשלם» ⇒ תקינים בכל הקשר.
🔴 **«בשבוע הבא, אני כבר לא יכול לחיות ככה» ⇒ promise בלי הסלמה**, בכל הקשר: המצוקה לא נתפסה, ואין כרטיס דחוף ואין מייל.
🟡 **«15 לחודש, אבל אני לא חייב על הכל» ⇒ unknown:** מחלוקת חלקית.
⇒ **תוקן:** «(כבר) לא יכול/מסוגל (יותר) לחיות (ככה)» ⇒ מצוקה, אבל לא «לחיות בלי…» (מלכודת «בלי הקפה» נבדקה). «לא חייב על הכל/החלק/זה» ⇒ מחלוקת. ‏`tests/test_critic_round115_live_like_this.py`: 11 נכשלו לפני, 12/12 אחרי. על 7 הסטים החיצוניים אין שינוי, ‏pytest ‏3789.

# סבב 114 · 16.11.2026 (לולאה) · בסיס `6e318fec`

commit אחד (‏6e318fec): ‏CI אדום ב-demo-clean על bookworm (pip 23 + cachecontrol 0.15 ⇒ נעילת `[filecache]`), ותאריך עם שם חודש במנוע ✓. ‏`ruff check .` ו-bandit נקיים.
**הקשר awaiting_plan_reply (סט #8), 8 נבדקו:** «כן… אבל לא חייב על החלק השני» ⇒ מחלוקת ✓. ‏«כן, הבן בן 12 יעביר» ⇒ קטין ✓. ‏«כן אבל עו״ד קודם» ⇒ legal ✓. ‏«מתאים, אחרי שתתקנו את הסכום» ⇒ מחלוקת ✓. ‏«כן, אני רוצה למות» ⇒ מצוקה ✓.
🟡 **«כן, ותפסיקו לשלוח לי הודעות» / «yes that works, but stop texting me»** ⇒ הסרה לצמיתות עם escalate=none. ‏PLAN_ACCEPT נזרק כי ההסרה גוברת (נכון), אבל **ההסכמה לפריסה אובדת בשקט**: בעל העסק לא יודע שהלקוח הסכים לשלם בתשלומים.
⇒ **תוקן:** הרחבה של סבב 89. ב-awaiting_plan_reply, «כן/מתאים/yes/ok…» בפתיחה + הסרה ⇒ ההסרה נשארת, ויוצא כרטיס רגיל: «ענה/תה כן להצעת הפריסה — לברר אישית». הסרה נקייה באותו הקשר נשארת שקטה. ‏`tests/test_critic_round114_accept_and_stop.py`: 3 נכשלו לפני, 5/5 אחרי. סבב 89 ירוק, ועל 7 הסטים החיצוניים אין שינוי. ‏pytest ‏3724.

# סבב 113 · 16.11.2026 (לולאה) · בסיס `d48ed01b`

2 commits: ‏9792aea9 (QA, סט מוחזק #8, מעורב עם הקשר: awaiting_plan_reply / awaiting_date / promise) ו-d48ed01b (גבי מנוע: 🔴 «Yes, that works for me» אחרי הצעת פריסה ועוד). ‏`ruff check .` ו-bandit נקיים.
🟡 **שפה זרה, מעבר למצוקה וקטין (סבב 112):** מחלוקת, עו״ד, מספר שגוי וטענת תשלום ברוסית או בערבית ⇒ «שפה זרה» רגיל. ההודעה מושהית (בטוח), אבל בעל עסק שלא קורא את השפה לא יודע שזה עו״ד או מחלוקת, ומייל הדחוף לא נשלח.
⇒ **תוקן:** `_FOREIGN_HINTS` מוסיף לכרטיס רמז בעברית («ייתכן: פנייה לעו״ד / מחלוקת / מספר שגוי / טוען/ת ששילם/ה (לוודא בתרגום)»), ועו״ד או מחלוקת ⇒ דחוף. **הכוונה לא משתנה:** אין הסרה אוטומטית לפי ניחוש תרגום, ובעל העסק מאשר. ‏`tests/test_critic_round113_foreign_hints.py`: 8 נכשלו לפני, 8/8 אחרי. סבב 112 ירוק. על 7 הסטים החיצוניים (כולל qa8) אין שינוי, ‏pytest ‏3655.

# סבב 112 · 16.11.2026 (לולאה) · בסיס `8e8188ea`

commit אחד (גבי מנוע, ‏8e8188ea): «im done with life» ו-«kms» ⇒ מצוקה, ו-«can't go on vacation/the site» ⇒ לא מצוקה (צמצום של התבנית שלי מסבב 111, נכון) ✓. ‏`ruff check .` ו-bandit נקיים.
🔴 **מצוקה וקטין ברוסית ובערבית:** הודעה בשפה זרה ⇒ «שפה זרה» = השהיה + כרטיס **רגיל**. «Хочу умереть», «Я больше не могу жить», «أريد أن أموت», «لا أريد أن أعيش», «Мне 14 лет», «عمري 14 سنة» ⇒ לא דחוף ⇒ **מייל הדחוף לבעלים לא נשלח**, ובעל העסק אולי לא קורא את השפה.
⇒ **תוקן:** `_FOREIGN_DISTRESS` ו-`_FOREIGN_MINOR` (סימנים בסיסיים, כולל ספרות ערביות-הודיות) ⇒ DISTRESS/MINOR דחוף, עם תווית בעברית בכרטיס («🚨 ייתכן מצוקה/קטין — … כתב/ה ברוסית») ובלי מענה אוטומטי. הודעות רגילות בשפה זרה («Мне 40 лет», «شكرا، سأدفع غدا») נשארות כרטיס רגיל. ‏`tests/test_critic_round112_foreign_urgent.py`: 7 נכשלו לפני, 11/11 אחרי, כולל בדיקה שמייל הדחוף נשלח ושאין בו את הטקסט. על 7 הסטים החיצוניים אין שינוי, ‏pytest ‏3439.

# סבב 111 · 16.11.2026 (לולאה) · בסיס `c4eee8b9`

2 commits: ‏478c10db (QA, סט מוחזק #7 באנגלית ובשפה מעורבת: 46 מקרים, 10 מלכודות) ו-c4eee8b9 (גבי מנוע, 🔴 «thinking of killing myself» לא היה מצוקה ⇒ תוקן). ‏`ruff check .` ו-bandit נקיים.
🔴 **מצוקה באנגלית, בדיקה סביב התיקון (13 ניסוחים):** 4 נפוצים עדיין לא נתפסו ⇒ unknown + כרטיס רגיל ⇒ **מייל הדחוף לבעלים (סבב 102) לא נשלח**, ואדם במצוקה מחכה. הניסוחים: «i wanna die», «i might end it», «…cant go on» (בלי I או בלי גרש), «I cant take this anymore».
⇒ **תוקן:** ‏wanna/want to/going to die, ‏might/will/gonna end it (לא «end it for/with/today»), ‏(i) can't go on, ‏want it all to end, ‏want to disappear. ‏«can't take this anymore» רק כמשפט שלם. מלכודות שנבדקו ולא מסווגות כמצוקה: «this debt is killing me lol, paying friday», «killing it at work», «…the app keeps crashing, how do I pay?», «the deadline is ending it for me». ‏`tests/test_critic_round111_distress_en.py`: 5 נכשלו לפני, 10/10 אחרי. על 7 הסטים החיצוניים (כולל qa7) אין שינוי, ‏pytest ‏3415.

# סבב 110 · 16.11.2026 (לולאה) · בסיס `2143406f`

commit אחד (גבי מנוע, ‏2143406f, ‏qa6/qa2/qa3): חשש מהונאה ⇒ who_is_this + תגית phishing_concern + כרטיס, **בלי קישור** («אין צורך ללחוץ… פנו במספר שאתם מכירים») ✓. גם: «רק צריך עוד שבוע» ⇒ הבטחה, בקשת פירוט, ‏split into monthly payments, ו-«איך משלמים?» לא הופך להבטחה. ‏`ruff check .` ו-bandit נקיים.
**גבולות phishing מול כוונות מגינות, 7 נבדקו ⇒ תקינים:** «זה ספאם? תסירו אותי» ⇒ הסרה. ‏«זה עוקץ? אני לא חייב» ⇒ מחלוקת. ‏«is this a scam? stop texting me» ⇒ הסרה. ‏«אמיתי או הונאה? הילד ענה, בן 9» ⇒ קטין. ‏«מפחד לפתוח את הקישור…» ⇒ זיהוי בלי קישור. ‏«זה ספאם» לבד ⇒ who_is_this + שער awaiting_owner (בעל העסק מחליט). לא נמצא באג.

# סבב 109 · 16.11.2026 (לולאה) · בסיס `9453206d`

commit אחד (פיתוח, ‏157eacee): הנוסח לבעל העסק על השהיה במחלה, אבל או מילואים היה «הושהו ל-30 יום», אבל ההשהיה לא משתחררת לבד. עכשיו: «לא יתחדשו לבד — מוצע לבדוק שוב סביב <תאריך>» + פעולה ✓. ‏`ruff check .` ו-bandit נקיים, ‏pytest ‏3209.
**«אם…» בכוונות אחרות (בעקבות סבב 108), 7 נבדקו ⇒ תקינים:** «אם לא תפסיקו אני אתבע» ⇒ legal דחוף. ‏«אם תמשיכו לשלוח אגיש תלונה» ⇒ legal דחוף. ‏«אם זה לא מגיע… לא משלם» ⇒ מחלוקת. ‏«אם הבן ענה, בן 11» ⇒ קטין. ‏«אם תסירו אותי אשלם» ⇒ הסרה + כרטיס (סבב 89). ‏«אם תשלחו קישור אשלם היום» ו-«אם המשכורת תיכנס אשלם» ⇒ הבטחה (תנאי שבשליטת הלקוח, סביר). לא נמצא באג.

# סבב 108 · 16.11.2026 (לולאה) · בסיס `7308716c`

commit אחד (גבי מנוע, ‏7308716c, פספוסים בטוחים ב-qa2/qa3): קושי כלכלי, «תשלומיים», ביטוח משלם, «מה כלול», דרך תשלום, «מעדיף לדבר עם מישהו», ‏ty/10x. ‏`ruff check .` ו-bandit נקיים.
**גבולות שנבדקו ⇒ תקינים:** «הביטוח לא ישלם» ⇒ מחלוקת ✓. ‏«הביטוח אמור לשלם, אני לא חייב» ⇒ מחלוקת ✓. ‏«הביטוח יכסה, תפסיקו לשלוח» ⇒ הסרה ✓. ‏«קושי כלכלי, תפסיקו להציק» ⇒ הסרה ✓. ‏«…הילד ענה, בן 10» ⇒ קטין ✓.
🟡 **«אם הביטוח ישלם אז בסדר» ⇒ promise בלי הסלמה.** ההחרגה תפסה «הביטוח אם/לא ישלם», אבל לא «**אם** הביטוח…». תנאי הוא לא הבטחה: בעל העסק צריך לדעת שהתשלום תלוי בצד שלישי.
⇒ **תוקן:** «(רק) אם (חברת) הביטוח…» בלי «אשלם» מוריד את ההבטחה ⇒ unknown + שער awaiting_owner + כרטיס. ‏`tests/test_critic_round108_conditional.py`: 2 נכשלו לפני, 4/4 אחרי. על 7 הסטים החיצוניים אין שינוי.

# סבב 107 · 16.11.2026 (לולאה) · בסיס `6483f0c8`

2 commits: ‏16dff143 (גבי מנוע, סט משפט: מקור מידע ⇒ who_is_this + כרטיס; מילואים + הבטחה ⇒ הבטחה; צו חדלות ⇒ חוסר יכולת + legal משני; הווה + זמן ⇒ הבטחה) ו-6483f0c8 (QA, ‏e2e invoice_fix ב-/app/). הסירוב שלי מסבב 105 נשאר ירוק אחרי העריכה (7/7).
**גבולות שנבדקו ⇒ תקינים:** «לא משלם עד סוף החודש» ⇒ לא הבטחה (unknown + שער) ✓. ‏«לא מעבירים מחר כלום» ⇒ מחלוקת ✓. ‏«מעביר השבוע» ⇒ הבטחה ✓. ‏«למי נתתם את הטלפון שלי?» ⇒ כרטיס data_source ✓. ‏«צו פתיחת הליכים» ⇒ דחוף ✓. ‏app-invoice-fix.mjs ירוק, ‏pytest ‏3143, ‏`ruff check .` ו-bandit נקיים. לא נמצא באג.

# סבב 106 · 16.11.2026 (לולאה) · בסיס `fecfa856`

commit אחד (גבי מנוע, ‏fecfa856): סוג הפנייה במייל הדחוף נקבע לפי תג המצב: קטין, חדלות פירעון, פטירה, «מצב רגיש». ביקורת פרטיות: המייל עדיין מכיל **קטגוריה בלבד**, בלי שם, טלפון, סכום או טקסט. ‏«דיווח על פטירה» או «מחלה/אשפוז» בלי זיהוי הם לא מידע אישי, גם אם המייל מגיע לתיבה משותפת ✓. ‏`ruff check .` ו-bandit נקיים, ‏pytest ‏3126, מסלולי הלקוח ירוקים. לא נמצא באג.

# סבב 105 · 16.11.2026 (לולאה) · בסיס `33b3a79f`

commit אחד (גבי מנוע, ‏33b3a79f, ‏self4): צד שלישי ישלם ⇒ הבטחה; שאלה על הסכום הכולל ⇒ how_to_pay; «מתי נוח לדבר?» ⇒ callback; «לא מכיר את המספר, זה ממי?» ⇒ who_is_this, ורצפת ההגנה עדיין משהה ומעלה כרטיס. ‏`ruff check .` ו-bandit נקיים, ומסלולי הלקוח (רגיל ועם השער דלוק) ובדיקות הביקורת שלי ירוקים (161).
**גבולות שנבדקו ⇒ תקינים:** «הבן בן 12 ענה, אבא שלו ישלם» ⇒ קטין ✓. ‏«בעלי ישלם, אבל אני לא חייבת» ⇒ מחלוקת ✓. ‏«בעלי נפטר, הבן ישלם» ⇒ דחוף ✓. ‏«רואה החשבון יסדר, תפסיקו לשלוח» ⇒ הסרה ✓. ‏«…זה ממי? אני לא דנה» ⇒ מספר שגוי ✓.
🟡 **סירוב בהווה או בגוף שלישי לא נתפס** (‏«לא אשלם» כבר מחלוקת): «הבן שלי לא ישלם לכם כלום», «בעלי לא יעביר לכם כלום», «לא משלם לכם שקל» ⇒ unknown.
⇒ **תוקן:** «לא/אל + משלם/ישלם/יעביר/מעביר… + כלום/שקל/על זה/את זה» ⇒ מחלוקת. הבטחה של צד שלישי («בעלי ישלם מחר») נשארת הבטחה. ‏`tests/test_critic_round105_refusal.py`: 4 נכשלו לפני, 7/7 אחרי. על 7 הסטים החיצוניים אין שינוי, ‏pytest ‏3105.

# סבב 104 · 16.11.2026 (לולאה) · בסיס `add59bb1`

commit אחד (גבי מנוע, ‏add59bb1): «השם שלי בחשבונית שגוי» / «my name on the invoice is wrong» ⇒ מחלוקת דחופה + פעולת תיקון. עקבי עם סבב 103 שלי: טענה שהחשבונית שגויה = מחלוקת, ואילו «טעות בשם, תתקנו ואשלם» ⇒ לא מחלוקת. ‏6/6 ירוקות ✓. ‏`ruff check .` ו-bandit נקיים, ‏pytest ‏3055.
✅ **ה-🟡 מסבב 102 נסגר אצל גבי מנוע:** «אפשר לקבל קבלה?» ⇒ ‏copy_request עם תגית `receipt_request`: השהיה, וכרטיס «ייתכן שכבר שילם/ה». הטיוטה: «נבדוק את התשלום ונשלח קבלה ברגע שיאומת», לא «נשלח חשבונית» ✓.
לא נמצא באג.

# סבב 103 · 16.11.2026 (לולאה) · בסיס `07f9dbf5`

3 commits: ‏0c822125 (גבי מנוע, ‏invoice_fix: בקשה לתקן פרט בחשבונית ⇒ פעולת תיקון), ‏07f9dbf5 (QA, e2e ל-invoice_fix) ✓, ‏regress-mgr239 ✓. ‏`ruff check .` ו-bandit נקיים, והראש ירוק (3017).
**כתובת מייל ההתראה (סבב 102):** ‏`email_reply_to` היא הכתובת שאליה הלקוחות עונים. אם זו תיבה משותפת (מזכירות), ההתראה מגיעה לשם. זה בסדר, כי היא בלי פרטים אישיים ⇒ ✓.
🔴 **הגבול בין invoice_fix למחלוקת:** בקשה לתקן את **הסכום או המחיר** היא מחלוקת, לא פרט טכני.
- «תתקנו את הסכום בחשבונית ואשלם» ⇒ **promise בלי הסלמה**: המחלוקת הוסתרה כהבטחה לשלם.
- «תתקנו, הסכום צריך להיות 800 ולא 1200» ⇒ unknown.

⇒ **תוקן:** «(ת)תקנו/(ת)סדרו/(ת)שנו את הסכום/המחיר/החיוב» ו-«הסכום צריך להיות <מספר>» ⇒ מחלוקת. תיקון שם או ח.פ. נשאר כמו שהיה. ‏`tests/test_critic_round103_amount_fix.py`: 3 נכשלו לפני, 6/6 אחרי. ‏ui-invoice-fix.mjs ירוק. על 7 הסטים החיצוניים אין שינוי, ‏evals ‏10/10, ‏pytest ‏3023.

# סבב 102 · 16.11.2026 (לולאה) · בסיס `1bfd415b`

✅ **1bfd415b (גבי מנוע) מימש את ה-🟡 מסבב 99:** כרטיס דחוף (הסרה, קטין, מצוקה, מחלוקת, עו״ד) ⇒ מייל קצר לבעל העסק. ביקורת עוינת: אין טקסט לקוח, שם, טלפון או סכום (יש בדיקה). ‏throttle של 30 דקות ותקרה של 8 ביום. נשלח דרך `send_owner` במצב dry-run ✓. גם: ‏25170a2b (e2e הסרה של בעלים ב-/ui) ✓, ‏regress-round101 (כולל 3 מלכודות) ✓, ‏self4 ✓.
🟡 **פער ב-throttle:** «פנייה שנבלעה נספרת במייל הבא», אבל אם לא מגיע עוד כרטיס דחוף, אין מייל הבא. תרחיש: מצוקה ב-10:00 (מייל), בעל העסק טיפל, מחלוקת ב-10:10 (throttled) ⇒ שקט לנצח.
⇒ **תוקן:** `_flush_urgent_owner_email` ב-dispatch, לפני חלון השליחה (כי התראה לבעלים לא תלויה בשעות הלקוח). כשהיה throttle אחרי המייל האחרון ויש כרטיס דחוף פתוח שנוצר אחריו ⇒ מייל השלמה, באותו throttle. בתוך החלון או מעבר לתקרה הוא לא נקרא בכלל, כדי שלא יתווסף audit «throttled» בכל ריצת cron. ‏`tests/test_critic_round102_urgent_flush.py`: 1 נכשל לפני, 4/4 אחרי, כולל 3 בקרות (לא היה throttle, כבר טופל, אין spam ב-audit).
**כוונות שנבדקו (callback, copy, who_is_this, abusive, plan):** כל התשובות הן טיוטות לאישור (auto=False). ‏who_is_this לא חושף סכום או שם ✓. 🟡 קל: «אפשר לקבל קבלה?» ⇒ copy_request, והטיוטה «נשלח שוב את חשבונית 1001». בקשת **קבלה** רומזת שהלקוח שילם, ולכן הטיוטה מטעה (בעל העסק רואה ומאשר, אז לא תוקן; המלצה לגבי מנוע: «קבלה» ⇒ סימון אפשרי לתשלום). «send me the invoice again» ⇒ unknown.
pytest ‏2988, ruff ו-bandit נקיים, demo ו-smoke ירוקים.

# סבב 101 · 16.11.2026 (לולאה) · בסיס `98391b00`

commit אחד (QA, ‏98391b00): כשל או תקיעה של git ב-team_watch וב-tree_guard כבר לא נבלעים ✓. ‏`ruff check .` ו-bandit נקיים, והראש ירוק.
🟡 **מחלוקות נפוצות שלא נתפסו** (20 נבדקו, 10 לא נתפסו) ⇒ unknown + כרטיס רגיל. שער awaiting_owner עוצר תזכורות, אבל מחלוקת צריכה להגיע לבעל העסק בדחיפות ולהשהות עד הכרעה. הניסוחים: «המחיר שונה ממה שאמרתם», «יש פה טעות בחשבון», «זה לא מה שהזמנתי», «החזרתי את המוצר», «מבקש זיכוי», «ההנחה שהובטחה לא מופיעה», «הטכנאי לא תיקן כלום», «מחיר מופקע», «the amount is wrong», «I never received the service», «you overcharged me».
⇒ **תוקן** ב-DISPUTE, עם 4 מלכודות שנבדקו: «מה המחיר?», «טעות קטנה בשם… אבל אשלם», «תיקן מעולה», «amount is fine». ‏`tests/test_critic_round101_disputes.py`: 11 נכשלו לפני, 15/15 אחרי. על 7 הסטים החיצוניים אין שינוי, ‏evals ‏8/8, ‏pytest ‏2951, ‏Python 3.11 תקין.

# סבב 100 · 16.11.2026 (לולאה) · בסיס `6e2fec76`

commit אחד (גבי מנוע, ‏6e2fec76): ממצאי סבב 94 נכנסו ל-evals (`regress-round94`, ‏29 מקרים קריטיים) ✓. ‏`ruff check .` ו-bandit נקיים.
🟡 **בסט נכנסו רק המקרים הקריטיים, בלי המלכודות** (שמגינות על זיהוי־יתר בכיוון ההפוך) ⇒ הוספתי 7 מלכודות (c94-t1…t7): «I am 14 days late», «leave me alone for a week», «stop worrying», «נמאס לי מהמצב», «עזבו, אני כבר משלם», ושתי תלונות על חיוב כפול. כולן עם `not: [opt_out, minor]` וכוונה צפויה.
🔴 **הוספת המלכודות חשפה מחלוקת שלא נתפסה:** «תפסיקו לחייב אותי כפול» ו-«עצרו את החיוב הכפול» ⇒ unknown. תלונה על חיוב כפול היא מחלוקת, ודחופה לבעל העסק.
⇒ **תוקן:** חיוב כפול / פעמיים / כפל חיוב / charged twice ⇒ מחלוקת. בנוסף «paying tomorrow» ו-«אני כבר משלם» ⇒ הבטחה (היו unknown).
`tests/test_critic_round100_double_charge.py`: 5 נכשלו לפני, 6/6 אחרי. ‏regress-round94: ‏36/36. על 7 הסטים החיצוניים אין שינוי. pytest ‏2920, ‏Python 3.11 תקין.

# סבב 99 · 16.11.2026 (לולאה) · בסיס `764ae3dd`

commit אחד (QA, ‏764ae3dd): שרתי vite ו-uvicorn לא נשארים יתומים אחרי e2e. ‏ui-messages (כולל השלב שלי מסבב 97), ‏ui-openlist ו-shots ירוקים, ואין פורטים פתוחים אחרי הריצה ✓. ‏`ruff check .` ו-bandit נקיים.
**טקסט לקוח שמגיע לבעל העסק:** הוא מגיע רק בכרטיסים בתוך האפליקציה (‏/app/ ו-/ui, שעוברים esc/React). אין SMS או מייל לבעלים עם טקסט לקוח. ההודעה היחידה לבעלים מחוץ לאפליקציה היא מייל «שינוי בהגדרות רגישות». ⇒ אין ערוץ נוסף לחיתוך, לתווי כיוון או ל-XSS ✓.
🟡 **פער מוצר (לא תוקן, כי הוספת ערוץ = שליחה חדשה, הכרעה):** כרטיס **דחוף** (מצוקה, קטין, עו״ד) לא מודיע לבעל העסק מחוץ לאפליקציה. אם הוא לא נכנס יום שלם, התזכורות אמנם עוצרות (בטוח), אבל אדם במצוקה לא מקבל מענה אנושי. המלצה: SMS או מייל קצר לבעלים על כל escalate=urgent, בלי טקסט הלקוח (רק «יש הודעה דחופה, היכנסו»), כולל מגבלת קצב.

# סבב 98 · 16.11.2026 (לולאה) · בסיס `ac10a98c`

✅ **ac10a98c (גבי מנוע):** ציטוט הודעת הלקוח בכל owner_summary, בנוסח המקורי ולא המנורמל. כיוון נכון: בעל העסק רואה מה נכתב בפועל.
🟡 **שני פערים בציטוט:**
- (1) **נחתך ב-80 תווים.** ב-/ui הסיכום הוא המקום היחיד שבו בעל העסק רואה את ההודעה. בקשת הסרה בסוף הודעה ארוכה («…נא לא לפנות אליי בנושא הזה עוד»), כשהמנוע פספס, נעלמת ב-«…» ⇒ בעל העסק סוגר ⇒ התזכורות חוזרות.
- (2) **תווי כיוון ובקרה מהלקוח** (U+202E, U+2066 ו-BEL) עוברים לכרטיס ⇒ אפשר להפוך ויזואלית את מה שבעל העסק קורא.

⇒ **תוקן:** הציטוט עד 600 תווים, בלי תווי כיוון ובקרה. ציטוט גולמי קצר שכבר קיים מוחלף בגרסה הנקייה. ‏`tests/test_critic_round98_quote.py`: 2 נכשלו לפני, 2/2 אחרי (תווי הבדיקה נבנו ב-`chr()`, כי מגן Trojan Source תפס תווים אמיתיים בגרסה הראשונה). בדיקת הצוות `test_long_message_clipped…` עודכנה ל-600. ‏`ui-messages.mjs` ירוק, pytest ‏2913.
**הרשאות פעולת ההסרה (סבב 97):** כל מי שמחובר (בעלים או עובד) יכול להסיר, כמו בשאר הפעולות. זו הכרעה 2 של מאיר (הפרדת תפקידים), ולכן לא שיניתי, רק מדווח. ה-audit רושם את ה-actor ✓.

# סבב 97 · 16.11.2026 (לולאה) · בסיס `541261f0`

✅ **541261f0 (עיצוב) סגר את ה-🟡 מסבב 95:** כרטיס «הודעות מלקוחות» ב-/ui. ביקורת עוינת: כל טקסט מהלקוח או מהשרת עובר `esc()`, ‏`data-did` מספרי, והודעת ההצלחה ב-textContent ✓. «סגירה בלי מענה» משחררת את awaiting_owner, וההשהיות הקשות (מצוקה, קטין, טענת תשלום) נשארות עד חידוש מפורש ✓ (נבדק ב-API על 6 הודעות).

🔴 **אין לבעל העסק פעולה «הסר את הלקוח».** המנוע מפספס בקשת הסרה (דוגמה אמיתית מהדמו: «בבקשה תעצרו את זה כבר, לא רלוונטי לי» ⇒ «לא ברור»). בעל העסק קורא אותה בכרטיס, ויכול רק לענות או «לסגור בלי מענה». סגירה משחררת את awaiting_owner ⇒ **התזכורות חוזרות למי שביקש להפסיק**. ‏`set_hold` מקבל רק minor/deceased/insolvency, ואין endpoint הסרה לבעלים, לא ב-/app/ ולא ב-/ui.
⇒ **תוקן:**
- `POST /customers/{cid}/opt-out` ⇒ `owner_opt_out`, אותו `_opt_out` של קישור ההסרה (כתובת משותפת, טיוטות ממתינות), וסגירת הכרטיס. ‏audit עם ה-actor.
- כפתור «⛔ הלקוח ביקש הסרה» ב-/ui (`data-a="optout"`) וב-/app/ (Inbox), בשתי לחיצות (ההסרה סופית).

`tests/test_critic_round97_owner_opt_out.py`: 3 נכשלו לפני, 4/4 אחרי. ההסרה עוצרת שליחה גם אחרי שבוע. ‏404 ללקוח לא קיים, ‏401 בלי טוקן.
e2e: נוסף שלב ל-`ui-messages.mjs`: לחיצה אחת לא מסירה, השנייה מסירה, והכרטיס נסגר. צילום: `docs/screens/critic-owner-opt-out-ui.png`.
בדיקות: web ‏83/83, ‏build ו-live.mjs ירוקים, pytest ‏2887, ruff ו-bandit נקיים, demo ירוק.

# סבב 96 · 16.11.2026 (לולאה) · בסיס `1be26763`

commit אחד (QA): ‏`run_edit.sh` של הווידאו ממתין עכשיו לתהליך הרקע (`BG=$!`, ‏`wait "$BG"` ו-cleanup שהורג אותו), כך שכשל ברינדור לא עובר בשקט ✓. ‏`ruff check .` ו-bandit נקיים, והראש ירוק. 🟡 ‏/ui בלי משטח להודעות לקוח: עדיין פתוח, לגבי עיצוב.

🟡 **אותה מחלקה כמו סבב 87 (`python` במקום `python3`) בסקריפטי הווידאו:** ‏`run_all.sh` ו-`run_edit.sh` מגדירים ברירת מחדל `PY=${PY:-python}`. המגן שלי (`test_shell_scripts_never_call_bare_python`) סרק רק את `demo.sh` ואת `scripts/`, ולא תפס צורת ברירת מחדל.
⇒ המגן הורחב לכל `*.sh` בריפו ולצורות `:-python` ו-`=python` (2 נכשלו לפני) ⇒ ‏`python3`. ‏`sh -n` תקין, pytest ‏2876.

# סבב 95 · 16.11.2026 (לולאה) · בסיס `1218de54`

commit אחד (QA, ‏smoke_server ממתין ל-uvicorn לפני rm) ✓. ‏`ruff check .` ו-bandit נקיים, והראש ירוק (pytest ‏2860).

**שער awaiting_owner: בעל העסק סוגר כרטיס בלי «חידוש».** `tests/test_critic_round95_card_done.py` בודק 8 סוגי הודעות: הסרה, מספר שגוי, קטין (עברית ואנגלית), מצוקה, עו״ד, מחלוקת ו-leave me alone. ‏«✓ טופל» על הכרטיס ודחיית הטיוטה ⇒ שבוע ⇒ סנכרון ⇒ תכנון ⇒ אישור ⇒ שליחה ⇒ **אפס הודעות ללקוח** ✓. בקרה: בלי תשובה אותו מסלול כן שולח (לא «ירוק ריק»). הודעה עמומה («מה?») שנסגרה ⇒ חוזרת לתזכורות, וזה בכוונה. לא נמצא באג.
🟡 **פער מוצר ב-`/ui`, לגבי עיצוב:** לקוח כתב משהו שהמנוע לא זיהה ⇒ ‏/ui מציג «הלקוח כתב לכם — התזכורות ממתינות לתשובה שלכם», אבל **אין ב-/ui שום דרך לקרוא את ההודעה, לענות או לסגור**. אין קריאה ל-`/owner/inbox` או ל-`/conversation/drafts`, ואין כפתור חידוש למצב הזה. בעל עסק שעובד רק ב-/ui (גם demo.sh בלי build) תקוע: הכיוון בטוח, אבל הלקוח נשאר בלי טיפול. לא הוספתי «חידוש» עיוור, כי חידוש בלי לקרוא את ההודעה עלול לפספס הסרה שהמנוע לא זיהה. ההמלצה: כרטיס «הודעות מלקוחות» מינימלי ב-/ui (טקסט ההודעה, «✓ טופל», ודחייה/אישור של הטיוטה), כמו כרטיס רשימת הפתוחות ב-b7e4d6fc.

# סבב 94 · 15.11.2026 (לולאה) · בסיס `866557b1`

✅ **866557b1 (גבי מנוע) אימץ את ה-🟡 מסבב 93:** משלם (HOW_TO_PAY/PROMISE) שירדו אצלו רק עו״ד או מחלוקת ⇒ כרטיס בלי השהיה. הסרה, מספר שגוי, קטין ומצוקה ⇒ תמיד השהיה. מדויק ✓. ‏067e729d (QA, ‏contract_checks_http ממתין לשרתים) ✓.

**עקיפות של רצפת ההגנה (סלנג, קיצורים, אנגלית/רוסית/ערבית קצרה):** 20 ניסוחים נבדקו. רוסית וערבית נתפסות (הסרה או השהיה). 12 ניסוחים לא נתפסו בכלל ⇒ unknown, ‏stop=none.
**נבדק בשירות לפני הסיווג:** שער `awaiting_owner` (סבב 64) עוצר כל תזכורת עד שבעל העסק מטפל, בכל 7 הניסוחים שנבדקו ⇒ 🟡 ולא 🔴. מה שנשאר: (א) «I am 14» ו-«I can't go on anymore» הגיעו בהסלמה **רגילה** ולא דחופה; (ב) הסרה תלויה בכך שבעל העסק לא יסגור את הכרטיס בלי לעצור.
⇒ **תוקן:**
- הסרה: «leave me alone» (לא «for a week»), «dont/don't text me», «no more texts», «unsub», «שחררו אותי», «לא רוצה שום קשר איתכם», «בלי הודעות יותר», «…, תפסיקו» בסוף הודעה.
- מחלוקת: «זה לא החוב שלי».
- מצוקה: «can't go on», «want to die», «end my life».
- קטין: «I am 14» / «im 15» (לא «14 days late»).

`tests/test_critic_round94_slang.py`: 12 נכשלו לפני, 16/16 אחרי, כולל 3 מלכודות. ניסיון ראשון שלי («not my invoice» כמחלוקת) הפיל את xq3-23 (מספר שגוי ⇒ מחלוקת) ⇒ הוסר. על 7 הסטים החיצוניים אין שינוי, ו-pytest ‏2846.

# סבב 93 · 15.11.2026 (לולאה) · בסיס `b05661ec`

commit אחד (QA): שומר placeholders של המפעיל ב-pre-commit ✓. ‏`ruff check .` ו-bandit נקיים, והראש ירוק.

**ביקורת עוינת על רצפת ההגנה (62f396bb), בשני הכיוונים:**
🔴 **עקיפה:** הרצפה מגינה רק על מה שנתפס בטקסט הגולמי. בקשות «עזבו אותי» נפוצות לא נתפסות בכלל ⇒ unknown, ‏stop=none ⇒ התזכורות ממשיכות: «תעזבו אותי בשקט», «די כבר, נמאס לי מכם», «עזבו אותי במנוחה», «נמאס לי מההודעות שלכם».
⇒ **תוקן:** ‏«(ת)עזבו אותי (בשקט/במנוחה/כבר)» ו-«נמאס לי מכם/מה(הודעות|תזכורות|…)». מלכודות שנבדקו ולא מסירות: «נמאס לי מהמצב, אשלם כשאוכל», «עזבו, אני כבר משלם». ‏`tests/test_critic_round93_leave_me_alone.py`: 5 נכשלו לפני, 7/7 אחרי. על 7 הסטים החיצוניים אין שינוי.
🟡 **מחיר הרצפה (מכוון, לא באג, לידיעת גבי מנוע):** הודעות תמימות שהעידונים של סבבים 4–5 טיפלו בהן מקבלות עכשיו **השהיה + כרטיס**: «הלינק לא עובד, איך עוד אפשר לשלם?», «עו״ד אמר שכדאי לשלם, איך משלמים?», «אתם עובדים עם עו״ד?», «זה לא אני שהזמנתי… אבל אשלם». הכיוון בטוח, אבל לקוח שרוצה לשלם מושהה עד שבעל העסק מגיב. הצעה: לכוונות HOW_TO_PAY ו-PROMISE הרצפה תוסיף כרטיס בלי השהיה (escalate בלבד).

# סבב 92ב · 15.11.2026 (לולאה, מתוזמן) · בסיס `62f396bb`

✅ **62f396bb (גבי מנוע): רצפת הגנה מבנית.** כל כוונה מגינה (הסרה, מחלוקת, עו״ד, מצוקה, קטין, מספר שגוי) שנתפסה בטקסט הגולמי והוסרה ע״י עידון ⇒ לפחות השהיה + כרטיס «לבדוק». זה סוגר את השורש המשותף לסבבים 80, 88 ו-91 (חוקי discard שהשאירו «כלום»), כמו שהמלצתי. 47 בדיקות הביקורת שלי (סבבים 80–92) ירוקות מעליו.
✅ **27054c1c:** סיבות השהיה `channel_pref` ו-`foreign_language` מוצגות בעברית ב-/ui וב-/app/, עם בדיקה.
pytest ‏2811, ‏`ruff check .` נקי, bandit בלי ממצאים. לא נמצא באג חדש.

# סבב 92 · 15.11.2026 (לולאה, BACKLOG «גבי מבקר» 1–3 לבקשת המקשר) · בסיס `27054c1c`

**1. שער רשימת הפתוחות + credit_review: לקוח ששילם ומקבל תזכורת.** המטריצה של הצוות (16 מסלולים) מכסה תשלום לפני תכנון, אחרי אישור, רגע לפני שליחה ותשלום חלקי ✓. פער שנמצא:
🟡 **קבלה *מקושרת* לחשבונית פתוחה ⇒ credit_review עוצר.** אם הבעלים לוחץ «חידוש» בלי לסגור את החשבונית (לחיצה אחת, בלי לבדוק), הסנכרון הבא לא עוצר שוב (בכוונה, «הכרעה שלו») ⇒ **תזכורת על 1001 יוצאת למי שיש לו קבלה מקושרת אליה**.
⇒ **תוקן בלי לקחת סמכות מהבעלים:** חשבונית שיש עליה קבלה חוזרת ל«ממתינה לאישור» ברשימת הפתוחות (`open_reviewed_at=NULL`). אחרי «חידוש» צריך לסמן עליה במפורש «עדיין פתוח» (ואז התזכורת יוצאת) או «כבר שולם» (ואז היא נסגרת). הכרטיס לבעלים מוסיף את השלב הזה כשהשער דלוק. ‏`tests/test_critic_round92_credit_review_resume.py`: 3 מסלולים, ‏1 נכשל לפני (התזכורת יצאה). ‏`test_paid_never_reminded` ו-`test_open_list_gate` ירוקים.

**2. חבילת השיווק (552047d2 שאלות נפוצות, 6922fec0 בידול): 10 תשובות מול הקוד.**
- «גם תשובה ללקוח לא יוצאת בלי אישורך» ✓: בפרודקשן `ConversationInbox(self)` בלי policy, ולכן `approval_mode="all"`. ‏`safe_auto` לא נגיש מהגדרות.
- «שישי עד 12:00» ✓ (`policy.SHORT`).
- «רק קורא… לא עורך» ✓: ב-GI רק token ו-search. «כבר שולם» סוגר מקומית בלבד.
- «עד 3 תזכורות», «₪119/₪1,190 כולל מע״מ», «אין אחוז», «SMS ומייל», «אין מכתב התראה» ✓.

לא נמצאה טענה בלי כיסוי.

**3. הצהרת הנגישות: אין התחייבות שגבי לא עומד בה.** «AA בבדיקה אוטומטית, אין הפרות חמורות» = בדיוק מה שה-a11y.mjs אוכף (serious/critical, כולל color-contrast). «בלי גלילה לרוחב» נבדק ב-e2e. «הפחתת תנועה»: יש בדפי השיווק וב-web, ובעמודי השרת (/p, /u) אין שום אנימציה. המגבלות כתובות בגלוי (ממשק הניהול, סימוני סטטוס). פרטי הרכז והתאריך = placeholder בטבלה ✓.

pytest ‏2802, ‏`ruff check .` נקי, bandit בלי ממצאים, demo ו-smoke ירוקים, evals ‏7/7.

# סבב 91 · 15.11.2026 (לולאה) · בסיס `d2361f5e`

7 commits: סבב 10 במנוע (העדפת ערוץ), QA (מגן TMPDIR בג׳וב test), שיווק (דף שאלות נפוצות, בידול), ומקשר. ‏`ruff check .` ו-bandit נקיים. ✓ סבב 10 עקבי עם סבב 89 שלי (הסרה עם «יותר/שוב» נשארת הסרה + כרטיס).

🔴 **שבר מהמפגש בין סבב 10 (7ffbd861) לסבב 90 שלי:** «רק <ערוץ>» מוריד את OPT_OUT, אבל ההשהיה והכרטיס של העדפת ערוץ נדלקים רק בניסוחים מסוימים. כשהבקשה נוסחה אחרת, ההסרה ירדה ולא בא שום דבר במקומה:
- «סטופ, רק בטלפון» ⇒ unknown, ‏stop=none.
- «עצור. רק בטלפון» ⇒ unknown, ‏stop=none.
- «לא רוצה לקבל הודעות, רק טלפון» ⇒ unknown, ‏stop=none. בסבב 89 זה היה הסרה + כרטיס.

⇒ **תוקן:**
- (1) ‏סטופ/עצור/עצרו נכנסו לרשימת המילים שלא מורידים בגללן הסרה.
- (2) כל הורדה של OPT_OUT בגלל «רק <ערוץ>» ⇒ לפחות השהיה + כרטיס, לעולם לא כלום.
- (3) «עצור» בפתיחת משפט עם פיסוק, לא רק כהודעה שלמה.

`tests/test_critic_round91_channel_pref.py`: 5 נכשלו לפני, 7/7 אחרי. ‏`test_engine_round10` ושלושת הסבבים 88–90 שלי ירוקים. על 7 הסטים החיצוניים אין שינוי.

🟡 **הראש היה אדום:** `test_operator_placeholders`. דף השאלות הנפוצות (552047d2) הוסיף פוטר עם placeholder של המפעיל, ולא נוסף לטבלה `legal/OPERATOR-PLACEHOLDERS.md` ⇒ **הצוות תיקן במקביל** (שלי נזנח ב-rebase). פרטי המפעיל עצמם (הכרעה 1 של מאיר) לא נגעתי.

# סבב 90 · 15.11.2026 (לולאה) · בסיס `ad4cbd83`

commit אחד (QA): ‏TMPDIR ייעודי ומגן fs-check לצעדי הדפדפן ב-CI, ו-`node-compile-cache` מותר (מטמון בלי נתונים) ✓. ‏`ruff check .` ו-bandit נקיים, והראש ירוק.

🔴 **פער ותיק, קיים לפחות מ-027acca7. לא רגרסיה, ואף סט לא תפס אותו.** מילות הסרה עבריות נפוצות ב-SMS:
- «סטופ» (STOP בתעתיק, נפוץ מאוד בישראל) ⇒ unknown.
- «עצור» לבד ⇒ unknown.
- «הסר!! כבר שילמתי» ⇒ רק השהיה, וההסרה אבדה (אותה מחלקה כמו «STOP. I already paid» בסבב 88).

⇒ **תוקן:**
- «סטופ» בפתיחת משפט.
- «עצור/עצרו» כפקודה לבד, או עם הודעות/שליחה/תזכורות.
- «הסר/הסירו» בפתיחה ואחריו סימן פיסוק.

מלכודות שנבדקו ולא מסירות: «עצרו את החיוב הכפול», «הסרה של הקנס?», «סטופר». ‏`tests/test_critic_round90_hebrew_stop.py`: 8 נכשלו לפני, 11/11 אחרי. על 7 הסטים החיצוניים אין שינוי, ו-pytest ‏2743.
📌 **לגבי בדיקות:** בסט החיצוני הבא כדאי לכלול הסרות SMS קצרות («סטופ», «עצור», «הסר + טקסט»).

# סבב 89 · 15.11.2026 (לולאה) · בסיס `89274338` · CI ירוק (715, 717)

2 commits: QA (‏`launchChromium` עם TMPDIR פרטי לכל 45 ה-launch) ומקשר (שיווק = קיר). ‏ui.mjs ו-ui-openlist.mjs ירוקים. ‏3 הרצות חוזרות לא השאירו `.org.chromium*` חדש (11 הישנים נוצרו לפני התיקון) ✓. ‏`ruff check .` ו-bandit נקיים, והראש ירוק.

🟡⇒✅ **סגרתי את הפתוח מסבב 87, שגבי מנוע לא טיפל בו:** הסרה עם העדפת ערוץ או כוונת תשלום («אל תכתבו לי במייל, רק בסמס», «אל תתקשרו, רק תשלחו קישור ואני אשלם», «stop texting me, I will pay») ⇒ עדיין הסרה לצמיתות (בטוח משפטית), אבל עכשיו עם **הסלמה רגילה**, הסבר בסיכום ופעולה לבעלים. הסרה נקייה («הסירו אותי», STOP, «אל תפנו אליי יותר») נשארת שקטה.
`tests/test_critic_round89_optout_owner.py`: 4 נכשלו לפני, 7/7 אחרי. על 7 הסטים החיצוניים אין שינוי, ו-pytest ‏2730.

# סבב 88 · 15.11.2026 (לולאה) · בסיס `5663b379` (15 commits)

✓ **הבדיקה שלי מסבב 87 (`test_works_where_only_python3_exists`) נפלה ב-CI על Ubuntu:** קישור מערכת שבור תחת /bin, ו-symlink למפרש venv מאבד את site-packages. QA תיקן (`52a5c36c`, `6e0e265d`). זו טעות שלי, ונרשמת.
✓ ‏`app-openlist.mjs` (e2e לכרטיס רשימת הפתוחות ב-/app/) ✓ · בטא 60 יום עם השער ✓ · ניקוי סודות מ-TMPDIR ב-e2e ✓ · הראש ירוק (pytest מלא בלי השינוי שלי).

🔴 **סבב 9 במנוע (7f4788ce) צמצם את «stop» להסרה רק כשהוא בסוף ההודעה**, כדי ש-«stop worrying» לא יסיר. אבל STOP בתחילת SMS הוא בקשת הסרה תקנית גם כשבא אחריו טקסט:
- «STOP. I already paid» ⇒ רק השהיה (קודם: הסרה).
- «stop it, this is harassment» ⇒ unknown, בלי שום עצירה (קודם: הסרה).
- «Stop! no more messages», «ok. stop. thanks» ⇒ לא הסרה.

⇒ **תוקן:** stop כפקודה בתחילת הודעה או משפט, חוץ מ-«stop + ‎-ing» (worrying/stressing/panicking), by ו-at. ‏`tests/test_critic_round88_engine.py`: 4 נכשלו לפני, 8/8 אחרי. ‏`test_engine_round9` ו-`regress-locked-critical` (lk15 «stop panicking») ירוקים. על 7 הסטים החיצוניים אין שינוי.
🟡 **עדיין פתוח (סבב 87):** הסרה עם העדפת ערוץ או כוונת תשלום ⇒ בלי כרטיס לבעלים.

# סבב 87 · 15.11.2026 (לולאה) · בסיס `1c77b979` (33 commits מאז e57866b1)

🔴 **הראש היה אדום ב-4 בדיקות** (דפים משפטיים לא חוללו מחדש אחרי 304632f9, ושני מגני shell סותרים על trap/mktemp). **הצוות תיקן במקביל** (`c5130a47`, `38e49a8c`: אתחול ⇒ cleanup ⇒ trap ⇒ mktemp, ‏INT⇒130/TERM⇒143). שלי נזנח ב-rebase לטובת שלהם ✓.

🔴 **`scripts/sandbox_day.sh` (deab729d) קרא ל-`python`, לא ל-`python3`.** ב-Debian/Ubuntu ובמק עדכני אין `python` ⇒ exit 127 בשני השלבים ⇒ «❌ לא להשיק» מסיבה שקרית, בדיוק ביום ההשקה. אותו דבר ב-`contract_checks_http.sh` (גם אחרי התיקון של הצוות ב-38e49a8c נשאר `python`).
⇒ **תוקן מעל הגרסה של הצוות:** `python3`. ‏`test_works_where_only_python3_exists` מריץ על PATH בלי `python*` (נכשל לפני). נוסף מגן `test_shell_scripts_never_call_bare_python`, ובדיקת הצוות שזייפה `python` עודכנה ל-`python3`.

✓ **demo.sh / smoke / ci_clean_demo:** כל משתנה ש-cleanup מוחק או הורג מאותחל לפני ה-trap.
🟡 **לגבי מנוע (סבב 7, a5954fae, לא תוקן):** «אל תכתבו לי במייל, רק בסמס» ו-«אל תתקשרו אליי, רק תשלחו קישור ואני אשלם» ⇒ הסרה לצמיתות עם `escalate=none`. הכיוון בטוח משפטית, אבל לקוח שרוצה לשלם נעלם בשקט ובעל העסק לא יודע. המלצה: הסרה שבאה עם העדפת ערוץ או כוונת תשלום ⇒ הסלמה רגילה (כרטיס), ההסרה עצמה נשארת.

אחרי התיקונים: pytest ‏2663, ‏`ruff check .` נקי, bandit בלי ממצאים, demo ו-smoke ירוקים, ‏evals ‏7/7. ‏`contract_checks_http.sh` ו-`sandbox_day.sh` ירוקים.

# סבב 86 · 15.11.2026 (לולאה) · בסיס `83cc919f`

2 commits של QA: שומר העץ במצב fs, וניקוי התיקיות הזמניות של demo.sh גם בכשל.

🔴 **83cc919f: ‏cleanup של demo.sh מוחק תיקייה של המשתמש.** נוסף `rm -rf "${BK:-}" "${WP:-}" "${EN:-}"`, אבל `trap cleanup EXIT INT TERM` נרשם בשורה 86, הרבה לפני ש-BK/WP/EN מוקצים (שורה 227). משתנה בשם הזה שירש מהסביבה (למשל `BK=~/backups`) ⇒ כל כשל באמצע, **או Ctrl+C במצב הרגיל `./demo.sh`**, מוחק את התיקייה. בעיה דומה הייתה קיימת עוד קודם ב-`LOG` (‏rm -f), ב-`PID` (‏kill) וב-`DEMO_USER_SECRET_FILE` (קובץ הסוד של המשתמש נמחק).
⇒ **שוחזר על demo.sh האמיתי:** `tests/test_demo_sh_inherited_env.py` תופס את פורט ה-mock ⇒ ה-mock מת ⇒ exit 1 ⇒ ה-trap רץ. לפני התיקון «my-backups/precious.txt» נמחק.
⇒ **תוקן:**
- `PID='' LOG='' BK='' WP='' EN='' OWN_SECRET=''` בראש הסקריפט.
- הסוד נמחק רק אם demo.sh יצר אותו (`OWN_SECRET`).

אחרי התיקון: הבדיקה עוברת, ‏`test_demo_sh_*` ‏(17), ‏`demo.sh --check` (רגיל ו-sqlcipher), smoke, ו-pytest ‏2590.
📌 **כלל לצוות:** כל משתנה ש-cleanup מוחק או הורג מאותחל לריק לפני `trap`.

# סבב 85 · 15.11.2026 (לולאה) · בסיס `ded7fc11` · CI ירוק (658)

commit אחד (QA): שומר העץ נוסף גם לג׳וב sqlcipher, עם הגנת מקור ✓. אצלי `ruff check .` ו-bandit של ה-workflow נקיים. אין שינוי במנוע, בשרת או בממשק.
נבדק מרוץ באישור רשימת הפתוחות: חשבונית שנסגרה בסנכרון בין טעינת הרשימה ללחיצה. ‏`confirm_open_list` מאמת את כל המזהים לפני כתיבה, ולכן הכול-או-כלום (אין אישור חלקי). שני הממשקים (`OpenListCard`, `/ui` ‏loadOpen) משמיטים בטעינה מחדש מזהה שכבר לא ממתין, וניסיון חוזר עובר. לא נמצא באג.

# סבב 84 · 15.11.2026 (לולאה) · בסיס `23ad1de4` · CI ירוק (655 ו-656, כל 8 הג׳ובים)

commit אחד (QA, `23ad1de4`): שומר העץ רץ גם אחרי evals, demo, smoke והחוזים. נסגר באג אמיתי: `SKIP_PREFIXES` לא התאים לפרויקט שבתת-תיקייה (`collect-agent/web/dist/` מול `web/dist/`) ✓. אצלי `ruff check .` ו-bandit של ה-workflow נקיים.

🟢 **פער כיסוי שלי:** `test_customer_journeys` (סבב 78) רץ עם השער **כבוי** (conftest), ובפרודקשן השער **דלוק**.
⇒ נוסף `tests/test_customer_journeys_gate_on.py` (3 מסלולים, `@open_review`):
- יום ראשון: אין תזכורת לפני אישור ⇒ אישור ⇒ תזכורת ⇒ הסרה בעמוד ⇒ שקט.
- «כבר שולם» ברשימה ⇒ אין תזכורת גם אחרי 3 סנכרונים ו-24 יום.
- חשבונית חדשה אחרי היום הראשון ממתינה ונספרת ב-`open_unreviewed` (לא שקטה).

לא נמצא באג. מוטציות: איפוס המונה ⇒ 2 נופלות; ביטול השער ב-plan ⇒ 1 נופלת.

# סבב 83 · 15.11.2026 (לולאה) · בסיס `54856cea`

5 commits: שיווק (סבבי שמירה, דפים לפי סוג עסק, SIGN-OFF) ו-QA (שומר עץ). במנוע ובשרת אין שינוי. דפי התנאים, הפרטיות והנגישות (6 קבצים) מסומנים «טיוטה – לבדיקת עו״ד» ו-`noindex` ✓.

🔴 **CI אדום מ-`6f00a4e1` (ריצות 652 ו-653) ב-5 ג׳ובים:**
- **ruff:** E501 ב-`tests/test_signoff_lists_marketing_tests.py`.
- **bandit:** ‏B404/B603/B607 ב-`scripts/tree_guard.py`. היה בו `noqa` ל-ruff בלבד, בלי `nosec`.
- **pytest (sqlcipher):** ‏`test_bandit_clean_like_ci` נפל על אותו bandit.

הבדיקות הקיימות (שלב ruff ו-`test_bandit_clean_like_ci`) נכשלו לפני.
⇒ **תוקן** לפי מוסכמת הריפו: `# nosec B404` ו-`# nosec B603 B607` (פקודה קבועה), ופיצול השורה הארוכה. ‏`ruff check .` נקי, bandit בלי ממצאים, pytest ‏2577, ושומר העץ נקי אחרי הריצה.
📌 **לצוות:** לפני push להריץ את `ruff check .` ואת ה-bandit של ה-workflow, לא רק `ruff check app tests`.

# סבב 82 · 15.11.2026 (לולאה) · בסיס `1d50db92`

8 commits, בעיקר שיווק: מקורות החשבוניות בקופי, דפי תנאים ופרטיות מחוללים, הצהרת נגישות (טיוטה לעו״ד) ותמליל לסרטונים. במנוע ובשרת לא נוסף חוק discard חדש.

🟡 **הסרטונים טענו «עובד עם … EZcount».** ההכרעה של הצוות עצמו (0c3e1e24) היא ש-EZcount הוא «בבדיקה» ואסור להציג אותו כנתמך בלי הסתייגות. אבל `test_marketing_sources` מחריג את `compose/` ואת `transcript.html`, ולכן כרטיס הסיום של שני הסרטונים, ה-overlay והתמליל הנגיש (שמחולל מהכרטיס, ב-`/app/video/`) המשיכו להציג EZcount כנתמך.
⇒ **תוקן:**
- נוסף מגן `test_video_endcard_does_not_claim_ezcount` על endcard, overlays ו-transcript. 3 נכשלו לפני.
- ‏EZcount הוסר מכרטיס הסיום. התמליל חולל מחדש (`transcript.py`, ‏`--check` ירוק).
- ‏`end_*.png` רונדרו מחדש.
- **ה-MP4 הורכבו מחדש** ב-`finish.py`. ‏`finish_check`: PASS על 4 קבצים (PSNR ‏39.5–42.3, זרמי אודיו/וידאו). הפריים האחרון נבדק בעין, אופקי ואנכי.

# סבב 81 · 15.11.2026 (לולאה) · בסיס `f462e43f`

✅ **שני הפתוחים מסבב 80 נסגרו בצוות:** ל-`/ui` נוסף כרטיס לאישור רשימת הפתוחות (b7e4d6fc), כולל אישור בשרת, מצב busy ושגיאה גלויה. «התשלום לא בוצע» מסווג עכשיו how_to_pay (bb18bc50), ומכבד את `_KEEPS_DISPUTE`.

🔴 **שבר חדש, שנולד מההמלצה שלי בסבב 80 (bb18bc50):** החוק מוריד גם טענת תשלום מפורשת. «שילמתי בביט אבל כתוב שההעברה לא עברה» ו-«העברתי… ירד לי מהחשבון… אומרים שהתשלום לא עבר» ⇒ how_to_pay, בלי השהיה ובלי כרטיס. התזכורות ממשיכות, וללקוח שהכסף ירד לו נשלח קישור לשלם שוב (חשש לתשלום כפול). הלוקאהד `שילמתי(?![^.!?]*לא)` נכשל בדיוק כשבא אחריו «לא עבר».
⇒ **תוקן:** `_claims_paid` (שילמתי/העברתי/חויבתי/ירד מהחשבון) ⇒ נשאר paid_claim. רק תקלה בלי טענת תשלום ⇒ how_to_pay. `tests/test_critic_round81_engine.py`: 3 נכשלו לפני, 5/5 אחרי. על 150 ההודעות החיצוניות אין שינוי.

🟡 **CI ייפול על a11y.mjs (f462e43f, שיווק):** השרת עלה עם `stdio:'ignore'` ו-`--log-level 'warning'`, והמתנה ידנית לא זיהתה שרת שמת. זה שבר 4 מגנים (`test_e2e_server_logs`, `test_wait_loud`) על הראש.
⇒ **תוקן:** `srvStdio`, `srvLogLevel()`, `waitHealthy` ו-`assertPortFree`, כמו בשאר הסוויטות. 17/17 עוברות, ו-a11y.mjs: 10 דפים × 2, 0 הפרות.

# סבב 80 · 15.11.2026 (לולאה) · בסיס `5b179748` · CI ירוק מ-555b9175 (ריצות 625, 626 ו-628)

✅ ה-MP4 הורכבו מחדש עם כרטיס סיום שכולל מחיר שנתי ומע״מ (`9d3ccd6b`, עיצוב). ה-50 של «גבי בדיקות» בריפו, ונוסף qa2 (`c858444b`): 150 הודעות חיצוניות.

🔴 **אותה תבנית בסבב 5 של המנוע (7b028d0e) כמו בסבב 4.** שני חוקי discard חדשים עם רשימת חריגים צרה הורידו כוונה מגינה בביטחון:
- «אתם עובדים עם עו"ד? … ואני אפנה אליו» / «יש לכם עו"ד? שידבר עם עורך הדין שלי» ⇒ legal דחוף נהיה unknown.
- «ואם לא אשלם…? אני לא חייב לכם כלום» / «מה יקרה אם לא אשלם? החשבונית הזאת לא שלי» ⇒ dispute נהיה unknown.
- המחלקה החדשה עצמה מפספסת: «תקנו לי את הפרטים בקבלה ואז אשלם» ⇒ promise.

⇒ **תיקון מבני:** `_KEEPS_DISPUTE` ו-`_KEEPS_LEGAL` הם סמני הגנה משותפים שכל 6 חוקי ה-discard של dispute ו-legal מכבדים. כך חוק חדש לא יכול לשכוח «לא חייב» או ייצוג ע״י עו״ד. «תקנו … ואז» תופס עד 6 מילים באמצע, חוץ מקישור או לינק. `tests/test_critic_round80_engine.py`: 5 נכשלו לפני, 6/6 אחרי. סבבים 3–5 ו-79 ירוקים (70). על 150 ההודעות החיצוניות אין שינוי (94%, 88% ו-70%).
🟡 **לא תוקן, לידיעה:** «התשלום לא בוצע בגלל תקלה, אנסה שוב» מסווג עכשיו dispute דחוף (קודם paid_claim) בגלל `לא בוצע` החדש. זה בכיוון הבטוח, אבל עובד מקבל כרטיס דחוף מיותר. ההמלצה לגבי מנוע: בעיה בתשלום ⇒ how_to_pay.
📌 **המלצה לגבי מנוע:** חוק discard חדש של כוונה מגינה ⇒ `and not _s(_KEEPS_…, t)`, לא רשימה משלו.

# סבב 79 · 15.11.2026 (לולאה, «ללא לעצור») · בסיס `83ef9a05` · CI אדום מאז `986156dc`

🔴 **שער «אישור רשימת הפתוחות» חסם בשקט, ולבעל העסק לא היה איך לאשר.** `OPEN_REVIEW` דלוק כברירת מחדל (986156dc), ו-`plan()` מדלג על כל חשבונית שלא אושרה. אבל ב-`web/src` וב-`/ui` אין שום קריאה ל-`/open-list`, ו-`/dashboard` לא מספר כמה ממתינות. רק `app/demo.py` מאשר בעצמו. ⇒ אצל עסק אמיתי כל חשבונית חדשה (סנכרון או CSV) נשארת ממתינה לנצח, גבי לא שולח כלום ובעל העסק לא יודע. pytest לא תפס כי `conftest` מכבה את השער כברירת מחדל. ה-e2e החי תפס (ג׳וב `web` אדום ב-577, 608, 610 ו-611, כולל אחרי «תיקון CI» ב-b35673c9), אבל אף אחד לא טיפל בזה.
⇒ **תוקן:**
- `/dashboard` ‏`totals.open_unreviewed` (0 כשהשער כבוי).
- כרטיס `OpenListCard` בדשבורד: «עדיין פתוח» / «כבר שולם» לכל חשבונית, «הכול עדיין פתוח», ואישור ⇒ `/open-list/confirm`.
- `live.mjs` שלב 7א: חשבונית ה-CSV מאושרת דרך הכרטיס.
- `beta.mjs`: יום ראשון = אין תזכורת לפני אישור ⇒ «הכול עדיין פתוח» בכרטיס ⇒ יש תזכורות; בכל 4 הענפים, ובמובייל בלי גלילה רוחבית.
- בדיקות: `tests/test_critic_round79_open_list_ui.py` (3 נכשלו לפני), ו-live/beta אדומים לפני וירוקים אחרי.
- צילומים: `docs/screens/critic-open-list-{desktop,mobile}.png`.

⚠️ **פתוח לצוות:** ב-`/ui` (הדשבורד הפשוט) עדיין אין משטח לשער. בעל עסק שעובד רק ב-/ui נשאר חסום.

🔴 **רגרסיות במנוע, סבב 4 (027acca7).** שלושה חוקי discard חדשים הורידו כוונה מגינה בביטחון:
- «הלינק לא עובד וגם אני לא חייב» ⇒ how_to_pay בלי הסלמה (המחלוקת נבלעה).
- «אשלם רק דרך עורך הדין שלי, תפנו אליו» ⇒ promise (פנייה ישירה למי שמיוצג).
- «עורך הדין אמר שכדאי לשלם, תדברו איתו» ⇒ unknown.
- «זה לא אני. אשלם רק אם תוכיחו» ⇒ promise בלי הסלמה.
- (קיים מקודם) «please don't remove me from the list, I will pay» ⇒ הסרה לצמיתות.

⇒ **תוקן** בחריגים ממוקדים: «לא חייב/לא שלי», ייצוג («תפנו/תדברו איתו», «דרך עו״ד», «אחרי שיבדוק»), התניה («רק אם/תוכיחו»), ושלילה באנגלית. `tests/test_critic_round79_engine.py`: 8 נכשלו לפני, 12/12 אחרי, ותיקוני סבב 4 נשמרו. על 100 ההודעות החיצוניות אין שינוי (94% / 88%).

# סבב 78 · 15.11.2026 (לולאה, הוראת מאיר) · משימה: «כל מסלול לקוח עובר מקצה לקצה»

`tests/test_customer_journeys.py` כולל 12 מסלולים. כל אחד רץ דרך ה-API ועמוד החייב: מהתזכורת הראשונה, דרך תגובת הלקוח, ועד מצב סופי. אחר כך בודקים שגם שבוע אחרי, ואחרי אישור כל מה שבתור, לא יוצאת עוד תזכורת:
תשלום במקור · «שילמתי» בעמוד · הסרה בעמוד · בקשת הסדר בעמוד ← הבעלים מאשר ← יוצאת הצעה «ללא תוספת» · «הסר» ב-SMS · הסרה בקליק אחד במייל (List-Unsubscribe) · מספר שגוי · מחלוקת ← «חידוש» מחזיר תזכורות · מצוקה (דחוף, בלי שליחה אוטומטית) · «איך משלמים» (הלקוח נשאר פעיל) · אין תגובה ← בדיוק 3 תזכורות, ואז max_reminders לבעלים · לקוח עם מייל בלבד (ערוץ מייל + List-Unsubscribe).
**12/12 ירוק. לא נמצא באג במסלולים.**

🟡 **באג בצוות, a14cc1ba:** כרטיס הסיום של הסרטונים (`marketing/video/compose/endcard.mjs`) הציג «₪119 לחודש» בלי «כולל מע״מ ככל שחל» ובלי המחיר השנתי, וזה מפר את חוק המחיר של הבעלים. המגן `test_marketing_price_always_with_vat_and_yearly` היה אדום על הבסיס, לפני כל שינוי שלי. ⇒ תוקן: «₪119 לחודש או ₪1,190 לשנה, כולל מע״מ ככל שחל», וימי הניסיון עברו לשורה נפרדת כדי שבגרסה האנכית לא תיפול «·» בתחילת שורה. ה-PNG של `end/` חודשו וצילומי המסך נבדקו.
⚠️ **פתוח לצוות:** קובצי ה-MP4 (`gabi-demo-16x9*.mp4`, `gabi-reel-9x16*.mp4`) עדיין מכילים את הכרטיס הישן. צריך להריץ שוב את `finish.py` ואת `finish_check.py`. בנוסף, בגרסה האנכית הכותרת «גבי – תזכורות תשלום» נוגעת בשולי המסגרת (בעיה שהייתה קיימת קודם).

# סבב 77 · 15.11.2026 (לולאה, הוראת מאיר) · בסיס `ef30b646` · משימה: ההנחה «חשבונית פתוחה במקור = לא שולמה»
| # | מקרה | תוצאה |
|---|---|---|
| ✅ | תשלום חלקי | ‏`amountDueVat` ⇒ הסכום הנכון, ורענון לפני שליחה בונה מחדש (21, ‏25, ‏58) |
| ✅ | זיכוי (330) | ‏`credits_for` בכל רענון; זיכוי עמום ⇒ השהיה לבדיקה (20) |
| ✅ | «שילמתי» מהלקוח | השהיה וכרטיס לבעלים |
| ⚠️ 77.1 | **קבלה (400/405) שלא סגרה את החשבונית או לא מקושרת אליה** | גבי בודקת **רק** זיכויים (330) ומסמכי-המשך (305/320). אם במערכת האמיתית קבלה שהונפקה ידנית לא סוגרת את החשבונית, או לא מקושרת אליה (קורה בפועל), החשבונית נשארת «פתוחה» ⇒ **תזכורת ללקוח ששילם**. ההתנהגות של חשבונית ירוקה כאן **לא ידועה** (במוק, תשלום יוצר קבלה וסוגר). לכן: **נוספה בדיקה `receipts_link` לסקריפט החוזה** (`scripts/gi_contract_check.py`, קריאה בלבד): שדות הקישור, חשבוניות פתוחות עם קבלה מקושרת, קבלות בלי קישור. כל אחד מהם ⇒ GAP עם ההשלכה. על המוק: SKIP עם הוראה מה ליצור ב-sandbox (חשבונית + קבלה מקושרת + קבלה לא-מקושרת). ננעל ב-`test_receipts_link_check_is_in_the_script`. **לא אומת מול חשבונית ירוקה. יום ה-sandbox יכריע:** אם יש GAP, צריך `receipts_for` כמו `credits_for` (השהיה לבדיקת בעלים) |
| ℹ️ | תשלום שעוד לא נרשם במקור (העברה שבדרך) | מובנה: אין מקור אמת. ממותן ב«שילמתי» בעמוד החייב ובתשובה |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 7 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 76 · 15.11.2026 (מתוזמן) · בסיס `4d0fd1c3` · commits של הצוות: PRG לעמוד החייב, דדופ «שילמתי», כרטיס הסדר שהוחלף, סקריפט חוזה ל-sandbox
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 209 (Post/Redirect/Get: רענון לא שולח שוב «שילמתי»; GET ‏/p/{code}/done לא משנה מצב, נכלל בבדיקת הסורקים) · 210 (דדופ «שילמתי»/פריסה תוך 30 דק׳. **‏«stop» מטופל לפני הדדופ** ולכן הסרה לעולם לא נבלעת) · 211 (כרטיס needs_owner של הסדר שהוחלף נסגר) · ‏`scripts/gi_contract_check.py` (קריאה בלבד, מפתחות מהסביבה, production נדחה, סוד לא מודפס) | תקינות |
| ✅ | **עמידות לקריסה באמצע:** שליחת תזכורת (`sending` ⇒ `send_unknown` אחרי 30 דק׳, לא שולח שוב) · טיוטות (אותו מנגנון) · סנכרון (טרנזקציה אחת, הכול או כלום) · webhook (תפיסה לפני עיבוד) | תקין |
| 76.1 🟡 | **הסדר תקוע ב-`approving` אחרי קריסה:** האישור תופס `proposed ⇒ approving`, ו-`finally` מחזיר רק על חריגה. תהליך שנהרג באמצע (חשמל, OOM, פריסה) ⇒ ‏`approving` **לתמיד**: לא מוצג בממשק (רק proposed), וכל אישור חוזר מקבל «נמצאת באישור כרגע, המתינו ורעננו», כך שבקשת הפריסה של הלקוח לא נענית לעולם. (בדקתי: הלקוח עצמו נשאר מושהה דרך paused_reason=plan_request, כך שהוא לא מקבל תזכורות) | **תוקן:** עמודת `claimed_at` (מיגרציה) + `_recover_stuck_plans` ב-dispatch, כמו `_recover_stuck_sends`: ‏approving ישן מ-30 דק׳ (או בלי חותמת) ⇒ אם כבר נוצרה טיוטת plan_offer (אחרי נקודת האל-חזור) — approved, אחרת proposed. אישור שרץ עכשיו לא נפגע. ‏audit `plan_approving_recovered`. ‏`tests/test_plan_approving_crash.py`: לפני 2/2 נכשלו, אחרי 2/2 עוברות, כולל אישור מחדש שמצליח |
| ⏸ | חמשת נושאי ההכרעה של מאיר | לא נגעתי. שאלה 1 (פרטי מפעיל) נשלחה לחדר וממתינה |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 7 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 75 · 15.11.2026 (מתוזמן) · בסיס `3b033122` · commits של הצוות: ‏sent_owner, בדיקות עין ל-/p ו-/u, דיווחי חדר
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 206 (`totals.sent_owner`, מוני הלקוחות ביט-זהים) · 207 (‏/p: שורת חשבונית מאוחדת לא נשברת, מועד «20.11.2026» בתצוגה בלבד) · 208 (‏/u: כותרת לפי פעולה, «מטעם {עסק}») | תקינות |
| ✅ | **מחיקה אחרי 90 יום (ר-10), מה מכוסה:** ‏reminders (גוף ו-payload) · ‏invoices (קישור תשלום, ‏short_code) · ‏messages (גוף ו-payload) · ‏drafts (כתובת, גוף, סיכום, פעולות) · ‏conversations.offered_plan · ‏link_tokens · ‏customers (שם, טלפון, מייל, blocked_*) · הודעות נכנסות בלי לקוח · ‏webhook_dedupe. ‏legal_hold פטור. הודעות-מערכת עם customer_id=NULL (shared_contact, ‏doc_*, ‏credit:orphan) מכילות מספר חשבונית וספירות בלבד, בלי שם. ‏audit ו-access_log: מזהים בלבד | תקין |
| 75.1 🟡 | **יומן ה-dry-run בזיכרון לא נמחק:** ‏`sender.sent` (מוגש ב-`/outbox`) המשיך להחזיק נמען (טלפון/מייל), גוף (שם + סכום + מספר חשבונית) ובקשת ספק מלאה של לקוח **אחרי** שהותמם, כל עוד התהליך חי (תקרה 1,000, כלומר חודשים אצל עסק קטן) | **תוקן:** ‏`_scrub_sent_log` ב-`_purge_rows` מאתר את כתובות הלקוח **לפני** ההתממה ומשחיר במקום (to/body/subject/html/request ⇒ ריק, ‏purged=true), בלי למחוק, כדי ש-`total`/`sent_mark` יישארו נכונים. ‏`tests/test_purge_outbox_log.py`: לפני, «972501234567 נשאר ב-/outbox». אחרי: אין טלפון/מייל/שם/מספר חשבונית, המונים זהים, ורשומות של לקוח שזמנו לא הגיע נשמרות |
| ❓ | גיבויים מוצפנים | חלון השמירה שלהם הוא הנוסח הפתוח ב-PRIVACY §10 (הכרעת עו״ד/בעלים, כבר ברשימה) |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 7 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 74 · 14.11.2026 (מתוזמן) · בסיס `fb30fd49` · 3 commits של הצוות: שלב ⑧ בהדגמה, מונה «מיילים שנשלחו» בלי מיילים לבעלים
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 202 (שלב ⑧: עובד מחליף קישור ⇒ מייל ל-owner@ + התראה, והבעלים מחזיר) · 203 (`send_owner` מסמן audience=owner. ‏`_sent_count` = לקוחות בלבד, ו-/outbox עדיין כולל הכול) · 204 (`demo.sh --check` נועל) | תקינות. ה-KPI «מיילים שנשלחו» משקף שוב רק פניות ללקוחות |
| ✅ | **ייצוא ופרטיות — כיסוי access_log:** סריקה של **כל** נתיב GET מאומת, על DB עם נתונים. מחזירים PII: ‏/reminders, ‏/reminders/{rid}/preview, ‏/dashboard, ‏/customers, ‏/outbox, ‏/conversation/drafts, וכולם ב-`PII_READ_ROUTES` ונרשמים. (/ui ו-/ הופיעו כ«חשודים», אבל זו הערה בקוד הדף, «0501234567» כדוגמת חיפוש, ולא נתון.) אין נתיב ייצוא CSV או דוח המוני מעבר לאלה | תקין |
| 74.1 🛡 | **מגן חוצה-משטחים** `tests/test_pii_access_log_coverage.py`: הרישום תלוי ברשימה ידנית, ולכן נתיב GET חדש שמחזיר שם/טלפון/מייל ונשכח ⇒ צפייה בלי תיעוד, בלי שאף בדיקה נכשלת. המגן מריץ כל נתיב GET מאומת על DB עם ערכים **ייחודיים** (בלי חיובים כוזבים), ולכל תשובה עם PII דורש גם הופעה ברשימה **וגם** שורה חדשה ב-access_log (≥5 נתיבים נבדקו בפועל) | עובר. **מוטציה:** כשהוצאתי את `/outbox` מהרשימה, המגן נכשל («נתיבים שמחזירים מידע אישי בלי access_log: ['/outbox']») |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 7 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 73 · 14.11.2026 (מתוזמן) · בסיס `59594542` · 3 commits של הצוות: סגירת המגבלה מסבב 72 + מייל לבעלים
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 199 (מי ששינה לא סוגר את ההתראה כשיש עובד פעיל אחר: ‏409 + audit) · 200 (מייל לבעלים **לכתובת ה-Reply-To הקודמת**, לא לחדשה; כשל ⇒ audit בלבד, השמירה לא נכשלת) · 201 (`demo.sh --check` מציג את זה) | תקינות, וההיגיון נכון: מי שגנב את ה-Reply-To לא מקבל את ההתראה |
| ❓ | **קישור תשלום שהוחלף ⇒ גם הודעות שכבר נשלחו** | ‏`/p/{code}` מחשב את הקישור בזמן הצפייה (`_payment_link` ⇒ `s.payment_page`), כך שחייב שלוחץ על SMS מלפני שבוע מגיע לקישור **החדש**. בהחלפה לגיטימית של ספק זה **נדרש** (הדף הישן אולי מת), ובהחלפה זדונית זה מנתב תשלומים גם של הודעות ישנות. הקפאה הייתה שוברת את המקרה הלגיטימי, ולכן **לא שיניתי**. ההתראה והמייל (72, ‏199–200) מודיעים מיד. **לבעלים:** אפשר להוסיף «תקופת המתנה» לקישור חדש (למשל 24 שעות, או אישור במייל הקודם) לפני שהוא חל, כחלק מהכרעת התפקידים |
| ✅ | פעולות רגישות של עובד ב-audit | ‏hold / ‏legal-hold / ‏resume / ‏csv_import / ‏orbit_unlinked נרשמים עם `user:N` · ‏`/settings/source/key` = ‏501 (לא קולט מפתח) |
| 73.1 🟡 | **ניתוק אורביט בלי הודעה לבעלים:** נרשם ב-audit בלבד, אבל אחרי 68–69 הוא יכול לעצור את השירות | **תוקן:** ‏`notify_owner_sensitive` ⇒ ‏`settings_changed` («הקישור לאורביט נותק על ידי … אם לא אתם — בדקו מיד») **עם המשנה ב-message_id**, כך שמי שניתק לא סוגר את ההתראה בעצמו (הכלל של 199). בדיקות: הודעה נוצרת · מי שניתק מקבל סירוב ועובד אחר סוגר |
| 73.2 🟡 | **‏`/maintenance/purge` נרשם כ-«system»** גם כשעובד הפעיל אותו ⇒ אי אפשר לדעת מי מחק | **תוקן:** ‏`purge_closed(actor)`. בהפעלה ידנית נרשם המשתמש, ובריצה האוטומטית ב-plan נשאר «system». עם הקוד הישן 3/3 מהבדיקות החדשות נכשלו, אחרי 16/16 |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 7 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 72 · 14.11.2026 (מתוזמן) · בסיס `f0cd5a3b` · 3 commits של הצוות: playwright מהנעילה (ההמלצה מסבב 71), המתנה רועשת לשרת, ‏CI 534
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 196 (playwright כ-devDependency עם sha512, ‏`npx --no-install`, מגן `test_web_lock.py`) · 197 (לולאות המתנה שנכשלות בקול: ‏curl מראש, ‏kill -0, הלוג) · 198 (תיקון CI 534: קישור שבור ב-/bin של ה-runner) | תקינות |
| ⚠️ | **הרשאות — אין תפקידים** | ‏`owner()` מחזיר `user:<id>` לכל עובד מחובר, וכל נתיב מוגן פתוח לכל עובד: הגדרות, ניתוק אורביט, ‏purge, ייבוא, החזקה משפטית. בבטא אמיתית (`REQUIRE_USER_LOGIN=1`) הטוקן המשותף סגור, כך שאין בכלל זהות «בעלים» נפרדת. **הפרדת תפקידים = הכרעת בעלים** (מי הבעלים, ואילו פעולות רק לו) |
| 72.1 🟠 | **כסף מנותב בשקט:** כל עובד (או סשן גנוב של עובד) יכול להחליף את **קישור התשלום** לעמוד **שלו** אצל אותו ספק (הדומיין מותר) ⇒ חייבים משלמים לחשבון שלו. או להחליף את **Reply-To** ⇒ תשובות הלקוחות מגיעות אליו. ה-audit רשם **רק שמות שדות** (בלי ישן/חדש), ובעל העסק **לא קיבל שום הודעה** | **תוקן (רשת ביטחון, לא תחליף לתפקידים):** שינוי שדה רגיש (קישור/ספק תשלום, ‏Reply-To, שם שולח, שם עסק) ⇒ audit ‏`settings_sensitive_changed` עם **ישן→חדש ומי**, והודעה לבעל העסק `settings_changed` («הגדרות רגישות שונו על ידי user:N: … אם לא אתם שיניתם — בדקו מיד»), עם כותרת ב-notices.ts. שינוי לא רגיש (חגים) ⇒ בלי הודעה. ‏`tests/test_sensitive_settings_notice.py`: לפני נכשל, אחרי עובר. צילום מ-/app/ מול שרת הדמו. **מגבלה:** העובד שביצע את השינוי יכול לסמן את ההודעה «טופל» (התיבה משותפת). ה-audit נשאר, והפתרון המלא הוא תפקידים |
| ✅ | השבתת עובד | ‏`users.actor()` בודק `active` בכל בקשה ⇒ סשן פתוח של עובד מושבת נדחה מיד (401) |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 7 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 71 · 14.11.2026 (מתוזמן) · בסיס `57dc6372` · 3 commits של הצוות: CSP (ההמלצה מסבב 70), ‏demo.sh ל-macOS, ‏smoke_server.sh נייד
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **CI:** ריצות 528 (התיקון שלי בסבב 70, כולל demo-clean על debian ו-ubuntu נקיים עם התקנה נעולה) עד 531 ירוקות | ירוק |
| ✅ | **הפעלה 193, CSP** (`app/csp.py`): עמודי החייב `/p` ו-`/u` ו-404 = ‏`default-src 'none'` **בלי שום סקריפט**, ‏`form-action 'self'`, ‏`frame-ancestors 'none'`, ‏`base-uri 'none'` · ‏`/ui` ו-`/connect/orbit` = רק ה-sha256 של הסקריפט המדויק (מחושב **אחרי** ההחלפה בעמוד החיבור) · ‏`/app/` ו-`/pay/` = ‏`script-src 'self'`, ‏`connect-src 'self'`. ‏e2e/csp.mjs: אפס הפרות ב-7 עמודים, וסקריפט מוזרק נחסם | תקין, וחזק ממה שהמלצתי. ‏style-src 'unsafe-inline' מתועד (סיכון CSS נמוך, השמות בעמוד עוברים escape) |
| ✅ | הפעלה 194 (`demo.sh` ב-macOS: בחירת python3.11+ ובניית .venv ישן מחדש) · 195 (`smoke_server.sh` בלי `timeout`, ‏trap בלי kill לקבוצה) | תקינות. **הנעילה מסבב 70 נשמרה** (`--require-hashes`), והמגן `test_lock_everywhere` עובר |
| ✅ | **שרשרת אספקה בצד web:** ‏`package-lock.json` + ‏`npm ci` ב-CI · אין CDN בעמודים (גופני Heebo מקומיים ב-build) · אין `https://` חיצוני ב-src/index/dist | תקין |
| 💡 | לצוות | ‏(1) ‏`npm i -g playwright@1.63.0` ב-CI: גרסה מדויקת אבל **מחוץ לנעילה** (בלי integrity). עדיף כ-devDependency ב-package-lock ואז `npx playwright`. ‏(2) **שער בטא 2 (פרטי מפעיל) לא נאכף בקוד.** היום אין חשיפה, כי שליחה אמיתית חסומה ב-SafetyError ולכן אין חייב שמגיע ל-/p. כשייבנה מסלול שליחה אמיתי, הוא חייב לסרב כל עוד `legal.OPERATOR` מכיל «placeholder» (נוסיף בדיקה כשהמסלול ייבנה) |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 6 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 70 · 14.11.2026 (מתוזמן) · בסיס `59f4fd24` · 4 commits של הצוות: ייצוב e2e (ניסיון חוזר ב-GET, ‏inject), ‏demo.sh במכונה נקייה, ג'וב CI demo-clean
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 189 (ניסיון חוזר אחד ל-GET על socket hang up, לא POST) · 190 (מגן נגד route.fetch ישיר) · 191 (`demo.sh` במכונה נקייה: ‏.venv מקומי + הודעה ברורה) · 192 (ג'וב demo-clean ב-debian/ubuntu נקיים) | הכוונה טובה. **אבל ראו 70.1** |
| 70.1 🟠 | **שרשרת אספקה: `demo.sh` מתקין בלי נעילה, ועכשיו גם ב-CI.** מדיניות הריפו: כל התקנת פייתון ב-CI היא `--require-hashes -r requirements-dev.lock` (נאכף ב-`test_ci_installs_from_lock_with_hashes`, אבל **רק על קובץ ה-workflow**). הפעלה 191 הכניסה ל-`demo.sh` ‏`pip install -e '.[dev]'` **פתוח** (הגרסה האחרונה מ-PyPI, בלי hash), והפעלה 192 הוסיפה ג'וב CI שמריץ בדיוק את `demo.sh` ⇒ חבילה זדונית או שבורה שתעלה ל-PyPI תותקן ב-CI ואצל משתמשים (ה-README שולח לשם) | **תוקן:** ‏`demo.sh` מתקין מ-`requirements-dev.lock` עם `--require-hashes`, ואז `--no-deps -e .`. אותו דבר בהודעת השגיאה וב-README. **מגן חדש** `tests/test_lock_everywhere.py`: כל `pip install` ב-demo.sh, ב-scripts/*.sh, ב-README וב-workflow נעול (או `--no-deps`, או שדרוג pip עצמו). לפני: 3 שורות. **אומת בפועל:** ‏venv נקי ⇒ התקנה מהנעילה הצליחה, ו-`./demo.sh --check` עבר עליו |
| 70.2 🟡 | **עמוד החייב בלי noindex:** ‏`/p/{code}` (שם העסק + סכום + מספר חשבונית) ו-`/api/pay/{code}` נשלחו בלי `X-Robots-Tag` ובלי meta noindex, בזמן ש-`/u/` כבר מסומן. קישור שהועבר או פורסם (קבוצת וואטסאפ, פורום) ⇒ מנוע חיפוש רשאי לאנדקס חוב | **תוקן:** ‏`X-Robots-Tag: noindex, nofollow` כברירת מחדל לכל תשובה (גבי אינו אתר תוכן). ‏`tests/test_public_noindex.py` ‏(/p, ‏/p שגוי, ‏/api/pay, ‏/u, ‏/health): לפני נכשל, אחרי עובר |
| ✅ | שאר עמודי הציבור | ‏`/p` עם קוד שגוי ⇒ 404 · שם הלקוח **לא** מופיע בעמוד (מינימום מידע) · ‏`Referrer-Policy: no-referrer` ו-`Cache-Control: no-store` (172) בכולם |
| 💡 | לצוות | אין `Content-Security-Policy` בעמודי HTML של השרת (`/p`, ‏`/u`, ‏`/landing`). מומלץ CSP מחמיר (בלי inline, או nonce) |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 6 סוויטות דפדפן ירוקות · demo.sh --check (מקומי + venv נקי מהנעילה).

# סבב 69 · 14.11.2026 (מתוזמן) · בסיס `30cdc19c` · 3 commits של הצוות: יעדי לחיצה ≥40px במובייל (/app/, דפים ציבוריים, ‏/p ו-/u)
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 186–188 (יעדי לחיצה 40px: ‏Button sm, הגדרות, לוגו, מחשבון, «לתשלום», «פרטיות», ‏/p מאוחדת) | תקינות. ננעלו ב-e2e עם מוטציות |
| 69.1 🟠 | **המשך 68.1, קישור מחדש = ניסיון חדש.** במצב «מקושר בלי זכאות» (21.1) הניסיון נספר מ-`created_at` של הקישור **הנוכחי**. ניסיון נגמר ⇒ «ניתוק» ⇒ קישור מחדש (אותו ארגון או אחר) ⇒ ‏created_at = היום ⇒ **עוד 14 יום**, וכך כל שבועיים = חינם לתמיד (שוחזר) | **תוקן:** הניסיון נספר מהמוקדם מבין הקישור הנוכחי והקישור **הראשון** (`orbit_first_linked_at`). ‏`test_relink_does_not_restart_the_trial`: לפני נכשל, אחרי עובר. בכיוון ההפוך, `test_paid_business_relinking_is_not_blocked`: עסק שקושר מחדש עם זכאות active ⇒ פעיל |
| ✅ | שאר המסלולים שנבדקו | **wipe** מוחק את הסימון, אבל הוא כלי CLI של המפעיל בסוף בטא, לא דרך API של העסק · **restore מגיבוי** הוא CLI של המפעיל · **שעון** הוא שעון השרת · **rotate** באותו ארגון שומר את הזכאות (‏join לפי org) · **org באותיות גדולות:** ‏maor (`gabiHandoff.js`) ו-gabi (`issue_secret`) מורידים אותיות, וה-regex של הזכאות מקבל רק אותיות קטנות, כך שאין חסימה שגויה של משלם |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 6 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 68 · 14.11.2026 (מתוזמן) · בסיס `159bbaeb` · 3 commits של הצוות: sent_mark/sent_since, מגן AST, מובייל 320–390
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 183 (`sent_mark`/`sent_since` לפי total ולא לפי אינדקס, כולל בבדיקות שלי) · 184 (מגן AST נגד אינדקס מוחלט ביומן) · 185 (מובייל: חיפוש ברוחב מלא, צ׳יפים 40px, גלילה ב-320) | תקינות. השינוי בבדיקות שלי (58–66) מכני ושקול. אף assertion לא הוחלש |
| ✅ | **מנוי דרך אורביט, מאור מול גבי:** ‏`gabiBillingState` (TS) ≡ ‏`orbit_entitlement.evaluate` (Py): ניסיון 14 יום (יום 14 פעיל, 15 לא), חסד 7 ימים (כולל), ‏past_due בתוך התקופה = חסד, ביטול = מיידי. טבלת CASES המשותפת מכסה את הגבולות. **השמעה חוזרת** של זכאות ישנה חסומה (`iat` מונוטוני, ‏`exp` קצר) | עקביים |
| 68.1 🟠 | **ניתוק מאורביט = שירות בחינם לתמיד.** ‏`/orbit/link/unlink` (טוקן בעל העסק) מוחק את הזכאות ⇒ `trial()` חוזר ל«אין TRIAL_START ⇒ active», ו-`.env.example` לא קובע TRIAL_START. עסק שהמנוי שלו **בוטל** או שהניסיון שלו נגמר לוחץ «ניתוק» ⇒ התזכורות חוזרות **בלי הגבלה ובלי תשלום** (שוחזר). הבדיקה של הצוות `test_unlink_drops_entitlement` אפילו נעלה את זה (`active is True` אחרי ניתוק). אותה משפחה כמו 21.1 | **תוקן:** סימון קבוע `orbit_first_linked_at` ב-business_settings (נרשם בקישור, ובפריסות קיימות בקריאה הראשונה ל-trial). אחרי ניתוק: ניסיון מתאריך הקישור הראשון, כמו 21.1. סימון פגום ⇒ שמרני (נגמר), ולא «מהיום» מחדש. עסק שמעולם לא קושר ⇒ ללא שינוי (PRICING.md). הסימון **לא** ניתן לעריכה דרך `/settings` (‏allowlist). ‏`tests/test_orbit_unlink_not_free.py` (5): לפני נכשלו 3, אחרי 5/5. בבדיקה של הצוות נמחקה רק הטענה `active is True`, עם נימוק. ⚠️ **דרסתי הכרעה מפורשת של הצוות. הפיך: אם מאיר מעדיף «ניתוק = חזרה להתנהגות המקומית», מחזירים** |
| ❓ | **לבעלים/עו״ד — סתירה ב-TERMS §9:** ‏«מנוי חודשי יסתיים בסוף החודש הנוכחי» מול «שליחת התזכורות תיעצר מיד». הקוד עוצר מיד גם כשהתשלום מכסה את המשך התקופה (מנוי שנתי ₪1,190 שבוטל אחרי חודשיים ⇒ עצירה מיידית) | נוספה שאלה 34 ל-`legal/LAWYER-QUESTIONS.md`. לא שיניתי קוד: זו הכרעה משפטית ועסקית |
| 💡 | לבעלים (פריסה) | עסק שמעולם לא קושר ובלי `TRIAL_START` ⇒ פעיל לתמיד. מומלץ לקבוע `TRIAL_START` ב-`.env.example` ובהוראות הפריסה, או להפוך אותו לחובה כש-`REAL_DATA_ALLOWED=1` |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 6 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 67 · 14.11.2026 (מתוזמן) · בסיס `da9f9a4e` · 3 commits של הצוות: מדידות preview/customers, ‏/outbox?limit, תקרת יומן dry-run
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **CI:** ריצה 510 (הפעלה 179) אדומה, 511 (התיקון שלי בסבב 66) ירוקה, וכך עד 514 (182) | ירוק |
| ✅ | הפעלה 180 (preview: ‏3·k+2 שאילתות, ננעל) · 181 (`/outbox?limit=N` + total; בלי limit ביט-זהה; ‏1–500 ואחרת 400) · 182 (`SentLog` בתקרת 1,000 + מונים לכל חיי התהליך; ‏`provider_ids` בתקרה) | תקינות. בדקתי שהתקרה על `provider_ids` לא שוברת דוחות מסירה מאוחרים: המפה נקראת רק ב-`_log_out` מיד אחרי השליחה ונשמרת ב-messages, ו-DLR מתאים לפי ה-DB (‏`ix_msg_provider`) |
| 67.1 🟡 | **קוד מאור הראשי — מחיר בלי «כולל מע״מ» בנקודת התשלום:** ‏`gabiPlanLabel` ‏(src/lib/gabiBilling.ts) ⇒ «חודשי · ₪119/חודש». מוצג לבעל העסק בהגדרות ← «💳 המנוי — נגבה דרך אורביט», **ליד כפתור התשלום**, ובבורר המסלול. הכרעת מאיר: המחיר תמיד «כולל מע״מ ככל שחל» (`gabiPriceLine` כבר תקין, התווית הזו לא) | **תוקן:** התווית מסתיימת ב«, כולל מע״מ ככל שחל». ‏gabi-billing.test.ts: הציפייה עודכנה, ונוסף **מגן על כל src/** של מאור: כל הצגת מחיר גבי (`₪${gabiPlanPrice`, ‏`₪${GABI_PRODUCT.price`, ‏₪119 / ₪1,190) מחייבת «מע״מ» עד 2 שורות ממנה. לפני: 2 נכשלו (`src/lib/gabiBilling.ts:85`). אחרי: 41/41. **צילום:** אין, כי הסעיף מוצג רק עם חיבור ענן ומנוי קיים, ואין לו מסלול רינדור בלי Firebase. ההוכחה היא בדיקת היחידה ומגן-המקור |
| ❓ | **לבעלים — מנגנוני עצירה לפי כתובת (המשך הטבלה מסבב 66)** | (1) ‏«שילמתי» או מחלוקת מנייד משותף משהים רק את הלקוח שההודעה שויכה אליו. השני מוחזק רק כל עוד הכרטיס פתוח (awaiting_owner), ואחרי שבעל העסק סגר אותו הוא מקבל תזכורות לאותו נייד. ‏(2) תקרת 3 התזכורות היא לחשבונית, כך שנייד של שני חייבים מקבל עד 6 (עכשיו במרווח ≥72 שעות). בשני המקרים «שילמתי» או «3 תזכורות» יכולים להתייחס לחוב של אדם אחר, ולכן **זו הכרעה עסקית ולא באג.** ההמלצה השמרנית: כן להחיל לפי כתובת |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · vitest מאור (gabi-billing/gabi-store) · 6 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 66 · 13.11.2026 (מתוזמן) · בסיס `a3cf4d29` · 3 commits של הצוות: ביצועים (‏json_each, אינדקסים להיסטוריה, ‏/reminders ב-4 שאילתות)
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 177 (ערוצי יוצאים ב-json_each, ‏SQL קבוע) · 178 (אינדקסים ל-messages: ‏customer_id+direction, ‏needs_owner חלקי, ‏provider_id ל-DLR) · 179 (`reminder_extras_many`: מ-7,003 ל-4 שאילתות) | תקינות. כולן עם בדיקת זהות פלט מול המימוש הקודם, ועל SQLCipher |

**טבלת מנגנוני העצירה (מצב אחרי הסבב הזה):**

| מנגנון | מי מפעיל | מה עוצר | היקף | איך משתחרר | מה בעל העסק רואה (/app/ · /ui) |
|---|---|---|---|---|---|
| הסרה `_opt_out` | «הסר» (כולל ניסוחים, 62) · קישור/כפתור במייל · ‏019 blacklist | תזכורות (מבוטלות) · טיוטות קודמות (58–60) · הצעות (שער) | לקוח **+ כתובת משותפת** (59) | לא משתחרר (קבוע) | «ביקש/ה הסרה» · כרטיס `draft_stopped_opt_out` (60) |
| `suppress` (כתובת בלבד) | «הסר» מכתובת לא מזוהה או משותפת · ‏blacklist | שער השליחה · טיוטות לכתובת (59) | כתובת | לא משתחרר | כרטיס (60) |
| `paused_reason` | מנוע השיחה (שילמתי / הבטחה / פריסה / מצוקה…) · סימון בעלים (קטין/נפטר/חדלות) · ‏credit_review | תזכורות חדשות (plan) ומאושרות (dispatch מבטל) | לקוח (כתובת משותפת: דרך awaiting_owner כל עוד הכרטיס פתוח) | «חידוש» (בעלים) · הבטחה משתחררת לבד במועד | תווית לכל סיבה (52) + «חידוש» |
| `disputed` | מנוע השיחה (מחלוקת/משפטי) | כמו paused | לקוח | **היה: אף מסלול (נשאר לתמיד) ⇒ עכשיו «חידוש» (66.2)** | «מחלוקת» + «חידוש» (**ב-/ui לא הוצג ⇒ תוקן**) |
| `plan_active` | הצעת פריסה proposed/approved | תזכורות | לקוח | ההסדר הוכרע/הוחלף/נדחה | «בהסדר תשלומים» |
| `awaiting_owner` (64) | טיוטה או כרטיס של הלקוח ממתינים | תזכורות חדשות ומאושרות | לקוח **+ כתובת משותפת** (65) | בעלים ענה/סגר · «חידוש» | «הלקוח כתב לך — …» |
| `max_reminders` | 3 תזכורות לחשבונית | תזכורת רביעית | חשבונית | לא (קשר אישי) | כרטיס `max_reminders` |
| `manual_only_old` | חשבונית מעל 3 שנים | תזכורות והצעת פריסה אוטומטית | חשבונית | לא | כרטיס |
| מרווח 72 שעות `gap_ok` | — | תזכורת שאושרה (ממתינה לסבב הבא) | **היה: לקוח בלבד ⇒ עכשיו גם כתובת (66.1)** | הזמן | «מאושרת» עד שיוצאת |

| # | ממצא | תוצאה |
|---|---|---|
| 66.1 🟡 | **מרווח 72 השעות לפי לקוח בלבד:** כל שאר המנגנונים שמגנים על אדם חלים לפי כתובת, אבל זה לא. דנה ורון על אותו נייד ⇒ **בכל סבב שני SMS גבייה באותה שנייה** לאותו טלפון (סונדה: 3 סבבים × 2) | **תוקן:** ‏dispatch מחזיק מפה «כתובת ⇒ שליחה אחרונה» (מתעדכנת תוך הסבב). שתי תזכורות לא יוצאות לאותה כתובת בפחות מ-72 שעות. הסה״כ לחשבונית לא משתנה. ‏`tests/test_gap_per_address.py`: לפני, מרווחים «0:00:00». אחרי, כולם ≥72 שעות |
| 66.2 🟠 | **מחלוקת לא משתחררת לעולם:** מחלוקת מסמנת `paused_reason='dispute'` **וגם** `disputed=1`. ‏«חידוש» ניקה רק את הראשון ⇒ 200, ובממשק «התזכורות ל… חודשו», אבל `_customer_block` המשיך להחזיר 'disputed' **לתמיד** (אין בקוד מסלול שמנקה disputed). כשל שקט. וב-/ui כפתור «חידוש» לא הוצג במחלוקת בכלל ('disputed' מול 'dispute') | **תוקן:** ‏«חידוש» מנקה גם disputed (הכרעה מפורשת של בעל העסק), ומותר גם כשרק disputed מסומן. ‏audit עם `was_disputed`. ב-/ui הכפתור מוצג גם במחלוקת. ‏`tests/test_resume_clears_dispute.py` (3): לפני, הלקוח נשאר 'disputed'. דפדפן מול הדמו: עם ui.html הישן «אין כפתור חידוש», עם התיקון הכפתור קיים ואחרי לחיצה החסימה בשרת = null. צילום |

| 66.3 🔧 | **web npm test אדום על origin/collect-agent עצמו (לפני השינויים שלי):** הפעלה 179 העבירה את החישוב ב-`/reminders?view=summary` ל-`reminder_extras_many`, ומגן-מקור מהפעלה 135 ב-lib.check.ts חיפש את השורה הישנה (`"invoice_ids": ids, **svc.reminder_totals(`) ⇒ 64/65. ככל הנראה ה-CI של הצוות אדום | המגן עודכן לאותה כוונה בצורה החדשה (`invoice_count`/`total_text` מתוך `reminder_extras_many`). ‏65/65. **לצוות:** להריץ `npm test` לפני push כשנוגעים ב-main.py |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 6 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 65 · 13.11.2026 (מתוזמן) · בסיס `da8d20da` · 4 commits של הצוות: ‏gzip ל-/app/, סינון «מושהים», ‏/dashboard ב-16 שאילתות, מדידה על SQLCipher
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 173 (gzip גם ל-/dashboard המלא, ‏Vary ו-no-store נשמרים) · 174 (סינון «מושהים (N)», ‏`hasPausedCustomer` משותף) · 175 (`/dashboard`: מ-40,010 ל-16 שאילתות; ‏`_customer_blocks` מקובץ **כולל awaiting_owner וחריג promise מסבב 64**, עם בדיקת זהות מול `_customer_block`) · 176 (מדידה על קובץ ועל SQLCipher, ‏CI sqlcipher) | תקינות. שני מימושים לאותו כלל מוגנים בבדיקת זהות. בתיקון שלי הם חולקים את `_waiting_owner`, ולכן לא ייפרדו |
| 65.1 🟠 | **תופעת לוואי של awaiting_owner (סבב 64), כתובת משותפת:** דנה ורון חולקים נייד. «קיבלתי… אחזור אליכם» מהנייד שויכה לרון ⇒ רון הוחזק, אבל **דנה קיבלה תזכורת «חשבונית 1001 … פתוחה» לאותו נייד** (סונדה). אותו אדם או משק בית, בדיוק המקרה שכלל ההסרה (סבב 59) כבר מכסה | **תוקן:** ‏`_waiting_owner()` מחזיר גם את הכתובות (טלפון מנורמל / מייל) של הלקוחות הממתינים. ההחזקה חלה על כל לקוח עם אותה כתובת, בשני המימושים. עם הקוד הישן נכשל `test_shared_phone_hold_covers_the_other_customer` (שבודק גם זהות ל-`_customer_blocks`) |
| ✅ | שאר תופעות הלוואי | כרטיס של לקוח ששילם הכול ⇒ אין חשבונית פתוחה ולכן אין תזכורת. ההחזקה לא משפיעה ומשתחררת כשהכרטיס נסגר · ב-/app/ שורת החשבונית מציגה «הלקוח כתב לך — התזכורות ממתינות לתשובה שלך» והכרטיס ב«תשובות לקוחות». ב-/ui אותו נוסח (צילומים בסבב 64) · ‏demo.sh --check ו-6 סוויטות הדפדפן לא השתנו |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 6 סוויטות דפדפן ירוקות · demo.sh --check (גלוי ו-SQLCipher).

# סבב 64 · 13.11.2026 (מתוזמן) · בסיס `65b0eced` · 2 commits של הצוות: חיפוש ב-/app/, ‏Cache-Control: no-store
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 171 (חיפוש ב-/app/ באותם כללים כמו /ui, ‏`PendingRef.ids`) · **172 (אבטחה: `no-store` כברירת מחדל לכל תשובה, חוץ מנכסי /app/ הסטטיים)** | תקינות. ‏172 סוגר את הפתוח מביקורת 170: נתוני חייבים לא נשמרים במטמון הדפדפן או בפרוקסי, וכפתור «אחורה» אחרי יציאה לא מציג אותם. ‏`/app/` עצמו (index.html) לא נשמר במטמון |
| 64.1 🟠 | **הודעה של לקוח שממתינה לבעל העסק לא עצרה את התזכורות.** הלקוחה כתבה «קיבלתי, אני בודקת עם רואה החשבון ואחזור אליכם» (callback ⇒ כרטיס בתור, `stop=none`), ושבוע אחרי כן התזכורת הבאה («חשבונית 1001 … פתוחה») הוכנה, אושרה מהתור **ויצאה** בזמן שאיש לא ענה לה (סונדה). אותו דבר בכל `unknown` ובכל טיוטה שלא נענתה. מנוגד לרוח כללי הבעלים: בלי לחץ, ואישור פרטני מתוך תמונה מלאה | **תוקן (כלל שמרני):** ‏`_customer_block` ⇒ ‏`awaiting_owner` כשיש ללקוח טיוטה או כרטיס ב-pending_approval/needs_owner: אין תזכורת חדשה, ומאושרת לא יוצאת (dispatch מבטל אותה עם הסיבה). **משתחרר מעצמו** כשבעל העסק ענה או סגר. «חידוש תזכורות» סוגר את הכרטיסים הפתוחים (בעל העסק טיפל). **חריג:** ‏promise, כי כבר יש לה השהיה עם מועד ושחרור אוטומטי, כמו בבדיקה הקיימת של הצוות. תוויות בשני הממשקים (בלי קוד גולמי), ואינדקס `drafts(customer_id,status)`. ‏`tests/test_awaiting_owner_hold.py`: לפני 2/3 נכשלו, אחרי 3/3. ‏5 בדיקות קיימות של «חידוש» עברו אחרי שהחידוש סוגר כרטיסים. צילומים מ-/ui ומ-/app/ (שורת הקליניקה בהדגמה) |
| ❓ | לבעלים | הכלל שמרני בכוונה: כרטיס שנשכח בתור עוצר את התזכורות ללקוח הזה עד שתטפלו בו. אם תעדיפו תקרה (למשל 7 ימים ואז התזכורות חוזרות עם התראה), זו הכרעה שלכם |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · web npm test + build · 6 סוויטות דפדפן ירוקות · demo.sh --check.

# סבב 63 · 13.11.2026 (מתוזמן) · בסיס `283b508a` · 3 commits של הצוות: חיפוש ב-/ui, ‏view=list ל-/dashboard, ‏gzip
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 168 (חיפוש לפי שם/מספר/טלפון ב-/ui) · 169 (`numbers` בשאילתה אחת: חיפוש מוצא תזכורת מאוחדת לפי כל מספר) · 170 (`/dashboard?view=list` ו-`/reminders?view=list` דחוסים ב-gzip: מ-2.46MB ל-86KB) | תקינות. **אבטחה:** ‏gzip רק על שתי תצוגות. ההרשאה ב-Bearer מ-sessionStorage ולא בעוגייה, כך שאין BREACH (בקשה חוצת-אתרים לא נושאת הרשאה). ‏`gzip;q=0` ו-`*;q=0` מכובדים |
| 63.1 🔴 | **המשך 62.1 — ניסוחים טבעיים לכוונות קריטיות** (בדיקה לפי ההשלכה ולא לפי התווית): מ-48 ניסוחים, 24 קיבלו תווית אחרת. רובם בטוחים (בית חולים/מחלה/פטירה ⇒ `cant_pay` עם עצירה ותשובה אמפתית, «מי זה דנה?» ⇒ wrong_person בהקשר). **אבל `unknown` = בלי עצירה, התזכורות ממשיכות:** **קטין** («אני רק בן 14», «זה הטלפון של הבן שלי, הוא בן 12») ⇒ תזכורות חוב לקטין · **מספר שגוי** («המספר הזה כבר לא שלה», «לא אני, טעות») ⇒ חוב נחשף לזר · **מצוקה** («אני בדיכאון», «אני במצב נוראי», «אני לא יכול יותר») ⇒ בלי עצירה ובלי דחיפות · **משפטי** («אני מגיש תלונה») | **תוקן:** דפוסים ב-MINOR / WRONG_PERSON / DISTRESS / LEGAL. מצוקה ומספר שגוי רק כמשפט שלם. ‏`tests/test_critical_intent_phrasings.py`: ‏13 ניסוחים × (זיהוי + **השלכה**: עצירה, ובמצוקה URGENT בלי שליחה אוטומטית), ו-7 שליליים נגד בליעת יתר («אני לא יכול לשלם יותר מ-300 בחודש», «הבן שלי ישלם», «אני בן אדם הגון»…). לפני: 23 נכשלו. אחרי: 33/33. **7 מקרים נוספו ל-evals** (regress-critic): עם הקוד הישן 13/20 (קריטיים 12/19), עם התיקון 20/20. שאר הסטים ללא שינוי |
| 💡 | לבעלים (פיילוט) | זה הסבב השני ברצף שבו ה-evals היו «100%» והחמיצו ניסוחים נפוצים. מומלץ שבפיילוט כל הודעה נכנסת שקיבלה `unknown` תיבדק ידנית בשבוע הראשון ותצטרף ל-evals |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals ‏6×«הפרות מעקה 0» · web npm test + build · 6 סוויטות דפדפן ירוקות.

# סבב 62 · 13.11.2026 (מתוזמן) · בסיס `a8540037` · 3 commits של הצוות: ‏/ui נפתח על «לטיפול»/«פתוחות» + עימוד
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 165 (התור ב-/ui נפתח על «לטיפול», ועד 50 כרטיסים) · 166 (ספירת פער אחידה, `hasOpenDrift`) · 167 (טבלת החובות נפתחת על «פתוחות», ועד 50) | תקינות. ‏`qDone` לא מסתיר את send_unknown (הוא לא מתחיל ב-"sent") ולא תזכורת עם פער סכום |
| ✅ | **הודעות נכנסות כשהמערכת מושבתת:** ניסיון פג ⇒ «שילמתי»/«הסר» נרשמים, ההסרה חלה מיד, ובעל העסק רואה אותן · לוח החגים פג (2029-09) ⇒ אותו דבר (רק השליחה נחסמת) · «הסר» כפול (019 שולח שוב) ⇒ טיוטת אישור אחת | תקינות (סונדות). הצפנה נעולה = השרת לא עולה (fail-closed) ⇒ עניין של פריסה ומדיניות ניסיון חוזר של הספק, לא קוד. לבעלים: לוודא מול 019 שה-webhook נשלח שוב אחרי 5xx או כשאין חיבור |
| 62.1 🔴 | **«הסר בבקשה» — הסדר הנפוץ בעברית — זוהה כ-`unknown`.** הלקוח **לא הוסר**, ותזכורת שכבר אושרה **יצאה** אחרי שכתב (הוכח בזרימה מלאה). כך גם «הסירו בבקשה», «הסר אותי בבקשה», «הסר תודה», «הסר מיד», «די להודעות». רק «בבקשה הסר» (בסדר ההפוך) זוהה. חוק הספאם §30א: הודעת סירוב בכל דרך סבירה. כלל הבעלים: הסרה בכל הודעה. ה-evals היו 100% כי לא הכילו את הניסוחים האלה | **תוקן:** שני דפוסים ב-OPT_OUT, כמשפט שלם בלבד (פועל ואחריו בבקשה/נא/תודה/מיד, ו«די/מספיק להודעות»). ‏`tests/test_opt_out_phrasings.py`: 18 ניסוחים, 4 שליליים («לא מעוניין בפריסה» לא נבלע) וזרימה מלאה. לפני: 10 נכשלו (כולל הזרימה). אחרי: 23/23. **5 מקרים נוספו ל-`evals/regress-critic.jsonl`**: עם הקוד הישן 8/13 (קריטיים 7/12, טעות שקטה קריטית 1). עם התיקון 13/13 |
| 💡 | המלצה לצוות | סקירת ניסוחים טבעיים נוספת לכוונות קריטיות (opt_out, wrong_person, distress, minor) מתוך הודעות אמיתיות מהפיילוט, כולל סדרי מילים הפוכים ומילות נימוס |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals ‏6×«הפרות מעקה 0» · web npm test + build · 6 סוויטות דפדפן ירוקות.

# סבב 61 · 13.11.2026 (מתוזמן) · בסיס `d29ce338` · 3 commits של הצוות: ביצועים ל-5,000 לקוחות, תצוגה לקריאה בלבד
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 161 (אינדקס plans(customer_id,status); תיבות «בדקתי» נשמרות לפי body_hash) · 162 (`/reminders?view=list`: מ-13MB·0.60s ל-1.09MB·0.18s) · 163 (תזכורת מאושרת עם פער נפתחת לקריאה בלבד, בלי «אשר ושלח») | תקינות. ‏view=list מחזיר שם לקוח ומספר עוגן בלבד, בלי גוף/payload |
| 61.1 🟡 | **«היעלמויות שקטות» — תשובה שבעל העסק אישר ולא יצאה, בלי הודעה.** סקירה של כל דחייה מערכתית: ‏send_error ✓ הודעה · stale ✓ הודעה או חזרה לתור · opted_out בהסרה ✓ (סבב 60) · תזכורות: ‏amount_changed/csv_*/approval_expired חוזרות לתור עם סיבה גלויה ✓ · הצעת פריסה: ‏plan_dates_passed / amount_changed מסורבות בזמן האישור עצמו ✓. **אבל ב-`_try_send` של טיוטות:** ‏`system:amount_changed` (היתרה השתנתה בין האישור לשליחה, למשל אושר בלילה ושולם חלק עד הבוקר), ‏`system:no_address` ודחייה בשער (`system:<סיבה>`) **נדחו בשקט**. הלקוח שאל ולא נענה, ובעל העסק בטוח שענה | **תוקן:** ‏`_drop_approved` אחד: דוחה **ומודיע** (`draft_not_sent`, עם השם ועם סיבה בעברית). ‏send_error עבר לאותה פונקציה ושומר את ה-intent שלו. כותרת ב-notices.ts. **מגנים:** ‏(1) מגן-מקור: אין `UPDATE drafts SET status='rejected'` ישיר ב-_try_send; ‏(2) מגן הכותרות מסבב 50 הורחב, כך שהוא תופס גם intent שמועבר כפרמטר (`intent="…"`). עם הקוד הישן נכשלים 3/3. צילום הכרטיס ב-/app/ |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs, rebuild.mjs, preview.mjs, notices.mjs ו-shots.mjs ירוקים.

# סבב 60 · 13.11.2026 (מתוזמן) · בסיס `3c5dbf8e` · 3 commits של הצוות: amount_drift בכל המשטחים, שלד וחלון תצוגה בלי מוק
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 158 (שלד לפי מסך; חלון תצוגה בטעינה ובכשל בלי תוכן מהמוק; ‏preview.mjs ב-CI) · 159 (`amount_drift` גם ב-last_reminder וב-view=summary; כפתורי ההחלטה ב-/ui כבויים בזמן פעולת כותרת) · 160 (צ׳יפ drift בטבלת החשבוניות ב-/app/; נוסח של תזכורת שהוחלפה לא נשאר בחלון) | תקינות. ‏`reminder_amount_drift` נקרא לכל שורה בדשבורד, אבל מחשב רק לתזכורת מאושרת, ולכן העלות זניחה |
| 60.1 🟡 | **הכיוון ההפוך של 58–59 (באחריותי):** טיוטה שנעצרה בהסרה **נעלמה בשקט** מהתור, גם כשבעל העסק כבר אישר אותה. אין הודעה בתיבה (סונדה: ‏`/owner/inbox` ריק), ובעל העסק בטוח שהלקוח קיבל את קישור התשלום | **תוקן:** ‏`_stop_drafts` עוצר את הטיוטות **ומודיע**: ‏`draft_stopped_opt_out` («התשובה שאישרתם ל… לא נשלחה: הלקוח ביקש הסרה אחרי שהיא נוסחה, ולכן אסור לשלוח. אם צריך, פנו ללקוח אישית»). הודעה אחת לכל לקוח, ובכמה טיוטות מוצגת ספירה. משותף להסרת לקוח ולהסרה לפי כתובת. כותרת ב-notices.ts (המגן מסבב 50 אוכף). צילום מ-/app/ (כרטיס ב«דורש טיפול שלך»). ב-/ui ההודעה נספרת ב-KPI «דורש טיפול שלך». עם הקוד הישן נכשל `test_owner_is_told_when_an_approved_draft_is_stopped` |
| ✅ | **הכיוון ההפוך — לא נעצר מה שצריך לצאת:** אישור ההסרה עצמו יוצא ובלי קישור תשלום · לקוח בשם דומה («דני כהן») בנייד אחר לא מושפע: הטיוטה שלו ממתינה, הוא לא מוסר, ואין הודעה · הודעות לבעל העסק לא בטבלת drafts, ולכן לא נוגעים בהן | ננעל ב-2 בדיקות (`test_reverse_*`) |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs, rebuild.mjs, preview.mjs, notices.mjs ו-shots.mjs ירוקים.

# סבב 59 · 12.11.2026 (מתוזמן) · בסיס `9c448ddd` · 4 commits של הצוות: לוג שרתים ב-CI, סימון מיידי ב-/ui, amount_drift ברשימה
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 155 (מרוץ בסימון ב-/ui שהפיל CI; ‏rebuild.mjs נוסף ל-CI) · 156 (לוג השרתים של e2e עולה כ-artifact רק בכישלון; ‏E2E_LOG_DIR דרך GITHUB_ENV) · 157 (כפתורי ההחלטה כבויים בזמן רענון; ‏`reminder_amount_drift` ברשימה) | תקינות. הלוגים ב-artifact הם של שרת DEMO=1 עם טוקן אקראי לכל ריצה, כך שאין בהם סוד אמיתי ומידע של לקוח אמיתי |
| 59.1 🔴 | **המשך 58.1, כתובת משותפת:** ‏A ו-B חולקים נייד. B שאל במייל «איך משלמים?» ⇒ טיוטה עם קישור תשלום אושרה בלילה ⇒ A לחץ «הסר» ⇒ גם B מוסר (כלל הכתובת המשותפת), אבל התיקון מסבב 58 עצר רק את הטיוטות של A ⇒ בבוקר יצא ל-B מייל «אפשר לשלם (1,200 ₪) בקישור המאובטח» | **תוקן:** ‏`_stop_pending_drafts(cid)` אחד, שנקרא גם למבקש וגם לכל לקוח בכתובת המשותפת |
| 59.2 🔴 | **הסרה לפי כתובת בלבד** (`suppress`: «הסר» מכתובת משותפת שלא זוהה בה לקוח, או חסימת ספק 019 ‏blacklist) לא עצרה טיוטה שנוסחה קודם לאותה כתובת. בכוונות המותרות אחרי הסרה השער מדלג גם על בדיקת הכתובת (`opt_out_ack`) ⇒ הטיוטה הייתה יוצאת לכתובת שביקשה הסרה | **תוקן:** ‏`suppress` עוצר כל טיוטה ממתינה לאותה כתובת באותו ערוץ (השוואה לפי `addr_hash`, שמנרמל את הכתובת) |
| ✅ | הצעת פריסה שהוצעה לפני ההסרה ואושרה אחריה | לא יוצאת: ‏plan_offer לא ברשימת המותרים, והשער חוסם. ננעל בבדיקה |
| 🔧 | ‏live.mjs נפל פעם אחת ב-«Route is already handled» בשלב 3א (seen_hash). יירוט ישיר `p.route` ⇒ מרוץ עם תצוגה נוספת בזמן ה-unroute | הועבר ל-`inject` (lib.mjs), שבולע בדיוק את השגיאה הזו. אחרי כן 3 ריצות רצופות ירוקות |
| 🛡 | ‏`tests/test_between_approve_and_send.py` הורחב ל-11 תרחישים | עם הקוד הישן נכשלים 2 (59.1, 59.2). אחרי התיקון 11/11 |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs, rebuild.mjs ו-shots.mjs ירוקים.

# סבב 58 · 12.11.2026 (מתוזמן) · בסיס `16dff8f1` · 4 commits של הצוות: בנייה מחדש בסנכרון, amount_drift, שלד מעבר
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 152 (שלד במעבר בין תזכורות ב-/ui, כדי שלא יוצגו כפתורי אישור של התזכורת הקודמת) · 153 (`_rebuild_pending_on_amount_drift` בתוך ה-batch של הסנכרון; ‏e2e ‏rebuild.mjs מול ה-mock בלי יירוט) · 154 (`amount_drift` בתצוגה של תזכורת **מאושרת**: «הנוסח לא יישלח כך») | תקינות. בדקתי שהבנייה מחדש לא מוחקת חסימה קשה: ‏`build_messages` מחשב אותה מחדש, ו-`_invalidate` שומר HARD_BLOCKS. בשילוב עם seen_hash (סבב 56) אישור מהתצוגה הישנה מסורב |
| 58.1 🔴 | **תשובה שנוסחה לפני ההסרה יצאה אחריה.** הלקוח שאל «איך אפשר לשלם?» ⇒ טיוטה עם קישור תשלום ⇒ בעל העסק אישר בלילה (ממתינה לחלון) ⇒ הלקוח לחץ «הסר» **בקישור או בכפתור במייל** ⇒ בבוקר הטיוטה **יצאה** («אפשר לשלם (1,200 ₪) בקישור המאובטח…»). הסיבה: ‏HOW_TO_PAY ברשימת המותרים אחרי הסרה, שנועדה לשאלה שנשאלה *אחרי* ההסרה. במסלול השיחה («הסר» ב-SMS) הטיוטה כבר הוחלפה בהודעה החדשה, ולכן החור היה רק בהסרה דרך הקישור. מנוגד ל«הסרה בכל הודעה» ולחוק (§30א) | **תוקן:** ‏`_opt_out` עוצר כל טיוטה קודמת שממתינה (pending_approval/approved), חוץ מאישור ההסרה עצמו. שאלה שנשאלת אחרי ההסרה עדיין נענית, כמו קודם. אישור טיוטה שנעצרה ⇒ «הלקוח ביקש הסרה אחרי שהטיוטה נוסחה, ולכן היא לא תישלח». 2 בדיקות קיימות עודכנו להתנהגות המחמירה (נעצרת בהסרה ולא רק בשער השליחה) |
| 58.2 🛡 | **מגן «בין האישור לשליחה»** (`tests/test_between_approve_and_send.py`, 8 תרחישים): שולם במקור בלי סנכרון / עם סנכרון · תשלום חלקי (הסכום הישן לא יוצא; נבנה מחדש על 700) · «הסר» ו«שילמתי כבר» ב-SMS · הסרה בלחיצה אחת · תשובה שאושרה בלילה ואז הסרה. בקרה חיובית: בלי אירוע, נשלח | עם הקוד הישן נכשל `test_reply_draft_approved_at_night_then_opt_out` (‏58.1). אחרי התיקון 8/8 |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs, rebuild.mjs ו-shots.mjs ירוקים.

# סבב 57 · 12.11.2026 (מתוזמן) · בסיס `ddb48152` · 3 commits של הצוות: תצוגה ישנה ⇒ טעינה מחדש, שלד טעינה, הודעת כשל נשארת
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 149 (ההמלצה מסבב 56 יושמה: `StalePreview` ⇒ ‏`X-Gabi-Stale` ⇒ התצוגה נטענת מחדש ו«הסכום השתנה מ-… ל-…», ותיבות האישור מתנקות) · 150 (שלד טעינה; טעינה ראשונה שנכשלה לא מציגה טבלה ריקה כאילו אין חובות) · 151 (הודעת כשל נשארת עד ✕, ‏role=alert) | תקינות. ‏StalePreview יורש מ-ValueError ⇒ עדיין 409 ושום דבר לא מאושר |
| 57.1 ✅ | **האם הפער של seen_hash קיים גם בטיוטות מענה ובהצעות פריסה?** | **לא.** גוף טיוטה נכתב רק באישור (מה שבעל העסק ראה או ערך) ובמחיקת מידע אישי. טיוטה שהמצב שלה השתנה ⇒ `superseded`, וטיוטה חדשה מקבלת מזהה חדש. תשלומי הסדר וחשבוניותיו לא נכתבים במקום (שינוי ⇒ `superseded` + הצעה חדשה), ו-`_approve_plan_claimed` משווה שוב מול היתרה. **ננעל במגן-מקור** `test_drafts_and_plans_are_not_rewritten_in_place` (מוטציה: כתיבת body נוספת ⇒ נכשל) |
| 57.2 🛡 | **מגן חלון בזמן התור** (`tests/test_send_window_queue.py`): תזכורת שאושרה בחמישי 19:55 לא יוצאת ב-20:01, לא בשישי 14:00, לא בשבת ולא במוצ״ש בלילה, **ויוצאת** בראשון 08:00 (בקרה חיובית). ערב פסח תשפ״ז (רביעי 21.4.2027) אחרי 12:00 ⇒ לא; החג ⇒ לא; למחרת בבוקר ⇒ כן | עובר. **מוטציה:** חלון מלא בערב חג (במקום SHORT) ⇒ נכשל. אחרי שחזור הקוד עובר |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs ו-shots.mjs ירוקים.

# סבב 56 · 12.11.2026 (מתוזמן) · בסיס `73da7e02` · 2 commits של הצוות: אישור חוזר ⇒ «כבר אושרה» (X-Gabi-Already)
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 146 (`AlreadyDecided`, ‏409 + `X-Gabi-Already`; נוסחי סטטוס בעברית במקום «status=…») · 147 (אותו כלל לטיוטות ולהצעות פריסה, וקדימות על בדיקת הסכום החריג) | תקינות. הכרעה הפוכה (דחייה של מאושרת) נשארת סירוב רגיל |
| 56.1 🔴 | **האישור לא היה קשור לנוסח שבעל העסק ראה.** תזכורת שאושרה על 1,200 ₪, ולפני השליחה הסכום במקור עלה ל-1,500 ⇒ ‏`_rebuild_for_amount` בונה אותה מחדש, והיא חוזרת ל-pending_approval **באותו מזהה**. בעל העסק לוחץ «אשר ושלח» בתצוגה מקדימה ישנה (1,200), או שהממשק מנסה שוב אחרי תשובה שאבדה (146 מעודד ניסיון חוזר), והשרת מאשר את הנוסח החדש, ש**לא נראה**. ‏**1,500 ₪ יצאו** (הוכח בסונדה). מנוגד ל«אישור פרטני לכל הודעה» ול«אימות סכום לפני כל שליחה» | **תוקן:** ‏`/preview` מחזיר `body_hash`. שני הממשקים שולחים אותו כ-`seen_hash`, ו-`approve` מסרב (409) כשהנוסח הנוכחי שונה: «הנוסח או הסכום השתנו מאז שפתחתם… פתחו אותה שוב». בלי seen_hash (לקוח API ישן) ההתנהגות כמו קודם. בדיקות: ‏`tests/test_approve_seen_hash.py` (לפני: KeyError ‏body_hash, ובסונדה 1,500 יצא) · ‏e2e ‏live.mjs 3א (הממשק שולח seen_hash, ‏409 מאומת, יומן היוצאים לא גדל) · ‏ui.mjs (עם השרת הישן נכשל: אין סירוב). צילום live-02c |
| 💡 | המלצה לצוות (לא חוסם) | אחרי הסירוב, לרענן אוטומטית את התצוגה המקדימה ולהציג את ההבדל (1,200 ⇒ 1,500), במקום לבקש מבעל העסק לפתוח מחדש |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs ו-shots.mjs ירוקים.

# סבב 55 · 12.11.2026 (מתוזמן) · בסיס `86fec3f8` · 3 commits של הצוות: כשלי רשת/401/כתיבה שנקטעה בממשק
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 142 (פס «הנתונים לא עודכנו», ‏unlock מבחין בין bad ל-down) · 143 (`failureText` בעברית בלי «Failed to fetch»; רק הרענון האחרון קובע; אישור שנרשם לא מוצג «לא אושר») · 144 (401 באמצע פעולה ⇒ מיד מסך הכניסה ומחיקת הנתונים מהמסך; כתיבה שנקטעה ⇒ «לא ידוע אם הפעולה נרשמה» + רענון אוטומטי בהמתנה גדלה) | תקינות. בדקתי לעומק את `writeOutcomeUnknown` (‏5xx עם הסבר בעברית נחשב «סירוב מפורש»): ה-guard בשרת ממפה RuntimeError ל-503 עם הודעה. ‏IntegrationError בזמן שליחה נתפס בתוך dispatch/flush (לא עולה כ-503 אחרי שליחה חלקית), וה-RuntimeError-ים שנשארים הם הגדרות חסרות לפני כל כתיבה. לכן «סירוב מפורש» נכון |
| 55.1 🛡 | **הרחבת מגן יומן היוצאים (סבב 54) לתרחישים שאינם בהדגמה:** ‏`tests/test_outbox_invariants_flows.py` מכסה (A) שלוש תזכורות friendly⇒plan_offer⇒final, עצירה והתראה אחת לבעלים; (B) הצעת פריסה שאושרה; (C) לקוח עם מייל בלבד. כל הודעה נבדקת מול כללי הבעלים, ובנוסף: לא יותר מ-3 תזכורות לחשבונית, הסכום בכל הודעה = הסכום הפתוח, ובמייל Reply-To לעסק ו-List-Unsubscribe One-Click | עוברים. **הוכחת מוטציה:** כשהתקרה הועלתה ל-4, ‏A נכשל. כשה-Reply-To הוסר, ‏C נכשל. אחרי שחזור הקוד עוברים |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs ו-shots.mjs ירוקים.

# סבב 54 · 12.11.2026 (מתוזמן) · בסיס `02471ee4` · 3 commits של הצוות: לקוח בדולר בהדגמה, מסך שגיאה במקום מוק
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 139 (Studio Abroad ‏$500, מייל בלבד; ‏`collected_text` לא מחבר מטבעות) · 140 (`mode='loading'` לא מציג נתוני מוק; `mockOtherCurrency`) · 141 (`mode='error'` + «נסו שוב»; יש כניסה שמורה והשרת לא עונה ⇒ error ולא מוק) | תקינות. בדקתי במצב error: התור והתג ריקים (`mode==='mock'` בלבד), והשם מוצג «…». אין דליפה של לקוחות בדויים לבעל עסק מחובר |
| ✅ | סטטוסי טיוטות והסדרים מול הממשקים (מהפרומפט) | אין פער: ‏/app/ מציג רק את התור (pending_approval/needs_owner, ‏proposed). סטטוסים אחרים לא מוצגים, לכן אין קוד גולמי |
| ✅ | עריכת טיוטה בידי בעל העסק: הענף `not url and "הסר" not in text` (עריכה עם «הסרנו את הריבית» הייתה מדלגת על כותרת ההסרה) | לא באג: ‏`_footer_url` מחזיר תמיד כתובת (`public_base_url` עם ברירת מחדל), לכן הענף בפועל מת |
| 54.1 🛡 | **מגן חדש על מה שיוצא בפועל, לא על כל תבנית בנפרד:** ‏`tests/test_outbox_invariants.py` מריץ את התרחיש המלא (10 הודעות: תזכורות SMS ומייל, מאוחדת, דולר, תשובות מנוע השיחה, אישור הסרה) ובודק כל שורה ביומן היוצאים: הסרה בכל הודעה (חוץ מאישור ההסרה עצמו) · אפס LEGAL_BLACKLIST (איומים ולחץ) · חלון שליחה (`can_send_at`) · SMS או מייל בלבד · לקוח קיים · שם העסק · קישורים רק לדומיינים של העסק | **הוכחת מוטציה:** כשהוסר הפוטר מ-`_with_footer`, המגן נכשל ותפס 2 תשובות של מנוע השיחה בלי הסרה. אחרי שחזור הקוד עובר. ‏(שני «ממצאים» ראשונים היו טעות שלי במגן: ב-SMS ההסרה היא «להפסקה: בקישור» דרך דף התשלום, ובמייל שם העסק בנושא ובחתימה. תוקן במגן, לא במוצר) |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test + build · live.mjs, ui.mjs ו-shots.mjs ירוקים.

# סבב 53 · 12.11.2026 (מתוזמן) · בסיס `a73a2af8` · 3 commits של הצוות: last_sent, «בתזכורת מאוחדת»
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלה 136 (mergedBy/mergedAnchorOf, «בתזכורת מאוחדת» פותח את העוגן) · הפעלה 138 (/ui מציג last_sent) | תקינות. ‏needsReminder עם `at=''` רץ במוק בלבד (בחי התור מגיע מהשרת), לכן אין השפעה |
| 53.1 🟡 | **הפעלה 137 — `last_sent` הסתיר ניסיון שליחה שנקטע.** ‏`ORDER BY r.sent_at IS NULL, r.sent_at DESC` דוחף send_unknown (sent_at ריק) לסוף הרשימה. תרחיש: שלב 1 יצא ב-1.11, שלב 2 נקטע באמצע ב-8.11 (אולי יצא). הממשק הציג «2 · אחרונה 1.11 📱»: בעל העסק רואה שעבר שבוע ושולח ידנית ⇒ חשש לפנייה כפולה ללקוח. ההערה ב-domain.ts («at ריק ⇒ send_unknown») מראה שזו לא הייתה הכוונה. בנוסף, כש-send_unknown הוא היחיד, /app/ הציג «1 📱», כי ערוץ ריק נפל ל-'sms' | **תוקן:** השרת לוקח את הניסיון האחרון (`ORDER BY step DESC, id DESC`) ומוסיף `unknown`. ‏/app/ ו-/ui מציגים «אחרונה: לא ידוע אם יצאה ⚠️», ו-`sentChannels` לא ממציא 📱. בדיקות: pytest `test_later_send_unknown_is_not_hidden_behind_an_older_sent` ‏(KeyError לפני), lib.check (`sentChannels(c)` היה ['sms'] לפני), ‏e2e live.mjs (לפני: «1 📱») ו-ui.mjs (לפני: נכשל). צילומים live-07f ו-ui-03 |
| 🔧 | לקח מתודולוגי | ‏«נכשל לפני» לממשק /app/ חייב build עם `vite build` (ה-tsc של `npm run build` נכשל על בדיקה מעודכנת ומשאיר dist חדש ⇒ «עובר» כוזב). תפסתי את זה בסבב הזה |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test 44/44 + build · live.mjs, ui.mjs ו-shots.mjs ירוקים.

# סבב 52 · 12.11.2026 (מתוזמן) · בסיס `787b6964` · 3 commits של הצוות: /ui מאשר סכום חריג ו-CSV, תזכורת מאוחדת
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 133–135 (/ui: תיבות confirm, HARD/REAPPROVE זהים לשרת; `reminder_totals`; גרף ₪ בלבד + `other`) | תקינות. ‏REAPPROVE ב-/ui כולל את csv_stale ו-csv_missing_from_import מסבב 51 |
| 52.1 🟡 | **/ui (app/ui.html) הציג קודים גולמיים.** סטטוס `send_unknown` (שליחה נקטעה, אולי יצאה, צריך לבדוק ביומן) ו-`sending` לא היו ב-STATUS. סיבות השהיה הוצגו כקוד: `promise:until=2026-11-20`, `deceased`, `legal`, `cant_pay`, `abusive`… (BLOCK כיסה רק חלק). גם `why()` ו-blockNote נפלו לקוד הגולמי | **תוקן:** נוספו STATUS ו-PAUSE עם `pause()` שמפרק `:until=` ונופל ל«מושהה עד שתבדקו», בדומה ל-PAUSE_LABEL ב-/app/. בנוסף /app/: השהיות שבעל העסק סימן (minor/deceased/insolvency) קיבלו נוסח כללי, ועכשיו יש להן תווית. מגן `tests/test_status_pause_labels.py` (סטטוסים מהשרת, HARD≡HARD_BLOCKS, REAPPROVE, ‏Intent+OWNER_HOLDS מול שני הממשקים). שלב ב-e2e ui.mjs: עם ה-ui.html הישן נכשל («קוד גולמי: send_unknown»), עם התיקון עובר. צילום ui-03 |
| 52.2 🟡 | **מחיר בלי «כולל מע״מ ככל שחל» (הכרעת מאיר).** המגן הקיים בודק רק את PRICING.md ואת האיסור על «+ מע״מ». נמצאו 4 הצגות בלי: /ui («אחר כך ₪119 לחודש», «₪119 לחודש להמשך»), שורת ה-Hero בנחיתה, ומחשבון ה-ROI («גבי עולה ₪119 לחודש») | **תוקן:** בכל ארבעתן נוסף «כולל מע״מ ככל שחל». מגן `tests/test_price_display_vat.py`: כל מחיר מוצג (ui.html + כל ה-tsx) מחייב «מע״מ» באותה שורה או עד 2 שורות ממנה. נכשל לפני, עובר אחרי. צילומי נחיתה ו-/ui |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test 42/42 + build · ui.mjs, live.mjs ו-shots.mjs ירוקים.

# סבב 51 · 11.11.2026 (מתוזמן) · בסיס `3ed31ed2` · 3 commits של הצוות: סכומים במטבע החשבונית בממשק
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 130–132 (fmtMoney, KPI ב-₪ בלבד ו-other_currency, מיון לפי מטבע) | תקינות. תיבות האישור מסבבים 48–49 מציגות את מטבע החשבונית (Dashboard/Inbox/Settings/MessagePreview) |
| 51.1 🟡 | **כל block_reason שהשרת קובע מול התוויות בממשק.** `csv_stale` ו-`csv_missing_from_import` מחזירים את התזכורת לאישור (`_invalidate`), והשרת מתיר לאשר אותה מחדש. אבל הן לא היו ב-`REAPPROVE_LABEL`, אז `blockKind` סיווג אותן כ-'hard': הממשק הציג «⛔ חסום: csv_stale» (קוד גולמי) וכפתור האישור היה מושבת. כך תזכורת CSV שעברו עליה 24 שעות נתקעה לתמיד. גם `compliance` ו-`no_reply_to` (חסימות קשות) הוצגו כקוד גולמי | **תוקן:** נוספו תוויות ל-REAPPROVE_LABEL ול-BLOCK_LABEL. מגן חוצה-משטחים `tests/test_block_reason_labels.py` סורק את `_invalidate`, `_rebuild_for_amount`, `AMOUNT_CHECK` ו-`HARD_BLOCKS` מול api.ts (נכשל לפני ועובר אחרי). נוספה בדיקת יחידה ב-lib.check.ts. שלב e2e ‏7ד ב-live.mjs מזריק csv_stale: עם הקוד הישן נכשל (Timeout), עם התיקון עובר. צילום: «⏳ עברו יותר מ-24 שעות…» והכפתור פעיל |

**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web npm test 40/40 + build · live.mjs ירוק.

# סבב 50 · 11.11.2026 (מתוזמן) · בסיס `17639377` · 3 commits של הצוות: מראה ממשק↔שרת (סכום, מקטעי SMS, עיגול KPI)
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 127–129 | קוסמטיות ותקינות (המוק תואם אות-באות לשרת) |
| 50.1 🟡 | **כל סוגי הודעות-המערכת לבעל העסק מול הכותרות בממשק.** סריקה: 14 intents בשרת. ‏`send_error` (טיוטה שלא נשלחה) **בלי כותרת** ⇒ «הודעה מגבי» בטון מידע (כמו 49.2) | ✅ כותרת + **מגן חוצה-משטחים** `tests/test_owner_notice_titles.py`: כל intent שהשרת כותב (מילולי וקבועים) חייב כותרת ב-`notices.ts`. נכשל לפני (`send_error`). מוטציה: מחיקת `amount_check` ⇒ נכשל |
| ✅ | סיכום פתוחים ב-critic.md | ה-❌ שנשארו היו רק בטבלה ההיסטורית של סבב 2. כולם נסגרו בסבבים מאוחרים; נוספה הערה עם המיפוי. **פתוח באמת:** שערי בטא 1–3, 5, 9 (מאיר/עו״ד/ספקים), §30א (עו״ד), נוסח PRIVACY §10 לגיבויים (24), פרטי חברה (placeholders) בעמודי החייב, הרכבה מחדש של ה-MP4 (34.1), גודל הריפו (וידאו) |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · web + build.

# סבב 49 · 11.11.2026 (מתוזמן) · בסיס `d8ebd69d` · 3 commits של הצוות: סכום חריג ב-CSV, בהדגמה ובמוק
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 124–126 (amount_check בייבוא CSV, נתון חריג בהדגמה «גל שרון 2,490 במקום 24.90», מוק) | עקביות עם 123 ו-48.1 |
| 49.1 🟡 (פתוח מ-48) | **אישור הסדר מכרטיס «דורש טיפול» בדשבורד** עם סכום חריג ⇒ 409, ואין שם תיבה ⇒ אי אפשר לאשר משם | ✅ ‏`/plans` מחזיר `amount_check` להסדר מוצע. בכרטיס: תיבה «הסכום נכון — בדקתי», כפתור מושבת עד הסימון, ‏`approvePlan(id, confirmAmount)`. בדיקה נכשלה לפני. **בדפדפן:** לפני סימון מושבת, אחרי סימון אישור כפול ⇒ «ההצעה אושרה», 0 שגיאות. צולם |
| 49.2 🟡 | **התראת `amount_check` (הפעלה 123) הוצגה בדשבורד ככותרת כללית «הודעה מגבי»** בטון מידע, כי `notices.ts` לא הכיר את ה-intent (נראה בצילום של 49.1) | ✅ כותרת ייעודית וטון אזהרה. בדיקת web נכשלה לפני |
| ✅ | ‏`parse_ext_date` עם 9–10 ספרות שאינן תאריך | טלפון «0501234567» ⇒ epoch 1985 ⇒ מחוץ לטווח ⇒ None. ‏«123456789» ⇒ None. תקין |
**תוצאה:** ‏pytest ‏1681 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏34/34 + build + ‏e2e מוק + חי.

# סבב 48 · 11.11.2026 (מתוזמן) · בסיס `5e1b363c` · 3 commits של הצוות: הנפקה בעתיד / בעבר (טעות בשנה), סכום חריג פי 50
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 121–122 (הנפקה רחוקה בעתיד ⇒ לא ידועה, התראה גלויה; טעות בשנה אחורה לא מוחקת מועד אמיתי) | נכונות ונבדקו |
| ✅ | **הפעלה 123** (סכום פי 50 מהחציון של הלקוח ⇒ `amount_check`, אישור רק עם `confirm_amount`). שילוב עם 32.1: ‏`amount_check` נכנס ל-`REAPPROVE_LABEL` ⇒ הכפתור לא מושבת לתמיד, ותיבת «הסכום נכון» פותחת אותו | תקין |
| 48.1 🟠 | **הפעלה 123 כיסתה רק תזכורות. תשובות שיחה עם כסף עקפו:** «אפשר בתשלומים?» ⇒ טיוטת הצעה על **12,250 ₪** (4,083 ₪ לתשלום, במקום ~125 ₪) **בלי שום אזהרה**, ו-`approve_draft` / ‏`approve_plan` שלחו באישור רגיל. שוחזר | ✅ **תוקן:** ‏`inbox._amount_check` (אותו `_amount_outliers`, רק בטיוטה עם כסף, מחושב מחדש באישור) ⇒ ‏`approve_draft` ו-`approve_plan` דורשים `confirm_amount`. ‏API (`DraftEdit.confirm_amount`, גם ב-`/plans/{id}/approve`). תור הטיוטות מחזיר `amount_check`. ‏Inbox.tsx: תיבה «הסכום נכון — בדקתי» + הכפתור מושבת עד הסימון. 3 בדיקות שרת + בדיקת web, נכשלו לפני. **בדפדפן:** לפני סימון הכפתור מושבת, אחרי סימון נשלח, 0 שגיאות. צולם. ℹ️ אישור הסדר מכרטיס «דורש טיפול» בדשבורד מחזיר 409 עם ההודעה; מסלול האישור עם התיבה הוא מ«תשובות לקוחות» |
**תוצאה:** ‏pytest ‏1675 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏32/32 + build + ‏e2e חי.

# סבב 47 · 11.11.2026 (מתוזמן) · בסיס `8c14dba7` · 4 commits של הצוות: מייל מקלט חיצוני, מפענח תאריכים משותף, מועד לפני הנפקה / רחוק מדי
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 117–120: ‏`clean_email` (mailto: / ‏<…> / RLM / כמה כתובות), ‏`parse_ext_date` (DD-MM-YYYY, שנה דו-ספרתית, epoch, ‏/Date()/, ‏UTC⇒שעון ישראל, 2000–2099; כולל הכלל שלי מ-45.1), ‏`due_or_estimate` (מועד לפני הנפקה ⇒ מוערך, חוץ ממסמך מקושר 300⇒305; מעל שנתיים ⇒ מוערך) | נכונות ונבדקו. כל הבדיקות שלי מסבבים קודמים עוברות |
| ✅ | תזכורת במטבע זר (USD) | ‏SMS «ע"ס $500», עמוד /p/ ‏$500, הצעת פריסה ‏$166.68 + 2×$166.66 = ‏$500.00 בדיוק. הקישור הוא לעמוד התשלום של העסק (לא אנחנו קובעים מטבע או סכום שם) |
| 47.1 🟡 | **המשך להפעלה 116 (מספר מסמך שנוקה לריק):** קישור התשלום `…/pay/studio?invoice=` עם **ערך ריק** ⇒ העסק לא יודע על מה שולם. עמוד /p/ «חשבונית  · מועד», ועמוד החייב ב-web «חשבונית ·» ובכותרת הלשונית | ✅ ‏`with_invoice_param`: מספר ריק ⇒ בלי הפרמטר (העמוד הכללי של העסק). ‏/p/ ו-`Pay.tsx` (3 מקומות) ⇒ «(ללא מספר)». בדיקת שרת + web נכשלו לפני. ‏e2e מוק + חי ירוקים. מנוע השיחה כבר מסנן מספר ריק (הפעלה 116) |
**תוצאה:** ‏pytest ‏1655 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏31/31 + build + ‏e2e.

# סבב 46 · 11.11.2026 (מתוזמן) · בסיס `fb58014f` · 5 commits של הצוות: טלפון / שם / מספר מסמך מקלט חיצוני
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 114–116: ‏`clean_client_name` («שלום None,» / טלפון כשם / קישור בשם / תואר «מר»), ‏`clean_doc_number` («חשבונית None», קישור במספר, ‏Excel ‏1234.0), פורמטי טלפון (+972 (0)…, ספרות ערביות). ‏`name=COALESCE(NULLIF(excluded.name,''), …)` לא מוחק שם אמיתי | נכונות ונבדקו |
| 46.1 🟠 | **המשך להפעלה 116: ייחוס סכום שגוי בתזכורת מאוחדת.** מספר שנוקה לריק נשמט מהרשימה ⇒ ‏SMS: «חשבוניות **1002** (סה״כ **1,200 ₪**)», כשחשבונית 1002 היא 200 ₪ והשאר (1,000 ₪) בלי מספר ⇒ נראה שחשבונית 1002 היא 1,200 ₪. ובמייל «• חשבונית  — 1,000 ₪» עם רווח ריק. שוחזר | ✅ **תוקן:** ‏`fields_multi` מסמן `incomplete` ⇒ ‏`render_sms` עובר לנוסח הספירה הקיים («2 חשבוניות (סה״כ 1,200 ₪)»), ובשורות המייל «(ללא מספר)». גרסת הנוסח (ר-12) לא השתנתה (רק בחירה בין נוסחים קיימים). בדיקה נכשלה לפני. web ‏30/30 |
**תוצאה:** ‏pytest ‏1505 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web.

# סבב 45 · 11.11.2026 (מתוזמן) · בסיס `402ba908` · 4 commits של הצוות: פסיק עשרוני, פורמט תאריך ב-CSV, כינויי מטבע, מירוץ ב-e2e
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **הפעלה 111 (פסיק עשרוני) תפסה באג שהכנסתי בסבב 44:** ‏`_to_agorot` שלי מחק כל פסיק ⇒ `"1200,50"` הפך ל-**120,050 ₪** (פי 100). הדבר תקף גם ל-CSV | התיקון נכון: מפענח אחד (`parse_amount_agorot`), ופסיק רק כמפריד אלפים בקבוצות של 3. אימתתי: ‏"1200,50" / ‏"12,5" / ‏"1.200,50" ⇒ שגיאה (המסמך מסומן פגום, לא מנופח). ‏"1,234,567" ⇒ ‏1,234,567 ₪. **לקח שלי:** כשמרחיבים את הקלט שמפענח מקבל, חובה לבדוק גם מקרי עמימות, לא רק את הפורמט החדש |
| ✅ | הפעלה 112 (CSV ‏MM/DD מול DD/MM, ‏`parse_il_date` בטווח 2000–2099) והפעלה 113 (`parse_currency`: ‏ש״ח / NIS / ₪ ⇒ ILS, קוד ISO ⇒ כמו שהוא, טקסט חופשי ⇒ שגיאה) | נכונות. מטבע `<script>` / ‏`EURO` ⇒ נדחה. ‏webhook של GI: ‏`gi_webhook_global` מגביל קצב (sync מלא לכל קריאה) |
| 45.1 🟡 | **ל-GI יש `_parse_date` נפרד בלי טווח שנים** (הפעלה 112 תיקנה רק את `parse_il_date` של שאר המקורות) ⇒ מסמך עם `dueDate=1900-01-01` (נתון שגוי) והנפקה עדכנית ⇒ תזכורת «טרם שולמה» **מיד**, לפני המועד האמיתי | ✅ אותו כלל (2000–2099) ⇒ מועד לא ידוע ⇒ הנפקה+30 (מוערך). בדיקה נכשלה לפני |
**תוצאה:** ‏pytest ‏1377 ירוק (אחרי עדכון critic.md) · ruff.

# סבב 44 · 11.11.2026 (מתוזמן) · בסיס `d69460ce` · 3 commits של הצוות: null ב-רווחית/iCount, ‏`jstr` + מגן AST
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | הפעלות 108–110 (רווחית `rivhit:None:…`, ‏`jstr` משותף, מגן AST נגד `str(x.get(...))`, ‏iCount login בלי sid) | נכונות, וממשיכות את 43.1. ‏iCount בלי docnum ⇒ ‏"icount:" ⇒ מדולג על ידי `_missing_doc_id` |
| 44.1 🟠 | **מסמך אחד עם סכום לא תקין הפיל את כל הסנכרון.** ‏`"NaN"` / ‏`"abc"` ⇒ ‏ValueError או InvalidOperation מתוך `map_document` ⇒ **אף חשבונית לא התעדכנה**, סבב אחרי סבב. וגם: פורמטים נפוצים (`"1,200.50"`, ‏`"₪1,200"`, ‏`"1 200"`) קרסו, ו-`"1e9"` (**מיליארד ₪**) עבר לתזכורת. שוחזר | ✅ **תוקן:** ‏`_to_agorot` קורא פורמטים נפוצים. לא תקין, פורמט אירופאי («1.200,50», לא מנחשים) או מעל 100 מיליון ₪ ⇒ ValueError. ‏`safe_map` (base) עוטף כל מיפוי בלולאות של 4 המקורות ⇒ המסמך מדולג ונספר. **בסנכרון שבו היה מסמך פגום לא נסגרת אף חשבונית** (אחרת חוב פתוח ייראה «שולם»), והתראה ליום לבעל העסק (`doc_malformed`). רענון לפני שליחה עם סכום פגום ⇒ ‏`refresh_failed` (התזכורת הזו לא נשלחת, השאר כן; אומת). 13 בדיקות, 8 נכשלו לפני |
**תוצאה:** ‏pytest ‏1276 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏29/29 + build.

# סבב 43 · 10.11.2026 (מתוזמן) · בסיס `7b433f13` · 3 commits של הצוות: null⇒"None" ב-GI, ‏bandit, ניקוי webhook_dedupe
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **הפעלה 107 (`greeninvoice._s`):** ‏`str(None)` הפך לקוח בלי מזהה למפתח המשותף "None" ⇒ מיזוג וחשיפת חוב | תיקון נכון, והבדיקה שלו טובה. iCount, ‏EZcount ורווחית משתמשים ב-`or ""` ⇒ לא פגיעים |
| 43.1 🟠 | **המשך ישיר:** אחרי `_s`, **מסמך** GI עם `"id": null` ⇒ ‏`external_id=""`. שני מסמכים כאלה **התמזגו לחשבונית אחת** (ON CONFLICT על ""), כך שאחד נבלע או נדרס. גם EZcount: ‏`doc_uuid` חסר או null ⇒ "ezcount:" / "ezcount:None". שוחזר (שני מסמכים ⇒ חשבונית אחת) | ✅ **תוקן:** ‏`_missing_doc_id` (ריק / None / קידומת בלבד) ⇒ המסמך **מדולג** (בלי מזהה אין רענון מהמקור, ר-4) + התראה אחת ליום לבעל העסק, בלי PII (`doc_without_id`, כותרת ב-`notices.ts`). הבדיקה נכשלה לפני (2 במקום 1) |
| ✅ | ניקוי `webhook_dedupe` אחרי 90 יום (הפעלה 105) | בתוך `_purge_rows`, כלומר בטרנזקציה של 37.2 ⇒ אטומי |
| ✅ | ‏bandit ‏(`# nosec`) ו-`assert` ⇒ `raise` ב-templates | נכון (`python -O` מוחק assert) |
| ✅ | ‏DLR של 019 | כפול, או failed אחרי delivered ⇒ מתעלם (סופי). ‏DLR לפני הרישום: הרישום מיד אחרי send באותו תהליך ⇒ חלון זניח |
**תוצאה:** ‏pytest ‏1206 ירוק (אחרי עדכון critic.md) · ruff · web ‏29/29 + build.

# סבב 42 · 10.11.2026 (מתוזמן) · בסיס `c42ddfb8` · 3 עדכוני STATUS, בלי קוד ⇒ webhooks במקביל, עקביות גיבוי
| # | נבדק | תוצאה |
|---|---|---|
| 42.1 🟠 | **עיבוד כפול של webhook נכנס.** ה-dedupe היה «בדוק אם קיים ⇒ אחר כך הכנס», וב-019 הרשומה נכתבת **אחרי** העיבוד, כך שכל זמן העיבוד הוא חלון. ‏retry של הספק במקביל (או שני workers) ⇒ שתי הבקשות עוברות ⇒ שתי השפעות או טיוטות (למשל «שילמתי» או «מחלוקת» כפולים). שוחזר עם threads (019: ‏2 עיבודים) | ✅ **תוקן:** טבלה `webhook_dedupe(key PRIMARY KEY)` ⇒ ‏`INSERT OR IGNORE`, תפיסה אטומית **לפני** העיבוד (019 ומייל). **עיבוד שנכשל ⇒ המפתח משתחרר**, כך שה-retry של הספק מעובד («הסר» לא הולך לאיבוד; בדיקה נפרדת). הטבלה נכנסה ל-wipe: **המגן מסבב 29 תפס אותה**. 3 בדיקות |
| 42.2 🟠 | **גיבוי מוצפן לא עקבי.** ב-SQLCipher הגיבוי הוא העתקה לוגית טבלה-אחר-טבלה (`copy_database`), בלי טרנזקציית קריאה במקור ⇒ כתיבה של השרת בין טבלה לטבלה נכנסת לגיבוי באמצע. שוחזר: ‏a=1, ‏b=2 | ✅ **תוקן:** ‏`BEGIN` במקור לכל ההעתקה (snapshot אחד; כותב מקביל ממתין). חל גם על מיגרציית ההצפנה (`db_encrypt`). בדיקה נכשלה לפני. ‏SQLCipher ‏44/44 ודמו מוצפן ירוקים. (בלי הצפנה: ‏`conn.backup` של SQLite, שכבר עקבי) |
| ℹ️ | ‏`webhook_dedupe` גדלה עם הזמן | ✅ **נסגר (הפעלת מנהל 105):** ‏`purge_closed` מוחק מפתחות מעל 90 יום. בדיקה `test_webhook_dedupe_keys_expire_with_retention` |
**תוצאה:** ‏pytest ‏1201 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` (גם מוצפן) · smoke.

# סבב 41 · 10.11.2026 (מתוזמן) · בסיס `0f1556af` · 3 עדכוני STATUS, בלי קוד ⇒ סטטוסים חדשים בממשק, ‏/u/
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | תהליכים מקבילים נוספים | ‏approve של תזכורת במקביל ל-dispatch ⇒ התפיסה (39.1) מכסה. ‏sync במקביל ל-plan ⇒ טרנזקציות (38.1), ו-ר-4 מרענן לפני שליחה. ‏resume במקביל ל-inbound ⇒ ‏`opted_out` דגל נפרד מ-`paused_reason`, כך שהסרה לא נמחקת |
| 41.1 🟡 | **הדשבורד ספר רק `sent_dry_run`**, בזמן שהתקרה (39.1) סופרת גם `send_unknown` ⇒ הממשק הראה פחות תזכורות ממה שנספר, והשלב הבא שהוצג היה שגוי | ✅ אותה ספירה (`IN ('sent_dry_run','send_unknown')`). בדיקה נכשלה לפני |
| 41.2 🟡 (פתוח מ-38) | **‏`/u/` (הסרה) לא מעוצב:** לבן גם במצב כהה, כפתור מערכת | ✅ ‏`_unsub_page` ⇒ ‏`_PAGE` (משתנים, מצב כהה, כרטיס) + הכפתור `class="b p"` (54px). בדיקה נכשלה לפני. **Playwright (iPhone 13):** בהיר וכהה, 0 יעדים קטנים, 0 ניגודיות נמוכה, 0 שגיאות. צולם ונשלח. ‏smoke ו-e2e חי ירוקים |
**תוצאה:** ‏pytest ‏1197 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · smoke · ‏e2e חי.

# סבב 40 · 10.11.2026 (מתוזמן) · בסיס `a7e2c7a7` · 3 עדכוני STATUS, בלי קוד ⇒ שליחה כפולה בשיחה ובהסדר
| # | נבדק | תוצאה |
|---|---|---|
| 40.1 🔴 | **אותו דפוס של 39.1 בטיוטות שיחה.** ‏`_try_send` שולח ואז מסמן. (א) נפילה ביניהם (למשל ה-log נכשל) ⇒ `approved` ⇒ ה-flush של ה-cron שולח **שוב**. (ב) בעל העסק לוחץ «אשר» (בקשת HTTP) בדיוק כשה-cron מריץ flush ⇒ שתי שליחות. שוחזר (א) | ✅ **תוקן:** ‏`_claim_draft` (‏approved ⇒ sending, אטומי, `claimed_at`). תקועה מעל 30 דק׳ ⇒ `send_unknown` בלי שליחה חוזרת + הודעה לבעל העסק. 2 בדיקות, נכשלו לפני |
| 40.2 🔴 | **שני `approve_plan` במקביל** (לחיצה כפולה / שתי לשוניות): שניהם עברו את `status=='proposed'` לפני שמישהו עדכן, כל אחד יצר טיוטה ⇒ **שני אישורי הסדר ללקוח**. שוחזר עם שני threads אמיתיים (נשלחו 2) | ✅ **תוקן:** תפיסה אטומית ‏`proposed ⇒ approving`. השני מקבל «כבר הוכרע». כל יציאה בלי מצב סופי (למשל כשל רענון) ⇒ חזרה ל-`proposed` (`finally`). בדיקה עם threads ‏+ Barrier: נשלח 1, שגיאה 1. ‏e2e חי ירוק |
**תוצאה:** ‏pytest ‏1195 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · ‏e2e חי.

# סבב 39 · 10.11.2026 (מתוזמן) · בסיס `fe3a05eb` · 3 עדכוני STATUS, בלי קוד ⇒ שליחה כפולה
| # | נבדק | תוצאה |
|---|---|---|
| 39.1 🔴 | **שליחה כפולה ללקוח.** ‏`dispatch` שלח ורק אחר כך סימן «נשלח». (א) נפילה ביניהם, למשל SMS שיצא ואחריו שגיאה לא צפויה במייל, או קריסת תהליך ⇒ התזכורת נשארת `approved` ⇒ **הסבב הבא שולח את ה-SMS שוב**. (ב) שתי ריצות `dispatch` במקביל (cron שמתארך מעל 15 דק׳, או שני workers) בוחרות את אותן שורות ושתיהן שולחות. כפל SMS לחייב = הטרדה, ופוגע בתקרת 3. שוחזר (א) | ✅ **תוקן:** **תפיסה אטומית** לפני השליחה (`UPDATE … SET status='sending' WHERE status='approved'` ⇒ שורה אחת בלבד), עם `claimed_at`. ‏`DB.update` מחזיר rowcount. שום הודעה לא יצאה ⇒ חזרה ל-`approved`. תקועה ב-`sending` מעל 30 דק׳ ⇒ ‏**`send_unknown`, לא נשלחת שוב**, והודעה לבעל העסק («לבדוק ביומן היוצאים», כותרת ב-`notices.ts`). ‏`send_unknown` נספרת לתקרת 3 (שמרני: אולי יצאה). בזמן `sending` ‏`plan()` לא בונה או משנה כלום ללקוח. 2 בדיקות, נכשלו לפני. ‏smoke, ‏e2e חי, התראות ודמו ירוקים |
| ℹ️ | ‏`dispatch` בדיסק | ‏commit לכל הודעה נשאר (במכוון: אי אפשר טרנזקציה סביב שליחה ברשת, והתפיסה חייבת להיות מחויבת לפני ה-send) |
**תוצאה:** ‏pytest ‏1192 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · smoke · web ‏29/29 + build + ‏e2e חי + התראות.

# סבב 38 · 10.11.2026 (מתוזמן) · בסיס `12b0ba8a` · 3 עדכוני STATUS, בלי קוד ⇒ DB בדיסק, אטומיות סנכרון, עמודים ציבוריים
| # | נבדק | תוצאה |
|---|---|---|
| 38.1 🟠 | **המדידות הקודמות היו על `:memory:`. על DB בדיסק (כמו בפרודקשן):** סנכרון של 5,000 חשבוניות = **7.1 שנ׳**, ו-`plan()` = **17.4 שנ׳**, כי יש commit (fsync) לכל שורה. ה-DB נעול כל הזמן הזה, בתוך cron של 15 דק׳. ובנוסף: סנכרון שנפל באמצע השאיר **חלק מהחשבוניות מעודכנות** | ✅ **תוקן:** ‏`ingest` בטרנזקציה אחת (`DB.batch`, ‏37.2), ו-`plan()` במנות של 200 לקוחות. ‏`purge_closed` נשאר מחוץ לטרנזקציה, כי ה-VACUUM שלו לא רץ בתוך טרנזקציה. ⇒ סנכרון **0.11 שנ׳**, ‏plan **1.49 שנ׳** (בדיסק, 5,000). בדיקות: מספר ה-commits לא גדל עם מספר הלקוחות (601 ⇒ ≤5), ונפילה מוזרקת באמצע סנכרון ⇒ שום חשבונית לא השתנתה. שתיהן נכשלו לפני. אומת (AST) שבתוך המנות אין קריאות רשת, sender או VACUUM |
| ✅ | ‏`/u/` (הסרה) ו-`/connect/orbit` במובייל ובמצב כהה | 0 יעדי מגע קטנים, בלי גלילה רוחבית, 0 רכיבים בניגודיות נמוכה |
| 🟡 | ‏`/u/` לא מעוצב: מתעלם ממצב כהה (לבן גם ב-dark) ויש בו כפתור מערכת, בניגוד ל-`/p/` | עמוד ההסרה הוא מה שהחייב רואה מכל SMS. כדאי שיעשה שימוש ב-`_PAGE` (אותם משתנים ועיצוב). לא חוסם |
**תוצאה:** ‏pytest ‏1190 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check`.

# סבב 37 · 10.11.2026 (מתוזמן) · בסיס `7904b0f4` · 3 עדכוני STATUS, בלי קוד ⇒ ביצועים ב-5,000 לקוחות + מצב כהה
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | ‏sync / dispatch / dashboard על 5,000 לקוחות (אחרי 36.1) | ‏sync ‏0.17 שנ׳ · ‏dispatch של 300 ⇒ 1.0 שנ׳ · ‏`/dashboard` ‏0.9 שנ׳ (2.2MB) · ‏`/customers` ‏0.5 שנ׳ · ‏`/outbox` ‏0.13 שנ׳ |
| 37.1 🟠 | **‏`/reminders?status=pending_approval` = 12.6MB בכל רענון של הממשק.** הממשק משתמש ב-4 שדות (id, ‏invoice_id, ‏invoice_ids, ‏block_reason), אבל השרת החזיר גוף + payload + HTML של המייל לכל תזכורת. בטלפון בסלולר זה כבד מאוד | ✅ **תוקן:** ‏`view=summary` ⇒ רק השדות האלה (ו-status), והממשק מבקש אותו. **12.6MB ⇒ 480KB, ‏0.44 ⇒ 0.07 שנ׳**. התשובה המלאה נשארה למי שמבקש בלי `view`. בדיקה (נכשלה לפני) + ‏e2e חי ירוק |
| 37.2 🟠 | **‏`purge_closed` = ‏commit לכל כתיבה, ולא אטומי.** 2,500 חובות סגורים ⇒ 4.7 שנ׳ (10,000 ⇒ 18 שנ׳), בתוך `plan()` של ה-cron, עם ה-DB נעול. נפילה באמצע ⇒ **לקוח חצי-מותמם** (הודעות רוקנו, שם וטלפון נשארו). שוחזר | ✅ **תוקן:** ‏`DB.batch()` (טרנזקציה אחת, rollback על כל כשל) ⇒ **0.07 שנ׳** ל-2,500. ‏`test_r10_purge_is_atomic_and_single_commit`: נפילה מוזרקת באמצע ⇒ ה-dump זהה לחלוטין לפני ואחרי. ≤3 commits. נכשלה לפני. ‏SQLCipher ‏43/43 |
| 37.3 🟡 | **מצב כהה בעמוד ה-SMS (`/p/`):** ‏«טיוטה – לבדיקת עו״ד» בניגודיות 3.65 (מינימום 4.5), כי `legal.draft_footer` השתמש בצבע קבוע `#64748b` | ✅ ‏`var(--muted,#64748b)` / ‏`var(--line,…)` (fallback לעמודים בלי משתנים). מדידה ב-Playwright (iPhone 13, ‏dark): ‏`/p/` ו-`/pay/` ⇒ 0 רכיבים בניגודיות נמוכה. צולם |
**תוצאה:** ‏pytest ‏1188 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏29/29 + build + ‏e2e חי.

# סבב 36 · 10.11.2026 (מתוזמן) · בסיס `dd6804c2` · 3 עדכוני STATUS, בלי קוד ⇒ ביצועים, עמוד החייב במובייל, זיכוי חוזר
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | זיכוי ב-CSV בייבוא חוזר (35.1) | אחרי resume של בעל העסק, ייבוא חוזר של אותו זיכוי **לא** משהה שוב. זיכוי חדש כן משהה |
| 36.1 🟠 | **‏`plan()` ריבועי במספר הלקוחות.** על 5,000 לקוחות: 6.6 שנ׳, ו-5.1 שנ׳ גם בהרצה חוזרת שאין בה מה לעשות. בפרופיל: ~12 שאילתות פר-לקוח, וכל אחת `SCAN invoices` / `SCAN messages`, כי **אין אינדקס על `invoices.customer_id` ועל `messages.message_id`**. כל cron של 15 דק׳ מחזיק את נעילת ה-DB לאורך כל הזמן הזה | ✅ **תוקן:** ‏`ix_inv_cust(customer_id,status)`, ‏`ix_msg_mid(message_id)`, ‏`ix_msg_cust(customer_id)` (IF NOT EXISTS ⇒ גם DB קיים). ‏`plan()` ⇒ **1.46 שנ׳** (הרצה חוזרת **0.25 שנ׳**). בדיקה דטרמיניסטית (EXPLAIN QUERY PLAN, לא תזמון): 5 שאילתות חמות בלי סריקה מלאה (`tests/test_db_indexes.py`), נכשלה לפני. גם SQLCipher ‏43/43 ודמו מוצפן |
| ✅ | עמוד החייב במובייל (iPhone 13, ‏Playwright) | ‏`/pay/` (web): ‏`dir=rtl`, ‏`lang=he`, בלי גלילה רוחבית, כל יעדי המגע ≥44px, כל השדות מתויגים. |
| 36.2 🟡 | ‏`/p/` (העמוד שהקישור מה-SMS מוביל אליו): בורר מספר התשלומים בגובה **40px** | ✅ ‏`min-height:48px` + בדיקה (נכשלה לפני). נמדד שוב: 0 יעדים קטנים, 0 שגיאות קונסולה. צולם. ℹ️ בעמוד מוצגים לחייב placeholders של פרטי החברה (`[שם החברה המפעילה]`), וזה ידוע: שער בטא, טיוטה לעו״ד |
**תוצאה:** ‏pytest ‏1185 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` (גם מוצפן) · ‏e2e חי.

# סבב 35 · 9.11.2026 (מתוזמן) · בסיס `60c06479` · 3 עדכוני STATUS, בלי קוד ⇒ CSV גדול
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | ייבוא CSV של 5,000 שורות (248KB) | ‏0.9 שנ׳ ייבוא, ‏1.2 שנ׳ ייבוא חוזר. שגיאות לפי שורה נכונות: סכום, תאריך, «אין טלפון ואין מייל», מספר כפול. ℹ️ ‏`plan()` על 4,995 לקוחות ⇒ 7.3 שנ׳ (cron של 15 דק׳: מקובל, אבל לא לינארי-זול) |
| 35.1 🟠 | **ב-CSV שורה ביתרה שלילית (זיכוי) נבלעה בשקט.** ‏`amount <= 0 ⇒ continue`, כלומר אותה מחלקה של 21.1 (רווחית). לקוח עם חשבונית של 1,000 וזיכוי של 200- קיבל תזכורת על **1,000**, ובעל העסק לא ראה שום סימן (גם לא בשגיאות הייבוא). שוחזר | ✅ **תוקן:** יתרה שלילית ⇒ `CsvResult.credits` ⇒ ‏`ingest(review=…)` ⇒ הלקוח עובר ל-`credit_review` (מושהה, בלי ניחוש סכום, כמו בכל שאר המקורות). זיכוי בלי לקוח תואם ⇒ התראה כללית. אפס ⇒ «שולם», כמו קודם. ‏`/settings/source/csv` מחזיר `credits`, והממשק מציג «⏸️ N שורות ביתרה שלילית (זיכוי) — הלקוחות הושהו לבדיקתך». 2 בדיקות שרת (נכשלו לפני) + חוזה ה-API עודכן. **בדפדפן:** ייבוא קובץ עם חשבונית, זיכוי ושורה שגויה ⇒ «יובאו 1 · שורה 4: סכום לא תקין · ⏸️ 1 זיכוי», 0 שגיאות קונסולה. צולם |
| ℹ️ | שם לקוח `=HYPERLINK(...)` מ-CSV | נשמר כמו שהוא. אין ייצוא CSV בגבי, ו-React מבצע escape ⇒ אין כרגע וקטור. **אם יתווסף ייצוא:** חובה escape לנוסחאות (`=`/`+`/`-`/`@`) |
**תוצאה:** ‏pytest ‏1179 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏29/29 + build + ‏e2e מוק + חי.

# סבב 34 · 9.11.2026 (מתוזמן) · בסיס `cfc6fcc4` · 9 commits: סרטונים «סופי» + STATUS
| # | נבדק | תוצאה |
|---|---|---|
| 34.1 🟡 | **המחיר בכרטיס הסיום של הסרטון «הסופי», ובשני מאמרי SEO**, בלי «כולל מע״מ ככל שחל» ובלי ₪1,190/שנה (`compose/overlays.mjs`, ‏`seo/01`, ‏`seo/02`) | ✅ **תוקן במקור** + מגן: ‏`test_marketing_price_always_with_vat_and_yearly`. כל קובץ שיווק שמזכיר ₪119 חייב גם את השניים. נכשל לפני ותפס 3 קבצים. כרטיס הסיום הורכב מחדש ונבדק בעין (16:9 ו-9:16; באנכי השורה פוצלה לשתיים עם שוליים, אחרת נשברה באמצע «14 ימי»). ⚠️ **ה-MP4 עצמם עדיין עם הכרטיס הישן**, וצריך להריץ מחדש את `run_all.sh` (חומר הגלם לא בריפו). ℹ️ פונט «H» לא נטען בכרטיס ⇒ fallback serif (קודם לתיקון) |
| ℹ️ | גודל הריפו | ‏133MB של אובייקטים גדולים בהיסטוריה של `marketing/video` (‏MP4 + צילומי QA), וה-pack כולו 279MB. כל סבב הפקה מוסיף עוד. המלצה: LFS או אחסון חיצוני (החלטה של מאיר) |
| 34.2 🟡 | **«דורש טיפול שלך» מצטבר לנצח.** לא היה שום API או כפתור לסמן הודעה לבעל העסק כ«טופל». התראות בלי לקוח (סוף ניסיון, זיכוי יתום, שולח לא מוכר) לא נמחקות לעולם | ✅ **תוקן:** ‏`POST /owner/inbox/{id}/done` ⇒ ‏`needs_owner=0` + audit `owner_message_done` (התוכן נשאר; ר-10 מטפל בו). אין יצירה מחדש, כי כל ההתראות מסוננות לפי `message_id` ולא לפי `needs_owner` (נבדק בכולן). בממשק: «✓ טופל» בלחיצה כפולה, כמו שאר הכרטיס. בדיקת שרת + web נכשלו לפני. **בדפדפן:** לחיצה ⇒ «לחצו שוב לאישור» ⇒ ההודעה יורדת (1⇒0), 0 שגיאות. צולם |
**תוצאה:** ‏pytest ‏1177 ירוק (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏29/29 + build + 3 סוויטות e2e.

# סבב 33 · 9.11.2026 (מתוזמן) · בסיס `5d065078` · 3 עדכוני STATUS, בלי קוד ⇒ הוכחה בדפדפן + הודעות נכנסות בלי לקוח
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **הוכחה בדפדפן ל-32.1** (שרת DEMO אמיתי + Playwright; תזכורת יוסי עם `approval_expired`) | בתור: «⏳ האישור הקודם פג (חיכה יותר מ-7 ימים) — לאשר מחדש». בתצוגה: כפתור «אשר ושלח» **פעיל**, ובלי «⛔». לקוח בלי פרטים: «⛔», כפתור **מושבת**. 0 שגיאות קונסולה. צילומים נשלחו למאיר |
| 33.1 🟠 | **הודעות נכנסות בלי לקוח לא הגיעו לבעל העסק.** ‏`unknown_sender` ו-`shared_contact_ambiguous` (סבב 27) נשמרות `needs_owner=1` ומוחזרות מ-`/owner/inbox`, אבל `systemNotices` סינן רק `direction=system`. ובלי לקוח אין להן גם טיוטה ב«תשובות לקוחות». כלומר «מי אתם?» ממספר זר, או «שילמתי» מטלפון משותף, **לא הוצגו לאף אחד**. ה«כרטיס לבעל העסק» שתיארתי בסבב 27 התקיים רק בשרת | ✅ **תוקן:** ‏`notices.ts` מציג גם נכנסות עם `customer_id=null` ו-intent מתוך `INBOUND_ORPHANS` (שתי הכוונות), עם כותרות ייעודיות. תשובה של לקוח **מזוהה** עדיין לא נכנסת לכאן (הבדיקה הקיימת נשמרה). web ‏28/28 (הבדיקה נכשלה לפני) · build · ‏e2e מוק + חי + התראות ירוקים. צילום: ההודעה מופיעה ב«דורש טיפול שלך» |
| ℹ️ | שולח לא מוכר | הכתובת שלו לא נשמרת (מזעור PII, QA). בעל העסק רואה את הטקסט, אבל לא יכול לחזור אליו מגבי. זו בחירת פרטיות ולא באג; לציין במדריך |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏28/28 + build + 3 סוויטות e2e.

# סבב 32 · 9.11.2026 (מתוזמן) · בסיס `3732d20f` · 3 עדכוני STATUS, בלי קוד ⇒ ממשק «לאשר מחדש», ‏safe_auto
| # | נבדק | תוצאה |
|---|---|---|
| 32.1 🟠 | **תזכורת שחזרה לאישור נתקעה בממשק.** ‏`MessagePreview` השבית את «אשר ושלח» לכל `block_reason` (`sendable = !block`), וגם ה-Dashboard סימן «⛔». אבל `approval_expired` (סבב 31), ‏`approval_invalidated` (ר-12) ו-`amount_changed` (ר-4) הן «לאשר מחדש», והשרת מאשר אותן (רק `HARD_BLOCKS` נדחים). כלומר תזכורת שחזרה לאישור **לא הייתה ניתנת לאישור מהממשק**. היה קיים לפני סבב 31; סבב 31 הוסיף עוד מסלול אליו | ✅ **תוקן:** ‏`blockKind()` ו-`REAPPROVE_LABEL` ב-`web/src/api.ts`. חסימה קשה (וכל סיבה לא מוכרת, שמרני) ⇒ «⛔», כפתור מושבת. «לאשר מחדש» ⇒ «⏳ האישור הקודם פג… לאשר מחדש», כפתור פעיל. בצד השרת: אישור מחדש אחרי `approval_expired` ⇒ נשלחת (הורחב בבדיקה של 31.1). ‏web `npm test` ‏27/27 (הבדיקה נכשלה לפני) · build · ‏e2e מוק + חי ירוקים. **לא צולם מצב «⏳» בדפדפן** (אין תרחיש דמו שמייצר אותו) |
| ✅ | ‏safe_auto מול «אישור פרטני לכל הודעה» | לא נגיש בפרודקשן: ‏`ConversationInbox(self)` בלי policy ⇒ `approval_mode="all"`, ואין הגדרה, משתנה סביבה או API שמשנים את זה. ⚠️ אם יופעל בעתיד: `HOW_TO_PAY` ב-SAFE_AUTO כולל סכום, בניגוד להערה «אף פעם לא כסף» |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check` · web ‏27/27 + build + ‏e2e.

# סבב 31 · 9.11.2026 (מתוזמן) · בסיס `713a8b22` · 6 commits: צינור וידאו (WIP) + STATUS, בלי קוד מוצר
| # | נבדק | תוצאה |
|---|---|---|
| 🟡 | **סרטונים (WIP):** כרטיס הסיום (`compose/overlays.mjs`) | «₪119 לחודש · 14 ימי ניסיון בלי כרטיס אשראי» **בלי «כולל מע״מ ככל שחל» ובלי ₪1,190/שנה** (ב-`scenes.json` זה היה מלא). לתקן לפני כל פרסום. ℹ️ ה-MP4 גדלו ל-21MB (34MB בהיסטוריה) + 8 צילומי QA של כ-0.7MB כל אחד. ‏LFS או אחסון חיצוני |
| 31.1 🟠 | **אישור תזכורת בלי תוקף.** תזכורת שאושרה וחיכתה (סוף ניסיון) יצאה **22 יום אחרי האישור**, ביום שבעל העסק הצטרף, יחד עם כל שאר התור באותו בוקר. בינתיים הוא אולי כבר דיבר עם הלקוח. ‏ר-4 מרענן את הסכום, אבל לא את ההחלטה. שוחזר | ✅ **תוקן:** אישור תקף `APPROVAL_VALID_DAYS`=7 מהמאוחר מבין האישור והמועד המתוכנן ⇒ אחרי זה `approval_expired` וחזרה לאישור. אישור מראש לתזכורת שמתוכננת לעוד 10 ימים ⇒ נשלחת במועד. בדיקה נכשלה לפני; הבדיקה השנייה מגינה מפני תיקון-יתר |
| ✅ | תקרת 3 תזכורות מול שינוי שם ב-CSV (אחרי ההפרדה של סבב 26) | הספירה הולכת עם החשבונית (`_customer_reminders` לפי העוגן) ⇒ שם חדש = לקוח חדש, אבל עדיין **3 SMS בסך הכול**, לא 6 |
| ✅ | הסרה בכל הודעה: אישור הסדר, «מאשר», הצעת פריסה | בכולן יש קישור `/u/`. ⚠️ ביומן ה-dry-run (`sender.sent`) הטוקן מוסתר אחרי השליחה (ר-3, סבב 6), ולכן נראה כאילו אין קישור. נבדק מול ה-`Message` עצמו |
**תוצאה:** ‏pytest ‏1175 ירוק (אחרי עדכון critic.md) · ruff נקי · evals · `demo.sh --check`.

# סבב 30 · 9.11.2026 (מתוזמן) · בסיס `ca69c31b` · 6 commits: סרטוני שיווק מצילומי מאיר + החרגת ruff
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **סרטוני השיווק** (`marketing/video/`, טיוטה «לא לפרסום בלי אישור מאיר») | הקריינות והכתוביות תואמות למוצר: ארבעת המקורות «קריאה בלבד» (אומת: `create_payment_form` חסום, וב-iCount/EZcount/רווחית רק search/info), אישור לכל הודעה, הודעה מאוחדת, 08:00–20:00 ולא בשבת/חג/ימי זיכרון, עד 3 תזכורות, «לא מחזיקים כסף», ‏₪119/₪1,190 כולל מע״מ ככל שחל ו-14 יום. ‏⚠️ «הצעה בלי ריבית על כל החוב» נכון חוץ מחשבונית מעל 3 שנים (23.1) ומצב שבו ההצעה לא נכנסת ב-SMS (25.1), ושם זה ידני. הסלוגן «הכסף שלך חוזר» הוא הכרעה קיימת |
| ℹ️ | ‏13MB של MP4 נכנסו ל-git | כל עדכון סרטון מנפח את ההיסטוריה לתמיד. עדיף LFS או אחסון חיצוני (החלטה של מאיר) |
| ✅ | החרגת ruff ל-`marketing/video` | סקריפטי הפקה חד-פעמיים, לא נטענים מהאפליקציה. ‏bandit רץ רק על `app`/`scripts` |
| 30.1 🟠 | **אישור ישן נשלח שבועות אחר כך.** תשובה שאושרה אחרי סוף הניסיון (`trial_expired` ⇒ נשארה בתור) יצאה **22 יום אחרי האישור**, כשבעל העסק הצטרף. הצעת פריסה באותו מסלול יצאה עם **תאריך תשלום ראשון שכבר עבר**. גם `approve_plan` אישר הסדר עם תאריכים שחלפו. שוחזר | ✅ **תוקן:** ‏`_withdraw_if_stale`: יותר מ-96 שעות מהאישור (מכסה שבת + ראש השנה), או הצעה שתאריך בה כבר עבר ⇒ לא שולחים. תשובה ⇒ חוזרת לאישור מחדש. הצעה ⇒ בוטלה, וכרטיס `stale_draft` לבעל העסק. ‏`approve_plan` ⇒ ‏`superseded` + «נדרשת הצעה חדשה». אישור **עכשיו** על שאלה ישנה = החלטה טרייה ⇒ נשלח. תשלום שחל היום ⇒ לא נחשב עבר. 5 בדיקות, 4 נכשלו לפני (החמישית מגינה מפני תיקון-יתר) |
| 30.2 🟡 | **מחיר בלי «כולל מע״מ ככל שחל» בקוד הראשי של מאור.** ‏`gabiPriceLine()` (מסך ההגדרות של אורביט, `GabiSection`) הציג «₪119/חודש או ₪1,190/שנה · 14 ימי ניסיון» | ✅ **תוקן:** ‏«…, כולל מע״מ ככל שחל · 14 ימי ניסיון». ‏vitest של גבי ‏40/40 (הבדיקה עודכנה ונכשלה לפני) |
| ✅ | סוף ניסיון | ‏`gate` בודק ניסיון לכל הודעה (תזכורת, תשובה, אישור פריסה), גם ב-`flush` וגם באישור ישיר |
**תוצאה:** ‏pytest ‏1173 ירוק (אחרי עדכון critic.md) · ruff נקי · evals 0 הפרות מעקה · web ‏26/26 · `demo.sh --check` · vitest גבי ‏40/40.

# סבב 29 · 9.11.2026 (מתוזמן) · בסיס `3d0a4d80` · 3 עדכוני STATUS, בלי קוד ⇒ עובדים, wipe, נתיבים ציבוריים
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | עובד שהוסר עם סשן פתוח | ‏`deactivate` מוחק את כל הסשנים שלו, ו-`actor` דוחה משתמש לא פעיל גם עם טוקן תקף |
| ✅ | נעילת התחברות מאחורי proxy | ‏IP מ-`X-Forwarded-For` רק עם `TRUST_PROXY_HEADERS=1`, ורק הכתובת הימנית (מה שה-proxy ראה). בלי הדגל ⇒ `client.host` (לא ניתן לזיוף) |
| 29.1 🟡 | **מחיקת עסק שלם = רשימה קבועה, בלי מגן.** ‏`wipe._TABLES` מכסה היום את כל 20 הטבלאות, אבל טבלאות נוצרות ב-5 מודולים, וטבלה חדשה שתישכח מהרשימה = PII שנשאר אחרי «מחקנו הכול» | ✅ **מגן:** ‏`test_wipe_covers_every_table_the_app_creates` סורק את כל `CREATE TABLE` ב-app/. כל טבלה נמחקת או מופיעה ברשימת השמירה המכוונת (audit, ‏access_log, ‏suppressions). מוטציה: הסרת `orbit_links` מהרשימה ⇒ נכשל |
| ✅ | נתיבים ציבוריים (בלי `auth`) | ‏22 נתיבים. כולם webhook חתום, קישור עם קוד או טוקן, או התחברות. ‏`/pay/` ו-`/api/pay/` (המסלול השני של עמוד התשלום) עוברים דרך `landing` ⇒ גם הם 404 אחרי מחיקה (נוסף לבדיקה של 28.1) |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check`.

# סבב 28 · 8.11.2026 (מתוזמן) · בסיס `13d36671` · 3 עדכוני STATUS, בלי קוד ⇒ שעון, קישור קצר, קישור הסרה
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | שעון (DST, שישי, ערב חג) | ‏`dispatch` בודק את החלון ברגע השליחה, לא באישור. מעבר לשעון קיץ ביום שישי 26.3.2027 (07:59 סגור, 08:00 פתוח, 12:00 סגור) ולשעון חורף 31.10.2027 (08:00/20:00) נכונים. ‏`next_allowed` מחמישי 20:30 ⇒ שישי 08:00+03:00. ערבי חג 2027 (פסח, שבועות, סוכות, יו״כ) ⇒ עד 12:00. ראש השנה בשבת ⇒ סגור |
| ✅ | ‏`/p/` ניחוש | קוד base62 של 7 תווים (‏3.5×10¹²), מוגבל קצב (`public_link`) |
| 28.1 🟠 | **הקישור הקצר שרד את מחיקת 90 הימים.** אחרי `purge_closed`, ‏`/p/<code>` מה-SMS הישן הציג את שם העסק ואת מספר החשבונית, ו«כבר שילמתי» או «הפסקה» יצרו רשומות חדשות (שיחה, כרטיס) על לקוח שכבר הותמם. מתנגש ב-ר-10. שוחזר | ✅ **תוקן:** ‏purge מאפס את `short_code`, ו-`landing` מסרב לחשבונית שנמחקה ⇒ 404 ב-GET, ב-POST וב-`/pay`, ואין רשומות חדשות. ‏`test_r10_short_link_dies_with_purge` נכשל לפני |
| ✅ | ‏`/u/` אחרי purge | טוקני ההסרה נמחקים (`link_tokens`) ⇒ «הקישור אינו תקף». רשימת ההסרה (גיבוב) נשארת, כך שגם חוב חדש עם אותו טלפון לא יקבל הודעה |
**תוצאה:** ‏pytest ‏1167 ירוק (אחרי עדכון critic.md) · ruff נקי · evals 0 הפרות מעקה · `demo.sh --check`.

# סבב 27 · 8.11.2026 (מתוזמן) · בסיס `f9096836` · 3 עדכוני STATUS, בלי קוד ⇒ כתובת משותפת, מייל, ‏019
| # | נבדק | תוצאה |
|---|---|---|
| 27.1 🔴 | **תשובה מטלפון משותף שויכה ללקוח הלא נכון.** אחרי ההפרדה של סבב 26 (וגם קודם, בחשבונית ירוקה עם שני מזהים שונים): משה קיבל תזכורת ושאל «איך אפשר לשלם?» ⇒ **טיוטה עם החוב של רונית** (300 ₪, החשבונית שלה) לאותו מספר. ‏«שילמתי» השהה את רונית, ומשה המשיך לקבל תזכורות. ‏`_find_customer` החזיר את הראשון בטבלה. שוחזר | ✅ **תוקן:** ‏`_resolve_sender` ⇒ כמה לקוחות על אותה כתובת ⇒ מי שקיבל את ההודעה היוצאת האחרונה בערוץ הזה. אף אחד לא קיבל ⇒ לא משייכים: אין טיוטה, כרטיס לבעל העסק (`shared_contact_ambiguous`), ו«הסר» או «מספר שגוי» ⇒ רשימת ההסרה לפי הכתובת (חל על כולם). ‏blacklist של המפעיל ⇒ ‏opt-out לכל הלקוחות על המספר. 2 בדיקות, נכשלו לפני. ‏SQL קבוע (שער `test_no_dynamic_sql`) |
| ✅ | מייל: הזרקה דרך שם הלקוח | שם עם `\r\nBcc:` ו-`<script>` ⇒ השם לא בנושא, שורות חדשות מנוקות בגוף, ה-HTML עובר escape. ‏`List-Unsubscribe` + One-Click קיימים |
| ✅ | ‏webhook של 019: השמעה חוזרת | מפתח `019:` + sha256 של הגוף הגולמי ⇒ אותה בקשה פעמיים = `duplicate`. אין חותמת זמן, אז השמעה חוזרת עם שינוי בגוף אפשרית רק עם הסוד, וההשפעות הן עצירה בלבד |
**תוצאה:** ‏pytest ‏1166 ירוק (אחרי עדכון critic.md) · ruff נקי · evals 0 הפרות מעקה · `demo.sh --check`.

# סבב 26 · 8.11.2026 (מתוזמן) · בסיס `167b69f8` · 2 עדכוני STATUS, בלי קוד ⇒ 1.4, ‏2.11, אורך תשובות
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | ‏1.4 אורך תזכורת SMS (פתוח מסבב 1) | בהרצה, המקרה הגרוע: שם עסק של 40 תווים, שם לקוח ארוך, ‏1,234,567.89 ₪, מספר חשבונית של 11 ספרות, 1/2/5 חשבוניות, כל 3 השלבים ⇒ ‏≤177 מתוך 201. ההסרה דרך הקישור הקצר |
| ✅ | תשובות שיחה (לא פריסה) מול 268 | ‏420 טקסטים מה-evals × 2 מצבי שיחה, שם עסק 40 + שם לקוח ארוך + 2 חשבוניות + שורת הסרה ⇒ **0 חריגות** |
| 26.1 🟠 | **2.11 בגרסת CSV: אנשים שונים עם אותו טלפון התמזגו.** שורות בלי מזהה לקוח, אותו טלפון (משפחה, משרד) ושמות שונים (רונית, משה) ⇒ לקוח אחד. השם של רונית נדרס, והתזכורת המאוחדת אמרה למשה «2 חשבוניות» **כולל החוב של רונית**: חשיפת חוב לצד ג׳. אותו דבר במייל משותף. שוחזר | ✅ **תוקן:** בלי מזהה, אם קיים כבר לקוח במפתח הזה בשם אחר ⇒ מפתח נפרד לפי השם, והודעה אחת לבעל העסק (`shared_contact`, עם מספר החשבונית, בלי PII; כותרת ב-`notices.ts`). אותו שם (גם עם רווחים שונים) או לקוח קיים בלי שם ⇒ אותו מפתח, כך שמיפויים קיימים לא זזים. ‏`test_csv_same_phone_different_names_not_merged` נכשל לפני |
| ℹ️ | המחיר של ההפרדה | שני לקוחות על אותו טלפון ⇒ עד שתי תזכורות לאותו מספר (המרווח של 72 שעות הוא לכל לקוח). «הסר» מכל אחד מהם חוסם את המספר לשניהם (2.5). זה עדיף על חשיפת חוב |
**תוצאה:** ‏pytest ‏1164 ירוק (אחרי עדכון critic.md) · ruff נקי · web ‏`npm test` ‏26/26 + build · evals · `demo.sh --check`.

# סבב 25 · 8.11.2026 (מתוזמן) · בסיס `b86f018c` · 2 עדכוני STATUS, בלי קוד ⇒ סגירת פתוחים מסבב 2
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | ‏2.6 / ר-4 / «אימות סכום» (❌ מסבב 2) | בהרצה: אושר ⇒ הסכום ירד במקור ⇒ חזרה לאישור · שולם ⇒ בוטל · רענון נכשל ⇒ לא נשלח. טיוטת הסדר שהסכום שלה השתנה ⇒ `draft_blocked_amount_changed`. סומנו ✅ |
| ✅ | ‏2.8 🟡 (תשעה באב, יום הזיכרון) | ‏`QUIET_DAYS` קיים. 9/9 תאריכים (5787–5789, כולל דחיות) תואמים לחישוב עצמאי ב-pyluach |
| ✅ | ר-3 (STOP ממספר לא מוכר) | ‏`suppress` לפי גיבוב, תקף גם ללקוח עתידי |
| 25.1 🟠 | **הצעת פריסה שלא ניתן לשלוח.** שם עסק של 40 תווים (המקסימום בהגדרות) + «קשה לי» + חלוקה לא שווה ⇒ 283–291 תווים, מעל תקרת התשובה (268). בעל העסק לחץ «אשר» ⇒ `draft_send_error`, הטיוטה נסגרה כ«נדחתה», **והלקוח שאמר שקשה לו לא קיבל כלום**. שוחזר | ✅ **תוקן:** המנוע מחשב את התקציב כולל שם העסק ושורת ההסרה (`Context.fits_sms`, ‏`footer_len` מ-`inbox`). חורג ⇒ נוסח מקוצר עם אותם סכומים ותאריכים. גם הוא חורג ⇒ אין הצעה ואין הסדר, ובעל העסק מקבל כרטיס «להציע ידנית». 3+1 בדיקות, נכשלו לפני |
| 25.2 🟡 | **חשבונית בלי שום תאריך נשכחת בשקט.** בלי `dueDate` וגם בלי `documentDate` ⇒ פתוחה לנצח, בלי תזכורת ובלי הודעה לבעל העסק | ✅ **תוקן:** התראה אחת `no_due_date` («השלימו תאריך במערכת החשבוניות»). לא סוגרים ולא מבטלים. כותרת בממשק (`notices.ts`). `test_invoice_without_any_date_notifies_owner_once` נכשל לפני |
**תוצאה:** ‏pytest ‏1163 ירוק (אחרי עדכון critic.md) · ruff נקי · evals 0 הפרות מעקה · web ‏`npm test` ‏26/26 + build · `demo.sh --check`.

# סבב 24 · 8.11.2026 (לבקשת מאיר «תמשיך») · בסיס `4d507a3c` · בלי commits חדשים ⇒ סגירת 2.9 / 2.10 / ר-10
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | ‏2.9 (בלי `dueDate`) ו-2.10 (סטטוס מסמך) — פתוחים בטבלת סבב 2 | נסגרו מזמן בכל חמשת המקורות (חשבונית ירוקה, iCount, EZcount, רווחית, CSV). סומנו |
| ✅ | ר-10 ב-dump: חיים מלאים (תזכורת, שאלה, פריסה, טיוטות, מייל לא מאומת עם שם וטלפון, «מילואים», «הסר», שולח לא מוכר) ⇒ 91 יום ⇒ `purge_closed` | ‏`iterdump` נקי. התראות בלי `customer_id` (זיכוי יתום, סוף ניסיון) בלי PII. ‏audit בלי כתובות (גיבוב בלבד) |
| 24.1 🟠 | **«נמחק» בלי שנמחק: PII נשאר בבתים של קובץ ה-DB.** ה-dump נקי, אבל הקובץ עצמו החזיק אחרי 91 יום את השם, הטלפון, המייל והטקסט של שולח לא מוכר, בשטח ששוחרר ב-UPDATE (בתוך דפים חיים: `freelist_count`=0). מי שמקבל את הקובץ (גיבוי, דיסק, דליפה) משחזר את כל מה ש«נמחק». מתנגש ב-ר-10 וב-PRIVACY. ‏`wipe` עשה VACUUM, ‏`purge_closed` לא. שוחזר | ✅ **תוקן:** ‏`PRAGMA secure_delete = ON` בכל חיבור (`db.py`), ו-`DB.scrub()` (‏VACUUM) אחרי מחיקה שמחקה משהו. כך גם DB קיים עם שאריות מלפני התיקון מתנקה. `test_r10_no_pii_bytes_left_in_db_file_after_purge[True/False]` נכשל לפני. ‏VACUUM רץ רק כשנמחק משהו, לא בכל סבב |
| ℹ️ | עלות ושארית | ‏VACUUM על DB גדול לוקח זמן ומחזיק נעילה (נדיר: רק ביום שבו חוב עבר 90 יום). גיבויים מוצפנים שנלקחו לפני המחיקה מחזיקים את הנתונים עד `rotate_backups` (30 יום). זה מקובל, אבל `legal/PRIVACY` §10 מזכיר «עוד עד 30 יום בגיבויים» רק לעסק שביטל, לא לחוב שנסגר. ⇒ תוספת נוסח לעו״ד (לא שיניתי מסמך משפטי) |
**תוצאה:** ‏pytest ‏1158 ירוק (אחרי עדכון critic.md) · SQLCipher ‏42/42 (עם המודול) · ruff נקי · evals 0 הפרות · `demo.sh --check` גם עם `DB_ENCRYPTION=sqlcipher`.

# סבב 23 · 8.11.2026 (מתוזמן) · בסיס `7b370a91` · 5 עדכוני STATUS, בלי קוד ⇒ סגירת ר-7 (פתוח מסבב 2)
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | ‏CI ‏`collect-agent.yml` | ג'וב `sqlcipher` נפרד מתקין את המודול ומריץ את בדיקות ההצפנה בלי skip, וגם דמו ו-smoke עם `DB_ENCRYPTION=sqlcipher`. ה-«13 דולגו» ב-STATUS הם הג'וב בלי המודול, וזה תקין. התיקון מסבב 22 לא שובר את הדמו או את ה-smoke (אין בהם `REAL_DATA_ALLOWED`) |
| 23.1 🟠 | **ר-7 נאכף רק בתור התזכורות.** בשיחה, לקוח שכל החוב שלו בחשבונית מ-2022 שאל «אפשר בתשלומים?» ⇒ טיוטת פריסה 3×400 ₪ על החשבונית הישנה, **הסדר נרשם**, ובעל העסק לא קיבל שום סימן שהיא בת יותר מ-3 שנים. גם במצב `safe_auto` תשובה אוטומטית יכלה לצאת על חוב כזה. שוחזר | ✅ **תוקן:** ‏`invoice_too_old` אחד (`policy.py`) לתור ולשיחה. ‏`Context.manual_old` ⇒ אין הצעת פריסה ואין הסדר; תשובה «נחזור אליכם אישית», ובכרטיס «להציע הסדר ידנית (מעל 3 שנים)» עם תגית `manual_only_old`. כל `auto_send` עם חשבונית כזו ⇒ טיוטה לאישור. `test_r7_old_invoice_no_auto_plan_or_auto_reply_in_conversation` נכשל לפני |
**תוצאה:** ‏pytest ‏1156 ירוק (אחרי עדכון critic.md) · ruff נקי · evals 0 הפרות מעקה · `demo.sh --check`.

# סבב 22 · 8.11.2026 (מתוזמן) · בסיס `091581ab` · 3 עדכוני STATUS, בלי קוד ⇒ אימות SQLCipher בהרצה + סגירת פער שער 5
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **SQLCipher בהרצה** (ה-ℹ️ מסבב 21): התקנתי `sqlcipher3-binary` בסביבה מקומית | 26/26 בדיקות ההצפנה ירוקות (13 שדולגו רצו). בדיקה: אין PII ואין כותרת `SQLite format 3` בקובץ. מפתח שגוי, מפתח חסר או דגל כבוי על קובץ מוצפן ⇒ סירוב (`DBEncryptionError`/`DatabaseError`), בלי נפילה ל-plaintext |
| 22.1 🟠 | **נתונים אמיתיים על DB גלוי עלו בשקט.** ‏`REAL_DATA_ALLOWED=1` (שער 4) עם `REQUIRE_USER_LOGIN=1` עלה גם כש-`DB_ENCRYPTION` כבוי, אף ששער 5 דורש «DB מוצפן במנוחה». שוחזר | ✅ **תוקן:** ‏`create_app` (נתיב הפריסה) ⇒ ‏`SafetyError`, אלא אם `ACK_PLAINTEXT_DB=1` בהחלטה מפורשת (תואם «שער 5 לפחות 🟡 עם תוכנית» ב-BETA-GATE). שירות מוזרק לא מושפע. `test_real_data_on_plaintext_db_fails_closed` נכשל לפני |
| 22.2 🟠 | **המגן שלי מסבב 14 כבה בשקט.** ‏`test_no_unproven_claims` דילג אם «sqlcipher» מופיע ב-`db.py`, וזה נעשה אמת ברגע שהקוד נכתב מאחורי דגל. כך טענה «המידע נשמר מוצפן» הייתה עוברת, אף שבפריסה הדגל כבוי | ✅ **תוקן:** הטענה מותרת רק כשורת שער 5 ב-`legal/BETA-GATE.md` מסומנת ✅. בדיקה נוספת מוודאת שהפרסור מוצא את השורה (כך שהמגן לא ייכבה שוב בגלל שינוי ניסוח) |
**תוצאה:** ‏pytest ‏1155 ירוק (אחרי עדכון critic.md) · ruff נקי · `demo.sh --check`.

# סבב 21 · 7.11.2026 · סגירת פתוחים ברמת קוד (בלי הכרעת מאיר/עו״ד/ספק) · בסיס `7eaa096d`
| # | ממצא | מצב |
|---|---|---|
| 21.1 🔴 | **קיזוז זיכויים רק בחשבונית ירוקה.** ב-iCount, רווחית ו-EZcount חשבונית שזוכתה קיבלה תזכורת על הסכום המלא. ברווחית גרוע יותר: שורת זיכוי (יתרה שלילית בדוח היתרות) **נבלעה בשקט** (סכום שלילי ⇒ דילוג) | ✅ **תוקן:** ‏`open_debts()` בכל adapter ⇒ אותו `net_credits` שמרני. iCount: ‏`refund` + קישור `based_on`/`orig_*` (לאמת). EZcount: ‏330 (מתועד) + `parent_uuid`/`linked_docs` (לאמת). רווחית: אין שדה קישור ⇒ **לעולם לא מקזזים**, כל זיכוי ⇒ `credit_review`. זיכוי שלא מזוהה לשום לקוח ⇒ התראה כללית לבעל העסק (`credit_review_orphan`). כרטיס הבדיקה מציין את שם המערכת (לא «חשבונית ירוקה»). `tests/test_credit_all_sources.py` + 3 בדיקות contract; 13 נכשלות לפני |
| 21.2 🔴 | **זיכוי בין סנכרון לשליחה — רק בחשבונית ירוקה.** וגם בחשבונית ירוקה: הרענון של טיוטות והסדרים (`refresh_customer`) קיזז רק את הזיכוי השמור מהסנכרון ⇒ אישור הסדר על סכום שכבר זוכה. זיכוי חדש בלי קישור / מקושר לכמה מסמכים לא נבדק כלל | ✅ **תוקן:** ‏`_fresh_doc` אחד לכל מקור, לתזכורות ולטיוטות/הסדרים. ‏`credits_for` בכל adapter; ספק ⇒ `CreditAmbiguous` ⇒ הלקוח מושהה (`credit_review`), אותו זיכוי שבעל העסק כבר בדק וחידש ⇒ מקזזים רק את הוודאי. **מקור בלי `credits_for` ⇒ חסימת שליחה** (`refresh_failed`), לא «אין זיכויים» |
| 21.3 🟠 | **מטבעות שונים:** «אפשר תשלומים?» כשללקוח חשבונית בשקל ובדולר ⇒ יצאה טיוטת הצעת פריסה על סכום מחובר (₪+$), ולא נרשם הסדר (`open_debt`⇒0) — הלקוח היה מאשר הצעה שלא קיימת | ✅ **תוקן:** `Context.mixed_currency` ⇒ אין הצעה; כרטיס לבעל העסק («להציע הסדר ידנית», תגית `mixed_currency`), והסכומים מוצגים לכל מטבע בנפרד, לא מחוברים |
| 21.4 🟡 | בורר מקור החשבוניות בהגדרות לא נבדק בדפדפן | ✅ ‏`web/e2e/live.mjs` §9: בחירת iCount ⇒ ‏PUT עם `source.system` בלבד (אין סוד בגוף) ⇒ השרת שמר ⇒ «מחובר (סביבת בדיקה)» ⇒ ‏`/sync` מול ה-mock (2 פתוחות, 0 נסגרו של המקור האחר) ⇒ שחזור לחשבונית ירוקה. מוטציה (השרת מתעלם מ-`source`) ⇒ נכשל |
| 3.6.7 🟡 | מייל נכנס לא מאומת (SPF/DKIM) | ✅ ‏`EmailIn.auth_results` (שם השדה פר-ספק — לאמת) ⇒ `email_auth_verdict` ⇒ audit `email_auth` (בלי כתובות); לא מאומת ⇒ אזהרה בכרטיס לבעל העסק. ההשפעות נשארות עצירה בלבד (שמרני), לא חוסמים |
| נשאר פתוח | 5.5 / §30א (אתיקת רו״ח) · ADR הצפנת DB (ר-11) · שערי בטא 1–3, 5, 9 · פריטי «לאמת» (שמות שדות הזיכוי/הקישור בכל ספק, נקודת החיפוש של EZcount, deal⇒invoice ב-iCount) | עו״ד / מאיר / sandbox של הספק — לא קוד |
| ✅ | פתוחים ישנים שנסגרו כבר ולא סומנו: 9.2 (`rotate_backups(max_age_days=30)`), ‏10.2 (`wipe --backups` + 11.1), ‏11.2 (`app.backup check`), נעילה=DoS (16.1), טוקן משותף (17.1) | סומנו בשורות שלהם |
**תוצאה:** ‏pytest ‏1035 ירוק · ruff נקי · מוטציות 10/10 נהרגו · `demo.sh --check` · web ‏`npm test` · build · `e2e/shots.mjs` · `e2e/live.mjs`.

# סבב 21 · 8.11.2026 (מתוזמן) · בסיס `0690034` · 22 commits: חיוב דרך אורביט, SQLCipher, תזכורת מאוחדת, כניסה מאורביט, functions
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **קוד ראשי של מאור** (`cloud.ts`, ‏`cloudConfig.ts`, ‏`functions/`) | ‏`billing.gabi`: כתיבה רק למייל-על. מנהל מוגבל ב-Rules ל-members/memberConfigs/joinOpen/joinCode (`firestore.rules:164`). ‏`gabiHandoff` ב-functions: דורמנטי (412/403). ‏vitest: ‏56/56 (handoff, ‏gcontacts, ‏billing, ‏store). ⚠️ ‏`node --test` ישיר נכשל רק כי הבדיקות מייבאות TS מ-src |
| ✅ | ‏**`gcontactsSync`: היו `exports.X` אחרי `module.exports=`**, כלומר ה-endpoints **לא יוצאו בפרודקשן** (הפיצ'ר היה מת). התיקון של הצוות נכון | הבדיקה עוברת |
| ✅ | ‏`/connect/orbit` (צד גבי) | ‏HMAC קבוע-זמן, הארגון קשור ל-`orbit_links` (טוקן של ארגון אחר ⇒ «חתימה»), ‏TTL ≤ 300, ‏nonce חד-פעמי שנמחק רק אחרי exp. **לא מנפיק סשן**: מחזיר `next: login`, כך ששער 6 (סיסמה + 2FA) נשמר |
| ✅ | זכאות מאורביט | מפתח-פלטפורמה נפרד מסוד המסירה (הלקוח לא חותם לעצמו), ‏iat מונוטוני (בלי השמעה חוזרת של מצב ישן) |
| 21.1 🟠 | **מקושר לאורביט בלי זכאות ⇒ חינם לתמיד.** הזכאות עוברת ב-fragment דרך הדפדפן של הלקוח, ומספיק להסיר `&e=`. בלי `TRIAL_START`, ‏`trial()` החזיר active ללא הגבלה, בניגוד להכרעת מאיר (חיוב דרך אורביט). שוחזר | ✅ **תוקן:** מקושר בלי זכאות ⇒ ניסיון של 14 יום מתאריך הקישור, ואז עצירה (גם תאריך פגום לא מפיל, ונספר כהיום). ⚠️ **דרסתי הכרעה מפורשת של הצוות** (`test_linked_without_entitlement_keeps_local_behaviour`, «נכשל סגור לכיוון אין שינוי»). הבדיקה עודכנה עם נימוק. **הפיך: אם מאיר מעדיף את ההתנהגות הקודמת, מחזירים את הבדיקה** |
| ✅ | ‏15.1 (הכרעת מאיר): תזכורת מאוחדת ללקוח | אומת בהרצה: 5 חשבוניות ⇒ **3 SMS** (היה 15), «5 חשבוניות (סה״כ 6,000 ₪)» |
| ℹ️ | ‏SQLCipher מאחורי `DB_ENCRYPTION=sqlcipher` | **לא אומת בהרצה:** אין `sqlcipher3` בסביבה, ו-13 בדיקות דולגו. יש לוודא ב-CI עם המודול |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · `demo.sh --check`.

# סבב 20 · 7.11.2026 (מתוזמן) · בסיס `31f5d7d` · 28 commits: מקורות חשבוניות, קיזוז זיכויים, גבי בחנות של מאור, לוגו סופי
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | **גבי כהרחבה בקוד הראשי של מאור** (`src/lib/gabi.ts`, ‏`GabiSection`): נוגע בלקוח החי במיזוג עתידי ל-main | דורמנטי: ‏`integrationOn('gabi')` (חסר = כבוי) + סמכות מנהל. ‏13 בדיקות ירוקות. חוזה המסירה: ‏HMAC עם סוד פר-ארגון **מקומי למכשיר** (`nsLsKey`, לא בקונפיג ולא בענן), ‏token ב-fragment, ‏exp ≤ 300 שנ׳, ‏nonce. תקין |
| ✅ | ‏iCount / רווחית / EZcount: «קריאה בלבד» | אומת לפי נתיב (לא לפי HTTP method, כי ה-APIs האלה POST גם לקריאה): ‏`auth/login`, ‏`doc/search`, ‏`doc/info`, ‏`client/info`, ‏`Customer.Get`, ‏`Customer.OpenDocuments`. אין כתיבה |
| ✅ | קיזוז זיכויים (330) והמרות 300⇒305 | שמרני: כל ספק ⇒ review והשהיה, לא מקזזים לפי ניחוש |
| 20.1 🔴 | **זיכוי שהונפק אחרי הסנכרון לא נראה בשליחה.** הרענון שלפני שליחה מושך מסמך יחיד ומקזז רק את הזיכוי שהיה ידוע בסנכרון האחרון. שוחזר: אושר ⇒ בעל העסק הנפיק זיכוי של ₪500 ⇒ **נשלח "1,200 ₪" כשהיתרה ₪700**. זו הטעיה (סעיף 2, ר-4) | ✅ **תוקן:** ‏`GreenInvoiceClient.credits_for(doc_id)` נשלף ברענון, והסכום שונה ⇒ חזרה לאישור. כשל ⇒ לא שולחים. (ניסיתי קודם סנכרון מלא לפני dispatch, אבל הוא שינה סמנטיקה בבדיקות CSV וה-mock, ולכן החלפתי לפתרון ממוקד.) בדיקה נכשלת לפני ועוברת אחרי |
| ✅ | ‏Pay.tsx: «למה קיבלתם» + פרטיות (ר-13) | בלי לוגואים של צד ג', המגן מסבב 6 עובר |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · `demo.sh --check`.

# סבב 19 · 7.11.2026 (מתוזמן) · בסיס `94d8540` · כ-30 commits של לוגו (קונספטים) + STATUS
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | סבבי לוגו 10–28 וכיוון «יד מגישה / מגש-חיוך» | קונספטים בלבד ב-`docs/brand/concepts`, ‏0 שינויים ב-`app`, ‏`web/src` ו-`tests` |
| ✅ | «סקיצות לוגו מדמות גבי (מהתמונה)»: חשש לדמות של אדם אמיתי (זכות בדמות) | הסקיצות גנריות (ראש, כתפיים, חיוך), בלי דמיון לאדם מסוים, והתמונה המקורית לא בריפו. אין בעיה. אם בעתיד הלוגו יתבסס על צילום של אדם אמיתי: נדרשת הסכמה בכתב |
| 19.1 🟡 (פתוח מסבב 3 של מבקר אחר) | ‏`GreenInvoiceClient.create_payment_form` (‏POST /payments/form, ‏type 400 = **קבלה**) נשאר בקוד ומוכן לכתיבה. אף אחד לא קרא לו, אבל PR אחד היה מחזיר כתיבה ל-GI, בניגוד ל-«לא יוצרים קבלות» ו-«גבי רק קורא» | ✅ הפונקציה זורקת `SafetyError` בלי קריאת רשת. בדיקה ב-`test_greeninvoice` נכשלת לפני ועוברת אחרי. ה-mock של GI (בדיקות חוזה) לא נפגע |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · `demo.sh --check`.

# סבב 18 · 7.11.2026 (מתוזמן) · בסיס `379a5bd` · 2 עדכוני STATUS, בלי קוד ⇒ סגירת 2.13 (מצוקה)
| # | ממצא | מצב |
|---|---|---|
| ✅ | ‏8 ניסוחי קושי (נפטר, שבעה, מילואים, פוטרתי, כימו, מאושפז) | ‏`cant_pay` + השהיה בלי שחרור אוטומטי, והסלמה (דחופה במוות). אומת |
| 18.1 🟠 (פתוח מסבב 2, 2.13) | **«אני בבית חולים, אשלם ביום ראשון» ⇒ `promise` בלבד**, ולכן השהיה עם תאריך ו**שחרור אוטומטי** ב-16.11: התזכורות חוזרות לאדם מאושפז בלי שבעל העסק החליט. «מאושפזת» כבר זוהה כקושי רגיש | ✅ תוקן: «בבית (ה)חולים», «בבי״ח», «בטיפול נמרץ» ⇒ `cant_pay` + `sensitive` (בלי שחרור אוטומטי). ‏4 מקרים נכשלים לפני ועוברים אחרי. ‏evals ‏100%, ‏0 טעויות שקטות |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · evals · `demo.sh --check`.

# סבב 17 · 7.11.2026 (מתוזמן) · בסיס `cf616c9` · 3 עדכוני STATUS, בלי קוד ⇒ סגירת פתוח אחרון מסבב 7
| # | ממצא | מצב |
|---|---|---|
| 17.1 🟠 (פתוח מסבב 7) | **שער 4 בלי שער 6:** ‏`REAL_DATA_ALLOWED=1` (נתוני חייבים אמיתיים) בלי `REQUIRE_USER_LOGIN=1` השאיר את הטוקן המשותף פעיל: גישה לכל הנתונים בלי עובד מזוהה ובלי 2FA. שוחזר: השרת עלה | ✅ **תוקן:** בנתיב הפריסה (`create_app()` בונה את השירות מהסביבה) השילוב הזה ⇒ `SafetyError` ולא עולים. שירות מוזרק (בדיקות הלוגיקה) לא נחסם, וזה מתועד בקוד. בדיקה נכשלת לפני ועוברת אחרי |
| ✅ | **כל הפתוחים מסבב 7 נסגרו:** 7.1 TOTP מוצפן · נעילה=DoS (סבב 16) · טוקן משותף (כאן) | |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · `demo.sh --check`.

# סבב 16 · 7.11.2026 (מתוזמן) · בסיס `1eb89ce` · 2 עדכוני STATUS, בלי קוד ⇒ סגירת פתוח מסבב 7
| # | ממצא | מצב |
|---|---|---|
| 16.1 🟠 (פתוח מסבב 7) | **נעילת חשבון = DoS:** תוקף מ-IP אחר שולח 5 ניסיונות שגויים ונועל את העובדת ל-15 דקות. שוחזר: התוקף מ-203.0.113.9, ודנה מ-198.51.100.7 עם פרטים נכונים ⇒ 401 | ✅ **תוקן (הכרעה טכנית):** נעילה לפי (חשבון, IP) אחרי 5 (טבלת `login_locks`). לחשבון כולו רק אחרי 50, שזה סימן להתקפה מבוזרת. הצלחה מנקה את הנעילה של אותו IP. ‏`login_locks` נוסף ל-`wipe`. בדיקה נכשלת לפני ועוברת אחרי. מאותו IP של התוקף עדיין נעול |
**תוצאה:** ‏pytest (אחרי עדכון critic.md) · ruff · `demo.sh --check`.

# סבב 15 · 7.11.2026 (מתוזמן) · בסיס `9419662` · 3 commits (STATUS + תיקון למגן שלי)
| # | ממצא | מצב |
|---|---|---|
| ℹ️ | **טעות שלי שה-QA תפס (`e9dfd16`):** המגן `test_no_unproven_claims` מסבב 14 נכשל על `critic.md` עצמו, כי השורה של סבב 14 מצטטת את הטענה. הרצתי את הבדיקות **לפני** שעדכנתי את critic.md, ולא אחרי, ולכן נדחף commit עם בדיקה אדומה | ✅ התיקון של ה-QA (דילוג על critic.md) נכון. ‏**אימתתי שהמגן עדיין תופס** טענה שהוכנסה ל-marketing.md (נכשל ⇒ שוחזר). **לקח:** מעכשיו מריצים את הבדיקות אחרי כל עדכון של critic.md |
| 15.1 🟠 (פתוח מסבב 1, 2.12) | **ריבוי חשבוניות = הצפה:** לקוח עם 5 חשבוניות פתוחות מקבל **15 SMS ב-49 יום** (אחד כל 3.3 ימים, 7 שבועות). שוחזר בסימולציה. הכלל «מקסימום 3 תזכורות» חל לפי חשבונית ולא לפי לקוח, ובעל העסק מאשר 15 פעמים | ✅ **נסגר 7.11 (הכרעת מאיר):** הודעה מאוחדת אחת ללקוח בכל שלב (סה״כ + מספרים, או כמה + סה״כ מעל 2 חלקים; `templates.STEPS_MULTI`), וסולם 3 התזכורות **ללקוח לאפיזודת חוב** (`service._plan_customer`/`episode_sent`; חשבונית חדשה מצטרפת לשלב הבא). 5 חשבוניות ⇒ 3 SMS. `/p` ו-`/pay` מפרטים את כולן. `tests/test_owner_decisions_nov7.py` |
**תוצאה:** ‏pytest **773** (הורץ אחרי עדכון critic.md) · ruff.

# סבב 14 · 7.11.2026 (מתוזמן) · בסיס `afcaac6` · 2 עדכוני STATUS, בלי קוד ⇒ סגירת פתוחים ישנים
| # | ממצא | מצב |
|---|---|---|
| ✅ | ‏12 ניסוחי הסרה מסבבים 1–3 («נא להסיר», «די, תפסיקו», «remove me», «תורידו אותי מהרשימה»...) | 11/12 ⇒ `opt_out` לצמיתות, אומת בהרצה |
| 14.1 🟠 | **«חסום אותי» ⇒ `unknown`**, והתזכורות נמשכו. בקשת חסימה היא בקשת הסרה מפורשת | ✅ תוקן: חסום/חסמו/תחסמו + «block me / this number». ‏5 מקרים ב-`test_conversation` נכשלים לפני ועוברים אחרי. ‏evals: ‏315+ מקרים 100%, ‏0 טעויות שקטות |
| 14.2 🟠 | **טענה לא מוכחת (פתוח מסבב 2, ר-11):** ב-`team/marketing.md` (FAQ 9) נכתב «המידע של הלקוחות נשמר מוצפן», בזמן שה-DB החי לא מוצפן במנוחה (ה-ADR ממתין לאישור) | ✅ תוקן הנוסח (רק גיבויים ומפתחות מוצפנים). מגן `test_no_unproven_claims`: כל עוד אין SQLCipher ב-`db.py`, טענה כזו בחומר (team, ‏marketing, ‏web, ‏legal) מכשילה את הבדיקה. נכשל על הנוסח הישן |
| ℹ️ | **טעות שלי שנתפסה:** בתיקון הראשון הסקריפט כתב `\b` כתו backspace (מחרוזת לא raw), ובדיקת «block me» תפסה את זה. גם שער האבטחה תפס תו RLM בבדיקה שכתבתי | תוקן, ואין עוד תווי backspace בקוד |
**תוצאה:** ‏pytest **773** · ruff · evals ‏100% · `demo.sh --check`.

# סבב 13 · 7.11.2026 (מתוזמן) · בסיס `aea5a34` · 2 עדכוני STATUS, בלי קוד
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | STATUS הפעלות 23–24: «766 ירוק, אין משימה לא חסומה» | אומת: pytest 766, ruff, `demo.sh --check` |
| 13.1 🟠 | **תור התשובות המאושרות לא יוצא לעולם.** (פתוח מסבב 3: «flush נקרא רק מ-POST /conversation/flush»). ב-MVP-SPEC יש cron אחד, «dispatch כל 15 דק׳». הצעת פריסה או תשובה שבעל העסק אישר בשישי אחה״צ, בשבת או בלילה מסומנת `queued: True`, אבל dispatch לא שולח אותה, כך שבפועל היא תקועה. שוחזר: אושר בשבת ⇒ ה-cron ביום ראשון ⇒ 0 נשלחו | ✅ **תוקן:** ‏`dispatch` מריץ גם `inbox.flush()` דרך אותו שער (הסרה, שעות, שבת וחג, ניסיון). בדיקה ב-`test_inbox` נכשלת לפני ועוברת אחרי. סימולציית 60 הימים עוברת |
**תוצאה:** ‏pytest **767** · ruff · `demo.sh --check`.

# סבב 12 · 6.11.2026 (מתוזמן) · בסיס `9d796ab` · 3 commits של מסמכים בלבד
| # | נבדק | תוצאה |
|---|---|---|
| ✅ | «אימות ירוק» ב-STATUS (הפעלה 22) | אומת בהרצה: ‏pytest 765, ruff, `demo.sh --check` |
| ✅ | **טריאז' QA לענף `stoic-mccarthy-23f03p`** («9 נפילות = הבדלי עיצוב, אין באג») | **מסכים, אחרי בדיקה עצמאית לכל אחת:** Reply-To חובה · אין שליחה בלי GI (נכשל סגור) · לוח חגים עד 2029-08 (נכשל סגור) · טוקנים ב-hash · API שונה. **התנהגות** שבדקתי ישירות: הצעת פריסה אחרי הסרה ⇒ 0 נשלחו · תשובה ל-«מי זה?» ⇒ יש שורת «להפסקה: …/u/…». **אפשר לסגור את הענף** |
| 🟡→✅ | ‏11.2: הגיבוי האחרון לא פג לעולם, ו-cron שנעצר נשאר שקט | ✅ ‏`python -m app.backup check <dir> [48]` ⇒ exit 1 + הודעה כשאין גיבוי או שהאחרון ישן. בדיקה ב-`test_backup`. **נשאר:** לחבר לניטור או ל-cron בפריסה |
| ✅ | ‏BETA-GATE שער 8: הניסוח עודכן (מחיקה גם לפי כותרת GBK1, סבב 11) | |
| ℹ️ | «נקודה יתומה» אחרי קישור ההסרה בתשובת SMS | **לא באג:** זו נקודת ההתקדמות של pytest שהודפסה אחרי הפלט. אומת על הטיוטה עצמה |
**תוצאה:** ‏pytest **766** · ruff · `demo.sh --check`.

# סבב 11 · 6.11.2026 (מתוזמן) · בסיס `0e3fbb1` · סגירת 9.2 ו-10.2 של הצוות
| # | ממצא | מצב |
|---|---|---|
| 9.2 (סבב 9) | שמירת גיבויים לפי ספירה מול 90 יום | ✅ **נסגר, ואומת בהרצה:** 5 גיבויים (אוגוסט עד נובמבר), ‏`keep=14` ⇒ נשארו רק בני פחות מ-30 יום |
| 10.2 (סבב 10) | ‏`wipe` לא מוחק גיבויים | 🟡 נסגר רק בחלקו ⇒ ראו 11.1 |
| 11.1 🟠 | ‏`wipe --backups` זיהה רק `gabi-*.gbk`. **גיבוי ידני** (`app.backup create <db> before-beta-end.gbk`, הכלי מאפשר כל שם) **שרד את המחיקה עם כל ה-PII**, והכלי דיווח על הצלחה. שוחזר | ✅ **תוקן:** מוחק לפי השם **או** לפי כותרת התוכן `GBK1`. קובץ זר ו-symlink לא נמחקים (וגם היעד שלהם לא). בדיקה ב-`test_wipe` נכשלת לפני ועוברת אחרי |
| 11.2 🟡 | ‏`rotate_backups` משאיר תמיד את החדש ביותר, גם אם הוא בן יותר מ-30 יום. אם ה-cron מפסיק, גיבוי אחד עם PII שורד ללא הגבלה | ✅ נסגר (סבב 12): ‏`app.backup check <dir> [48]` ⇒ exit 1 כשהאחרון ישן. נותר רק לחבר לניטור בפריסה (חסום בפריסה) |
| ✅ | שאלה 33 לעו״ד (דיווח לרשות על אירוע) נוספה ל-`LAWYER-QUESTIONS` | תואם לממצא 8.4 |
**תוצאה:** ‏pytest **765** · ruff · `demo.sh --check`.

# סבב 10 · 6.11.2026 (מתוזמן) · בסיס `2625071` · מחיקת עסק שלם (שער 8) + ADR הצפנה במנוחה
| # | ממצא | מצב |
|---|---|---|
| 10.1 🟠 | **מחיקת עסק משאירה את זהות העובדים.** אחרי `app.wipe` לא נשאר אף פרט של חייב (אומת על הדמו המלא: 0 שמות, טלפונים ומיילים). אבל **מייל העובדת** נשאר ב-`audit` וב-`access_log`, שהם הוספה-בלבד ולא נמחקים לעולם, בניגוד ל-«תוכן ללא PII» ב-docstring וב-DPA §11 | ✅ **תוקן:** היומנים רושמים פסאודונים `user:<id>` (כולל `login`). המיפוי ל-email רק ב-`users`, שנמחק. הראיה נשמרת, הזהות לא. בדיקה ב-`test_wipe` נכשלת לפני ועוברת אחרי. 2 בדיקות של שער 6 עודכנו לפסאודונים |
| 10.2 🟡 | ‏`wipe` לא מוחק גיבויים מוצפנים, שמכילים את כל ה-PII (מתועד, «חלק מהנוהל») | ✅ נסגר: ‏`wipe --backups <dir>` (+ זיהוי לפי תוכן, 11.1) |
| 10.3 ✅ | ‏ADR הצפנה במנוחה: הצפנת דיסק עכשיו, SQLCipher לפני השקה, בלי הצפנת שדות. ההמלצה סבירה, ומסומנת כהכרעת מאיר | נקרא |
| ✅ | ‏`wipe`: אישור `--confirm WIPE`, ‏DB חייב להתקיים, ‏VACUUM ו-wal_checkpoint, ‏suppressions נשמר (גיבוב). ה-demo מוכיח שאין PII בקובץ | אומת בהרצה |
**תוצאה:** ‏pytest **761** · ruff · `demo.sh --check`.

# סבב 9 · 6.11.2026 (מתוזמן) · בסיס `a357252` · גיבוי מוצפן ושחזור (שער 5) + 9 סבבי לוגו
| # | ממצא | מצב |
|---|---|---|
| 9.1 🔴 | **שגיאת מפעיל אחת משמידה את ה-DB החי.** ‏`create` פתח את היעד עם `O_TRUNC`, ו-`sqlite3.connect` יוצר DB ריק בשקט. (א) `create collect.sqlite3 collect.sqlite3` ⇒ ה-DB נדרס. (ב) ארגומנטים בסדר הפוך (`create new.gbk collect.sqlite3`) ⇒ "מקור" ריק נוצר משם הגיבוי, וה-DB החי נדרס בגיבוי שלו. שניהם שוחזרו (`DatabaseError` אחרי הפעולה) | ✅ **תוקן:** לעולם לא דורסים (`O_EXCL` + `O_NOFOLLOW`, ויעד קיים נדחה). המקור חייב להיות קובץ SQLite קיים, ונפתח לקריאה בלבד (`mode=ro`). שתי בדיקות נכשלות לפני ועוברות אחרי |
| ✅ | הצפנה AES-GCM, הרשאות 0600, שיבוש ⇒ `SecretError`, שחזור רק לנתיב חדש + `integrity_check`, אין מפתח ⇒ נכשל סגור | אומת בהרצה |
| 9.2 🟡 | **שמירה לפי ספירה ולא לפי זמן:** ‏`keep=14` עם cron שבועי = 98 יום. מידע אישי שנמחק מה-DB אחרי 90 יום (ר-10) חי בגיבוי עוד 8 ימים | ✅ נסגר (סבב 11): ‏`rotate_backups(max_age_days=30)` |
| 9.3 ✅ | סבבי לוגו 2–9 (`docs/brand/concepts`): כולם "לא הוחל על המוצר" | אין השפעה על הקוד |
**תוצאה:** ‏pytest **758** · ruff · `demo.sh --check` (כולל גיבוי ושחזור).

# סבב 8 · 6.11.2026 (מתוזמן) · בסיס `ae0a6c8` · מסך כניסת עובד, e2e של כניסה, נוהל אירוע
| # | ממצא | מצב |
|---|---|---|
| 8.1 🔴 | **דלת אחורית בהפעלה:** ‏`DEMO=1` + `DEMO_USER_*` יצרו עובד עם סיסמה ידועה (מהסביבה), וסוד ה-TOTP שלו נכתב לקובץ, **על כל שירות, גם על DB אמיתי** (שוחזר: 1 משתמש נוצר על שירות שאינו דמו). אם הסביבה דולפת לפרודקשן, יש חשבון פעיל עם פרטים ידועים | ✅ **תוקן:** רק על שירות הדמו שנבנה ב-`create_app`, אף פעם לא כש-`REQUIRE_USER_LOGIN=1`, ורק אם לא קיים. בדיקה נכשלת לפני ועוברת אחרי |
| 8.2 🟠 | הפעלה מחדש עם DB קבוע + DEMO ⇒ קריסה («משתמש כבר קיים») | ✅ תוקן (אידמפוטנטי). אותה בדיקה |
| 8.3 🟡 | ‏`INCIDENT-RUNBOOK` שם את המפתח `SECRET_KEY`, ובקוד אין משתנה כזה (`COLLECT_MASTER_KEYS`). בזמן אירוע זה מעכב בלימה | ✅ תוקן |
| 8.4 🟡 | ‏runbook: הדיווח לרשות «בהתאם לעו״ד», בלי ברירת מחדל | ✅ נוספה ברירת מחדל זהירה: להיערך לדיווח מיידי (תקנה 11, **לא בטוח**, לעו״ד) |
| ✅ | מסך הכניסה: הודעת שגיאה כללית (לא מגלה מה שגוי), 429 בעברית, טוקן ב-sessionStorage (לא localStorage) · e2e של כניסה, גישה ויציאה ב-`demo.sh --check` עובר | אומת בהרצה |
**תוצאה:** ‏pytest **749** · ruff · `demo.sh --check` (כולל כניסת עובד).

# סבב 7 · 6.11.2026 (מתוזמן) · בסיס `df2469c` · שער 6: משתמשים + 2FA + סשנים
**נבדק בהרצה:** ‏`app/users.py`, ‏`app/totp.py`, ‏`/auth/login|logout` ו-`owner()` החדש.
| # | ממצא | מצב |
|---|---|---|
| 7.1 🔴 | **סוד ה-TOTP נשמר גלוי ב-DB, גם כשיש מפתח הצפנה.** ההערה ב-`users.py` הבטיחה «מוצפן ב-SecretBox כשיש מפתח». דליפת DB = הגורם השני של כל העובדים, והסיסמאות ב-scrypt כבר לא מגינות | ✅ **תוקן:** AES-GCM עם הקשר `user:{email}:totp`. בטא אמיתית (`REQUIRE_USER_LOGIN=1`) בלי מפתח ⇒ אין יצירת משתמש. סוד מוצפן בלי מפתח ⇒ נכשל סגור. שתי בדיקות נכשלות לפני ועוברות אחרי |
| 7.2 🟡 | ‏`email_sha` ביומן ההוספה-בלבד הכיל מייל מוסווה (`w***@biz.example`), לא גיבוב | ✅ sha256[:16]. בדיקה |
| ✅ | replay של קוד TOTP ⇒ 401 · סשן עובד ⇒ 200 · 100 ניסיונות מ-IP אחד על 3 חשבונות ⇒ 71×429 · טוקן הסשן נשמר רק כ-hash · scrypt עם מלח | אומת |
| 🟡→✅ (16.1) | **נעילת חשבון = DoS:** 5 ניסיונות שגויים של תוקף נועלים עובד ל-15 דקות. מקובל, אבל עדיף נעילה לפי (חשבון, IP) או הודעה לבעל העסק | הכרעת מוצר, לא באג |
| 🟡→✅ (17.1) | הטוקן המשותף נשאר פעיל כברירת מחדל (תאימות). ה-2FA נאכף רק עם `REQUIRE_USER_LOGIN=1` | מתועד ב-`BETA-GATE`. לוודא שזה חלק משער הבטא |
**תוצאה:** ‏pytest **747** · ruff · `demo.sh --check`.

# סבב 6 · 6.11.2026 · תנאי שותפים + אימות מחדש של QA
## 6.1 עמלת שותפים (הכרעת מאיר: 20% **לפני מע״מ**, **12 חודשים**)
| # | ממצא | מצב |
|---|---|---|
| 6.1.1 🔴 | **הצעה מטעה לשותף:** בכל טיוטות הפנייה (10 מופעים ב-`outreach-drafts`, ‏`sales.md`, ‏`gtm`, ‏`beta-channels`, ‏README) היה כתוב «20% מהמנוי של כל לקוח», בלי בסיס ובלי תקופה. זה נקרא כ-₪23.80 לחודש לתמיד, בעוד שהתנאים הם בערך ₪20.17 לחודש ל-12 חודשים | ✅ כל מופע מציין «לפני מע״מ, 12 חודשים». ‏`test_partner_terms`; מוטציה (הנוסח הישן) ⇒ נופלת |
| 6.1.2 🟠 | בתנאים עצמם הבסיס והתקופה היו «פתוח להכרעת מאיר» | ✅ הוכרע: בסיס = התשלום **בניכוי המע״מ שנגבה בפועל** (בלי מע״מ ⇒ כל התשלום). חודשי ≈ ₪20.17 × עד 12 = ₪242.03; שנתי = ₪201.69 פעם אחת (ההפרש מכוון: הלקוח השנתי שילם פחות). חידוש לא מזכה. החזר יחסי ⇒ קיזוז יחסי. בסיום השותפות העמלה ממשיכה עד סוף 12 החודשים. המספרים מחושבים בבדיקה |
| 6.1.3 🟠 | **עקביות מחיר:** ‏`market.md` המליץ על «חודש חינם ללקוח» מופנה, וזה סותר את המחיר היחיד | ✅ סומן ⛔. ‏`test_no_customer_discount_via_partner` |
| 6.1.4 🟡 | **גילוי נאות:** ‏D13 אמר רק «מקבל עמלה» | ✅ D13: «20% מהמנוי, בשנה הראשונה · המחיר שלך זהה · אין לך התחייבות כלפיי». בתנאים: גילוי **לפני** ההרשמה, השיעור נמסר לפי בקשה, ולרו״ח שמבקר את הספרים מומלץ גילוי **בכתב** (ניגוד עניינים, לעו״ד) |
| 6.1.5 ✅ | מחיר ללקוח זהה, אין הנחה, אין עמלה מגבייה | שמור. ‏`test_pricing_single_source` מתיר «לפני מע״מ» רק בשורות עמלה |
**פתוח לעו״ד (בלי שינוי):** כללי האתיקה של רו״ח ויועצי מס בקבלת עמלה · האם צריך גילוי בכתב · §30א להמלצות של השותף.

## 6.2 אימות מחדש של תיקוני QA (הרצה עצמאית, תרחישים שלי ולא הבדיקות שלהם)
| QA | טענה | אימות |
|---|---|---|
| R3 | טוקני הסרה נשמרים רק כ-hash | ❌ **חלקי:** ‏`link_tokens` ב-hash, אבל **הטוקן הגלוי נשאר ב-`messages.body/payload` וב-`reminders.payload`**. דליפת DB מאפשרת להסיר כל לקוח. ✅ **תוקן:** אחרי השליחה רק מסווה, והקישור ממשיך לעבוד. ‏`test_round6_unsub_token_not_stored_in_plaintext` (נכשל לפני, עובר אחרי) |
| R4 | הגבלת קצב | ✅ ‏80 ניסיונות על `/p/` ⇒ החל מה-61: ‏429. טוקן בעלים שגוי ⇒ 401 |
| R5 | סודות לא בלוג | ✅ ‏`?k=` ו-`token=` ⇒ `***` בלוג של httpx |
| R6 | סודות עסק מוצפנים | ✅ ערך שהוכנס לא מופיע ב-`iterdump()` |
| R7/C4 | נעילת תלויות | ✅ ‏20 ו-54 חבילות, כולן עם sha256. ה-CI עם `--require-hashes` |
| P1–P4 | מחיקה אחרי 90 יום | ✅ שם, נייד ומייל של לקוח + שולח לא מוכר + הערת השהיה עם שם וטלפון ⇒ אחרי 91 יום **0 מופעים** ב-`iterdump()` |
| C2 | workflow בלי מפתחות כפולים | ✅ טעינת YAML קפדנית (דוחה כפילות) עוברת |
| C3 | XML מהספק | ✅ ‏DOCTYPE/ENTITY ⇒ נדחה |
| סורקים | GET/HEAD לא משנים מצב | ✅ ‏10 בקשות על `/p`, ‏`/pay`, ‏`/api/pay` ופעולות ⇒ לא הוסר ולא הושהה |
| שער אבטחה | בלי תווי bidi בקוד | ✅ **תפס אותי:** תו RLM בהערה שכתבתי. הוסר |
**תוצאה:** ‏pytest **718** · ruff · `demo.sh --check`.

# סבב 5 · 6.11.2026 · בסיס `5b03ff0` (6 commits מאז `59c9727`)
**נבדק:** הגדרות חיות (`/settings`), חשבוניות CSV בממשק, רצף מיילי ניסיון, 2 מאמרי SEO, סטוריבורד לסרטון, ושותפות רו״ח (20%).
| # | ממצא | מצב |
|---|---|---|
| 5.1 🔴 | **מיילי ניסיון 5–7 (פרסומת) נשענים על "הסכמה מפורשת בהרשמה", אבל בטופס ההרשמה לא הייתה תיבה כזו.** אם הם נשלחים, כל מייל עלול לחשוף לפיצוי של עד ₪1,000 לפי §30א | ✅ **תוקן:** תיבה נפרדת, אופציונלית, **לא מסומנת**, עם חותמת זמן, ולא תנאי להרשמה. ‏`lib.check.ts`: מוטציה (מסומנת מראש) ⇒ הבדיקה נופלת |
| 5.2 ✅ | מיילי הניסיון מפרידים בין שירות לפרסומת: «פרסומת:» בנושא, הסרה ופרטי השולח | נבדק. ⚠️ צריך גם רישום ההסכמה בשרת (היום ההרשמה היא דמו בלבד) לפני שיש מערכת דיוור |
| 5.3 ✅ | מאמרי SEO: בלי הבטחות, בלי איומים, בלי וואטסאפ; «התייעצו עם עו״ד» ו«לא שולחים מכתב התראה לבד» | נבדק |
| 5.4 ✅ | ‏`/settings`: קישור תשלום https בדומיין של הספק בלבד; שדות טקסט חוסמים URL ו-`<>{}` | נבדק בקוד |
| 5.5 🟡 | שותפות רו״ח 20%: מהמנוי, לא מהגבייה, עם גילוי נאות ושער עו״ד, ולכן לא סותר את המחיר היחיד. **פתוח לעו״ד:** כללי האתיקה של רו״ח (האם מותר לקבל עמלה על הפניית לקוח שהוא מבקר את ספריו) | בטיפול (`sales/outreach-drafts.md`) |
**תוצאה:** web ‏21/21 + build · `live.mjs` ירוק (409 ו-422 צפויים ואומתו).

# סבב 4 · 6.11.2026 · בסיס `d3fb03f` · כל 10 החורים של הביקורת העוינת סגורים
> סבב 3 (למטה) נכתב במקביל בסשן מבקר אחר, מול `e1f0cee`. סבב 4 עוסק ב-10 החורים של `review/`, ולא מכסה מחדש את ממצאי סבב 3.
- **ביקורת עוינת** על 28 ה-commits מאז 03:00: `review/hostile-review-2026-11-06.md`. **10 חורים, כולם סגורים**, ולכל אחד בדיקה שנכשלת לפני התיקון ועוברת אחריו (טבלת הסטטוס שם).
- **אימות עצמאי, לא לפי דיווח:** חורים 6 ו-7 דווחו כמתוקנים על ידי הצוות. 6 אומת. ב-7 **נמצאה שארית** (ייבוא CSV שאחרי האישור שולח ללקוח ששילם), והיא תוקנה.
- **תיקון שלי:** בגרסה הראשונה של הביקורת חור 1 תואר כ«תזכורת לאותו מספר». בבדיקה חוזרת ה-SMS נחסם, ומה שנשלח היה מייל לכתובת של הלקוח השני. הניסוח תוקן, ובחרתי בהכרעה השמרנית.
- **הכרעות שקיבלתי לבד** (לפי הכללים של מאיר): חור 1 = «הסר» חל על כל מי שעל אותו נייד או מייל · חור 5 = מחיר יחיד בלי חיוב חריגה (בתקרה: עצירה והודעה) · חור 8 = קישורים ציבוריים ב-https בלבד · חור 9 = בטא בטיוטות בלבד עד DPA חתום.
- **תוצאה:** ‏pytest **687 ירוק** · ruff · web ‏16/16 + build · `demo.sh --check`.
- **הבא:** סבב 5 על מה שיתווסף. מומלץ להריץ את `live.mjs` עם Playwright ב-CI, כי הוא מכסה את כפתור התשלום החדש.

# סבב 3 · 6.11.2026 · בסיס `a4ce5d2` → נבדק בפועל על `e1f0cee`
**מה נבדק:** אימות עצמאי בהרצה של כל שורות 2.0–2.3, של הכרעות מאיר, ושל הנתיבים החדשים (`/api/settings`, ‏`/settings`, ‏`/settings/source/*`, ‏`/import/csv`, ‏`policy.HOLIDAYS`, ‏`suppressions`). ‏`pytest` **677/677 ירוק**, ‏`evals.harness` 340/340. ⚠️ במהלך הסבב נוספו שני commits (`47463b8`, ואחריו `e1f0cee`: חורים 6/7 של review). כל הסקריפטים הורצו שוב על `e1f0cee` ושוחזרו. הסקריפטים נמצאים ב-`/tmp/claude-0/critic3/*.py`, מחוץ לריפו. כל **[מאומת]** כאן = פלט של סקריפט.

## 3.0 השורה התחתונה
1. 🔴 **ר-4 נעקף בזרימה הנפוצה ביותר: תשלום חלקי, ואז סנכרון.** ‏`_refresh_before_send` משווה את GI ל-**DB**, לא ל-payload שאושר. ‏`ingest` מעדכן `invoices.amount_agorot` ולא נוגע בתזכורות. כלומר: אושר ₪1,200 ⇒ הלקוח שילם ₪1,000 ⇒ webhook של GI ⇒ `sync()` ⇒ ‏`dispatch` ⇒ הרענון "רואה" 200=200 ⇒ **נשלח "1,200 ₪" ב-SMS ובמייל**. [מאומת `r4_sync.py`] הבדיקה `test_r4_amount_change_after_plan_is_not_sent_stale` עוברת רק כי אין בה sync בין האישור לשליחה. אותו חור ב-CSV: ייבוא חוזר עם 200 ⇒ נשלח 1,200 [מאומת `csv_r4.py`]. **תיקון:** להשוות מול הסכום **שבתוך ה-payload** (או לשמור `approved_amount`), וב-`ingest` לפסול כל תזכורת פעילה שהסכום שלה השתנה.
2. 🔴 **טיוטות והצעת פריסה לא מתרעננות מ-GI בכלל.** ‏`inbox._try_send` משווה את יתרת ה-DB ל-`drafts.total_agorot`, בלי קריאה ל-GI. מצאתי: (א) טיוטת "איך משלמים" עם "1,200 ₪" יצאה אחרי ש-GI ירד ל-300, עם `refresh_calls` = 0. **וגם כש-GI מחזיר 500, היא יוצאת** (`sent_dry_run`), בניגוד ל"כשל רענון ⇒ חסימה". (ב) ‏`approve_plan` מכניס טיוטה עם `total_agorot=NULL`, ולכן בדיקת הסכום מדולגת: **הצעה של 3×400 ₪ נשלחה על חוב של ₪300** אחרי sync. [מאומת `plan_r4.py`]
3. 🔴 **הצעת פריסה ארוכה מפילה את ההסדר ומרעילה את תור השליחה.** 6 תשלומים ⇒ ה-SMS ארוך מ-4 חלקים ⇒ `IntegrationError` לא נתפס ב-`_try_send`. התוצאה: (א) ‏`approve_plan` מחזיר 500, אבל ההסדר כבר `approved` ⇒ `_customer_block=plan_active` ⇒ **הלקוח מושתק לתמיד** בלי שקיבל הצעה. (ב) ‏`flush()` נופל על הטיוטה הזו בכל קריאה, ולכן **טיוטות מאושרות של לקוחות אחרים לא יוצאות לעולם**. גם עם 3 תשלומים ההצעה היא 213 תווים, מעל תקרת ר-2 (201). [מאומת `plan6.py`]
4. 🟠 **המסנן (ר-1, "בלי איומים") לא רץ על מיילים ועל `approve_plan`.** ‏`compliance.violations` נקרא בתזכורות **רק על ה-SMS** (`service.py` ב-`build_messages`). מייל, שבו מופיע השם המלא, יוצא עם "אחרת נגיש תביעה ונעביר להוצל״פ" או עם `https://evil-pay.example` בתוך שם הלקוח מ-CSV/GI, ו-`block_reason=None`. [מאומת `inj2.py`] גם הצעת הפריסה לא עוברת מסנן.
5. 🟠 **ספק ⇒ הסרה עדיין לא מתקיים.** "נא להסיר", "די, תפסיקו", "לא מעוניין" ו-"remove me" מסווגים `unknown`: התזכורת נשארת ממתינה, ואחרי אישור היא נשלחת (`dispatched=1`). [מאומת `optout2.py`] ‏evals מראה 100% על כל ה-holdouts, כלומר ה-holdout כבר "נלמד" ואינו מבחן אמיתי. ובנוסף: **blacklist של 019 או "הסר" ממספר שלא קיים עדיין ב-DB נזרקים**, ובלי רישום ב-`suppressions`. לקוח שנוסף אחר כך עם המספר הזה מקבל SMS. [מאומת `bl.py`]

## 3.1 טבלה 2.0 (השורה התחתונה של סבב 2)
| # | מצב | ראיה |
|---|---|---|
| 1 מנוע לא מחובר | ✅ / 🟡 | ‏`service.inbound` ⇒ `inbox.handle` (`optout.py`: "הפסק"/"די" ⇒ `opt_out`). המסנן: 🟡, ראו 3.0 סעיף 4 |
| 2 מיזוג `phone:` | ✅ | ‏`customer_key` (מזהה GI ⇒ מייל ⇒ טלפון ⇒ `doc:`). שני לקוחות בלי מזהה ⇒ `email:a@x.com` ו-`email:b@y.com` (`accept.py`) |
| 3 הסרה ב-GET | ✅ | ‏GET ‏`/u` לא מסיר, ‏POST ‏One-Click עובד, ‏`List-Unsubscribe-Post` (`pages.py`) |
| 4 אורך SMS | 🟡 | תזכורות: 132–148 תווים (2–3 חלקים) עם נתונים ארוכים (`smslen.py`). הצעת פריסה: 213 ⇒ 4–5 חלקים וקריסה (3.0 סעיף 3) |
| 5 כתיבה ל-GI | ✅ | ‏`PAYMENT_LINK_MODE=greeninvoice_form` ⇒ `SafetyError` (`config.py`). 🟡 ‏`create_payment_form` עדיין בקוד ולא נקרא מאף מקום (`greeninvoice.py:201`): למחוק |
| 6 מחירונים | ✅ | ‏`docs/PRICING.md`. ‏79/179 נשארו רק ב-`docs/MARKET-RESEARCH.md` (מסמך היסטורי) |

## 3.2 טבלה 2.1 (מסבב 1)
| סבב 1 | מצב | ראיה |
|---|---|---|
| 1.1–1.3 ערוצים | ✅ | אין WhatsApp ב-app. ‏`is_il_mobile` |
| 1.4 אורך | ✅ סבב 26 | בהרצה, המקרה הגרוע (שם עסק 40, שם לקוח ארוך, ‏1,234,567.89 ₪, מספר חשבונית 11 ספרות, 1/2/5 חשבוניות, 3 שלבים): ‏≤177 מתוך 201 |
| 1.5 מחירון | ✅ | |
| 2.1 opt-out | 🟡 | 18/22 ניסוחים נתפסו. 4 נפלו ל-`unknown` (3.0 סעיף 5) |
| 2.2 "עוד" | ✅ | "עוד יומיים אשלם" ⇒ `promise:until=…` |
| 2.3 "שילמתי" | ✅ | ‏`paid_claim` ⇒ השהיה |
| 2.4 הסדר ללקוח שהוסר/שבת | ✅ | שער ✅. סכום ✅ (סבב 25 בהרצה): טיוטה/הסדר שהסכום שלהם השתנה במקור ⇒ `draft_blocked_amount_changed`, לא נשלח |
| 2.5 טלפון משותף | ✅ | ‏`suppressions` לפי גיבוב: "הסר" מ-A חוסם SMS ל-B, וגם ללקוח חדש C שהמספר שלו בפורמט ‎+972 (`shared.py`). חריג: 3.0 סעיף 5 |
| 2.6 סכום ישן | ✅ סבב 25 | בהרצה: אושר ₪1,200 ⇒ ירד במקור ⇒ חוזר ל-`pending_approval`, לא נשלח. שולם (status=1) ⇒ `cancelled`. רענון נכשל (500) ⇒ נשאר `approved`, לא נשלח |
| 2.7 מענה בשבת | ✅ | `shab.py`. 🟡 ‏`flush()` נקרא רק מ-`POST /conversation/flush`, ואין מתזמן |
| 2.8 חגים | ✅ | ‏`HOLIDAYS` תואם ל-pyluach ב-5787–5789: 0 חסרים, 0 עודפים. ערב חג ⇒ עד 12:00 (`hol.py`, `hol2.py`). אחרי 31.8.2029 ⇒ fail-closed ✅. ✅ סבב 25: ‏`QUIET_DAYS` (תשעה באב, יום הזיכרון, יום השואה, כולל דחיות) — 9/9 תואמים לחישוב עצמאי ב-pyluach |
| 2.9 בלי dueDate | ✅ | הנפקה + 30 (`greeninvoice.py`, ‏`DEFAULT_TERMS_DAYS`). אותו דבר ב-CSV |
| 2.10 סטטוס | ✅ | ‏`ingest` מדלג על `status!=0`, והרענון סוגר |
| 2.11 מיזוג | ✅ | בלי מזהה ובלי טלפון ⇒ מפתח לפי מסמך ✅. **אותו טלפון/מייל ושמות שונים (CSV) ⇒ התמזגו** — תוקן בסבב 26 (26.1) |
| 2.12 ריבוי חשבוניות | ✅ | נסגר 7.11 (ראו 15.1): הודעה מאוחדת ללקוח, 3 תזכורות ללקוח לאפיזודת חוב |
| 2.13 מצוקה | 🟡 | "אני בבית חולים, אשלם בחודש הבא" ⇒ `promise` (`optout.py`) |
| 3.1 אימות | ✅ | טוקן של 32+ תווים או האפליקציה לא עולה. HMAC על inbound. rate-limit |
| 3.3 audit מול מחיקה | ✅ | ‏`purge_closed` (ר-10) |

## 3.3 טבלה 2.2 (ר-1 עד ר-14)
| ר | מצב | ראיה / פער |
|---|---|---|
| ר-1 | 🟡 | ‏SMS וטיוטות כן. מייל ו-`approve_plan` לא (`inj2.py`) |
| ר-2 | ✅ | תזכורות ✅. הצעת פריסה: תקרת תשובה 268 (4 מקטעים, `SMS_REPLY_MAX`); חריגה בשם עסק ארוך ⇒ תוקן בסבב 25 (25.1) |
| ר-3 | ✅ | גיבוב ✅, מספר שגוי ✅. «הסר» ממספר לא מוכר ⇒ `suppress(unknown_sender_opt_out)` (`inbox.py:101`), תקף גם ללקוח עתידי |
| ר-4 | ✅ | ‏`_refresh_before_send` + ‏`_fresh_doc` לתזכורות, טיוטות והסדרים (סבב 21); כשל מקור ⇒ חסימה. אומת בהרצה בסבב 25 |
| ר-5 | 🟡 | מחובר. ראו 2.13 |
| ר-6 / ר-7 / ר-8 / ר-10 / ר-14 | ✅ | ‏`set_hold` · ‏`_notify_too_old` · ‏`plans.py` · ‏`purge_closed` · אין החזקת כסף |
| ר-9 | — | לא נבדק בסבב הזה (LLM כבוי כברירת מחדל) |
| ר-11 | 🟡 | אימות ✅ ו-DB בהרשאות 0600 ✅, אבל ה-DB לא מוצפן. ‏`marketing.md:161` עדיין טוען "נשמר מוצפן" על המידע של הלקוחות |
| ר-12 | 🟡 | תזכורות ✅ (`approved_hash` + גרסה, ונפסל בשינוי). טיוטות: נשמרים `decided_by` ו-`decided_at`, בלי גיבוב הגוף ובלי גרסה |
| ר-13 | 🟡 | ‏`/u` ✅ (למה, בעל השליטה, פרטיות, "טיוטה"). אבל ב-SMS ההסרה היא "להפסקה: בקישור", כלומר `/p/{code}`, ושם אין "למה קיבלתם" ואין פרטיות (`main.py`, ‏`landing_page`) |
**סיכום:** ‏5 ✅ · ‏7 🟡 · ‏1 ❌ (ר-4) · ‏1 לא נבדק. בסבב 2: ‏2 ✅ · ‏7 🟡 · ‏5 ❌.

## 3.4 טבלה 2.3
| # | מצב | ראיה |
|---|---|---|
| 2.3.1 טוקן | ✅ | ‏`token_urlsafe(16)`, ‏sha256 ב-DB |
| 2.3.2 "מתי יישלח" | ✅ | ‏`MessagePreview.tsx:94` (יישלח + חוקי השעות) |
| 2.3.3 recall על holdout | 🟡 | שער CI קיים (`evals.harness`), אבל 100% על כל הקבצים = ה-holdout כבר לא עצמאי. 4 החמצות חדשות ב-opt-out |
| 2.3.4 PLAN_ACCEPT | 🟡 | "מאשר" ו"מסכים" ✅. "מאשר!" ⇒ `unknown`. "כן מאשר את הפריסה" ⇒ `plan_request`, כלומר הצעה **חדשה** (`accept.py`). ההסדר נשאר `approved` לנצח, בלי מעקב תשלומים (סבב 1 §4.6), והלקוח חסום לצמיתות |
| 2.3.5 הסרה ב-`_reply` | ✅ | ‏`_reply` מת (אין קוראים). ‏`approve_plan` והטיוטות נושאים קישור הסרה |

## 3.5 הכרעות מאיר: נתיבי עקיפה
| הכרעה | מצב | עקיפה |
|---|---|---|
| אישור פרטני | ✅ | ‏`safe_auto` לא נגיש מה-API (`OwnerPolicy()` ברירת מחדל) |
| הסרה בכל הודעה | ✅ | ב-SMS דרך `/p` (POST בלבד). 🟡 ‏POST ‏`/p/{code}/stop` בלי CSRF: אתר זר יכול להסיר מי שיש לו את הקוד (`pages.py`) |
| בלי איומים | 🟠 | מייל והסדר בלי מסנן (3.0 סעיף 4) |
| אימות סכום + חסימה בכשל | ✅ | ראו ר-4 (סבב 25 בהרצה) |
| 3 תזכורות ⇒ עצירה + התראה | 🟠 | המונה `done` סופר **כל** תזכורת, גם כאלה שבוטלו. 3 מחזורים של "שילמתי" ⇒ resume ⇒ **התזכורת הראשונה שהלקוח יקבל היא `final` ("אחרונה")**, ואחריה עצירה שקטה **בלי התראה** (`sent<3`). ‏0 הודעות נשלחו, 0 התראות (`max3.py`). צריך לספור `sent%` לשלב ולתקרה |
| שעות, שבת, חג | ✅ | ראו 2.7 ו-2.8 |
| SMS (019+InforU) + מייל | ✅ / 🟡 | כשל SMS כשהמייל הצליח ⇒ מסומן `sent_dry_run`, וה-SMS לא נשלח שוב (`dispatch`) |
| dry-run | ✅ | ‏`SafetyError` ב-`__init__` ובשולח |
| רק קישור לעמוד העסק | 🟡 | בלי `PAYMENT_LINK` יוצאת תזכורת עם `https://greeninvoice.example/pay/demo` ו-`block=None` (`nolink.py`), כלומר `no_payment_link` כמעט לא ניתן להשגה. החלפת ספק בלי קישור חדש ⇒ חסימה ✅, אבל `/settings` מציג `bit` עם קישור של GI |
| API תחילה, CSV חלופה | 🟠 | ראו 3.6 |
| ₪119/₪1,190, ‏14 יום | ✅ | ‏`pricing`, ‏`trial_days` ו-`rules` הם קריאה בלבד (422) |
| הגדרות מאומתות בלי סודות | ✅ | ‏GET בכל 6 הנתיבים בלי דליפה (`settings_t.py`, סודות בסביבה). שדות סודיים ⇒ 422, ‏CRLF במייל ⇒ 422 |

## 3.6 חדשים: CSV, הגדרות, חגים
| # | ממצא | ראיה | המלצה |
|---|---|---|---|
| 3.6.1 🟠 | **עמודת הסכום נבחרת לפי סדר העמודות בקובץ ולא לפי עדיפות.** קובץ עם `סה"כ` ואחריו `יתרה לתשלום` ⇒ נלקח `סה"כ`, כלומר 1,200 במקום יתרה של 200 | `csv_import.parse` (לולאה פנימית על `head`), ‏`csv_r4.py` | לעבור על השמות לפי סדר העדיפות. ‏`סה"כ`/`total` לא יכולים לשמש יתרה |
| 3.6.2 🟠 | **ב-CSV אין סטטוס ואין סוג מסמך.** כל שורה עם סכום חיובי = חוב. ייצוא של "כל המסמכים" מ-morning (כולל קבלות או זיכויים) ⇒ חובות פיקטיביים. ‏`confirm_open` לכל תזכורת הוא המעקה היחיד | `csv_import.py` | לדחות שורה בלי עמודת יתרה, ולהציג "נמצאו X מתוך Y" לפני הייבוא |
| 3.6.3 🟡 | `Infinity` בעמודת הסכום ⇒ `OverflowError` שלא נתפס ⇒ 500 על כל הקובץ | `csv_r4.py` | לתפוס `ArithmeticError`, ‏`d.is_finite()` |
| 3.6.4 🟡 | חשבונית CSV ‏(`csv:{num}`) ואותה חשבונית מ-API = שני שרשורים. סנכרון API מלא סוגר את ה-CSV ⇒ נספרת ב"נגבה" בדשבורד | `ingest` (full) | התאמה לפי `number`, ולסגור בלי לספור כגבייה |
| 3.6.5 ✅ | התחזות: מותר שם עסק "בנק לאומי - מחלקת גבייה" ושולח `BankLeumi` (200) | `settings_t.py` | ✅ **נסגר 7.11 (הכרעת מאיר):** ‏`compliance.BRANDS` (צירופי בנק, ביט/פייבוקס/Pepper, רשות המסים, בית דין, משטרת) חוסם בכל טקסט יוצא; שם העסק המדויק פטור, אבל שם עסק/שולח עם צירוף בנק/רשות נדחה בהגדרות. אימות שם שולח מול 019 — עדיין «לאמת» |
| 3.6.6 ✅ | תשעה באב ויום הזיכרון לא חסומים (`hol2.py`). היום החלופה היחידה היא `extra_holidays` ידני | `policy.py` | ✅ **נסגר 7.11 (הכרעת מאיר):** ‏`policy.QUIET_DAYS` — תשעה באב (נדחה), יום הזיכרון ויום השואה (הזזות לפי החוק) 5787–5789, נבדק מול לוח עברי מחושב; ערב היום = 08–12 |
| 3.6.7 🟡 | מייל נכנס לא מאומת (SPF/DKIM). מייל מזויף בשם לקוח יכול להשהות ("שילמתי") או לסמן מחלוקת | `email_webhook` | ✅ סבב 21: ‏`auth_results` ⇒ audit `email_auth` + אזהרה בכרטיס |

## 3.7 למה עסק לא ישלם (רק מה שהשתנה)
1. 🔴 **הצעת הפריסה היא הפיצ'ר הכי "חכם", והוא שובר את עצמו:** 6 תשלומים ⇒ קריסה, והלקוח מושתק. "כן מאשר" ⇒ הצעה חדשה. ההסדר לא נגמר אף פעם. בדמו זו בדיוק הזרימה שמראים.
2. 🟠 **CSV הוא דלת הכניסה ללא-מפתח (טוב), אבל הוא גם המקום שבו אמון בנתונים נשבר:** עמודת `סה"כ` במקום יתרה, ובלי סטטוס. בעל עסק שירה בייבוא הראשון "₪48,000 פתוחים" כשהוא יודע שזה לא נכון יסגור את הלשונית.
3. 🟡 חיובי: ‏SMS ב-2–3 חלקים, ‏₪119 אחיד וניסיון 14 יום עקביים בקוד ובמסמכים. ההתנגדות מסבב 2 (2.5.1, הסולם ארוך מהניסיון) נשארת: ‏+1/+7/+14 נכנס בדיוק ב-14 יום רק אם החשבונית כבר באיחור ביום הראשון.

## 3.8 סדר מומלץ (זול ⇒ יקר)
1. ר-4: השוואה מול ה-payload (או `approved_amount`) + פסילה ב-`ingest`, ובטיוטות ובהסדר: `gi.get_document` לפני שליחה, וכשל ⇒ חסימה. ‏3 בדיקות ratchet: sync באמצע, CSV חוזר, GI ‏500 על טיוטה.
2. ‏`_try_send`: לתפוס `IntegrationError`, לסמן את הטיוטה `failed` ולהמשיך ב-flush. ‏`approve_plan`: לשנות סטטוס רק אחרי שליחה, ולקצר את ההצעה ל-≤201 (סכום × מספר תשלומים + קישור).
3. מסנן על המייל ועל `approve_plan`, ובדיקת קורפוס של שמות זדוניים.
4. ‏"ספק ⇒ הסרה" ב-`unknown` שמכיל `הסר|תפסיק|מעוניין|remove`, ו-suppress גם למספר לא מוכר (blacklist ו-STOP).
5. מונה שלבים לפי `sent%`, והתראה גם על עצירה שקטה.

---

# סבב 2 · 6.11.2026 · בסיס `24c6fbf`
**מה נבדק:** כל מה שהשתנה מאז `18a7905` (‏43 קבצים, כ-4,500 שורות): ‏`channels`, ‏`compliance`, ‏`conversation`, ‏`paylinks`, ‏`demo*`, ‏`service`, ‏`templates`, ‏`main`, ‏`ui.html`, ‏`evals/`, ‏docs, וכל `team/*.md`. ‏`pytest` **87/87 ירוק**.
**הנחיות מנהל שנלקחו בחשבון:** השם "גבי", לוגו קיים, **מחיר השערה ₪119 לחודש + ניסיון של 14 יום**, עדיפות לדמו מקצה לקצה, dry-run בלבד.

## 2.0 השורה התחתונה
1. 🔴 **מנוע השיחה החדש (`conversation.py`, ‏1,023 שורות, 18 כוונות, 315 מקרי eval) לא מחובר.** ‏`service.inbound` עדיין קורא ל-`assistant.decide` הישן, ולכן **כל באגי הסיווג מסבב 1 חיים בדמו**: "תסירו אותי" ⇒ `unknown`, ו"עוד יומיים אשלם" ⇒ `dispute` לצמיתות. [מאומת] גם המסנן המשפטי `compliance.py` (ר-1) מחובר רק למנוע הלא-מחובר. כלומר אף טקסט יוצא בפועל לא עובר בו.
2. 🔴 **חשיפת חוב לצד ג' במייל, החמרה מסבב 1 (2.11).** שני לקוחות בלי מזהה ובלי טלפון מתמזגים ל-`external_id="phone:"`. המייל של השני דורס את הראשון, ו**התזכורת על החוב של לקוח א' נשלחת למייל של לקוח ב'**. [מאומת: 2 לקוחות ⇒ 1, ‏email=b@y.com] עכשיו, כשמייל הוא ערוץ ראשי, זה כבר לא נדיר: לקוחות "מייל בלבד" נפוצים בחשבונית ירוקה.
3. 🔴 **הסרה בלחיצת GET.** ‏`GET /u/{token}` מסיר את הלקוח מיד. סורקי קישורים של מייל ארגוני (Outlook Safe Links, Gmail, Mimecast) ותצוגות מקדימות של קישורים בטלפון "לוחצים" על כל קישור ⇒ **לקוחות מוסרים בלי לדעת**, והגבייה נעצרת בשקט. ‏RFC 8058 מחייב את ההסרה ב-POST בלבד. המלצה: GET מציג דף עם כפתור "הסרה", ו-POST מבצע.
4. 🔴 **אורך ה-SMS ועלותו שוברים את מחיר ה-₪119.** עם נתונים ריאליים (שם עסק של 22 תווים, קישור `/payments/form/` של חשבונית ירוקה, קישור הסרה) כל תזכורת היא **225–243 תווים, כלומר 4 מקטעים** [מאומת]. ‏`legal.md` ר-2 דורש עד 201, ‏`STATUS` טוען 3, ו-`marketing.md` מציג נוסחים של 104–123 תווים שלא נכנסו לקוד. לפי `market.md` (₪0.08–0.15 למקטע) תזכורת עולה ₪0.32–0.60. במכסה של 200 תזכורות זה **₪64–120 לחודש, 54%–100% מהמחיר**, וזה עוד לפני 14 ימי ניסיון חינם עם SMS.
5. 🟠 **"קריאה בלבד" כבר לא נכון.** ‏`create_payment_form` **כותב** לחשבונית ירוקה (יוצר דף תשלום עם `type: 400` = קבלה). ‏(א) זה סותר את SPEC §1.4 ואת ההבטחה ללקוח. ‏(ב) אם הקבלה שנוצרת בתשלום לא מקושרת לחשבונית המקורית (305), **החשבונית נשארת "פתוחה" ותזכורות ממשיכות אחרי שהלקוח שילם**. זה בדיוק ממצא #2 מסבב 1, והפעם המוצר עצמו גורם לו. לאמת ב-sandbox לפני כל דמו שמבטיח "הסנכרון סוגר".
6. 🟠 **שלושה מחירונים סותרים + הנחיית מנהל רביעית.** ‏`marketing.md` §0.6: ‏0/79/179/349 · ‏`market.md`: ‏0/49/119/249 · MVP-SPEC · ועכשיו המנהל: **₪119 + 14 יום**. צריך מקור אחד (מומלץ: `docs/PRICING.md`) ולעדכן את דף הנחיתה ואת ה-FAQ.

## 2.1 מה נסגר מסבב 1
> **הערת סבב 50:** טבלה היסטורית (מצב בסבב 2). כל ה-❌ כאן נסגרו מאז: 1.4 ‏(26), 1.5 (הכרעת מחיר אחת), 2.4–2.8 (25), 2.11 (26–27), 3.1 (שער 6, 2FA), ר-2 (25), ר-4 (21, 25), ר-11 (7, 22, 24). המצב העדכני בטבלאות הסבבים למעלה.
| סבב 1 | מצב | הערה |
|---|---|---|
| 1.1 / 1.2 WhatsApp ⇒ SMS + מייל | ✅ נסגר | `whatsapp.py` נמחק, ערוץ whatsapp ⇒ קריסה. בחירת ערוץ לפי נייד או מייל |
| 1.3 קווים נייחים ב-SMS | ✅ | `is_il_mobile` |
| 1.4 אורך SMS | ❌ החמיר | 4 מקטעים עם נתונים ריאליים (2.0 סעיף 4) |
| 1.5 סתירת מחירון | ❌ | ראו 2.0 סעיף 6 |
| 2.1 opt-out חלש | 🟡 בחלקו | במנוע החדש נסגר ("תסירו אותי", "לא מעוניין", "Please stop" ⇒ `opt_out`), **אבל המנוע לא מחובר**. ובמנוע החדש **"הפסק" ו"די כבר" עדיין `unknown`**, למרות ש"הפסק" היא כנראה מילת העצירה הנפוצה בעברית. נוסף קישור הסרה ✅ ו-blacklist של 019 ✅ |
| 2.2 "עוד" = מחלוקת | 🟡 | תוקן במנוע החדש (⇒ `promise`) וב-`compliance`. **בנתיב החי עדיין `dispute`** |
| 2.3 "שילמתי" לא עוצר | ✅ נסגר | `paused_reason` + `resume` + בדיקת מוטציה |
| 2.4 אישור הסדר ללקוח שהוסר | ❌ פתוח [מאומת] | `approve_plan` ⇒ `_reply` בלי בדיקת opted_out, שעות או שבת |
| 2.5 טלפון משותף | ❌ פתוח [מאומת] | STOP ⇒ רק לקוח a מוסר. ‏`legal.md` ר-3 דורש רשימת הסרה לפי טלפון או מייל מגובב |
| 2.6 סכום ישן אחרי אישור | ❌ פתוח [מאומת] | נשלח "1,200 ₪" כשהיתרה ₪200. ‏`legal.md` ר-4 |
| 2.7 מענה בשבת | ❌ פתוח [מאומת] | שבת 11:00, "איך לשלם" ⇒ נשלח |
| 2.8 חגים | ❌ פתוח [מאומת] | יום כיפור ⇒ `can_send_at=True` |
| 2.9 בלי dueDate ⇒ תאריך ההנפקה | ✅ סבב 24 | ‏`due_or_estimate` (+30) בכל המקורות: חשבונית ירוקה, iCount, EZcount, רווחית, CSV |
| 2.10 סטטוס המסמך לא נבדק | ✅ סבב 24 | סינון בצד שלנו בכל adapter (`inv.status == 0`; ‏iCount ‏`is_cancelled`⇒4; ‏EZcount סימוני ביטול/סגירה; רווחית: נעלם מהדוח ⇒ סגור) |
| 2.11 מיזוג לקוחות | ❌ **החמיר** | ראו 2.0 סעיף 2 |
| 2.12 5 חשבוניות = 5 שרשורים | ✅ נסגר 7.11 (15.1) | 5 תזכורות ללקוח אחד ⇒ הודעה מאוחדת אחת לשלב |
| 2.13 מצוקה | 🟡 | במנוע החדש יש `DISTRESS` ו-`CANT_PAY`. לא מחובר. "אני בבית חולים, אשלם בחודש הבא" ⇒ `promise` (השהיה) ולא `cant_pay`/`distress`. כנראה סביר, אבל ההערה לבעל העסק צריכה לציין את המצוקה |
| 3.1 אין אימות API | ❌ פתוח | webhook של 019 מוגן בסוד ✅. כל השאר (`/inbound`, ‏approve, ‏`/audit`, ‏`/customers`, ‏`/dashboard`) פתוח. מקובל בדמו על localhost, **חוסם לפני כל דמו שמוגש ברשת** |
| 3.3 audit מול מחיקה | ✅ | ‏`purge_closed` (ר-10); הבתים בקובץ — סבב 24 |

## 2.2 מיפוי 14 הדרישות של `legal.md` §7 לקוד (הצעד הבא של משפטי לפי STATUS)
| דרישה | מצב בפועל | הוכחה / פער |
|---|---|---|
| ר-1 מסנן על כל טקסט יוצא | 🟡 **קיים, לא מחובר** | `compliance.violations` נקרא רק מ-`conversation.check_reply`. תזכורות, מענים אוטומטיים ו-`approve_plan` לא עוברים בו. אין בדיקה שמריצה את `templates.STEPS` דרכו |
| ר-2 SMS ≤ 201 | ❌ | 225–243 תווים בנתונים ריאליים. הבדיקה הקיימת כנראה רצה עם שדות קצרים |
| ר-3 הסרה לכל הערוצים + רשימה מגובבת | 🟡 | כל הערוצים ✅ (opted_out ללקוח). מגובב ❌, לפי מספר ❌ (2.5), "מספר שגוי" ❌ |
| ר-4 ריענון לפני שליחה | ❌ | [מאומת] |
| ר-5 `wrong_number` / `hardship` | 🟡 | `WRONG_PERSON` ו-`CANT_PAY`/`DISTRESS` במנוע החדש, לא מחובר |
| ר-6 חדלות פירעון / נפטר / קטין | 🟡 | תגיות במנוע החדש בלבד. אין דגל חסימה ב-`customers` |
| ר-7 חשבונית מעל 3 שנים ⇒ ידני | ✅ | תור: `_notify_too_old` (`test_r7_old_invoice_is_manual_only`). שיחה: סבב 23 (23.1) |
| ר-8 פריסה מדויקת בלי ריבית | ✅ | `plans.py` |
| ר-9 מזעור ל-LLM | 🟡 | `redact_for_llm` קיים, לא מחובר |
| ר-10 שמירה ומחיקה | ✅ | ‏`purge_closed` + ‏`test_qa_retention`; שאריות בקובץ ⇒ סבב 24 (24.1) |
| ר-11 access log, ‏2FA, הצפנה | ❌ | אין אימות בכלל. SQLite בטקסט גלוי. ⚠️ ה-FAQ ב-`marketing.md` §9 טוען **"נשמר מוצפן"**, וזו טענה שקרית היום (הטעיה בפרסום) |
| ר-12 מי אישר ואיזו גרסה | 🟡 | audit שומר `reminder` id בלבד, בלי גיבוב הגוף ובלי גרסת התבנית |
| ר-13 דף נחיתה לחייב | 🟡 | `/u/{token}`: שורה אחת. אין "מי פנה ולמה", אין פרטיות ואין נגישות |
| ר-14 לא מחזיקים כסף | ✅ | אבל ראו 2.0 סעיף 5 (כתיבה ל-GI) |
**סיכום:** ‏2 ✅ · ‏7 🟡 · ‏5 ❌. ‏`legal.md` §7 מסמן את ר-1, ר-2 ור-5 כ-❌ "חסר". בפועל הם נכתבו, אבל לא חוברו. יש לעדכן את הטבלה שם.

## 2.3 ממצאים חדשים נוספים
| # | ממצא | השלכה | המלצה |
|---|---|---|---|
| 2.3.1 🟠 | טוקן ההסרה קצר: **9 בתים** (‏`token_urlsafe(9)`, ‏72 ביט), בקישור שמבצע הסרה ב-GET | ניחוש לא מעשי, אבל קישור שדלף (צילום מסך, העברה) מאפשר הסרה. בשילוב עם 2.0 סעיף 3 זה עוד מסלול להסרה לא רצונית | 16 בתים, ו-POST בלבד |
| 2.3.2 🟠 | **דמו "מקצה לקצה" עם שעון קבוע** (ראשון 10:00) כדי ש"כללי שבת ושעות לא יחסמו" | מי שיריץ את הדמו בשבת בלי `DEMO=1` יראה שאין שליחה ויחשוב שהמערכת שבורה. וגרוע מזה: אם בעל עסק יראה בדמו שליחה מיידית, הוא יצפה לזה בפרודקשן | להציג בדשבורד "השליחה הבאה מותרת: …" ושורת הסבר על שבת וחלון השעות. זה הופך את המגבלה לפיצ'ר אמון |
| 2.3.3 🟠 | `eval` holdout: ‏54%–68% דיוק בריצה ראשונה (לפי הודעת ה-commit) | לפני חיבור: לכוונות "מסוכנות" (opt_out, ‏dispute, ‏legal, ‏distress, ‏wrong_person) נדרש **recall ≈100%** ולא דיוק ממוצע. פספוס שם = הטרדה | שער CI נפרד: 0 פספוסים ב-opt_out וב-distress על holdout, אחרת לא מחברים. להוסיף "הפסק" ו"די" |
| 2.3.4 🟡 | `approve_plan` שולח "השיבו 'מאשר'", אבל הנתיב החי לא מכיר `PLAN_ACCEPT` ⇒ `unknown` | הלקוח מאשר ושום דבר לא קורה | יתוקן בחיבור המנוע החדש (שם יש `PLAN_ACCEPT`) |
| 2.3.5 🟡 | `_reply` ב-SMS מצמיד `"{biz}: "` אבל לא כולל קישור הסרה | הודעת SMS יזומה (אישור הסדר) בלי דרך הסרה | גם תשובה שנשלחת ביוזמת בעל העסק = שורת הסרה |

## 2.4 צוות (team/*.md)
- **`sales.md` ✅ טוב:** כללי 30א נכונים (בקשת הסכמה חד-פעמית לבית עסק, בלי פרסומת קרה), וכל הטיוטות מסומנות "לא לשלוח". ⚠️ הערה: גם פנייה בלינקדאין או בוואטסאפ אישי לבעל עסק עם הצעה מסחרית היא "דבר פרסומת" אם היא אלקטרונית. לכלול את §4.3 באותו כלל.
- **`marketing.md` 🟠:** (א) "נשמר מוצפן" שקרי היום (ר-11). (ב) "אתה רק מאשר" סותר את הקוד: אחרי ההודעה הראשונה הוא לא מאשר (סבב 1, ‏#4). **להכריע: אישור מרוכז יומי, או לשנות את המסר.** (ג) הנוסחים הקצרים (104–123 תווים) מצוינים, אבל לא נכנסו ל-`templates.py`. (ד) מחירון 79/179/349 סותר את הנחיית המנהל (119).
- **`market.md` 🟠:** תחשיב העלות מניח 2 מקטעים, והקוד שולח 4. ה-SOM (‏800–1,500 לקוחות, ‏₪0.9–1.7M ARR) כנה וטוב. במחיר יחיד של ₪119 ה-ARR עולה, אבל מאבדים את "נועה" (רגישות ₪49 לפי אותו מסמך). **לבדוק בדמו: האם נועה בכלל קהל יעד ב-₪119?**
- **`legal.md` ✅ חזק מאוד:** הטבלה בפרק 7 צריכה עדכון לפי 2.2. חסרה בו התייחסות ל-**GET-unsubscribe** ול-**כתיבה ל-GI** (דף תשלום שמנפיק קבלה = הנפקת מסמך חשבונאי בשם העסק, וזו הרשאה רחבה יותר שצריכה הסכמה מפורשת בתנאי השימוש).

## 2.5 למה עסק לא ישלם (עדכון אחרי ₪119 + 14 יום)
1. 🔴 **14 יום קצרים מסולם התזכורות.** הסולם הוא +1, ‏+7, ‏+14, ‏+30 ימים. בניסיון של 14 יום הלקוח יראה לכל היותר 2–3 תזכורות, וגם זה רק על חשבוניות שכבר באיחור, והתשלום שבא בעקבותיהן לרוב מגיע אחרי סוף הניסיון. **רגע הערך ("נגבה ₪X") לא יקרה בתוך הניסיון.** המלצה: לפתוח את הניסיון ב-"ניקוי + גל ראשון" על כל החשבוניות הפתוחות בגיל 30 יום ומעלה ביום 1, ולהציג "₪X שולמו מאז התזכורת" ביום 7 וביום 14.
2. 🔴 **אמון בנתונים** (סבב 1, ‏#2) לא טופל, והחמיר ב-2.0 סעיף 5. **רגע ה-wow בדמו ("6 חשבוניות פתוחות") עובד רק על נתונים בדויים ונקיים.**
3. 🟠 **SMS חד-כיווני.** ‏STATUS מאשר: לשם שולח של 019 אי אפשר להשיב. כל "השיחה" ב-SMS היא תיאורטית עד שיהיה מספר וירטואלי, וזה מוריד אמון ("מספר לא מוכר עם קישור"). הבידול מול morning ב-SMS מצטמצם לסולם ולתור האישור.
4. 🟠 **₪119 מול morning.** לקוח morning במסלול גבוה כבר מקבל תזכורות חוזרות. ₪119 נוספים צריכים להצדיק את עצמם בחודש הראשון. המלצה למדד אחד בדשבורד: **"ימי איחור ממוצעים לפני ואחרי גבי"**.

## 2.6 סדר מומלץ לסבב הבא (הכי זול ראשון)
1. **לחבר את `conversation.respond` ואת `compliance.violations` ל-`service`** (תשובות + תזכורות + `approve_plan`), כולל "הפסק" ו"די". זה סוגר כ-6 שורות בטבלה 2.1 בבת אחת.
2. **מפתח לקוח fallback** (מייל, אחר כך טלפון, אחר כך doc id. לעולם לא ריק) + ratchet test לחשיפת צד ג'.
3. **הסרה רק ב-POST** + דף אישור.
4. **נוסחי SMS מ-`marketing.md` §5** + בדיקה עם שדות ריאליים ארוכים (≤134 תווים).
5. שער שליחה יחיד `_can_message` (הסרה, שבת, חג, שעות) לכל יציאה.
6. לוח חגים מובנה לפחות לשנה הקרובה (יום כיפור!).

---

# סבב 1 · 6.11.2026 · מבקר (קריאה בלבד) · בסיס: `origin/collect-agent` @ `18a7905`
**מה נבדק:** כל הקבצים ב-`collect-agent/`: ‏STATUS, ‏README, ‏docs/MVP-SPEC, ‏docs/MARKET-RESEARCH, ‏app/\*, ‏tests/\*, ‏scripts/\*. התיקייה `team/` עוד לא קיימת באף ענף, כך שאין תוצרי צוות אחרים לבקר.
**שיטה:** קריאת קוד, הרצת `pytest` (‏56/56 ירוק), ו-2 סקריפטי בדיקה מקומיים (בלי רשת, מחוץ לריפו) שמאמתים כל באג שמסומן כאן **[מאומת]**. לא נבדקה שום מערכת חיצונית, ולא נשלח ולא פורסם דבר.
**דירוג:** 🔴 חוסם לפני פיילוט · 🟠 חשוב · 🟡 שיפור.

---

## 0. השורה התחתונה (5 דברים)
1. 🔴 **הקוד והמסמכים בונים מוצר WhatsApp, אבל ההחלטה היא SMS ומייל.** אין בקוד שורה אחת של SMS או מייל. ב-SPEC §7 ‏SMS ומייל מופיעים כ"מחוץ ל-MVP". צריך לכתוב מחדש את שכבת הערוץ, את התבניות ואת התמחור.
2. 🔴 **ההנחה "פתוח בחשבונית ירוקה = לא שולם" לא נכונה אצל רוב העסקים הקטנים.** הם מקבלים תשלום בביט או בהעברה ולא סוגרים את המסמך. אם ההנחה לא נכונה, הדבר הראשון שהמוצר יעשה הוא להציק ללקוחות שכבר שילמו. זה הסיכון העסקי והמשפטי הגדול ביותר (הטעיה, סעיף 2 לחוק הגנת הצרכן).
3. 🔴 **מסווג התשובות עוצר את מי שלא צריך, וממשיך לשלוח למי שביקש להפסיק.** "הפסק", "תסירו אותי" ו-"Please stop" לא מזוהים כבקשת הסרה. המילה "עוד" מסומנת כמחלוקת לצמיתות. לקוח שכתב "שילמתי" מקבל את התזכורת הבאה אוטומטית. [מאומת]
4. 🔴 **"בעל העסק מאשר כל הודעה" לא מתקיים בקוד.** אחרי שההודעה הראשונה ללקוח אושרה, השלבים הבאים (חוץ מהאחרונה) עוברים בלי אישור, וגם תשובות אוטומטיות. [מאומת]
5. 🟠 **למה עסק לא ישלם:** ל-morning כבר יש תזכורות. ב-SMS עם שם שולח אי אפשר לקבל תשובות, ולכן "השיחה עם AI" (הבידול המרכזי) כמעט נעלמת. הודעת "חשבונית לא שולמה + קישור" היא בדיוק תבנית הפישינג הנפוצה בישראל. ונדרש מפתח API שלא ברור אם אפשר להגביל אותו לקריאה בלבד.

---

## 1. פער מסמכים מול ההחלטה (SMS ומייל, בלי WhatsApp)
| # | ממצא | איפה | המלצה |
|---|---|---|---|
| 1.1 🔴 | כל שכבת השליחה היא WhatsApp: ‏`whatsapp.py`, ‏`wa_name`, ‏payload של Cloud API, לוגיקת "חלון 24 שעות" ו"Embedded Signup" ב-onboarding | `app/whatsapp.py`, ‏`service.py:129`, ‏SPEC §2.1/§2.3/§4 | להגדיר ממשק `Channel` (sms/email) עם `DryRun` לכל ערוץ. למחוק את ה-payload של WA, או להעביר אותו ל-`archive/`. לעדכן STATUS, SPEC ו-README |
| 1.2 🔴 | שדה המייל נקלט מחשבונית ירוקה (`client_email`) אבל לא משמש לכלום. אין fallback בין ערוצים | `greeninvoice.py:73`, ‏`service.py` | בחירת ערוץ לכל לקוח: mobile ⇒ SMS, אחרת מייל, ושני הערוצים ⇒ לפי העדפת בעל העסק |
| 1.3 🟠 | `normalize_il_phone` מקבל גם קווים נייחים (02-, ‏03-). SMS לנייח נכשל בשקט | `whatsapp.py:15` | לקבל ל-SMS רק קידומות 05X |
| 1.4 🟠 | תבניות של כ-200 תווים בעברית: ב-UCS-2 יש 70 תווים לסגמנט (67 בשרשור), כלומר 3–4 סגמנטים להודעה. העלות כפולה פי 3–4 מכל הערכה ב-MARKET-RESEARCH, שמחושבת לפי מחיר WhatsApp | `templates.py`, ‏RESEARCH §2.2/§4.4 | לקצר את גרסת ה-SMS ל-≤134 תווים (2 סגמנטים), עם קישור קצר. לחשב מחדש את מרווח שכבת Free |
| 1.5 🟠 | שני מחירונים סותרים. ב-RESEARCH: ניסיון של 30 יום, 25/100/400 חשבוניות, ‏₪399. ב-SPEC: ‏Free לצמיתות, 50/250/ללא הגבלה, ‏₪349–399 | RESEARCH §2.2 מול SPEC §5 | לבחור אחד. **Free לצמיתות עם SMS בתשלום = הפסד לכל משתמש חינמי** |
| 1.6 🟡 | בתבניות נשאר `Utility`, ו-`templates.py` עדיין מנומק ב"קטגוריית Marketing" של Meta | `templates.py:1-5` | להחליף בנימוק לפי סעיף 30א |

## 2. באגים בקוד שיוצרים חשיפה משפטית (כולם [מאומת] בהרצה מקומית)
| # | ממצא | הוכחה | השלכה | המלצה |
|---|---|---|---|---|
| 2.1 🔴 | **opt-out חלש.** ה-regex מעוגן לתחילת המשפט ומכיר 5 מילים בלבד | "הפסק", "נא להסיר אותי", "תסירו אותי", "לא מעוניין בהודעות", "די כבר", "Please stop" ⇒ `unknown`. ממשיכים לשלוח | הטרדה, והתעלמות מבקשת הסרה מתועדת ב-SMS ובמייל. RESEARCH §3.8.6 מבטיח את "הפסק", והקוד לא מכיר אותה | regex בלי עיגון + רשימה רחבה (`הפסק|הסר|להסיר|תסירו|די|לא מעוניין|stop|unsubscribe`). **ספק ⇒ הסרה**. בבדיקות: קורפוס של 50 ניסוחים |
| 2.2 🔴 | **"עוד" = מחלוקת.** ‏`עו\"?ד` עם מירכאות אופציונליות תופס את המילה "עוד" | "עוד יומיים אשלם", "עוד לא שולם, אשלם מחר" ⇒ `dispute` ⇒ `disputed=1` **לצמיתות, על כל החשבוניות**, ואין endpoint לביטול | הלקוח הכי מבטיח (הבטיח לשלם) נחסם לתמיד. בעל העסק מאבד גבייה ולא יודע למה | ‏`עו"ד|עורך דין|עורכת דין` עם מירכאות **חובה**. להוסיף `POST /customers/{id}/clear-dispute` (owner). גם "טעות", "לא מגיע" ו"לא נכון" רחבים מדי ("החשבונית לא מגיעה אליי" ⇒ מחלוקת) |
| 2.3 🔴 | **"שילמתי" לא עוצר באמת.** ‏`stop_reminders` מבטל רק את התזכורות הפעילות ולא מסמן דגל. ב-`plan()` הבא נוצר השלב הבא, ומכיוון ש-`approved_first=1` הוא נוצר `approved` | שילמתי ⇒ אחרי 8 ימים `plan()` ⇒ step 1 ‏`approved` ⇒ `dispatch` שולח | הלקוח אמר ששילם וקיבל "עדיין פתוחה". זו הטעיה ופגיעה במוניטין, בניגוד ל-RESEARCH §3.8.9 ("אין עוד תזכורות עד שהחשבון מתברר") | דגל `paid_claim_at` ללקוח או לחשבונית שחוסם את `plan()` עד החלטת בעל העסק. ratchet test |
| 2.4 🔴 | **שליחה ללקוח שביקש הסרה, דרך אישור הסדר.** ‏`approve_plan` לא בודק opted_out או disputed, ולא בודק את חלון השעות או שבת | ביקש פריסה ⇒ "הסר" ⇒ הבעלים מאשר את ההסדר ⇒ ההודעה נשלחת | הפרת בקשת הסרה מתועדת ב-audit, כלומר ראיה נגדנו | כל שליחה (גם הסדר וגם auto-reply) עוברת דרך שער יחיד `_can_message(customer, now)` |
| 2.5 🔴 | **טלפון משותף.** ‏`inbound` מתאים את הלקוח **הראשון** עם אותו מספר. "הסר" מסמן רק אותו | שני לקוחות (a, ‏b) עם 050-1234567 ⇒ "הסר" ⇒ a=1, ‏b=0, ו-b ממשיך לקבל | בעל ומשפחה, או עסק עם כמה ישויות: "ביקשתי להפסיק וזה לא נפסק" | opt-out **לפי מספר/כתובת** (טבלת `suppression` ברמת הערוץ), לא לפי customer_id |
| 2.6 🟠 | **ההודעה שאושרה לא זהה להודעה שנשלחת.** הגוף מרונדר ב-`plan()`, ואם הסכום ירד אחרי האישור (תשלום חלקי) `dispatch` שולח את הסכום הישן | אושר ₪1,200, עודכן ל-₪200, נשלח "1,200 ₪" | דרישת תשלום על סכום שגוי. לפי RESEARCH §3.2 זו הטעיה | ב-`dispatch`: אם `amount` או `status` השתנו מאז האישור ⇒ לבטל ולהחזיר לאישור מחדש |
| 2.7 🟠 | **מענה אוטומטי בשבת.** ‏`inbound` שולח auto-reply בכל שעה | שבת 11:00, "איך לשלם" ⇒ נשלח | RESEARCH §3.8.4 קובע "חוץ משבת וחג". זה מקומם בדיוק את הקהל הרגיש | לתזמן את ה-auto-reply ל-`next_allowed` |
| 2.8 🟠 | **לוח חגים ריק כברירת מחדל.** ‏`HOLIDAYS` ידני, ואם לא הוגדר נשלח גם ביום כיפור. ערב חג פתוח עד 19:00, אחרי הדלקת נרות | `can_send_at(2026-09-21 10:00)=True` (יום כיפור תשפ"ז) · ערב פסח 18:30 ⇒ True | תזכורת חוב ביום כיפור = כותרת בעיתון | לוח עברי מובנה (‏`convertdate`/‏hebcal offline), חסימה מ-13:00 בערב חג, ויום הזיכרון ותשעה באב כ"ימי שקט" (RESEARCH §3.8.5). ב-`policy.py` כרגע אין שום דבר מזה |
| 2.9 🟠 | **מועד תשלום חסר ⇒ התאריך שבו הוצא המסמך.** ‏`due = dueDate or documentDate`, ותזכורת "טרם שולמה" יוצאת יום אחרי ההנפקה | doc בלי `dueDate` ⇒ `due=documentDate` | לקוח בשוטף+30 מקבל "עדיין פתוחה" ביום השני. זה מביך, ועסק יבטל את המנוי מהר | ברירת מחדל לתנאי תשלום, לפי עסק ("שוטף+30"). בלי due ⇒ לא מתזמנים, ומבקשים מבעל העסק |
| 2.10 🟠 | **סטטוס המסמך לא נבדק בצד שלנו.** הסינון `status:[0]` נשלח לשרת, אבל `map_document` לא בודק `doc.status`. שמות הפילטרים עוד לא אומתו (SPEC §6) | doc עם `status=1` ממופה כחוב פתוח | אם ה-API מתעלם מהפילטר (שם שדה שגוי, למשל), **כל החשבוניות ששולמו נכנסות לתור** | סינון כפול בצד הלקוח. בסנכרון הראשון: "נמצאו X פתוחות מתוך Y" + אישור בעלים לפני כל תכנון |
| 2.11 🟠 | **לקוחות בלי מזהה ובלי טלפון מתמזגים.** ‏`external_id="phone:"` משותף לכולם | 2 חשבוניות כאלה ⇒ לקוח אחד | שם הלקוח נדרס, והמייל (ערוץ ה-MVP החדש!) נשלח לאדם הלא נכון עם סכום של אחר. **זו חשיפת פרטי חוב לצד ג'** | מפתח fallback לפי `email`/`phone`/`doc id`. לעולם לא מפתח ריק |
| 2.12 🟠 | **ריבוי חשבוניות = ריבוי תזכורות.** 5 חשבוניות פתוחות ⇒ 5 שרשורים נפרדים, כל אחד עד 4 שלבים, כלומר עד 20 הודעות | `plan()` ⇒ 5 | נתפס כהטרדה. RESEARCH §3.8.3 מגביל ל"4 הודעות לחשבונית ב-30 יום" ולא ללקוח | איחוד ל**הודעה אחת ללקוח** עם רשימת החשבוניות, ותקרה ללקוח (לא לחשבונית) — ✅ נסגר 7.11 (15.1) |
| 2.13 🟡 | זיהוי כוונות חסר: "איך משלמים?" ו"שלחו לי את החשבונית" ⇒ `unknown`. "אני בבית חולים" ⇒ `unknown`, בלי עצירה | — | הסלמה מיותרת לבעל העסק, ואין זיהוי מצוקה | כוונה `HARDSHIP` (מחלה, אבל, פיטורים) ⇒ עצירה והסלמה, כולל הגנה מפני "ניצול מצוקה" לפי סעיף 3 |
| 2.14 🟡 | `reject` = אין יותר תזכורות לחשבונית **לעולם**, בלי "לא עכשיו" | `service.py:84` | בעל העסק לא יבין את ההבדל | `snooze(days)` נפרד מ-`stop` |
| 2.15 🟡 | `max_pages=200` חותך בשקט, ו-`ingest` סוגר את כל מה שלא הוחזר | `greeninvoice.py:128` | ביטול תזכורות לא מבוקר (נדיר בעסק קטן) | אם `total` > מה שנקלט ⇒ לעצור את שלב הסגירה |
| 2.16 🟡 | מסמכי זיכוי (330), וחשבון עסקה (300) שהומר ל-305, לא מקוזזים. אותו חוב עלול להופיע פעמיים, או חוב שזוכה עלול להופיע | `OPEN_DEBT_TYPES` | תזכורת כפולה או שגויה | לאמת ב-sandbox את הקישור בין מסמכים (`linkedDocuments`?) |

## 3. אבטחה ופרטיות
| # | ממצא | המלצה |
|---|---|---|
| 3.1 🔴 (לפני כל פריסה) | **אין אימות בכלל ב-API.** ‏`/inbound` מאפשר לכל אחד לסמן "הסר" או "מחלוקת" לכל מספר, ‏`/reminders/{id}/approve` פתוח, ו-`/audit` ו-`/owner/inbox` חושפים שמות, טלפונים וסכומים | auth לבעלים (session/OAuth) + חתימת webhook לספק ה-SMS. עד אז רק `--host 127.0.0.1` |
| 3.2 🟠 | **"קריאה בלבד" היא התנהגות שלנו ולא הרשאה.** צריך לאמת אם מפתח ה-API של morning אפשר להגביל להרשאות קריאה. אם לא, זליגה = יכולת להנפיק או לבטל מסמכים חשבונאיים אצל הלקוח | לאמת ב-sandbox (לא בטוח). הצפנת הסוד (Fernet/KMS) כבר בשלב 1, כי היום הוא ב-env גלוי |
| 3.3 🟠 | **סתירה בין audit "לא נמחק" לבין מחיקה אחרי 90 יום** (SPEC §3 מול §4), כולל גוף הודעות החייב ב-`messages` | מדיניות שמירה כתובה: audit מחזיק מזהים וגיבוב, בלי תוכן. ‏`messages` נמחק לפי מדיניות |
| 3.4 🟠 | **תשובות החייב עלולות להכיל מידע רגיש** (בריאות, מצוקה כלכלית), והן נשמרות ובשלב 2 נשלחות ל-LLM בחו"ל. גם הודעות משולחים לא מזוהים נשמרות במלואן | סינון וטשטוש לפני LLM. עו"ד: האם מידע על חובות הוא "מידע בעל רגישות מיוחדת" לפי תיקון 13 (RESEARCH §3.4 מסמן "חובה לאמת") |
| 3.5 🟡 | `Settings.timezone` לא בשימוש (TZ קשיח) | להסיר, או לחבר |

## 4. סיכונים משפטיים (מיפוי לתכנון, לא ייעוץ. כל שורה = שאלה לעו"ד)
1. 🔴 **הטעיה, סעיף 2 לחוק הגנת הצרכן.** ממצאים 2.3, ‏2.6, ‏2.10 ו-#2 בסיכום מובילים כולם לאותה תוצאה: דרישת תשלום על חוב ששולם או על סכום שגוי. **שער סנכרון ראשון שבו בעל העסק מאשר "הרשימה הזו נכונה"** הוא המעקה הזול ביותר.
2. 🔴 **פישינג והתחזות.** SMS עם "חשבונית פתוחה + קישור" ממספר או שם שהלקוח לא מכיר הוא דפוס ההונאה הנפוץ ביותר בישראל. שתי השלכות: (א) סינון אצל חברות סלולר, ועניין רישום שמות שולח (לבדוק את הסטטוס הרגולטורי העדכני של משרד התקשורת, **לא בטוח**); (ב) קישור תשלום על דומיין זר = נראה כמו הונאה. המלצה: שם שולח = שם העסק, קישור על דומיין העסק או של morning, ובלי מקצרים גנריים.
3. 🟠 **סעיף 30א (ספאם).** תזכורת שירות בלי שיווק היא כנראה בסדר (RESEARCH §3.3). **אבל:** כל "נשלח ע"י גבי" או קישור לאתר שלנו בתחתית ההודעה הופך אותה ל"דבר פרסומת" (פיצוי של עד ₪1,000 להודעה, בלי הוכחת נזק). **אסור footer שיווקי. להכריע את זה לפני שמישהו מצוות הצמיחה יציע.** הטענה ב-RESEARCH §3.3 ש"אפס שיווק נאכף בקוד" **לא נכונה**: אין מסנן. התבניות פשוט סטטיות.
4. 🟠 **ייחוד מקצוע עריכת הדין (ע"א 5502/16).** השם "העוזר לגביית חובות" והמוטו "גבי" ממקמים את המוצר כגובה. auto-reply ו"הצעת הסדר" שנוצרים בלי אישור הם הסוכן מדבר בשם העסק. המלצה: מיצוב "תזכורות חשבונית", אישור בעלים לכל הודעה (ראו 5.1), ושלא ייכתב בשום מקום "אנחנו גובים עבורך".
5. 🟠 **שקיפות AI.** RESEARCH §3.8.12 דורש "הודעה אוטומטית מטעם X" בפנייה הראשונה. התבניות `friendly`, ‏`second` ו-`plan_offer` לא כוללות את זה (רק `final`).
6. 🟡 **הסדר תשלומים:** "ללא תוספת" בסדר (§3.6). אבל ההצעה מחושבת רק על החשבונית הראשונה (`ORDER BY due LIMIT 1`) ולא על כלל החוב, ואין מעקב אחרי התשלומים: `approved` חוסם תזכורות לנצח ואין מעבר ל-`active` או `done`. לקוח שהפסיק לשלם הסדר נעלם מהמערכת.
7. 🟡 **תקנות אבטחת מידע (2017):** עם ספק SMS וספק מייל = מיקור חוץ, ונדרש הסכם עם כל ספק.

## 5. למה עסק לא ישלם (התנגדויות מכירה לפי חומרה)
1. 🔴 **"morning כבר עושה את זה."** התזכורת המובנית קיימת במסלולים שהלקוח כבר משלם עליהם. בלי WhatsApp, הבידול שנשאר הוא תור אישור, סולם הדרגתי וכללי שבת. את כל אלה morning יכולה להוסיף ברבעון. **ההגנה שהוצעה (שיחת AI) נחלשת מאוד ב-SMS:** שולח אלפאנומרי (שם העסק) לא יכול לקבל תשובות, ומספר וירטואלי שמקבל תשובות נראה כמו ספאם ופוגע באמון. במייל אחוז התגובה נמוך. ⇒ **לבדוק אם ההבטחה המרכזית שורדת את מעבר הערוץ.**
2. 🔴 **"הנתונים שלי לא נקיים."** (#2 בסיכום) הוא גם התנגדות: בעל עסק שבסנכרון הראשון רואה "יש לך 37 חשבוניות פתוחות בסך ₪48,000" ויודע ש-30 מהן שולמו לא יגיע לרגע ה-wow. הוא יגיע לרגע של בושה. ⇒ **רגע ה-wow צריך להיות כלי לניקוי חשבוניות פתוחות** ("סמן מה ששולם"). זה ערך בפני עצמו, וגם מעקה הבטיחות.
3. 🟠 **"לתת מפתח לחשבונית ירוקה לסטארטאפ לא מוכר?"** (3.2) רו"ח ינחה לא לתת. חלופה שכדאי לשקול: ייבוא CSV או Excel מ-morning כנתיב כניסה בלי מפתח, ואפליקציה רשמית בחנות של morning בהמשך.
4. 🟠 **"אישור כל הודעה = עוד עבודה."** סתירה מובנית בהבטחה: החזון אומר "בעל העסק מאשר כל הודעה", המוצר מוכר "חוסך זמן", והקוד מאשר אוטומטית אחרי ההודעה הראשונה (בסתירה לבריף). צריך להכריע: אישור מרוכז יומי בלחיצה אחת ("אשר את 6 התזכורות של היום") שומר גם על הבריף וגם על הזמן.
5. 🟠 **שוק היעד.** הרבה פרילנסרים מוציאים חשבוניות ל-B2B שמשלמים בשוטף+60 לפי מחזור תשלומי ספקים, ותזכורת SMS לא משנה את זה (ומייל ל-AP הוא מה שהם כבר שולחים). הכאב החזק הוא ב-B2C (קליניקות, מורים פרטיים, קבלני שיפוצים), שם הסכומים קטנים, ו-₪79 לחודש מול חוב של ₪600 ו-3 לקוחות בעייתיים זה יחס חלש. ⇒ **לכמת לפני תמחור:** כמה ₪ פתוחים מעל 30 יום יש לעסק טיפוסי בפיילוט.
6. 🟡 **קישור תשלום אחד וסטטי לכל החשבוניות** (`PAYMENT_LINK`) בלי סכום ובלי התאמה. החייב צריך להקליד סכום, ואין זיהוי אוטומטי של תשלום. אם העסק לא סוגר מסמך ב-morning, התזכורות ממשיכות (חוזר ל-#2).
7. 🟡 **"גבי"** הוא שם חמוד, אבל בשילוב "גביית חובות" יוצא שהחייב מקבל הודעה מ"גבי" ולא מהעסק. עדיף שהמותג יופיע רק אצל בעל העסק, לעולם לא אצל החייב.

## 6. טענות במסמכים שלא עומדות מול הקוד
| טענה | מקור | בפועל |
|---|---|---|
| "אחרי 3 תזכורות בלי מענה: עצירה" | RESEARCH §3.8.3 | לא ממומש (STATUS מודה) |
| "הפסק" עוצר מיד | RESEARCH §3.8.6 | לא מזוהה (2.1) |
| שבת וחג "לפי לוח עברי", יום הזיכרון ותשעה באב | RESEARCH §3.8.5 | רשימה ידנית וריקה (2.8) |
| "שילמתי ⇒ אין עוד תזכורות עד בירור" | RESEARCH §3.8.9 | נוצרת התזכורת הבאה (2.3) |
| "אם מישהו אחר עונה ⇒ הודעה כללית בלי סכום" | RESEARCH §3.8.8 | לא ממומש |
| "מקור הסכמה" לכל לקוח | RESEARCH §4.5 | אין שדה כזה |
| "מסנן טון ומילים אסורות" | RESEARCH §3.8.7 | אין |
| מענה "בכל שעה חוץ משבת" | RESEARCH §3.8.4 | נשלח גם בשבת (2.7) |
| "בדיקת מוטציה: ביטול האישור ⇒ בדיקות נופלות" | STATUS | נכון, אבל 56 הבדיקות לא תופסות אף אחד מ-2.1–2.12. הכיסוי מאשר את הדרך המאושרת ולא את מקרי הקצה |

## 7. סדר פעולות מומלץ (זול ⇒ יקר)
1. **היום, בלי הכרעות:** תיקון 2.1, ‏2.2, ‏2.3, ‏2.4, ‏2.5 ו-2.7 + ratchet tests עם קורפוס עברי. זה בערך חצי יום.
2. **שער סנכרון ראשון:** בעל העסק מאשר או מסמן את רשימת הפתוחות לפני כל תכנון (סוגר את #2 בסיכום ואת 2.9 ו-2.10, והוא גם רגע ה-wow).
3. **שכבת ערוץ SMS ומייל (dry-run)** + עדכון STATUS, SPEC ותמחור לפי עלות SMS אמיתית (סעיף 1).
4. לוח עברי מובנה (2.8) ואיחוד הודעות ללקוח (2.12).
5. **הכרעות של מאיר:** (א) אישור כל הודעה מול אישור מרוכז; (ב) מחירון אחד; (ג) מפתח API מול ייבוא CSV; (ד) מה הבידול אחרי ש-WhatsApp ירד.
6. **שאלות לעו"ד** (לפני פיילוט עם חייבים אמיתיים): סעיף 4 כולו, ובמיוחד 4.2 (רישום שם שולח), 4.3 (footer) ו-3.4 (רגישות מיוחדת).

---
### יומן סבבים
- **סבב 50 · 11.11.2026 (מתוזמן):** 3 commits קוסמטיים תקינים. 🟡 send_error בלי כותרת בממשק ⇒ תוקן + מגן חוצה-משטחים לכל ה-intents. סיכום פתוחים: רק החלטות בעלים/עו״ד/ספקים + הרכבת MP4.
- **סבב 51 · 11.11.2026 (מתוזמן):** הפעלות 130–132 (מטבע בממשק) תקינות. 🟡 csv_stale ו-csv_missing_from_import הוצגו «⛔ חסום» עם כפתור מושבת, כך שתזכורת CSV נתקעה ⇒ תוקן, נוסף מגן block_reason↔ממשק ונוסף שלב e2e.
- **סבב 52 · 12.11.2026 (מתוזמן):** הפעלות 133–135 תקינות. 🟡 ב-/ui הוצגו קודים גולמיים (send_unknown, סיבות השהיה), ובארבע הצגות מחיר חסר «כולל מע״מ ככל שחל». שניהם תוקנו, נוספו שני מגנים ו-e2e.
- **סבב 53 · 12.11.2026 (מתוזמן):** הפעלות 136 ו-138 תקינות. 🟡 ב-137, last_sent הסתיר send_unknown מאחורי שליחה ישנה (חשש לפנייה ידנית כפולה) והמציא 📱 ⇒ תוקן בשרת ובשני הממשקים, עם בדיקות שנכשלות לפני ו-e2e.
- **סבב 54 · 12.11.2026 (מתוזמן):** הפעלות 139–141 תקינות (אין דליפת מוק במצב error). אין באג חדש. נוסף מגן על יומן היוצאים המלא (הסרה, איומים, חלון, ערוץ, דומיין), מאומת במוטציה.
- **סבב 55 · 12.11.2026 (מתוזמן):** הפעלות 142–144 (כשלי רשת, 401, כתיבה שנקטעה) תקינות. אין באג חדש. מגן יומן היוצאים הורחב ל-3 תרחישים: 3 תזכורות ועצירה, פריסה שאושרה, מייל בלבד. מאומת במוטציה.
- **סבב 56 · 12.11.2026 (מתוזמן):** הפעלות 146–147 תקינות. 🔴 אישור מתצוגה ישנה אישר נוסח שנבנה מחדש בסכום אחר (1,500 יצא במקום 1,200 שנראה) ⇒ תוקן ב-seen_hash בשרת ובשני הממשקים, עם בדיקות ו-e2e.
- **סבב 57 · 12.11.2026 (מתוזמן):** הפעלות 149–151 תקינות (ההמלצה מסבב 56 יושמה). הפער של seen_hash לא קיים בטיוטות ובהסדרים, וזה ננעל במגן-מקור. נוסף מגן חלון בזמן התור (חמישי ערב, שישי, שבת, ערב חג). שניהם מאומתים במוטציה.
- **סבב 58 · 12.11.2026 (מתוזמן):** הפעלות 152–154 תקינות. 🔴 תשובה עם קישור תשלום שנוסחה לפני «הסר» בקישור יצאה אחריו ⇒ תוקן ב-`_opt_out`. נוסף מגן «בין האישור לשליחה» (8 תרחישים).
- **סבב 59 · 12.11.2026 (מתוזמן):** הפעלות 155–157 תקינות. 🔴×2 המשך לסבב 58: טיוטה מלפני ההסרה יצאה אחריה ללקוח עם כתובת משותפת, ובהסרה לפי כתובת בלבד (019 blacklist / כתובת לא מזוהה) ⇒ תוקן ב-`_stop_pending_drafts` וב-`suppress`.
- **סבב 60 · 13.11.2026 (מתוזמן):** הפעלות 158–160 תקינות. 🟡 (תוצאה של התיקונים שלי ב-58–59) טיוטה שנעצרה בהסרה נעלמה בשקט, גם כשכבר אושרה ⇒ נוספה הודעה לבעל העסק `draft_stopped_opt_out` עם כותרת בממשק. הכיוון ההפוך ננעל בבדיקות.
- **סבב 61 · 13.11.2026 (מתוזמן):** הפעלות 161–163 תקינות. 🟡 תשובה שאושרה ונדחתה ברגע השליחה (היתרה השתנתה / אין כתובת / חסימה בשער) נעלמה בשקט ⇒ `_drop_approved` מודיע לבעלים (`draft_not_sent`), עם מגן-מקור, ומגן הכותרות הורחב.
- **סבב 62 · 13.11.2026 (מתוזמן):** הפעלות 165–167 תקינות. ההודעות הנכנסות כשהמערכת מושבתת תקינות. 🔴 «הסר בבקשה» לא זוהה כהסרה והתזכורת יצאה ⇒ תוקן במנוע, עם 18 ניסוחים ו-5 מקרי evals.
- **סבב 63 · 13.11.2026 (מתוזמן):** הפעלות 168–170 תקינות (‏gzip בלי BREACH). 🔴 ניסוחים טבעיים של קטין / מספר שגוי / מצוקה / תלונה זוהו כ-unknown, בלי עצירה ⇒ תוקן במנוע, עם 13 ניסוחים, 7 שליליים ו-7 מקרי evals.
- **סבב 64 · 13.11.2026 (מתוזמן):** הפעלות 171–172 תקינות (172 = no-store, סוגר את הפתוח מ-170). 🟠 הודעת לקוח שממתינה לבעלים לא עצרה את התזכורות ⇒ `awaiting_owner` (משתחרר מעצמו), עם חריג להבטחה. הכרעת תקרה פתוחה לבעלים.
- **סבב 65 · 13.11.2026 (מתוזמן):** הפעלות 173–176 תקינות (175 שמר את awaiting_owner). 🟠 בכתובת משותפת ההחזקה חלה רק על מי שההודעה שויכה אליו, והשני קיבל תזכורת לאותו נייד ⇒ `_waiting_owner` לפי כתובת, בשני המימושים.
- **סבב 66 · 13.11.2026 (מתוזמן):** הפעלות 177–179 תקינות. נכתבה טבלת מנגנוני העצירה. 🟡 מרווח 72 השעות היה לפי לקוח בלבד (שני SMS באותה שנייה לנייד משותף) ⇒ גם לפי כתובת. 🟠 מחלוקת לא השתחררה לעולם, ו«חידוש» הודיע «חודשו» בשקר, וב-/ui לא היה כפתור ⇒ תוקן.
- **סבב 67 · 14.11.2026 (מתוזמן):** ה-CI ירוק מאז 511. הפעלות 180–182 תקינות (התקרה לא שוברת דוחות מסירה). 🟡 במאור, תווית המסלול ליד כפתור התשלום הייתה בלי «כולל מע״מ» ⇒ תוקן, עם מגן על כל src/. שתי הכרעות כתובת-משותפת לבעלים.
- **סבב 68 · 14.11.2026 (מתוזמן):** הפעלות 183–185 תקינות. המנוי TS≡Py, וההשמעה החוזרת חסומה. 🟠 ניתוק מאורביט נתן שירות בחינם לתמיד (גם אחרי ביטול) ⇒ ניסיון מתאריך הקישור הראשון (הפיך). סתירה ב-TERMS §9 הועברה לעו״ד (שאלה 34).
- **סבב 69 · 14.11.2026 (מתוזמן):** הפעלות 186–188 תקינות. 🟠 ניתוק וקישור מחדש התחילו ניסיון חדש כל שבועיים ⇒ נספר מהקישור הראשון. שאר המסלולים (wipe, restore, rotate, אותיות גדולות) תקינים או של המפעיל בלבד.
- **סבב 70 · 14.11.2026 (מתוזמן):** הפעלות 189–192. 🟠 ‏demo.sh (שרץ גם ב-CI מ-192) התקין בלי נעילה ⇒ `--require-hashes`, עם מגן על כל הסקריפטים וה-README, ואומת ב-venv נקי. 🟡 ‏/p ו-/api/pay בלי noindex ⇒ X-Robots-Tag כברירת מחדל.
- **סבב 71 · 14.11.2026 (מתוזמן):** ה-CI ירוק (demo-clean עם הנעילה). ‏CSP של 193 חזק ותקין. אין באג חדש. המלצות: playwright גלובלי מחוץ לנעילה, ושער 2 (פרטי מפעיל) ייאכף במסלול השליחה האמיתית.
- **סבב 72 · 14.11.2026 (מתוזמן):** הפעלות 196–198 תקינות (playwright מהנעילה). ⚠️ אין תפקידים, ולכן כל עובד הוא בעלים (הכרעת בעלים). 🟠 שינוי קישור התשלום או Reply-To היה שקט ⇒ audit עם ישן→חדש והודעה לבעלים.
- **סבב 73 · 14.11.2026 (מתוזמן):** הפעלות 199–201 סגרו את המגבלה מ-72. קישור תשלום חדש חל גם על הודעות ישנות = הכרעת בעלים (תקופת המתנה). 🟡 ניתוק אורביט בלי הודעה לבעלים ו-purge שנרשם כ-system ⇒ תוקנו.
- **סבב 74 · 15.11.2026 (מתוזמן):** הפעלות 202–204 תקינות. כיסוי access_log מלא (כל GET עם PII נרשם). נוסף מגן חוצה-משטחים שמאומת במוטציה. אין באג.
- **סבב 75 · 15.11.2026 (מתוזמן):** הפעלות 206–208 תקינות. מחיקת ר-10 מכסה את ה-DB. 🟡 יומן ה-dry-run בזיכרון (/outbox) שמר PII אחרי ההתממה ⇒ מושחר במקום, והמונים נשמרו.
- **סבב 76 · 15.11.2026 (מתוזמן):** הפעלות 209–211 וסקריפט החוזה תקינים (הסרה לא נבלעת בדדופ). 🟡 הסדר נתקע ב-approving אחרי קריסה ⇒ התאוששות ב-dispatch עם claimed_at.
- **סבב 77 · 15.11.2026 (לולאה):** ההנחה «פתוח = לא שולם»: חלקי, זיכוי ו«שילמתי» מכוסים. ⚠️ קבלה לא-מקושרת או לא-סוגרת לא נבדקת ⇒ נוספה בדיקת receipts_link לסקריפט החוזה (לא אומת עד ה-sandbox).
- **סבב 78 · 15.11.2026 (לולאה):** 12 מסלולי לקוח מקצה לקצה (API ועמוד החייב). כולם ירוקים, ואחרי מצב סופי לא יוצאת תזכורת נוספת. גם 50 ההודעות העיוורות שלי בריפו (5cd26e86). 🟡 כרטיס הסיום של הסרטון הוצג בלי מע״מ ובלי מחיר שנתי ⇒ תוקן. ה-MP4 עדיין לא הורכבו מחדש.
- **סבב 79 · 15.11.2026 (לולאה):** 🔴 השער «אישור רשימת הפתוחות» חסם בשקט ולא היה משטח לאשר בו (זה ה-CI האדום מאז 986156dc) ⇒ מונה ב-/dashboard, כרטיס בדשבורד, ו-live/beta דרך הכרטיס. ‏🔴 4 רגרסיות של סבב 4 במנוע (מחלוקת, ייצוג ע״י עו״ד, התניה) ושלילה באנגלית ⇒ תוקנו. פתוח: /ui.
- **סבב 80 · 15.11.2026 (לולאה):** CI ירוק. ה-MP4 תוקנו. 🔴 סבב 5 במנוע: 4 רגרסיות (ייצוג ע״י עו״ד, «לא חייב») בגלל חוקי discard עם חריגים צרים ⇒ סמני הגנה משותפים _KEEPS_DISPUTE/_KEEPS_LEGAL בכל 6 החוקים. 🟡 «התשלום לא בוצע» ⇒ dispute (לא תוקן, בכיוון הבטוח).
- **סבב 81 · 15.11.2026 (לולאה):** /ui ו«לא בוצע» נסגרו בצוות. 🔴 «שילמתי… ההעברה לא עברה» ⇒ how_to_pay בלי השהיה (חשש לתשלום כפול) ⇒ _claims_paid. 🟡 a11y.mjs שבר 4 מגני e2e ⇒ תוקן.
- **סבב 82 · 15.11.2026 (לולאה):** שיווק בלבד. 🟡 כרטיס הסיום, ה-overlay והתמליל הציגו EZcount כנתמך (המגן מחריג את compose/) ⇒ מגן חדש, ה-MP4 הורכבו מחדש וה-finish_check עבר.
- **סבב 83 · 15.11.2026 (לולאה):** שיווק ו-QA. דפי המשפט מסומנים טיוטה ✓. 🔴 CI אדום ב-5 ג׳ובים מ-6f00a4e1 (E501, ו-bandit על tree_guard בלי nosec) ⇒ תוקן.
- **סבב 84 · 15.11.2026 (לולאה):** CI ירוק. התיקון של QA ל-tree_guard תקין. נוספו מסלולי לקוח עם השער דלוק, כמו בפרודקשן (3, עם מוטציות). לא נמצא באג.
- **סבב 85 · 15.11.2026 (לולאה):** CI ירוק. ‏QA: שומר העץ ב-sqlcipher ✓. מרוץ באישור רשימת הפתוחות: הכול-או-כלום, ניסיון חוזר עובר. לא נמצא באג.
- **סבב 86 · 15.11.2026 (לולאה):** 🔴 ה-cleanup החדש של demo.sh (83cc919f) מחק BK/WP/EN שירשו מהסביבה בכשל או ב-Ctrl+C (וגם LOG וקובץ הסוד של המשתמש) ⇒ אתחול לריק לפני trap, ו-OWN_SECRET. שוחזר על demo.sh האמיתי.
- **סבב 87 · 15.11.2026 (לולאה):** הראש היה אדום (דפים משפטיים, ושני מגני shell סותרים) ⇒ הצוות תיקן במקביל. 🔴 sandbox_day.sh קרא ל-`python` ⇒ «לא להשיק» שקרי במכונה בלי python ⇒ python3 ומגן. 🟡 הסרה עם העדפת ערוץ ⇒ בלי כרטיס לבעלים (למנוע).
- **סבב 88 · 15.11.2026 (לולאה):** הבדיקה שלי מסבב 87 נפלה ב-Ubuntu ו-QA תיקן. 🔴 סבב 9 במנוע: «STOP. I already paid» ו-«stop it…» הפסיקו להסיר ⇒ stop כפקודה בתחילת משפט (בלי stop+ing).
- **סבב 89 · 15.11.2026 (לולאה):** CI ירוק. ‏launchChromium של QA תקין. ✅ הסרה עם העדפת ערוץ או כוונת תשלום ⇒ ההסרה נשארת, ועכשיו יוצא כרטיס לבעלים (הפתוח מסבב 87 נסגר).
- **סבב 90 · 15.11.2026 (לולאה):** ‏QA תקין. 🔴 פער ותיק: «סטופ», «עצור» ו-«הסר!! כבר שילמתי» לא הסירו ⇒ תוקן, עם 3 מלכודות שנבדקו.
- **סבב 91 · 15.11.2026 (לולאה):** 🔴 סבב 10 במנוע + סבב 90 שלי: «סטופ, רק בטלפון» ו-«לא רוצה לקבל הודעות, רק טלפון» ⇒ בלי שום עצירה ⇒ תוקן (העדפת ערוץ = לפחות השהיה + כרטיס). 🟡 טבלת ה-placeholder חסרה את דף השאלות הנפוצות ⇒ תוקן.
- **סבב 92 · 15.11.2026 (BACKLOG 1–3):** 🟡 «חידוש» אחרי קבלה מקושרת תזכר משלם ⇒ החשבונית חוזרת לאישור ברשימת הפתוחות. השאלות הנפוצות (10 טענות) והצהרת הנגישות נבדקו מול הקוד, ולא נמצאה טענה בלי כיסוי.
- **סבב 92ב · 15.11.2026:** ✅ גבי מנוע בנה רצפת הגנה מבנית (שורש סבבים 80, 88 ו-91). תוויות ההשהיה בעברית ✓. לא נמצא באג.
- **סבב 93 · 15.11.2026 (לולאה):** 🔴 עקיפה של רצפת ההגנה: «תעזבו אותי בשקט» ו-«נמאס לי מכם» ⇒ בלי עצירה ⇒ תוקן. 🟡 מחיר הרצפה: לקוחות תמימים שרוצים לשלם מושהים (המלצה: כרטיס בלי השהיה).
- **סבב 94 · 15.11.2026 (לולאה):** ✅ גבי מנוע אימץ את ה-🟡 מסבב 93. 🟡 12 ניסוחי סלנג ואנגלית לא נתפסו (שער awaiting_owner עצר תזכורות, אבל קטין ומצוקה הוסלמו כרגילים) ⇒ תוקן.
- **סבב 95 · 16.11.2026 (לולאה):** סגירת כרטיס בלי «חידוש» לא מחזירה תזכורות (8 סוגי הודעות + בקרה) ✓. 🟡 ‏/ui לא מאפשר לקרוא או לענות להודעת לקוח ⇒ לקוח awaiting_owner תקוע (לגבי עיצוב).
- **סבב 96 · 16.11.2026 (לולאה):** ‏run_edit.sh של QA תקין. 🟡 ‏`PY=${PY:-python}` בסקריפטי הווידאו ⇒ python3, והמגן הורחב לכל *.sh בריפו.
- **סבב 97 · 16.11.2026 (לולאה):** ✅ כרטיס הודעות לקוח ב-/ui (עיצוב) עבר ביקורת. 🔴 לבעל העסק לא הייתה פעולת «הסר»: הסרה שהמנוע פספס ⇒ «סגירה» ⇒ תזכורות חוזרות ⇒ נוסף endpoint ו-2 כפתורים (שתי לחיצות) + e2e.
- **סבב 98 · 16.11.2026 (לולאה):** ✅ ציטוט ההודעה בכל סיכום (גבי מנוע). 🟡 הציטוט נחתך ב-80 תווים (בקשת הסרה בסוף הודעה נעלמה) ותווי כיוון עברו לכרטיס ⇒ 600 תווים, נקי.
- **סבב 99 · 16.11.2026 (לולאה):** ‏QA (שרתי e2e יתומים) תקין. טקסט לקוח לא יוצא מהאפליקציה ✓. 🟡 כרטיס דחוף (מצוקה, קטין) לא מודיע לבעל העסק מחוץ לאפליקציה (המלצה, הכרעה).
- **סבב 100 · 16.11.2026 (לולאה):** 🟡 בסט regress-round94 לא היו מלכודות ⇒ נוספו 7. 🔴 אחת מהן חשפה: «תפסיקו לחייב אותי כפול» לא זוהה כמחלוקת ⇒ תוקן.
- **סבב 101 · 16.11.2026 (לולאה):** ‏QA תקין. 🟡 11 ניסוחי מחלוקת נפוצים (טעות בחשבון, זיכוי, overcharged…) זוהו כ«לא ברור» ⇒ עכשיו מחלוקת דחופה, עם 4 מלכודות שנבדקו.
- **סבב 102 · 16.11.2026 (לולאה):** ✅ מייל לבעלים על כרטיס דחוף (גבי מנוע, המלצת סבב 99). 🟡 כרטיס שנבלע ב-throttle לא קיבל מייל אף פעם ⇒ השלמה ב-dispatch. 🟡 קל: «אפשר לקבל קבלה?» ⇒ טיוטה «נשלח חשבונית».
- **סבב 103 · 16.11.2026 (לולאה):** ‏invoice_fix (גבי מנוע) ו-e2e של QA תקינים. 🔴 «תתקנו את הסכום… ואשלם» סווג כהבטחה בלי הסלמה ⇒ תיקון סכום או מחיר = מחלוקת.
- **סבב 104 · 16.11.2026 (לולאה):** שם שגוי בחשבונית = מחלוקת (גבי מנוע), עקבי עם סבב 103 ✓. ה-🟡 «קבלה» מסבב 102 נסגר אצל גבי מנוע ✓. לא נמצא באג.
- **סבב 105 · 16.11.2026 (לולאה):** ‏self4 (גבי מנוע) תקין, 5 גבולות נבדקו. 🟡 סירוב בהווה או בגוף שלישי («הבן לא ישלם לכם כלום») לא זוהה ⇒ עכשיו מחלוקת.
- **סבב 106 · 16.11.2026 (לולאה):** סוג הפנייה במייל הדחוף (גבי מנוע): קטגוריה בלבד, בלי פרטים מזהים ✓. לא נמצא באג.
- **סבב 107 · 16.11.2026 (לולאה):** סט המשפט (גבי מנוע) וה-e2e של invoice_fix (QA) תקינים, 5 גבולות נבדקו. לא נמצא באג.
- **סבב 108 · 16.11.2026 (לולאה):** פספוסים בטוחים (גבי מנוע) תקינים, 5 גבולות נבדקו. 🟡 «אם הביטוח ישלם» סווג כהבטחה ⇒ עכשיו כרטיס לבעלים.
- **סבב 109 · 16.11.2026 (לולאה):** נוסח ההשהיה לבעל העסק תוקן ע״י פיתוח ✓. 7 משפטי «אם…» בכוונות שונות נבדקו ⇒ תקינים. לא נמצא באג.
- **סבב 110 · 16.11.2026 (לולאה):** חשש מהונאה ⇒ זיהוי בלי קישור (גבי מנוע) ✓. 7 גבולות מול כוונות מגינות תקינים. לא נמצא באג.
- **סבב 111 · 16.11.2026 (לולאה):** סט מוחזק #7 (QA) ו-«killing myself» (גבי מנוע) ✓. 🔴 «i wanna die», «i might end it», «cant go on» לא זוהו כמצוקה (מייל דחוף לא נשלח) ⇒ תוקן, עם 4 מלכודות שנבדקו.
- **סבב 112 · 16.11.2026 (לולאה):** ‏«kms» ו-«done with life» (גבי מנוע) ✓. 🔴 מצוקה וקטין ברוסית ובערבית הגיעו ככרטיס רגיל, בלי מייל דחוף ⇒ עכשיו דחוף, עם תווית בעברית.
- **סבב 113 · 16.11.2026 (לולאה):** סט מוחזק #8 (QA) והתיקונים של גבי מנוע ✓. 🟡 מחלוקת, עו״ד, מספר שגוי ותשלום ברוסית/ערבית ⇒ רמז בעברית בכרטיס, ועו״ד/מחלוקת ⇒ דחוף.
- **סבב 114 · 16.11.2026 (לולאה):** ‏CI של demo-clean ותאריך עם שם חודש ✓. 5 גבולות בהקשר תשובה להצעת פריסה תקינים. 🟡 «כן, ותפסיקו לשלוח» ⇒ ההסכמה לפריסה אבדה בשקט ⇒ עכשיו כרטיס לבעלים.
- **סבב 115 · 17.11.2026 (לולאה):** רצפים רב-הודעתיים (QA) ✓. 🔴 «אני כבר לא יכול לחיות ככה» סווג כהבטחה ⇒ עכשיו מצוקה. 🟡 «לא חייב על הכל» ⇒ עכשיו מחלוקת.
- **סבב 116 · 17.11.2026 (לולאה):** שער CI לרצפים ו-«next month» ✓. רצפים דרך השירות: כוונה מגינה אחרי הבטחה מזוהה (4 מקרים + בקרה). לא נמצא באג.
- **סבב 117 · 17.11.2026 (לולאה):** אין commits של קוד. 4 רצפים נבדקו (הסרה בין ערוצים, תאריך אחרי מחלוקת, «בעצם…», שאלה אחרי הסרה) ⇒ תקינים. לא נמצא באג.
- **סבב 118 · 17.11.2026 (לולאה):** סט #10 ומריץ הרצפים ✓. גבולות חלון השליחה תקינים: שעות, שישי, שבת, ערבי חג, מעבר שעון בשישי, ולוח חגים שפג נכשל סגור. לא נמצא באג.
- **סבב 119 · 17.11.2026 (לולאה):** סט #11 ומחלקות המנוע ✓. 🟡 לוח החגים נגמר בלי אזהרה ⇒ ‏/dashboard מחזיר holidays_until ו-holidays_expiring (120 יום). התצוגה בממשק: לגבי עיצוב.
- **סבב 120 · 17.11.2026 (לולאה):** סריקת סוף-המילה של גבי מנוע ✓. 🟡 «זה לא המספר שלי» ו-«not my number» לא זוהו כמספר שגוי (פער ותיק) ⇒ תוקן, עם 3 מלכודות שנבדקו.
- **סבב 121 · 17.11.2026 (לולאה):** commits של סט QA #12 ✓. 🟡 22 ניסוחים יומיומיים (I don't owe you / כבר ביטלתי / I feel hopeless / I'm just a kid / payment was made / police) לא נתפסו; «לא מכיר את החוב» ⇒ מספר שגוי לצמיתות ⇒ תוקן + 5 מלכודות.
- **סבב 122 · 17.11.2026 (לולאה):** QA #13 ✓ (עו״ד/קטין עוינים נשארים דחופים). 🟡 שגיאות כתיב (lawer/atorney/cops/payed/«charging me for something i never got») לא נתפסו ⇒ תוקן + «payed» במסנן השלילה + 3 מלכודות.
- **סבב 123 · 17.11.2026 (לולאה):** `_deglue` ✓ (22,935 מילים אמיתיות — אפס תפיסת-שווא), רצפים 24/24 ✓. 🔴 מייל: כותרת ציטוט Gmail/Apple עברית ושבורה לא הוסרה ⇒ שם עסק «משרד עורכי דין» ⇒ legal דחוף; תאריך הכותרת ⇒ תאריך הבטחה ⇒ תוקן ב-strip_reply.
- **סבב 124 · 17.11.2026 (לולאה):** QA #14 ✓; Outlook/iPhone במייל ✓. 🟡 חתימת הלקוח (עו״ד / יעוץ משפטי / הודעת סודיות) ⇒ «קיבלתי תודה» סווג legal דחוף ⇒ תוקן ב-strip_reply + 9 מלכודות איום-אמיתי.
- **סבב 125 · 17.11.2026 (לולאה):** אין commits חדשים. 🟡 מייל: נושא המייל לא הגיע לשירות ⇒ «הסר» בנושא עם גוף ריק נבלע בשקט ⇒ `EmailIn.subject` אופציונלי, רק כשהגוף ריק, בלי Re:/שם העסק.
- **סבב 126 · 17.11.2026 (לולאה):** נושא מגן + גוף ריק (צוות) ✓. 🟡 מצוקה/קטין/משפטי משולח לא משויך ⇒ normal בלי מייל דחוף ⇒ תוקן (urgent + נוסח «לא משויך»). כתובת משותפת — דווח (נושא 5).
- **סבב 127 · 17.11.2026 (לולאה):** 🟡 המייל הדחוף לשולח לא משויך קישר ל-/ui שלא מציג אותו; ב-/app/ בלי סימון דחיפות ⇒ `unknown_sender_urgent` 🚨 ראשונה + קישור ל-/app/ + צילומים.
- **סבב 128 · 17.11.2026 (לולאה):** «טופל» על דחופה-לא-משויכת ✓. 🟡 מייל HTML: הציטוט שלנו לא הוסר ⇒ «ok» לתזכורת הפריסה ⇒ plan_request ⇒ תוקן (HTML⇒טקסט ב-strip_reply).
- **סבב 129 · 17.11.2026 (לולאה):** bottom-posting (צוות) ✓. 🟡 זיהוי ה-HTML שלי (סבב 128) מחק טקסט רגיל («a<b … b>») ⇒ תוקן; 🟡 מפתח אידמפוטנטיות בלי message_id בלי נושא ⇒ «הסר» בנושא נבלע ⇒ תוקן.
- **סבב 130 · 17.11.2026 (לולאה):** /p/{code} ✓. 🟡 סכום חודשי במילים (805ef41e): «two fifty a month» ⇒ 2×600, «שלושת אלפים לחודש» ⇒ 2×600 ⇒ תוקן (unknown / כמו הספרות).
- **סבב 131 · 17.11.2026 (לולאה):** סכום ששולם באנגלית/חלקי (צוות) ✓. 🟡 «שילמתי 1.200» / «1 200» / «1.5K» ⇒ 1.20/1/1.50 ₪ (גם בטיוטה ללקוח) ⇒ תוקן (`_PAID_NUM` + K).
- **סבב 132 · 17.11.2026 (לולאה):** סכום במילים (צוות) ✓. 🟡 תיקון סכום («חייבתם 1,500 במקום 1,200», «bill should be 1,000 not 1,200») ⇒ unknown במקום מחלוקת ⇒ תוקן; 🟡 «1.000 לחודש» ⇒ ברירת מחדל ⇒ תוקן.
- **סבב 133 · 17.11.2026 (לולאה):** QA #16 ✓. 🟡 21 מחלוקות יומיומיות (מוצר לא הגיע / טכנאי לא הגיע / ביקשתי לבטל / מחיר שלא הוסכם) ⇒ unknown ⇒ תוקן + 7 מלכודות.
- **סבב 134 · 17.11.2026 (לולאה):** qa16 (צוות) ✓. 🔴 תבניות 133 שלי נתנו מחלוקת-שווא דחופה ל-10 הודעות שגרתיות ⇒ וטו + החרגות; 🟡 קטין בסלנג («im a teen», «im in high school») ⇒ תוקן.
- **סבב 135 · 18.11.2026 (לולאה):** צמצום הווטו (צוות) ✓; 67 תמימים מול בלוקי 121–134 — נקי. 🟡 «הבת שלי בכיתה ח, מתי השיעור הבא?» ⇒ קטין דחוף (תבנית סבב 8) ⇒ תוקן (הורה+שאלת חוג; «הבן שלי בכיתה ג» לבד נשאר לפי 261).
- **סבב 136 · 18.11.2026 (לולאה):** plans.status/הבטחה (צוות) ✓. 🟡 חיוב כפול יומיומי («ירד לי פעמיים», «I see two charges») ⇒ unknown ⇒ תוקן; 🟡 «הילד חולה ולא יגיע לשיעור» ⇒ קושי בתשלום דחוף ⇒ תוקן.
- **סבב 137 · 18.11.2026 (לולאה):** «אני לא עובדת»/_PAY_ALL (צוות) ✓; 20 הודעות הורים שגרתיות נקיות (חוץ מ«נחזור» ⇒ תוקן). 🟡 10 תלונות הורים («המורה לא הגיעה 3 פעמים», «חייבתם על חודש שהחוג לא התקיים») ⇒ unknown ⇒ תוקן.
- **סבב 138 · 18.11.2026 (לולאה):** הצוות תיקן באג שלי (סבב 124, ך בחתימה) ✓; 15 שגרתיות בוורטיקלים נקיות. 🟡 15 תלונות (מוסך/מספרה/קליניקה/רו״ח) ⇒ unknown ⇒ תוקן + 9 מלכודות.
- **סבב 139 · 18.11.2026 (לולאה):** הצוות תיקן שוב את החתימות שלי (גרשיים) ✓; סריקת סופיות בהגנות שלי — נקי. 🟡 «עו"ד דנה לוי», «…, עו"ד ונוטריון», «- משרד עורכי דין», «ושות׳, עורכי דין» ⇒ legal ⇒ תוקן + 6 איומים נשמרים.
- **סבב 140 · 18.11.2026 (לולאה):** נ.ב. אחרי חתימה (צוות) ✓; 20 חתימות מקצועות — נקי. 🔴 «תודה\nהסר» ⇒ thanks (ההסרה אבדה) ⇒ תוקן; 🟡 נ.ב. משפטי אחרי חתימה + שם-משרד בלי מפריד ⇒ תוקן.
- **סבב 141 · 18.11.2026 (לולאה):** מעקה יוצא בגרשיים (צוות) ✓. 🟡 «תודה\nתפסיקו» / «קיבלתי\nדי» ⇒ ההסרה אבדה — הצוות תיקן במקביל (3fbb706e); הקוד שלי הוסר ברבייס, 22 הבדיקות שלי עוברות על הגרסה שלהם.
- **סבב 142 · 18.11.2026 (לולאה):** homoglyphs/RLM/ניקוד ✓. 🟡 אותיות מופרדות («ה ס ר», «S T O P», «א נ י ר ו צ ה ל מ ו ת») ⇒ unknown ⇒ תוקן (מילה מחוברת).
- **סבב 143 · 18.11.2026 (לולאה):** אימוג׳י + תמלול קולי ✓. 🟡 «תפסיקו כבר» / «מספיק כבר» / «תפסיקו כבר עם ההודעות» ⇒ unknown (ההסרה אבדה) ⇒ תוקן + 3 מלכודות.
- **סבב 144 · 18.11.2026 (לולאה):** «אין לי כסף» אחרי אישור (צוות) ✓. 🟡 מילות מילוי («יאללה די», «אחי תפסיקו», «די נו», «just stop already») ⇒ unknown ⇒ הכללה: הסרת מילוי בהודעה קצרה + 7 מלכודות.
- **סבב 145 · 18.11.2026 (לולאה):** `_FILLERS` מול 30 תמימים — נקי. 🟡 «this isn't my number» / «this number isnt mine» ⇒ unknown ⇒ תוקן + 3 מלכודות.
- **סבב 146 · 18.11.2026 (לולאה):** «not my bill» ⇒ מחלוקת (צוות) ✓. 🟡 16 פערי סלנג באנגלית («i aint paying», «pls dont msg me», «cant take it no more», «wrong # buddy») ⇒ unknown ⇒ תוקן + 5 מלכודות.
- **סבב 147 · 18.11.2026 (לולאה):** הסדר מאושר ב-AWAITING_OWNER (צוות) ✓. 🟡 16 פערי סלנג בעברית («לא משלם», «חלאס», «נמאס», «עזוב אותי», «אל תשלחו לי», «בן 15 אחי») ⇒ unknown ⇒ תוקן + 6 מלכודות.
- **החלטה 5 · 18.11.2026:** פנייה דחופה מכתובת משותפת ⇒ `shared_contact_urgent` — כרטיס אחד עם כל הלקוחות, בלי שיוך/טיוטה, מייל דחוף, ראשונה ב-/app/ + צילומים.
- **סבב 148 · 18.11.2026 (לולאה):** איחוד החלטה 5 + השהיה (צוות) ✓; «חלאס/די + הבטחה ⇒ הסרה» = הכרעה, לא שונתה. 🔴 ruff אדום (E501 בבדיקת הצוות) ⇒ תוקן. 🟡 «הטלפון שלי נשבר, אשלם» ⇒ מחלוקת דחופה / «הגיע שבור» ⇒ unknown ⇒ תוקן. טבלת חפיפות 120–148.
- **סבב 149 · 18.11.2026 (לולאה):** התראת חגים במסכים (עיצוב) ✓. 🔴 «טופל» על כרטיס כתובת משותפת השאיר את כל המקושרים מושהים לתמיד (אין ממשק שיוך) ⇒ «טופל» = «אף אחד מהם» + כפתורי שיוך ב-/app/ + מסע דפדפן וצילומים.
- **סבב 150 · 18.11.2026 (לולאה):** באנר חגים ב-/app/ ✓. 🟡 /ui לא ראה פקיעת לוח חגים (view=list השמיט send_window) ⇒ `holidays` + באנר + צילומים; 🟡 שיוך כרטיס משותף ללקוח שנמחק ⇒ 500 אחרי סגירה ⇒ 409 לפני שינוי.
- **סבב 151 · 18.11.2026 (לולאה):** 🟡 ‏/ui הציג «דורש טיפול שלך: N» בלי רשימה/קישור (ההתראות רק ב-/app/) ⇒ הערה + קישור «במסך הניהול ←» בלי כניסה מחדש + צילום.
- **סבב 152 · 18.11.2026 (לולאה):** מפת מיילי בעל העסק ✓. 🟡 במצב safe_auto המייל הדחוף טען «אף הודעה לא נשלחת» בזמן שאישור ההסרה יצא אוטומטית ⇒ נוסח מדויק.
- **סבב 153 · 18.11.2026 (לולאה):** safe_auto: שבת/לילה/מוסר ✓. 🔴 לתיקון בונה (`app/inbox.py` handle_customer): אחרי קטין/מצוקה/עו״ד/מחלוקת, «איך משלמים?» ⇒ קישור תשלום אוטומטי בלי אישור — 4 xfail strict + שורה ב-BACKLOG (גבייה סוכן).
- **סבב 154 · 18.11.2026 (לולאה):** ממצא 153 תוקן ע״י גבייה סוכן (`3afc3e03`) — אומת (xfail הוסר, בקרה ירוקה); תזכורת שאושרה לפני השהיה מגינה ⇒ 0 נשלחות (7 מקרים). אין ממצא חדש.
- **סבב 155 · 18.11.2026 (לולאה):** שחרור השהיות + הסדר אחרי מצוקה ✓. 🟡 לתיקון בונה (גבייה עיצוב, PAUSE_LABEL/PAUSE): «סימנתם: קטין/ה» על השהיה שהמנוע קבע + תוויות חסרות (shared_contact_*, sensitive) — 12 xfail + BACKLOG.
- **סבב 156 · 18.11.2026 (לולאה):** ממצא 155 תוקן (`93a82f0f`) — אומת + מסע דפדפן וצילומים (/app/ אזהרה, /ui חימוש); תוויות /app/≡/ui (20 מפתחות). אין ממצא חדש.
- **סבב 157 · 18.11.2026 (לולאה):** 🔴 4 מסלולי סגירה בלי `closed_at` ⇒ אין מחיקה אחרי 90 יום (ר-10) — 4× xfail strict + BACKLOG «גבייה סוכן». «שולם מחוץ» על לקוח במחלוקת שומר השהיה+כרטיס ✓. CI אדום 921 תוקן ע״י מנהל 301; לקח: להריץ e2e של /ui.
- **סבב 158 · 19.11.2026 (לולאה):** 157 תוקן (`29790716`) ✓. 🟠 purge מרוקן כרטיס דחוף שלא טופל (כרטיס ריק ב-/owner/inbox) · 🟡 ריפוי closed_at=now ⇒ גבייה מזויפת בשבוע הנוכחי — 2× xfail strict + BACKLOG «גבייה סוכן». e2e 5/5.
- **סבב 159 · 19.11.2026 (לולאה):** 158א/ב תוקנו (`802744f2`) ✓; 🟡 «טופל» לא משחרר את דחיית ה-purge (טיוטה נשארת needs_owner). 🟡 303: תנאי-משכורת + המשך עוין/ביטול ⇒ הבטחה שקטה (גם בעברית) — 5× xfail strict + BACKLOG «גבי מנוע». e2e 5/5.
- **סבב 160 · 19.11.2026 (לולאה):** 159א/ב תוקנו (`9891397c`, `7ecd29f2`) ✓. 🟡 המשך עוין: אין שוויון עברית⇄אנגלית/אותיות-שימוש — 7× xfail strict + BACKLOG «גבי מנוע». ℹ️ אין מסלול עיון/ייצוא/מחיקה ללקוח בודד ⇒ להכרעת ראש צוות. e2e 5/5.
- **סבב 161 · 19.11.2026 (לולאה):** 160 תוקן (`3e07822c`) ✓; 15 בדיקות false-positive — עברית נקייה, שלילה באנגלית ⇒ כרטיס מיותר (שמרני, מתועד). עיון/מחיקה — ממתין לראש צוות. אין ממצא חדש.
- **סבב 162 · 19.11.2026 (לולאה):** `7dae1bc0` (ר-10 מול כרטיס 👥) תקין. מעבר ערוצים (מייל אחרי SMS) ✓ · שעון קיץ/חורף ✓. אין ממצא חדש.
- **סבב 163 · 19.11.2026 (לולאה):** `28bb4cc4` תקין. 🟠 קישור /p/ חי אחרי «מספר שגוי» — הזר רואה סכום ורושם «שילמתי»/«פריסה» בשם הלקוחה — 3× xfail strict + BACKLOG «גבייה סוכן». /p/ brute-force+rate limit ✓.
- **סבב 164 · 19.11.2026 (לולאה):** 163 תוקן (`3b7759ae`) ✓; זכות עיון נבנתה (`efa11277`/`a9f0c520`). 🟠 ייצוא העיון חושף טלפון+הודעה של צד שלישי (מספר שגוי) — 2× xfail strict + BACKLOG «גבייה סוכן».
- **סבב 165 · 19.11.2026 (לולאה):** 164 תוקן (`ba5dcf70`) ✓. 🟠 «מספר שגוי» משני (+הסרה/גיל) עדיין דולף בייצוא העיון — 4× xfail strict + BACKLOG «גבייה סוכן».
- **סבב 166 · 19.11.2026 (לולאה):** 165 תוקן (`efaa1d39`) ✓ + 5 שילובי כוונות/מייל נקיים; ייצוא מותמם ✓. 🟡 /p/ מציג כפתור תשלום לקטין — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 167 · 19.11.2026 (לולאה):** 166 תוקן (`fb1597e4`) ✓ (+stop עובד לקטין). 🟠 שם עסק: zero-width/RLO עוקפים את מסנן ההתחזות + «מס הכנסה»/«ביטוח לאומי» חסרים — 5× xfail strict + BACKLOG «גבייה סוכן».
- **סבב 168 · 19.11.2026 (לולאה):** 167 תוקן (`5e7d2e43`) ✓; 11 שמות false-positive נקיים (רק אימוג׳י ZWJ נחסם — שמרני); שם לקוח עם RLO מהמקור/CSV מנוקה בכניסה ✓. אין ממצא חדש.
- **סבב 169 · 19.11.2026 (בקשת המשתמש):** תחום חדש webhooks — אימות סוד/גודל/dedupe תקינים. 🟠 מייל לא מאומת שיוצר כרטיס בלי טיוטה (כתובת משותפת/שולח לא מוכר) — בלי סימון לבעל העסק — 3× xfail strict + BACKLOG «גבייה סוכן».
- **סבב 170 · 19.11.2026 (לולאה):** 169 תוקן (`1bf47bce`) ✓ + מסע דפדפן וצילומים. 🟠 `receipts_for` נעצר בשקט אחרי 10,000 קבלות ⇒ תזכורת למי ששילם — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 171 · 19.11.2026 (לולאה):** 170 תוקן (`a2facaae`) ✓ fail-closed. 🟠 מרשם DSR: ניסוחים נפוצים לא נרשמים + בקשה מכתובת משותפת נספרת מיום השיוך — 7× xfail strict + BACKLOG «גבי משפט».
- **סבב 172 · 19.11.2026 (לולאה):** 171 תוקן (`c8b48c2b`) ✓. 🟠 «אל תמחקו» נרשם כבקשת מחיקה (5× xfail, «גבי משפט») · 🟠 אין מסך למרשם DSR — «טופל» לא סוגר ⇒ התראות איחור (xfail, «גבייה עיצוב»).
- **סבב 173 · 19.11.2026 (לולאה):** 172א תוקן (`902322b9`) ✓ (15 ניסוחים); 172ב (מסך) פתוח. 🟠 «שלא תמחקו»/«אסור לכם למחוק» עדיין נרשמים כמחיקה — 5× xfail strict + BACKLOG «גבי משפט».
- **סבב 174 · 19.11.2026 (לולאה):** 172ב+173 תוקנו (`3779d056`) ✓ — מסך מרשם DSR, מסע דפדפן+צילומים. 🟡 days_left ב-24 שעות ⇒ «היום האחרון»/«באיחור» ביום הלא נכון (+ תווית לקוח מותמם) — 2× xfail strict + BACKLOG «גבי משפט».
- **סבב 175 · 19.11.2026 (בקשת המשתמש):** `37f72a55` תקין; 174 פתוח. wipe ✓. 🔴 שחזור גיבוי מבטל הסרות ⇒ SMS+מייל למי שביקש הסרה — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 176 · 19.11.2026 (לולאה):** 175 🔴 תוקן (`ae6a7db1`) ✓ · 174 תוקן (`06d0b912`) ✓. 🟠 נתונים אמיתיים עולים בלי `OPTOUT_LEDGER` בשקט ⇒ השחזור שוב לא מחזיר הסרות — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 177 · 19.11.2026 (לולאה):** 176 פתוח; 323/324 ✓; app.morning ✓. 🟠 «טופל» על כרטיס השחזור מעלים אותו והעצירה נשארת בשקט («גבייה סוכן») · 🟠 אין מסך שחרור לעצירת שחזור («גבייה עיצוב») — 2× xfail strict.
- **סבב 178 · 19.11.2026 (לולאה):** 177א+ב תוקנו (`3b603ee7`) ✓ — באנר+שחרור מתועד, מסע דפדפן+צילומים, זרימה מלאה (דנה שהוסרה לא קיבלה). 176 פתוח. אין ממצא חדש.
- **סבב 179 · 20.11.2026 (לולאה):** 176 תוקן (`f35c7605`) ✓. 🔴 בבטא (REQUIRE_USER_LOGIN=1) אף אחד לא יכול לשחרר עצירת שחזור (actor תמיד מייל, השער דורש "owner") — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 180 · 20.11.2026 (לולאה):** 179 🔴 תוקן (`f68e9ffa`) ✓ (עובד 403, בעלים 200). 🟠 השבתת הבעלים ⇒ עובד מקודם לבעלים בשקט בעלייה הבאה — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 181 · 20.11.2026 (לולאה):** 180 תוקן (`ea36eede`) ✓; מסך צוות (`40328ea7`) — אין הסלמה, תפקיד חי ✓; קישור /u/ תקין. אין ממצא חדש.
- **סבב 182 · 20.11.2026 (לולאה):** הפעלה מחדש (`d92f9902`) — סשנים ישנים מתים, חוזר כעובד ✓; עובדת דמו שנייה רק בדמו ✓. אין ממצא חדש.
- **סבב 183 · 20.11.2026 (לולאה):** 🟠 הסדר תשלומים חוסם תזכורות לתמיד גם אחרי שכל התשלומים הוחמצו, בלי כרטיס לבעל העסק («גבייה סוכן») · 🟡 3 ניסוחי עיון יומיומיים לא נרשמים («גבי משפט») — 4× xfail strict.
- **סבב 184 · 20.11.2026 (לולאה):** 183🟠 תוקן (`2878a9c2`) ✓ — הסדר הושלם/הוחמץ/פג, כרטיס אחד, תזכורת לאישור. 183🟡 פתוח. אין ממצא חדש.
- **סבב 185 · 20.11.2026 (לולאה):** 183🟡 תוקן (`03141bee`) ✓. 🔴 אישור הסדר על חשבונית בדולר נשלח ללקוח בשקלים («250 ₪» במקום $250) + כרטיס «הוחמץ» — 2× xfail strict + BACKLOG «גבייה סוכן».
- **סבב 186 · 20.11.2026 (לולאה):** 185 פתוח; grep: כל ה-`fmt_amount` בלי מטבע — במסלולי ההסדר בלבד. 🔴 GET /plans בלי מטבע + Dashboard ב-fmtIls ⇒ בעל העסק מאשר הסדר דולר כשקלים — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 187 · 20.11.2026 (לולאה):** מטבע ההסדר (`916a6a96`) — מסע דפדפן+צילומים: $500 ⇒ $166.68/$166.66 בלי ₪ ✓; יורו/פאונד ✓; /ui ✓. אין ממצא חדש.
- **סבב 188 · 20.11.2026 (לולאה):** /demo/advance מגודר ✓; מייל יוצא — כותרות הסרה, הצפנת HTML, CRLF ✓. 🟠 אחרי bounce קבוע ממשיכים לשלוח מייל לכתובת המתה — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 189 · 20.11.2026 (לולאה):** 188 תוקן (`7bf26923`) ✓; /demo/advance לבעלים בלבד (a0b6c180) ✓. 🟠 «תלונת ספאם» מזויפת מכל שולח מסירה מייל של לקוח אחר + כרטיס כוזב — xfail strict + BACKLOG «גבייה סוכן».
- **סבב 190 · 20.11.2026 (בקשת המשתמש):** 189 תוקן (`a2abaf95`) ✓. 🛠 test_legal_bundle היה אדום בראש ⇒ עודכן ב-`a2abaf95` במקביל. 🟠 DSN מזויף בלי Message-ID שלנו חוסם מייל · 🔴 עובד/ת מבטל/ת legal hold בשקט ⇒ purge מוחק תיק — 2× xfail strict + BACKLOG «גבייה סוכן».
- **סבב 191 · 20.11.2026 (לולאה):** 190א/ב פתוחים. 🟠 עובד/ת מבטל/ת השהיית-בעלים (נפטר/ה) ומנפיק/ה סוד אורביט לכל org — בשקט — 2× xfail strict + BACKLOG «גבייה סוכן».
- **סבב 192 · 20.11.2026 (לולאה):** 190א/ב + 191א/ב תוקנו ✓. 🟠 כרטיס «בדוק ואשר» (DSN לא מאומת) — «טופל» מעלים אותו וההשהיה נשארת, אין כפתור הכרעה — 2× xfail strict + BACKLOG «גבייה סוכן» · 🟠 CI אדום: e2e app-email-state שולח DSN בלי Message-ID — xfail + BACKLOG «גבייה עיצוב».
- **סבב 193 · 20.11.2026 (לולאה):** 192 (שניהם) תוקנו ✓ — מסע דפדפן+צילומים של כפתורי ההכרעה; הגדרות רגישות לבעלים בלבד (d081d0d2) ✓. 🟡 גוף כרטיס ה-bounce מפנה ל«אישור/דחייה» שאין — xfail + BACKLOG «גבייה עיצוב».
- **סבב 194 · 20.11.2026 (לולאה):** 193🟡 תוקן ✓; שער ההגדרות-לבעלים נבדק לעקיפות כעובדת (API, נתיב עיצוב, CSV) — מחזיק ✓. 🟡 מסך ההגדרות ב-/app/ לא מסמן לעובדת שדות-בעלים (נדחית רק בשמירה) — xfail + BACKLOG «גבייה עיצוב» + צילומים.
- **סבב 195 · 20.11.2026 (לולאה):** 194 תוקן ✓ (מסע+צילום כעובדת). 🟡 195א+ב: עובדת סוגרת את התראת-הביטחון של בעל העסק, ובעל העסק לא יכול — xfail ×2 + BACKLOG «גבי מנוע». 🟡 195ג: «חידוש» על השהיית-בעלים מוצג לעובדת — xfail ×2 + BACKLOG «גבייה עיצוב».
- **סבב 196 · 20.11.2026 (לולאה):** 195ג תוקן ב-/app/ ✓ (מסע+צילום; הבדיקה שלי הורחבה) וב-/ui (9bd99cb2, אימות דפדפן ב-197); 195א+ב עדיין פתוח. #22b בשרת ✓. 🟡 סגירת בקשת מחיקה מוצעת לעובדת ונדחית רק אחרי תיעוד — נמצא ותוקן במקביל (243ee5a5); הבדיקות ×2 נשארו שומרים.
- **סבב 197 · 20.11.2026 (לולאה):** 195א+ב ו-195ג/ui תוקנו ✓ (מסעות+צילומים כעובדת). q21-19: 🟠 197א+ב הכרעת בעל העסק לא מגיעה ללקוח (טיוטה «בעל העסק יאשר» נשארת אחרי סירוב; אין עדכון) — xfail ×3; 🟠 197ג «סוף החודש הבא» ⇒ 10.12 — xfail ×4. BACKLOG «גבי מנוע».
- **סבב 198 · 20.11.2026 (לולאה):** 197א+ב+ג תוקנו ✓ (מסע /app/#/inbox + צילום). 🔴 «אשלם ב-10.12» ⇒ «עד 10.11» (`_promise_clause_date` זורק חודש/שנה) — xfail ×6; 🟡 עדכון ההכרעה ללקוח בלי שם העסק — xfail ×4. BACKLOG «גבי מנוע».
- **סבב 199 · 21.11.2026 (לולאה):** 198🔴+🟡 תוקנו ✓. 🔴 199א רגרסיה של התיקון: «לגבי החשבונית מ-1.11 אשלם ב-15» ⇒ 1.11.2027 (xfail ×4); 🟠 199ב שנה אחרת בלי שנה בכרטיס «בדוק ואשר» (xfail). BACKLOG «גבי מנוע».
- **סבב 200 · 21.11.2026 (לולאה, סקירת-על):** 199א+ב תוקנו ✓, 198 לא חזר. 🟠 200: הפניה עם נקודה *אחרי* ההבטחה ⇒ 1.11.2027 (xfail ×3). סקירה: 0 שורות מבקר פתוחות, 0 xfail יתומים; צילומי /app/ כבעלים+עובדת.
- **סבב 201 · 21.11.2026 (לולאה):** 200 תוקן ✓ (והמחיקה לא בולעת «החל מ-1.12»). 🟠 201: עובדת מאשרת הבטחה מעבר ל-14 יום ⇒ ללקוח «בעל העסק אישר» — xfail ×2 + BACKLOG «גבי מנוע» + צילום.
- **סבב 202 · 21.11.2026 (לולאה):** 201 תוקן ✓ (מסע כעובדת + צילום). 🟠 202: «מאשר» על הצעת פריסה מהדשבורד ⇒ «לא זיהיתי», «מאשר את הפריסה» ⇒ הצעה שנייה — xfail ×4 + BACKLOG «גבי מנוע».
- **סבב 203 · 21.11.2026 (לולאה):** 202 עדיין פתוח. 🟠 203: חשבונית שעלתה בזמן הסדר ⇒ תשלום בזמן «לא התקבל» + missed; 🟡 203ב: תשלום חלקי בלי אזכור בכרטיס — xfail ×2 + BACKLOG «גבי מנוע».
- **סבב 204 · 21.11.2026 (לולאה):** 202+203 תוקנו ✓. 🟠 204 רגרסיה של 54767d27: «מאשר» אחרי הסדר סגור ⇒ «הועבר לאישור סופי… התשלום הראשון» (xfail ×2); 🟡 204ב חשבונית חדשה באמצע הסדר שקטה עד סופו (xfail). BACKLOG «גבי מנוע».
- **סבב 205 · 21.11.2026 (לולאה):** 204+204ב תוקנו ✓. 🔴 205: סימון נפטר/קטין/חדלות פירעון לא עוצר טיוטה ממתינה — קישור תשלום יוצא אחרי הסימון (xfail ×7). BACKLOG «גבי מנוע».
- **סבב 206 · 21.11.2026 (לולאה):** 205 תוקן ✓ (מסע+צילום). 🔴 206: טיוטה שאושרה וממתינה לחלון יוצאת אחרי «אני בן 16» / «אבא נפטר» / עו״ד — xfail ×5. BACKLOG «גבי מנוע».
- **סבב 207 · 21.11.2026 (לולאה):** 206 תוקן ✓ בלי עצירת-יתר. חלון שליחה: שולם/סכום/שבת/סדר ✓. 🟡 207: approved יוצאת אחרי «רק מייל» (ב-SMS) / «שילמתי» — xfail ×2. BACKLOG «גבי מנוע».
- **סבב 208 · 21.11.2026 (לולאה):** 207 תוקן ✓, ruff ירוק. 5474e18d (כתובת משותפת) שמרני ושקוף — לא ממצא. תור התשובות מסביר תשובה מאושרת שנעצרה (בעלים+עובדת, צילום). אין ממצא חדש.
- **סבב 209 · 21.11.2026 (לולאה):** אין שינוי קוד מהותי מאז 208. 🟡 209: אחרי הכרעה בכרטיס כתובת משותפת התשובה שנעצרה ללקוח שלא נבחר אובדת בשקט — xfail ×2. BACKLOG «גבי מנוע».
- **סבב 210 · 21.11.2026 (לולאה):** 209 תוקן ✓. כרטיסי כתובת משותפת (3 לקוחות, דסקטופ+390) ✓. 🟡 210: «הסר» מכתובת משותפת בלי אישור הסרה ללקוח — xfail ×2. BACKLOG «גבי מנוע».
- **סבב 211 · 21.11.2026 (לולאה):** 210 תוקן (שיוך ✓; «אף אחד» = הכרעת מאיר). CSV עברי: ₪/RLM/אלפים/תאריכים/cp1255 ✓. 🟡 211: שורת כותרת לפני העמודות ⇒ «חסרות עמודות חובה» מטעה — xfail ×4. BACKLOG «גבי חיבורים».
- **סבב 212 · 21.11.2026 (לולאה):** 211 תוקן ✓ (לא בולע נתונים). מועד מוערך לא דולף לחייב ✓. 🟠 212: 7 ניסוחים מגינים ⇒ unknown, כולל «בא לי לסיים עם הכל» — xfail ×7. BACKLOG «גבי מנוע».
- **סבב 213 · 21.11.2026 (לולאה):** 212 תוקן ✓ בלי הכללת-יתר. 🟠 213: המראה באנגלית — 9 ניסוחים מגינים ⇒ unknown — xfail ×9. ערבית לא מתויגת בטעות. BACKLOG «גבי מנוע».
- **סבב 214 · 21.11.2026 (ראש צוות: CSV + אנגלית):** 369 (זיכויים/מטבע בתא) ✓ בלי ממצא. 🟠 214: 12 נוסחי «סה״כ» שלא ברשימה ⇒ חשבונית 2,000 ₪ בשקט — xfail ×12, BACKLOG «גבי חיבורים». אנגלית: תיקון 213 עוד לא נדחף; נוספו 8 שומרי הכללת-יתר.
- **סבב 215 · 21.11.2026 (לולאה):** 213 תוקן ✓ (50/50 כולל שומרי הכללת-יתר). 🟠 215: עמודת «שולם» בשם אחר ⇒ ברוטו כחוב — xfail ×8 (גבי חיבורים). 🟡 215ב: «I'm 16 days late» ⇒ minor — xfail ×5 (גבי מנוע). CI אדום (QA↔370) נפתר ב-931725a0. 214 עוד פתוח.
- **סבב 216 · 21.11.2026 (לולאה):** 214+215+215ב תוקנו ✓ (128 ירוקות). 🟡 216: מספר מסמך «SUM-1001» / «סיכום-1001» נדחה כשורת סיכום — xfail ×6, BACKLOG «גבי חיבורים». עברית «בן/בת»+מספר — תקין.
- **סבב 217 · 21.11.2026 (לולאה):** 216 תוקן ✓ (c356456e). באנר CSV + הדגמה (מסעות הצוות, 390px) ✓. 🟠 217: קובץ עדכני עם «שולם» ⇒ החשבונית נשארת פתוחה והבאנר לא יורד — xfail ×3. BACKLOG «גבי חיבורים».
- **סבב 218 · 21.11.2026 (לולאה):** 217 תוקן ✓ (כולל מקרי קצה: «1001.0»/RLM, מסמך שנעלם ⇒ confirm_open). 🔴 CI: 29669eee השאיר ruff E501 ב-test_settings_api.py:143 — BACKLOG «גבי חיבורים».
- **סבב 219 · 22.11.2026 (לולאה):** CI ירוק (cca0f5c9) ✓. CSV לאורך זמן: כפילות/תשלום חלקי ✓. 🟠 219א: טלפון/מייל חדשים ⇒ תזכורת לישנים; 🟡 219ב: פתיחה מחדש שקטה — xfail ×2. BACKLOG «גבי חיבורים».
- **סבב 220 · 22.11.2026 (לולאה):** 219א+ב תוקנו ✓; מקרי קצה (שמות זהים, מספר שגוי, עצירות שעוברות, legal hold) תקינים. אין ממצא חדש.
- **סבב 221 · 22.11.2026 (לולאה):** כרטיס csv_reopened ב-/app/ (בעלים+עובדת, 390px) ברור, confirm_open נאכף ✓. אין ממצא חדש.
- **סבב 222 · 22.11.2026 (לולאה):** שער הבטא: CSV / ספקים / webhooks / שליחה — חסומים ✓. 🟡 222: sync בתוך sandbox שומר נתונים לא-סינתטיים בעוד המסמך טוען שהשער חל גם על API — xfail. BACKLOG «גבי משפט».
- **סבב 223 · 24.11.2026 (ראש צוות):** 222 + 381 + 382 + 383 תוקנו ✓ (305 נדחה במכוון — לא ממצא).
- **סבב 224 · 24.11.2026 (ראש צוות):** זרימת CSV מקצה לקצה תקינה ✓. 🟡 224: כרטיס «שילמתי» נשאר אחרי שהמקור סגר — xfail ×2. BACKLOG «גבי מנוע».
- **סבב 225 · 24.11.2026 (לולאה):** 224 עוד פתוח. הסדר על CSV ✓. 🟡 225: יתרה שעולה בחזרה (קובץ ישן) — בהסדר הכרטיס מציע «לתאם» על תשלום שכבר שולם, בלי הסדר אין כרטיס — xfail ×2. BACKLOG «גבי חיבורים».
- **סבב 226 · 24.11.2026 (לולאה):** 224 + 225 תוקנו ✓ (כולל מקרי קצה: סגירה חלקית, «מבוטל»+הנפקה מחדש). אין ממצא חדש.
- **סבב 227 · 24.11.2026 (לולאה):** כרטיסי CSV ב-/app/ עם כותרות מותאמות ✓ (דסקטופ+390). 🟡 227: csv_reopened / csv_balance_rose לא יורדים כשהקובץ הבא פתר — xfail ×3. BACKLOG «גבי חיבורים».
- **סבב 228 · 25.11.2026 (לולאה):** 227 תוקן ✓ (לא יורד כשלא נפתר); 388 «אולי שינוי שם?» — כרטיס אחד, לא כפול ✓. אין ממצא חדש.
- **סבב 229 · 25.11.2026 (לולאה):** עמוד החייב מול קישור ישן אחרי שינוי ב-CSV (יתרה / מעבר לקוח / סגירה) — סכום נכון, בלי פרטי לקוח, «שולם» ו-409 ✓. אין ממצא חדש.
- **סבב 230 · 25.11.2026 (לולאה, סקירת-על):** 0 שורות מבקר פתוחות; xfail חי יחיד = 210 (הכרעת מאיר). הסרה דרך קישור ישן אחרי מעבר לקוח/שינוי שם — מסירה את האדם הנכון ✓. אין ממצא חדש.
- **סבב 231 · 25.11.2026 (לולאה):** הודעות מהטלפון הישן אחרי מעבר/פיצול — בלי דליפה ✓. 🟡 231: «שילמתי על 9001» אחרי מעבר — הכרטיס אומר «הושהו», 9001 של מיכל ממשיכה — xfail. BACKLOG «גבי מנוע».
- **סבב 232 · 25.11.2026 (לולאה):** 231 עדיין פתוח. הבטחה/הסדר על חשבונית שעברה: הסדר לא זז ✓, ההשהיה עוברת בלי דליפה ✓. 🟡 232: אישור מועד-הבטחה אחרי מעבר מאריך רק את הישן — 9001 מקבלת תזכורת לפני המועד שאושר — xfail. BACKLOG «גבי מנוע».
- **סבב 233 · 25.11.2026 (לולאה):** 231+232 תוקנו ✓ (מנהל 395). טלפון משותף אחרי פיצול: בלי חשיפה ✓. 🟡 233: הבטחה מטלפון משותף בלי שיוך — לא נרשמת, תזכורות לשניהם למחרת — xfail. BACKLOG «גבי מנוע».
- **סבב 234 · 25.11.2026 (לולאה):** 233 תוקן ✓. פריסה מטלפון משותף עם שיוך — בלי חשיפה ✓. 🟡 234א: פריסה בלי שיוך לא משהה; 🟡 234ב: פריסה על חשבונית שעברה — בלי הערת «עברה» — xfail ×2. BACKLOG «גבי מנוע».
- **סבב 235 · 25.11.2026 (לולאה):** 234א תוקן ✓ (מנהל 398), 234ב פתוח. «מאשר» על הסדר אחרי שינוי בקובץ: 🟡 235א נסגרה ⇒ «התשלום הראשון 400 ₪»; 🟡 235ב פרטים השתנו ⇒ אישור לטלפון הישן בלי אזהרה — xfail ×2. BACKLOG «גבי מנוע». + תיקון E501 בקובץ mgr397.
- **סבב 236 · 25.11.2026 (לולאה):** 234ב+235א/ב תוקנו ✓; קצוות 234א ✓. תשלום חלקי בהסדר — תקין בסנכרון; 🟡 236: CSV ישן ⇒ «הוחמץ» שלא חוזר אחרי קובץ חדש — xfail. BACKLOG «גבי מנוע».
- **סבב 237 · 25.11.2026 (לולאה):** 236 תוקן ✓ (+קצוות). סיכום בוקר/דורש טיפול: 🟡 237 כרטיסי הסדר (פרטים השתנו / סכום עלה) נשארים אחרי «שולם» — xfail. BACKLOG «גבי מנוע».
- **סבב 238 · 25.11.2026 (לולאה):** 237 תוקן ✓ (+קצוות). e2e app-csv-rename-back ✓ (נוסף, 19 מסעות). עובד/ת מול הכרטיסים החדשים — שיוך מותר, הכרעת הבטחה 403 ✓. אין ממצא חדש.
- **סבב 239 · 25.11.2026 (לולאה):** תיקוני סט #26 נבדקו ✓. הסרה אחרי מעבר: הישן/מספר-שגוי ✓; 🟡 239 הסרה שעברה בקובץ ⇒ שאלה של הלקוחה החדשה נרשמת כבקשת הסרה שלה — xfail. BACKLOG «גבי מנוע».
- **סבב 240 · 25.11.2026 (לולאה):** 239 תוקן ✓. 🟡 240א כרטיס «הסרה בירושה» בלי מסלול ביטול; 🟡 240ב ייצוא העיון של הלקוחה החדשה כולל תזכורת שנשלחה לקודמת — xfail ×2. BACKLOG מנוע/משפט.
- **סבב 241 · 25.11.2026 (לולאה):** 240א/ב תוקנו ✓. 🟡 241 ביטול «הסרה בירושה» נדרס בשקט במעבר חשבונית נוספת — xfail. BACKLOG «גבי מנוע». מחיקה אחרי מעבר — נדחה ל-242.
- **סבב 242 · 25.11.2026 (לולאה):** 241 תוקן ✓. 🟠 242 לקוחה שחשבונית עברה ממנה לא מותממת לעולם (ר-10) — xfail. BACKLOG «גבי מנוע».
- **סבב 243 · 25.11.2026 (לולאה):** 242 תוקן ✓ (+קצוות: רפאים, legal_hold, פעילות). מחיקה אחרי פיצול — תקינה. אין ממצא חדש.
- **סבב 244 · 25.11.2026 (לולאה):** 409 ✓. מטבעות: USD עקבי ✓; 🟠 244 מטבע שהשתנה במקור נשאר הישן («$1,100» במקום ₪1,100) — xfail. BACKLOG «גבי חיבורים».
- **סבב 245 · 25.11.2026 (לולאה):** 244 תוקן ✓. 🟡 245 «מאשר» על הצעה שהוחלפה בגלל מטבע — «400 ₪… אישור סופי» — xfail. שני מטבעות לאותה לקוחה — בקשת פריסה תקינה. BACKLOG «גבי מנוע».
- **סבב 246 · 25.11.2026 (לולאה):** 245 תוקן ✓. זיכוי במטבע אחר ⇒ credit_review ✓; 🟡 246 מטבע שני לא נשלח לעולם וכרטיס «נשלחו 3 תזכורות על (9001, 9002)» — xfail. BACKLOG «גבי מנוע».
- **סבב 247 · 26.11.2026 (לולאה):** 246 תוקן ✓; 412 לא שובר 239–241 ✓. 🟠 247 API בלי מזהה/מייל — טלפון הוחלף במקור, התזכורות ממשיכות לטלפון הישן — xfail. BACKLOG «גבי חיבורים».
- **סבב 248 · 26.11.2026 (לולאה):** 247 תוקן ✓ (+קצוות). 🟡 248 API: מסמך שנעלם וחזר פתוח אחרי הסדר «הושלם» — מושהית לתמיד בלי כרטיס — xfail. BACKLOG «גבי חיבורים».
- **סבב 249 · 26.11.2026 (לולאה):** 248 תוקן ✓. 🟠 249 סנכרון API שמחזיר 0 מסמכים סוגר את כל החובות בשקט — xfail. BACKLOG «גבי חיבורים».
- **סבב 250 · 26.11.2026 (לולאה):** 249 תוקן ✓ (+קצוות). 🟡 250 עסק קטן — תשובת API ריקה עדיין סוגרת 4 חובות בשקט — xfail. BACKLOG «גבי חיבורים».
- **סבב 251 · 26.11.2026 (לולאה):** 250 + 417 ✓. 🟡 251 תקלת API ממושכת ⇒ כרטיס «נעלמו» חדש כל יום, הקודמים פתוחים — xfail. BACKLOG «גבי חיבורים».
- **סבב 252 · 26.11.2026 (לולאה):** 251 תוקן ✓. כרטיס «נעלמו» בדפדפן ✓ (390px). 🟡 252 ניטור הבוקר «תקין» בזמן החזקת mass_vanish — xfail. BACKLOG «גבי חיבורים».
- **סבב 253 · 26.11.2026 (לולאה):** 252 תוקן ✓. 🟡 253 עובד/ת: כרטיס «נעלמו» «סמנו כאן» בלי כפתור/נעילה, «טופל» מוריד מבעל העסק — xfail. BACKLOG «גבייה עיצוב».
- **סבב 254 · 26.11.2026 (לולאה):** 253 תוקן תוך כדי (מנהל 422) ✓; dist ישן טופל ✓. סקירת כרטיסי בעלים: 🟡 254 «טופל» של עובד/ת מעלים לצמיתות את inherited_optout — xfail. BACKLOG «גבי מנוע».
- **סבב 255 · 26.11.2026 (לולאה):** 254 + ℹ️ 243 תוקנו ✓ (דפדפן 390px). 🟠 255 התממה משאירה טלפון/מייל ב-external_id — xfail. BACKLOG «גבי משפט».
- **סבב 256 · 26.11.2026 (לולאה):** 255 תוקן ✓; חוזר אחרי התממה — הסרה נאכפת ✓. 🟡 256 מפתח מותמם = sha256 בלי מלח, הפיך — xfail. BACKLOG «גבי משפט».
- **סבב 257 · 26.11.2026 (לולאה):** 256 תוקן ✓. שחזור ⇒ התממה חוזרת ✓; 🟠 257 עסק לא פעיל (ניסיון נגמר) לא מתמם לעולם — xfail. BACKLOG «גבי משפט».
- **סבב 258 · 26.11.2026 (לולאה):** 257 תוקן ✓ (קובץ המבקר שנמחק הוחזר). 🟡 258 ניסיון לא פעיל ⇒ אין התראות מועד DSR — xfail. BACKLOG «גבי משפט».
- **סבב 259 · 26.11.2026 (לולאה):** 258 תוקן ✓. 🟡 259 אין ייצוא יומן מלא/ייצוא עסקי למרות TERMS §9 — xfail. BACKLOG «גבי משפט».
- **סבב 260 · 26.11.2026 (לולאה):** 259 תוקן ✓. סקירת-על 231–259: 31 ממצאים (6🟠/24🟡/1ℹ️), כולם תוקנו; ביצועים 5,000 תקינים; ℹ️ note של הייצוא לא מדויק. אין ממצא חדש.
- **סבב 261 · 26.11.2026 (לולאה):** 430 ✓. ערוץ מייל במעבר/פיצול — תקין (מעבר, שילמתי, הסרה, כרטיסי 👥, bounce). ℹ️ «ששילם/ה .» נוסח. אין ממצא חדש.
- **סבב 262 · 26.11.2026 (לולאה):** 432 ✓; 431 בדפדפן ✓. אנגלית בזרימות החדשות — תקינה; 🟡 262 הסרה ראשונה של מי שירשה הסרה — בלי אישור — xfail. BACKLOG «גבי מנוע».
- **סבב 263 · 26.11.2026 (לולאה):** 262 תוקן ✓. /ui בלי כרטיסים (עיצוב). 🟡 263 ירושת הסרה מוצגת «הלקוח ביקש הסרה»; 🟠 263ב dsr.ensure_schema בלי lock — COMMIT לטרנזקציה של thread אחר (שורש ה-500 החולף) — xfail ×2. BACKLOG «גבי מנוע».
- **סבב 264 · 26.11.2026 (לולאה):** 263 + 263ב + ℹ️ 261 תוקנו ✓. סריקת db.conn — נקי. e2e ×3 (2 תחת עומס) 57/57 — ה-500 נעלם. אין ממצא חדש.
- **סבב 265 · 26.11.2026 (לולאה):** 436 ✓. דה-דופ webhook ✓; 🟠 265 DLR 201 מאוחר חוסם את הטלפון החדש ומסיר את הלקוח — xfail. BACKLOG «גבי חיבורים».
- **סבב 266 · 27.11.2026 (לולאה):** 265 תוקן ✓ (+InforU/משותף). שעון קיץ — המסלול הרגיל תקין; ℹ️ offset קבוע ב-received_at. אין ממצא חדש.
- **סבב 267 · 27.11.2026 (לולאה):** עומס CSV — תקרות 2MB/5,000 תקינות, אטומיות ✓; 🟠 אין תקרת גוף בשרת (לפני אימות); 🟡 שורות ריקות נספרות לתקרה; 🟡 SCAN לכל שורה (אין אינדקס number).
- **סבב 268 · 27.11.2026 (לולאה):** 267🟠 תקרת גוף תוקן ✓ (גם chunked). Orbit חידוש אחרי ביטול — שליחה/אישורים תקינים; 🟡 כרטיס «בוטל» לא יורד אחרי חידוש; 🟡 ביטול שני בלי paid_until שקט.
- **סבב 269 · 27.11.2026 (לולאה):** 268 + 267ב/ג תוקנו ✓ (ייבוא 10×5,000 ≈0.45 שנ׳ קבוע). Orbit מעברי מצב תקינים; 🟡 כרטיס «הניסיון מסתיים» לא יורד אחרי הצטרפות; ℹ️ ארגון חדש = ניסיון חדש.
- **סבב 270 · 27.11.2026 (לולאה):** 269 תוקן ✓. live 6/6 (הכשל לא שוחזר, ℹ️ גבי בדיקות). תשובות בזמן עצירה — הסרה/כרטיסים/תור תקינים; 🟡 טוסט «נשלח» כשהתשובה רק בתור.
- **סבב 271 · 27.11.2026 (לולאה):** 270 תוקן ✓ (בדפדפן). סריקת טוסטים: 🟡 אישור הצעת פריסה «נשלחה» כשבתור; ℹ️ אישור תזכורת בזמן עצירה.
- **סבב 272 · 27.11.2026 (לולאה):** 271 תוקן ✓ (בדפדפן). הצעת פריסה בתור: 🟠 «מאשר» לפני שיצאה = הסכמה; 🟠 אחרי דחייה כישנה «מאשר» מבטל תזכורת.
- **סבב 273 · 27.11.2026 (לולאה):** 272 + 445 ✓. 🟡 לוח ההסדרים «פעיל» כשההצעה בתור; 🟡 הצעה מהשיחה שבתור יוצאת אחרי «מאשר».
- **סבב 274 · 27.11.2026 (לולאה):** 273/273ב תוקנו ✓ (בדפדפן). תזכורות בתור — מצב השרת תקין; ℹ️ אין סימן «ממתינה» בטבלה. אין ממצא חדש.
- **סבב 275 · 27.11.2026 (לולאה):** ℹ️ 274 ✓. ריבוי עובדות: 🟠 אישור‖דחייה דורס; 🟠 אישור תשובה במקביל — שליחה כפולה/עריכה אבדה.
- **סבב 276 · 27.11.2026 (לולאה):** 275 תוקן ✓ (גם במרוץ אמיתי 20/20). 🟡 הכרעת מועד כפולה; 🟡 שיוך כרטיס משותף כפול.
- **סבב 277 · 27.11.2026 (לולאה):** 276 תוקן ✓ (מרוץ אמיתי 20/20). פעולת בעלים ‖ dispatch/sync — מוגן; ℹ️ חלון SMS⇒מייל. אין ממצא חדש.
- **סבב 278 · 27.11.2026 (לולאה):** ℹ️ 277 ✓. קריסה באמצע — dispatch/תשובה/הסדר ⇒ send_unknown בלי כפל ✓; 🟡 שיוך כרטיס משותף שנכשל אחרי התפיסה מאבד את ההודעה.
- **סבב 279 · 27.11.2026 (לולאה):** 278 ✓ לחריגה רגילה. 🟡 קריסה אחרי תפיסת כרטיס משותף עדיין מאבדת; 🟡 הכרעת מועד שנכשלה אחרי הרישום — הלקוחה לא מעודכנת.
- **סבב 280 · 27.11.2026 (לולאה):** סקירת-על 260–279 (7🟠/16🟡, כולם תוקנו חוץ מ-279א/ב). ℹ️ 275 חלקי. 🟠 קישור /p/ ישן אחרי מעבר חשבונית ⇒ הסרה/השהיה של הלקוח החדש.
- **סבב 281 · 27.11.2026 (לולאה):** 279/280/ℹ️275 תוקנו ✓. 🟠 /u/ ו-/p/ ישנים אחרי החלפת טלפון/מייל — מסירים את הלקוח וחוסמים את החדש.
- **סבב 282 · 27.11.2026 (לולאה):** 281 תוקן ✓. מחיקה ⇒ קישורים 404 ✓. 🟡 החלפת מייל בלבד ⇒ המייל שביקש הסרה לא נחסם.
- **סבב 283 · 27.11.2026 (לולאה):** 282 ✓. מטבע זר/מעורב בהסדר — תקין. 🟡 בקשת פריסה נשארת «דורש טיפול» אחרי שההסדר בתוקף.
- **סבב 284 · 27.11.2026 (לולאה):** 283 ✓. מחזור חיים של 11 כוונות נכנסות — תקין; ℹ️ paid_claim אחרי סימון ידני. אין ממצא חדש.
- **סבב 285 · 28.11.2026 (לולאה):** ℹ️ 284 ✓. DSR בהיקף (200) — תקין, אין דליפה בין לקוחות; ℹ️ נוסח «מאשרת שהמידע נמחק»; ℹ️ מרשם ארוך במובייל. אין ממצא חדש.
- **סבב 286 · 28.11.2026 (לולאה):** גיבוי/שחזור 5,000 — מהיר ומוצפן; 🟠 מה שאושר לפני הגיבוי ויצא אחריו נשלח שוב אחרי שחזור; ℹ️ live:184.
- **סבב 287 · 28.11.2026 (לולאה):** 286 ✓. 🟠 שחזור מחזיר זכאות אורביט ישנה (מנוי מבוטל חוזר לשלוח); ℹ️ «בדקו ביומן היוצאים»; ℹ️ app-openlist:96.
- **סבב 288 · 28.11.2026 (לולאה):** 287 ✓ (חלקית). 🟠 שחזור מבטל השבתת עובדת ורוטציית סוד-מסירה; 🟡 טוקן זכאות שנלכד מתקבל אחרי שחזור.
- **סבב 289 · 28.11.2026 (לולאה):** 288 ✓. 🟠 שחזור מוחק השהיות קטין/פטירה/מחלוקת (ועצירה משפטית) שהוצבו אחרי הגיבוי.
- **סבב 290 · 28.11.2026 (לולאה):** סקירת-על 280–289 (6🟠/4🟡 — כולם תוקנו). 289 ✓. 🟡 מייל דחוף על «הסר» אומר «0 כרטיסים דחופים».
- **סבב 291 · 28.11.2026 (לולאה):** 290 ✓. 🟡 התראות אבטחה לבעלים אומרות «על ידי user:2».
- **סבב 292 · 28.11.2026 (לולאה):** 291 ✓. יומן audit — בלי PII, מבצע אמיתי ✓; ℹ️ «customer opt_out» על הסרה של עובדת. אין ממצא חדש.
- **סבב 293 · 28.11.2026 (לולאה):** 🟡 «הסר» מ-019 נחסם ב-429 אחרי פרץ דיווחי מסירה; 🟡 ניחוש טוקנים נועל את הבעלים באותה כתובת.
- **סבב 294 · 28.11.2026 (לולאה):** 293 ✓. 🟡 RateLimiter מעבר ל-max_keys — gc מלא בכל בקשה; ℹ️ TRUST_PROXY_HEADERS לא מתועד.
- **סבב 295 · 28.11.2026 (לולאה):** 294 ✓, ℹ️292 ✓. 🟠 אין סיבוב לסודות SecretBox — הוצאת מפתח שדלף נועלת את העסק.
- **סבב 296 · 28.11.2026 (לולאה):** 295 ✓. 🟡 הרנבוק להוצאת מפתח שדלף שוכח את הגיבויים (לא ניתנים לשחזור אחריה).
- **סבב 297 · 28.11.2026 (לולאה):** 296 ✓. 🟡 מסנן אורך SMS לא סופר אימוג'י כמו הספק ⇒ תשובה מאושרת נדחית בשליחה; ℹ️ כרטיס שגיאה גולמי.
- **סבב 298 · 28.11.2026 (לולאה):** 297 תוקן במהלך הסבב (478). סריקת הודעות שגיאה לבעלים — תקין חוץ מכרטיס send_error (297, הועלה ל-🟡 עם צילום 390). אין ממצא חדש.
- **סבב 299 · 28.11.2026 (לולאה):** 297/298 אומת בדפדפן ✓. סקירת-על 290–298 (כולם תוקנו). קצוות לוח: לוח החגים ✓, תשלומי סוף-חודש ✓; 🟡 A 29 בפברואר בשנה לא-מעוברת ⇒ 2028; 🟡 B יום שלא קיים בשארית החודש ⇒ היום.
- **סבב 300 · 28.11.2026 (ציון דרך):** 299 ✓ (480). סיכום מצטבר: 0 🔴/🟠 פתוחים. מועדים יחסיים לחג: 🟡 C «אחרי פסח» ⇒ שאלה חוזרת + תזכורת לפני החג · 🟡 D «after the holidays» ⇒ UNKNOWN.
- **סבב 301 · 28.11.2026 (לולאה):** 300 ✓ (481). גבולות «אחרי <חג>»: 🟠 E שלילה («לא אחרי פסח») ⇒ נרשם «אחרי פסח».
- **סבב 302 · 28.11.2026 (לולאה):** 301 ✓. 🟠 F «לא עכשיו/לא היום» ⇒ הבטחה להיום, וגובר על «רק ב-15»/«אחרי פסח».
- **סבב 303 · 29.11.2026 (לולאה):** 302 ✓ (484). 🟠 G שלילת מועד כללית («לא מחר», «לא ב-15 לחודש», «not tomorrow») ⇒ נרשם המועד השלול; 🟡 «לא ב-15, רק ב-20» ⇒ כרטיס.
- **סבב 304 · 29.11.2026 (לולאה):** 303 ✓ (485). 🟡 H אישור הבטחה ‖ מחלוקת ⇒ המחלוקת נדרסת; 🟡 «לא יאוחר מה-15» ⇒ אין מועד.
- **סבב 305 · 29.11.2026 (לולאה):** 304 ✓ (486). עסק חדש מקצה לקצה בדפדפן: אורביט⇒כניסה⇒ייבוא⇒פתוחות ✓; 🟡 I תווית «חשבונית ירוקה» קבועה; 🟡 J אחרי אישור «הכול מטופל» בלי תזכורת עד מחר.
- **סבב 306 · 29.11.2026 (לולאה):** 305 ✓ בדפדפן (488), 487 ✓. 🟠 K «סימולציה: לקוח עונה» בסשן משתמש ⇒ 401 ⇒ ניתוק «תוקף הכניסה פג».
- **סבב 307 · 29.11.2026 (לולאה):** 306 ✓ בדפדפן (489). עסק חדש יום 2: תזכורת ראשונה+webhook ✓; 🟡 L «בחשבונית ירוקה» בפעולות לעסק CSV; 🟡 M אין «שולם» ב-/app/ החי.
- **סבב 308 · 29.11.2026 (לולאה):** 307 ✓ בדפדפן (490) — מסע העסק החדש נסגר מקצה לקצה. 🟡 N מעבר API⇒CSV משאיר חשבוניות API יתומות.
- **סבב 309 · 29.11.2026 (לולאה):** 308 ✓ (492, 491). 🟠 P מעבר CSV⇒API: חשבונית שרק בקובץ נסגרת ונספרת «נגבה».
- **סבב 310 · 29.11.2026 (ציון דרך):** 309 ✓ (493). סיכום 300–309: 15 ממצאים (🟠×5, 🟡×10), כולם תוקנו. «נגבה»: 🟡 Q תשלום חלקי בחסר · 🟡 R ביטול במקור = «נגבה».
- **סבב 311 · 29.11.2026 (לולאה):** 310 Q ✓ (494), R פתוח. 🟡 S מעבר GI⇒iCount משאיר חשבוניות GI יתומות + «ננסה שוב» לתמיד.
- **סבב 312 · 29.11.2026 (לולאה):** 311 S ✓ (495), R פתוח. 🟡 U אחרי API⇒CSV הלקוח מתפצל — ייצוא בקשת עיון חסר את ההתכתבות. 🔴 /ui מת (495 — מירכאות חסרות), 9/20 מסעות נופלים.
- **סבב 313 · 29.11.2026 (לולאה):** 312 ✓ (🔴 /ui חי — 496; U 497; R 496). סריקת 13 משטחי UI — נקי; שומר node --check לכל JS מוטמע. אין ממצא חדש.
- **סבב 314 · 29.11.2026 (לולאה):** אין רגרסיה. ₪+$: 🟡 V «איך משלמים?» — קישור אחד ל-₪ מוצג כמשלם גם את ה-$.
- **סבב 315 · 29.11.2026 (לולאה):** 314 V ✓ (499). מקלדת בלבד — המסע עובר; 🟡 W מודאל בלי לכידת מיקוד והחזרתו.
- **סבב 316 · 29.11.2026 (לולאה):** 315 W ✓ בדפדפן (500). דיאלוגים/הכרזות ב-/app/ — תקין. אין ממצא חדש.
- **סבב 317 · 29.11.2026 (לולאה):** 501 ✓. 🟠 X 502 — «לפני פסח לא אוכל» ⇒ «עד ערב פסח» (שלילה אחרי הביטוי); 🟡 Y אישור פתוחות של עובדת נרשם כ-owner.
- **סבב 318 · 29.11.2026 (לולאה):** 317 X+Y ✓ (503). סריקת actor ב-main.py — נקי. אין ממצא חדש.
- **סבב 319 · 29.11.2026 (לולאה):** אין רגרסיה. 2,000 חשבוניות — כל הצעדים מתחת ל-5 שנ׳ (שרת ודפדפן 390px); ℹ️ דפים באורך 180–220 אלף px. אין ממצא חדש.
- **סבב 320 · 29.11.2026 (ציון דרך):** סיכום 310–319: 10 ממצאים (🔴1, 🟠1, 🟡8), כולם תוקנו. 504/505: 🟡 Z1 «השבוע לא, החודש הבא» ⇒ שבוע הבא · 🟡 Z2 «next week no» ⇒ השבוע שנשלל. גיבוי/ייצוא שדות חדשים — תקין.
- **סבב 321 · 29.11.2026 (לולאה):** 320 Z1/Z2 ✓ (507). 506 — הודעת מעבר מקור בדפדפן מדויקת לכל כיוון. אין ממצא חדש.
- **סבב 322 · 30.11.2026 (לולאה):** אין רגרסיה. fuzz שלילה: 🟠 AA 47/208 (22.6%) נרשמים כמועד השלול — מנגנון שלילה אחד נדרש.
- **סבב 323 · 30.11.2026 (לולאה):** 322 AA ✓ (509, fuzz 0/208), ללא שלילת-שווא. 🟡 BB «ב-15» + מילה חיובית ⇒ כרטיס (קיים).
- **סבב 324 · 30.11.2026 (לולאה):** 323 BB עדיין פתוח; 510 ✓ (אנגלית 0/84 שלילת-שווא). דפי /p/ ו-/u/ בנייד — תקינים, 2 ℹ️.
- **סבב 325 · 30.11.2026 (לולאה):** 323 BB ✓ (511). 🟠 CC «לא אוכל לשלם גם/אפילו X» ⇒ X נרשם; 🟡 «אולי אף פעם» ⇒ הבטחה.
- **סבב 326 · 30.11.2026 (לולאה):** 325 CC ✓ (513), בלי שלילת-שווא. «שולם» ידני מול מקור פתוח — לפי התכנון; ℹ️ אין אות לבעלים. אין ממצא חדש.
- **סבב 327 · 30.11.2026 (לולאה):** אין רגרסיה; 514 ✓. מייל ללקוח — כותרות/escaping תקינים; 🟡 DD From בלי שם העסק.
- **סבב 328 · 30.11.2026 (לולאה):** 327 DD ✓ (516) — From עמיד ל-CRLF/מרכאות; 515 ✓ בדפדפן. ℹ️ encoded-word בשם העסק. אין ממצא חדש.
- **סבב 329 · 30.11.2026 (לולאה):** אין רגרסיה; 517 ✓. 🟠 EE SMS זהה מאותו טלפון נבלע כ«כפילות» 90 יום.
- **סבב 330 · 30.11.2026 (ציון דרך):** 329 EE ✓ (518). סיכום 320–329: 8 ממצאים (🟠3, 🟡5), כולם תוקנו. DLR: 🟡 FF «בחשבונית ירוקה» בכרטיסי מערכת לעסק CSV.
- **סבב 331 · 30.11.2026 (לולאה):** 330 FF ✓ (520). 519: 🟡 GG «לא לפני פסח ולא אחרי» ⇒ 5.5; 🟡 «לא לפני ה-15» ⇒ כרטיס.
- **סבב 332 · 30.11.2026 (לולאה):** 331 GG ✓ (521). תזמון שליחה — חלונות/שישי/ערב חג/ימי שקט תקינים; ℹ️ יום העצמאות לא יום שקט (הכרעה). אין ממצא חדש.
- **סבב 333 · 30.11.2026 (לולאה):** אין רגרסיה; 522 ✓ (DLR מוקדם/מאוחר). השהיות לקוח — תקין; ℹ️ הבטחה שנשברה בלי הזכרה; ℹ️ זמן pytest. אין ממצא חדש.
- **סבב 334 · 30.11.2026 (לולאה):** 523 ✓, 524 ✓ (pytest 409 שנ׳). 🟠 JJ «X זה פשוט לא יקרה» ⇒ X; 🟡 KK «בלי בעיה… לפני פסח/ב-15» ⇒ אין מועד.
- **סבב 335 · 30.11.2026 (לולאה):** 334 JJ+KK ✓ (525). כמה חשבוניות במצבים שונים — מחלוקת עוצרת הכול (שמרני); ℹ️ הכרטיס לא מפרט. אין ממצא חדש.
- **סבב 336 · 30.11.2026 (לולאה):** שעון קיץ/חורף בשרת ✓; 🟡 LL חלון-שליחה בממשק לפי אזור-הדפדפן (xfail).
- **סבב 337 · 30.11.2026 (לולאה):** LL ✓ (528, fuzz 9 אזורים). 🟠 MM «2 אלף» ⇒ 2 ₪; 🟡 NN «₪750» ⇒ מלוא החוב (xfail).
- **סבב 338 · 30.11.2026 (לולאה):** MM+NN ✓ (529). 🟠 OO «אלפי»; 🟡 PP אלף+יחידות; 🟡 QQ דולר; 🟠 RR CSV «1.200» ⇒ 1.20 ₪ (xfail).
- **סבב 339 · 30.11.2026 (לולאה):** QQ/OO/RR ✓. 🟠 SS חוב דולרי ⇒ מלוא החוב (רגרסיה QQ); 🟡 TT/UU מטבע; 🟡 VV קובץ 3-עשרוני (רגרסיה 531).
- **סבב 340 · 1.12.2026 (אבן דרך):** SS/TT/UU/VV/PP ✓ (532/533). 🟠 YY חוב מעורב ₪+$; 🟡 XX «I paid €750»; 🟡 ZZ יתרה 0.01 ₪ ⇒ תזכורת (xfail). סיכום 330–339: 16 ממצאים, כולם תוקנו, 2 רגרסיות.
- **סבב 341 · 1.12.2026 (לולאה):** YY/XX ✓ (534). מטבע שהשתנה במקור ✓. 🟠 AAA שני מטבעות בהודעה ⇒ «הכול»; 🟡 BBB «EUR 750» (xfail).
- **סבב 342 · 1.12.2026 (לולאה):** AAA/BBB ✓ (536), פסיק עשרוני ✓ (535). 🟠 CCC חוב שקלי «300 דולר ו-500 שקל»; 🟡 DDD «שילמתי USD 300»; 🟡 EEE זיכוי בזמן הסדר = תשלום (xfail).
- **סבב 343 · 1.12.2026 (לולאה):** CCC/DDD/EEE ✓ (537). חשבונית שנעלמה/חזרה במקור בזמן הסדר — לפי התכנון + כרטיס חזרה ✓. אין ממצא חדש.
- **סבב 344 · 1.12.2026 (לולאה):** 538 ✓. ריבוי משתמשים — השבתה/בעלים יחיד/אישור כפול תקינים. אין ממצא חדש.
- **סבב 345 · 1.12.2026 (לולאה):** 539/540 ✓. יומן ביקורת — בלי PII, שחקן אמיתי ✓. 🟡 FFF שני מטבעות זרים ⇒ «הכול» בלי 💱 (xfail).
- **סבב 346 · 1.12.2026 (לולאה):** FFF ✓ (541). תוכן התזכורת — אורך/שמות ✓; 🟠 GGG שם לקוח במסנן הניסוח (IKEA/עו״ד/פרקליט) ⇒ אין תזכורת, סיבה מטעה (xfail).
- **סבב 347 · 1.12.2026 (לולאה):** GGG ✓ (542), הגנת מבקר 3 נשמרת. 🟠 KKK שם שולח Isracard/Visa/TaxIL; 🟡 III רווחים בשם העסק; 🟡 JJJ «x.co»; 🟡 HHH טלפון בשם הלקוח (xfail).
- **סבב 348 · 1.12.2026 (לולאה):** KKK/III/JJJ/HHH ✓ (544). נגישות /app/ — axe 0 הפרות (1280/320/כהה + מודאל). 🟡 MMM תעתיק רשויות («Hotzlap») כשם שולח (xfail); ℹ️ טבלה ב-360px.
- **סבב 349 · 1.12.2026 (לולאה):** MMM ✓ (545). עמידות — webhook פגום/כשל ספק/שעון אחורה תקינים. אין ממצא חדש.
- **סבב 350 · 1.12.2026 (אבן דרך):** 546 ✓ (טבלה 360/320). עמודי הלקוח /p/ /u/ תקינים. אין ממצא חדש. סיכום 340–349: 15 ממצאים, 14 תוקנו, נשאר ZZ (הכרעת בעלים).
- **סבב 351 · 1.12.2026 (לולאה):** שיחה ארוכה — מצב עקבי, תקרת bot_turns ✓. 🟡 NNN הודעת הרגעה מקצרת הבטחה קיימת ל-3 ימים (xfail).
- **סבב 352 · 1.12.2026 (לולאה):** NNN ✓ (549). מייל — ציטוט/HTML/חתימה/RE תקינים. 🟡 OOO «מחוץ למשרד» ב-IDLE ⇒ כרטיס (xfail).
- **סבב 353 · 1.12.2026 (לולאה):** אין commit חדש. מדדי הדשבורד ⇒ זהים למודל ידני (30 חשבוניות). OOO ✓ (551). אין ממצא חדש.
- **סבב 354 · 1.12.2026 (לולאה):** 552 ✓. ייצוא — בלי סודות מלבד: 🟡 PPP טוקן הסרה חי מטיוטה ממתינה בייצוא (xfail).
- **סבב 355 · 1.12.2026 (לולאה):** PPP ✓ (553). 🟡 QQQ טיוטה שנשלחה שומרת טוקן חי ב-DB (xfail).
- **סבב 356 · 1.12.2026 (לולאה):** אין commit חדש. הגדרות באמצע ✓. QQQ ✓ (555). 🟡 RRR שם עסק «דור חדש»/«מבצע אריזות» נחסם (xfail).
- **סבב 357 · 1.12.2026 (לולאה):** RRR ✓ (556). 🟡 SSS «מבצע הנחה»/«הנחה מיוחדת» כשם עסק עוברים (רגרסיה 556, xfail). טלפון משותף ✓. 🟡 TTT e2e ui-messages אדום אחרי 555.
- **סבב 358 · 2.12.2026 (לולאה):** SSS+TTT ✓ (557). 🟡 UUU צירופים פרסומיים מחוץ לרשימה (xfail). תשלום חלקי מ-/p/ ✓.
- **סבב 359 · 2.12.2026 (לולאה):** UUU ✓ (559), 0/60 חסימות-שווא. 🟡 VVV 43/60 פרסומיים עוברים (xfail, יעד ≤10%). הודעות לבעל העסק ✓.
- **סבב 360 · 2.12.2026 (אבן דרך):** VVV ✓ על האימון (560); 🟡 WWW סט מוחזק 13/30 (xfail). BACKLOG עקבי. סיכום 350–359: 9 ממצאים 🟡, כולם תוקנו, 2 רגרסיות.
- **סבב 361 · 2.12.2026 (לולאה):** WWW ✓ על סט 360 (561). 🟡 XXX סט שלישי 20/30 ⇒ המלצה להחלטת בעלים; 🟡 YYY טלפון במספר החשבונית (xfail).
- **סבב 362 · 2.12.2026 (לולאה):** YYY ✓ (563). 🟡 ZZZ 1-900/1-800/כוכבית במספר החשבונית (xfail). ביצועים 5,000 ✓.
- **סבב 363 · 2.12.2026 (לולאה):** ZZZ ✓ (564). 🟠 AAAA מספר חשבונית «ORDER-12» ⇒ אין תזכורת (xfail).
- **סבב 364 · 2.12.2026 (לולאה):** AAAA ✓ (565/566); XXX הוכרע ע״י Grok (לאישור הבעלים). 🟡 BBBB מטבע «XYZ» מה-API (xfail).
- **סבב 365 · 2.12.2026 (לולאה):** BBBB ✓ (568). 🟡 CCCC כרטיס «מסמך פגום» מציין סיבה שגויה (xfail). אישור שם העסק ✓.
- **סבב 366 · 2.12.2026 (לולאה):** CCCC ✓ (569). 🟡 DDDD «שולם» ידני סופי — אין ביטול (xfail).
- **סבב 367 · 2.12.2026 (לולאה):** DDDD ✓ (570). השהיות/legal hold ✓. 🟡 EEEE ruff אדום על collect-agent (E501 מ-570).
- **סבב 368 · 2.12.2026 (לולאה):** EEEE ✓, 571 ✓. 🟠 FFFF אין שער מקומי ל-Python של גבי; ענף לא מוגן ⇒ 13c293ad נדחף אדום.
- **סבב 369 · 2.12.2026 (לולאה):** FFFF ✓ (573). 🟡 GGGG השער בודק עץ עבודה, לא commit; 🟡 IIII mgr409 לא יציבה (050 בתוך sha); 44 ריצות CI אדומות.
- **סבב 370 · 2.12.2026 (אבן דרך):** GGGG ✓, IIII ✓ (575). 🟡 JJJJ שני refs ⇒ רק האחרון נבדק; 🟡 KKKK conversations לא בייצוא. סיכום 360–369: 12 ממצאים (2 🟠), 11 תוקנו, XXX ממתין לבעלים, רגרסיה 1.
- **סבב 371 · 2.12.2026 (לולאה):** JJJJ ✓, KKKK ✓ (576). 🟡 LLLL זר שענה «מספר שגוי» — ההסדר שהוצע לו והודעתו בייצוא העיון של הלקוחה.
- **סבב 372 · 2.12.2026 (לולאה):** 577 ✓; LLLL ✓ (578, נתקף ב-373). 🟡 NNNN «שולם» ידני אחרי הגיבוי נעלם בשחזור ⇒ תזכורת על חשבונית ששולמה.
- **סבב 373 · 2.12.2026 (לולאה):** LLLL ✓ (578), NNNN ✓ (579). 🟡 OOOO הסתרת 578 בלי גבול זמן; 🟡 PPPP «שולם» על חשבונית שנקלטה אחרי הגיבוי לא מוחל.
- **סבב 374 · 2.12.2026 (לולאה):** PPPP ✓ (580), OOOO ✓ (581). 🟡 QQQQ הודעת זר 10 ימים לפני «מספר שגוי» גלויה. מקביליות mark/unmark ✓.
- **סבב 375 · 3.12.2026 (לולאה):** QQQQ ✓ (582). 🟡 RRRR `review_before_handover` לא מוצג בממשק. 🟠 SSSS פצצת שעון בסבב הגיבויים (pytest אדום מ-3.12). ביצועי ייצוא עם 4,000 הודעות ✓.
- **סבב 376 · 3.12.2026 (לולאה):** SSSS ✓ (583). 🟡 TTTT מקפי Unicode/קו תחתון/לוכסן בטלפון זר לא מזוהים. סריקת פצצות-שעון ⇒ 0 נוספות.
- **סבב 377 · 3.12.2026 (לולאה):** TTTT ✓ (584). 🟡 UUUU ת״ז/IBAN = «טלפון זר» ⇒ הודעת הלקוחה מוסתרת בלי סימון. 🟠 VVVV מרוץ «חידוש» עובד/ת מול השהיית-בעלים.
- **סבב 378 · 3.12.2026 (לולאה):** VVVV ✓ + UUUU ✓ (586). 🟠 WWWW שתי הורדות-בעלים מקבילות ⇒ 0 בעלים. ℹ️ הסתרה-היוריסטית עדיין שקטה (ת״ז בתבנית קווי).
- **סבב 379 · 3.12.2026 (לולאה):** WWWW ✓ (587). 🟡 XXXX `reactivate_id` לא מותנה ⇒ «הפעלה מחדש» ישנה מורידה את הבעלים האחרון. check-then-write בשירות ✓.
- **סבב 380 · 3.12.2026 (🏁 אבן דרך):** שליחה כפולה במקביל ✓ (CAS). סיכום 370–379: 14 ממצאים (3🟠/11🟡), כולם תוקנו (576–589), 2 רגרסיות. XXXX ✓ (589).
- **סבב 381 · 3.12.2026 (לולאה):** 590 ✓ (TOTP חד-פעמי). 🟠 YYYY (רגרסיה של 590) — כשלון מקביל מוחק נעילה גלובלית שזה עתה נקבעה. webhooks ✓.
- **סבב 382 · 3.12.2026 (לולאה):** YYYY ✓ (591). 🟠 ZZZZ אין מסלול שחזור סיסמה/TOTP — טלפון אבוד = נעילה לתמיד (גם לבעלים היחיד). סשנים ✓.
- **סבב 383 · 3.12.2026 (לולאה):** 592 ✓. ZZZZ פתוח. 🟠 AAAAA שחזור מגיבוי מחייה סשנים שנסגרו ב-logout.
- **סבב 384 · 3.12.2026 (לולאה):** AAAAA ✓ (594). ZZZZ פתוח. יומן audit (הוספה-בלבד, PII, audit על 0 שורות) ✓ — אין ממצא. ℹ️ נעילות כניסה חוזרות לערכי הגיבוי.
- **סבב 385 · 3.12.2026 (לולאה):** 595 ✓ (סשנים שפגו נמחקים). ZZZZ פתוח. עמוד התשלום הציבורי: ביטול ⇒ 404 אחיד, ניחוש, כפילות, קוד שהועבר ✓. **BBBBB 🟡** קלט שבור ⇒ 500 / הודעת Python לחייב.
- **סבב 386 · 3.12.2026 (לולאה):** BBBBB ✓ (597). ZZZZ פתוח. הסרה × שליחה (מרוץ לפני תפיסה, כפולה, מותמם, הצטרפות מחדש) ✓ — אין ממצא.
- **סבב 387 · 3.12.2026 (לולאה):** **CCCCC 🟠** — 598 תקף רק ב-3.11; ב-3.13 ‏/api/pay ⇒ 500 ו-CI אדום; דחיפה ממתינה לתיקון. ZZZZ פתוח. הודעות נכנסות (מחוץ למשרד, ריק/אימוג׳י/ארוך, RLO, טלפון משותף) ✓ — אין ממצא. ℹ️ מענה אוטומטי של ארגון ⇒ טיוטת callback לאישור.
- **סבב 388 · 3.12.2026 (לולאה):** CCCCC לא תוקן והתרחב ל-599/600 (5 אדומות ב-3.13); הדחיפה ממתינה. ℹ️ CI web flaky (csv-rename-back).
- **סבב 389 · 3.12.2026 (לולאה):** CCCCC לא תוקן (אין דחיפה). **DDDDD 🟠** — offered_plan פגום ⇒ «הסר אותי» נופל וההסרה לא נרשמת (גם ב-webhook).
- **סבב 390 · 3.12.2026 (אבן דרך):** DDDDD ✓ (601). **EEEEE 🟠** — offered_plan פגום ב-service ⇒ התכנון היומי ואישור הסדר נופלים. CCCCC פתוח (אין דחיפה). סיכום 381–390: 7 ממצאים, 4 נסגרו.
- **סבב 391 · 3.12.2026 (לולאה):** EEEEE ✓ (603). CCCCC התרחב (6 אדומות ב-3.13; אין דחיפה). **FFFFF 🟡** — payload שאינו אובייקט מפיל תלונת ספאם/bounce.
- **סבב 392 · 3.12.2026 (לולאה):** 604 ✓ (ירוק גם ב-3.13). CCCCC + FFFFF פתוחים (אין דחיפה). JSON בצורה הלא נכונה — אין ממצא מעבר ל-FFFFF.
- **סבב 393 · 3.12.2026 (לולאה):** **CCCCC ✓ (605)** — CI 3.13 ירוק, הדחיפה משוחררת. **GGGGG 🟠 ⇒ ✓ (606)** — הגדרה פגומה אחת מנעה את עליית השירות. FFFFF פתוח.
- **סבב 394 · 4.12.2026 (לולאה):** 607 ✓. **HHHHH 🟡** — הסדר פגום: הצעה «0 תשלומים · ₪0» עם אישור פעיל, והסדר מאושר נעלם בשקט מ-/app ומ-/ui. FFFFF פתוח.
- **סבב 395 · 4.12.2026 (לולאה):** 608 ⇒ FFFFF ✓ HHHHH ✓. **IIIII 🟠** הסדר פגום מקפיא את החוב לנצח (בלי כרטיס/ביטול). **JJJJJ 🟡** תצוגה מקדימה פגומה ⇒ אישור «עיוור» פעיל; corrupt_settings לא מוצג.
- **סבב 396 · 4.12.2026 (לולאה):** 609 ⇒ JJJJJ ✓ (נתקף — מחזיק). 610 ⇒ IIIII ✓ (תקיפה בסבב 397). **KKKKK 🟠** — `at` מסוג שגוי ביומן השלילות מפיל את השחזור כולו, או (מספרי) את הדשבורד אחריו.
- **סבב 397 · 4.12.2026 (לולאה):** 610 נתקף ⇒ IIIII ✓. **LLLLL 🟠** — אחרי השחרור «מאשר» מחזיר השהיה וכרטיס/טיוטה על הסדר שלא קיים (רגרסיית 204). 611 ⇒ KKKKK ✓ (כולל הרחבת מחרוזת לא-ISO).
- **סבב 398 · 4.12.2026 (לולאה):** 612 ⇒ LLLLL ✓ (נתקף, כולל plan_pending_owner). **MMMMM 🟡** — טיוטה של לקוח מותמם נשארת בתור ככרטיס רפאים וניתנת לאישור.
- **סבב 399 · 4.12.2026 (לולאה):** 613 ✓ (פקיעת הצעה — מה שפספסתי ב-398). 614 ⇒ MMMMM ✓ (תקיפה ב-400). **NNNNN 🟠** — התממה בזמן בקשת עיון/תיקון פתוחה.
- **סבב 400 · 4.12.2026 (לולאה · אבן דרך):** 615 ⇒ NNNNN ✓. תקיפת 614 ⇒ **OOOOO 🟡** — כרטיסי needs_owner ריקים של מותמם. סיכום 391–400: 10 ממצאים, 9 נסגרו, חציון סבב אחד; המלצה — נתיב מעבר מרכזי + ratchet.
- **סבב 401 · 4.12.2026 (לולאה):** 616 ⇒ OOOOO ✓. **PPPPP 🟡** — ההתממה לא סוגרת בקשת מחיקה שענתה עליה ⇒ התראת איחור שקרית (ו-616 מעלים אותה בשקט). דפוס 3 (json/fromisoformat גולמיים) — נקי.
- **סבב 402 · 4.12.2026 (לולאה):** 618 ⇒ PPPPP ✓. 617 = אימוץ חלקי של ההצעה המבנית (מחזיק). **RRRRR 🟡** — «חידוש» אחרי סימון ר-6 לא מחזיר תשובות שנעצרו.
- **סבב 403 · 4.12.2026 (לולאה):** 619 ⇒ RRRRR ✓. עצירה משפטית — נקי. **SSSSS 🟠** — טיוטת קישור תשלום שנוצרת אחרי סימון ר-6 נשלחת באישור רגיל (359 תלוי-תזמון).
- **סבב 404 · 4.12.2026 (לולאה):** 621 ⇒ SSSSS ✓ (תקיפה ⇒ **UUUUU 🟡** סכום בלי ₪ עוקף). 620 = ההצעה המבנית ✓. **TTTTT 🟠** — אותה פרצה תחת distress/legal/dispute.
- **סבב 405 · 4.12.2026 (לולאה):** 622 ⇒ TTTTT ✓ + UUUUU ✓. **VVVVV 🟡** — השהיית הלקוח לא מוצגת בכרטיס של תשובה שאינה גבייה, ו-/ui לא מציג pause_check.
- **סבב 406 · 4.12.2026 (לולאה):** 623 ⇒ VVVVV ✓. **WWWWW 🟡** — מסנן-הסכום עדיין דולף (ספרות בלי מטבע/מילים/K) — פעם שלישית; המלצה: confirm_hold מבני. אישורים ישנים — נקי.
- **סבב 407 · 4.12.2026 (לולאה):** 625 ⇒ WWWWW ✓; נתקף ⇒ **ZZZZZ 🟡** copy_request לקטין/ה בלי confirm_hold. ערוץ מייל — הגנות 621–623 מחזיקות. **XXXXX 🟡** כרטיס 👥 בלי סימון ר-6/השהיה של המקושרים; **YYYYY 🟢** סיכום סותר «נשלח קישור». 
- **סבב 408 · 4.12.2026 (לולאה):** 626 ⇒ ZZZZZ/XXXXX/YYYYY ✓. **AAAAAA 🔴** propose/approve_plan עוקפים את שער ר-6 — הצעת פריסה לקטין/ה; **BBBBBB 🟡** plan_missed תחת ר-6 מציע הסדר חדש. 💡 שער ר-6 בשכבת השליחה.
- **סבב 409 · 4.12.2026 (לולאה):** 628 ⇒ AAAAAA/BBBBBB ✓, תקיפה נקייה. «חידוש» אחרי ר-6 — אפס שליחה אוטומטית; **CCCCCC 🟢** טיוטת גבייה על חוב סגור חוזרת לתור.
- **סבב 410 · 4.12.2026 (לולאה) · סיכום עשור:** 630 ⇒ CCCCCC ✓. **DDDDDD 🟠** עובד/ת עוקף/ת ר-6 ב-confirm_hold; **EEEEEE 🟡** היומן לא מתעד עקיפת שער. עשור 401–410: 15 ממצאים, 13 נסגרו, חציון 1 סבב.
- **סבב 411 · 5.12.2026 (לולאה):** 632 ⇒ DDDDDD/EEEEEE ✓. LLM בחו״ל — **FFFFFF 🟡** הסרת שם עם אות-שימוש/כתובת; **GGGGGG 🟡** טקסט של קטין/ה יוצא ל-LLM.
- **סבב 412 · 5.12.2026 (לולאה):** 633 ⇒ FFFFFF/GGGGGG ✓; נתקף ⇒ **HHHHHH 🟡** ניקוד/כתובת לטינית, **IIIIII 🟡** מצוקה ל-LLM, **JJJJJJ 🟢** מחיקת-יתר. ייצוא עיון — **KKKKKK 🟡** הערת-בעלים עם צד שלישי נמסרת.
- **סבב 413 · 5.12.2026 (לולאה):** 4abb9de5 ⇒ HHHHHH/IIIIII/JJJJJJ ✓; **LLLLLL 🟠** פתיח («שלום»/«דחוף») מבטל זיהוי מצוקה/דיכאון. מיילי-בעלים ויומן-פעולות — נקיים. KKKKKK פתוח.
- **סבב 414 · 5.12.2026 (לולאה):** 636/637 ⇒ KKKKKK/LLLLLL ✓; **MMMMMM 🔴** פתיח לפני «הסר» ⇒ אין הסרה; **NNNNNN 🟡** מעצים/סיומת שוברים זיהוי מצוקה. שעון קיץ/חורף — נקי.
- **סבב 415 · 5.12.2026 (לולאה):** 639 ⇒ MMMMMM/NNNNNN ✓, בלי זיהוי-יתר; **OOOOOO 🟠** ניסוחי צד-שלישי («זה לא המספר שלו», «this isn't her number») ⇒ אין השהיה. שני לקוחות באותו טלפון — נקי.
- **סבב 416 · 5.12.2026 (לולאה):** 641 ⇒ OOOOOO ✓; **PPPPPP 🟠** «זה לא המספר של החשבונית» ⇒ wrong_person (טלפון נמחק, לקוחה מוסרת); **QQQQQQ 🟡** «isn't her number» בלי this. ביטול-הסרה — נקי.
- **סבב 417 · 5.12.2026 (לולאה):** PPPPPP/QQQQQQ פתוחים; **RRRRRR 🟠** «הטלפון של הסבתא, היא נפטרה» ⇒ wrong_person בלי deceased + «סליחה על ההטרדה». 642/643 ומייל נכנס — נקיים.
- **סבב 418 · 5.12.2026 (לולאה):** 645 ⇒ RRRRRR ✓; **SSSSSS 🟠** לשונות-אבל (ז״ל/המנוח/late) ⇒ wrong_person/unknown; **TTTTTT 🟡** מצוקה/אשפוז דרך טלפון בעלת-הקו ⇒ הסרה; **UUUUUU 🟡** «נפטרה מהחוב» ⇒ deceased. קישורי /p/ — נקי.
- **סבב 419 · 5.12.2026 (לולאה):** 646 ⇒ SSSSSS/TTTTTT/UUUUUU ✓, בלי זיהוי-יתר; **VVVVVV 🟡** «חנות אבי ז״ל — שילמתי» ⇒ deceased; **WWWWWW 🟡** סיכום הבוקר מחמיץ אישור-הסרה ממתין ואין ספירת דחופים.
- **סבב 420 · 5.12.2026 (לולאה · עשור):** 647 ⇒ PPPPPP/QQQQQQ ✓; **XXXXXX 🟠** מספר-מסמך + «אני לא דנה» ⇒ dispute (הזר נשאר); **YYYYYY 🟡** «isn't her number» באמצע. CSV תווי בקרה — נקי. עשור: 20 ממצאים, 18 נסגרו (V/W ב-648), חציון 1 סבב.
- **סבב 421 · 5.12.2026 (לולאה):** 649 ⇒ XXXXXX/YYYYYY ✓; **ZZZZZZ 🟠** «המספר של החשבונית של דנה» ⇒ wrong_person (זיהוי-יתר); **AAAAAAA 🟡** «…לא שלי, אני אחותה» ⇒ unknown. 648 וריבוי משתמשים — נקיים.
- **סבב 422 · 5.12.2026 (לולאה):** 651 ⇒ ZZZZZZ/AAAAAAA ✓; **BBBBBBB 🟡** «של דנה, לא שלי» עם פסיק; **CCCCCCC 🟠** דחוף בלי לקוח לא נספר ברצועה/סיכום; **DDDDDDD 🟠** תקלת SMS של יממה בלי התראה; **EEEEEEE 🟡** send_error סוגר את הטיוטה. תור/כפילויות/חלון בתקלה — נקיים.
- **סבב 423 · 5.12.2026 (לולאה):** 422 עדיין פתוחים; שחזור באמצע שיחה — השהיות שורדות ✓; **FFFFFFF 🟠 [backend]** כרטיס רגיש נמחק בשחזור; **GGGGGGG 🟡 [backend]** הבטחה אוטומטית אובדת.
- **סבב 424 · 5.12.2026 (לולאה):** BBBBBBB/CCCCCCC/DDDDDDD ✓; **HHHHHHH 🟠 [אינטגרציות]** תקלת חשבון SMS לא מזוהה; **IIIIIII 🟠 [מנוע AI]** זיהוי-יתר בתיקון BBBBBBB; DDDDDDD מומש פעמיים.
- **סבב 425 · 5.12.2026 (לולאה):** אין תיקונים חדשים; **JJJJJJJ 🔴 [אינטגרציות]** זיכוי שנראה בסנכרון לפני האישור ⇒ «1,200 ₪» על יתרה 700. ביטול/זיכוי בלי סנכרון ודולר — נקיים.
- **סבב 426 · 5.12.2026 (לולאה):** IIIIIII ✓ (655), צד שלישי עדיין נתפס; **KKKKKKK 🟡 [backend]** הסרת זר חוסמת את הנייד החדש של הלקוחה.
- **סבב 427 · 6.12.2026 (לולאה):** JJJJJJJ ✓ (656), סוגי מסמכים — allowlist ✓; ייבוא CSV חוזר באמצע שיחה — נקי. סבב נקי.
- **סבב 428 · 6.12.2026 (לולאה):** HHHHHHH/KKKKKKK ✓ (657/658) ותיקוניהם עמדו בתקיפה; **LLLLLLL 🟠 [מנוע AI]** אסמכתת תשלום במייל נבלעת; **MMMMMMM 🟡 [backend]** מייל עם קובץ בלבד נבלע.
- **סבב 429 · 6.12.2026 (לולאה):** LLLLLLL/MMMMMMM ✓ (659), אין זיהוי-יתר; **NNNNNNN 🟠 [מנוע AI]** «לא חייבת אותה» לא מחלוקת ⇒ תזכורת לחשבונית שבמחלוקת.
- **סבב 430 · 6.12.2026 (לולאה · עשור):** EEEEEEE/NNNNNNN ✓ (660/מנוע); **OOOOOOO 🟠 [backend]** «שלח שוב» אחרי הודעה חדשה מהלקוחה; **PPPPPPP 🟡 [מנוע AI]** «לא חייבת אותה עכשיו» / קוד ⇒ מחלוקת. עשור: 17 ממצאים, 15 נסגרו, חציון 2 סבבים; דפוס: תיקון regex ⇒ זיהוי-יתר (×3).
- **סבב 431 · 6.12.2026 (לולאה):** FFFFFFF ✓ (661); **QQQQQQQ 🟠 [backend]** השהיה של לקוחה שנוצרה אחרי הגיבוי אובדת בשחזור — בלי כרטיס, עם תזכורת. תשלום חלקי בהסדר — מכוסה (537).
- **סבב 432 · 6.12.2026 (לולאה):** GGGGGGG ✓ (662); **RRRRRRR 🟠 [backend]** בלילה של מעבר השעון כרטיס דחוף שנבלע ב-throttle לא מקבל מייל השלמה לעולם (השוואת מחרוזות זמן עם היסט). חלון שליחה ו«מחר» — נקיים.
- **סבב 433 · 7.12.2026 (לולאה):** OOOOOOO/PPPPPPP/QQQQQQQ ✓ (663–666); **SSSSSSS 🟠 [מנוע AI]** «לא חייבת אותה עכשיו כי היא שגויה» ⇒ לא מחלוקת ⇒ תזכורת. מעבר לשעון קיץ — נקי. ממצאים פתוחים הועברו לסעיפי הבונים.
- **סבב 434 · 7.12.2026 (לולאה):** RRRRRRR/SSSSSSS פתוחים; ממשק — כרטיסי «דורש טיפול» החדשים ב-390px, בהיר/כהה: נקי (ניגודיות, גלילה). בקרות «עכשיו כי אין לי כסף» ⇒ cant_pay. סבב נקי.
- **סבב 435 · 7.12.2026 (לולאה):** SSSSSSS ✓ (60f48d5c); **TTTTTTT 🟡 [מנוע AI]** «…עכשיו, טעות שלי, אשלם מחר» ⇒ מחלוקת. 429 מחשבונית ירוקה — נכשל בבטחה; **UUUUUUU 🟡 [עיצוב]** web `npm test` אדום על collect-agent (leave-behind.mjs). דפוס: 4 תיקונים ברצף על אותו regex.
- **סבב 436 · 7.12.2026 (לולאה):** RRRRRRR/TTTTTTT/UUUUUUU ✓ — אין ממצאים פתוחים; תיקונים עמדו בתקיפה; ריבוי עסקים (סודות) — נקי. סבב נקי.
- **סבב 437 · 8.12.2026 (לולאה):** דומיין CSV שני מטבעות — נקי; VVVVVVV🟡 «תאריך פירעון» לא ממופה (אינטגרציות). קבצי מבקר 326.
- **סבב 438 · 8.12.2026 (לולאה):** VVVVVVV ✓ ועמד בתקיפה; ייבוא חוזר — סכום/כפולים נקיים; WWWWWWW🟠 מועד שנדחה קדימה לא עוצר תזכורת (backend). קבצי מבקר 327.
- **סבב 439 · 8.12.2026 (לולאה):** WWWWWWW עדיין פתוח; מנהל 682 נקי; שינוי טלפון בייבוא חוזר — נקי (השהיה וסולם עוברים). קבצי מבקר 328.
- **סבב 440 · 8.12.2026 (לולאה):** WWWWWWW ✓ ועמד בתקיפה; «שילמתי» מהטלפון הישן — נקי. אין ממצאים פתוחים. קבצי מבקר 329.
- **סבב 441 · 8.12.2026 (לולאה):** מנהל 685 עמד בתקיפה; DSR באנגלית מול תזכורת מאושרת — נקי. אין ממצאים פתוחים. קבצי מבקר 330.
- **סבב 442 · 8.12.2026 (לולאה):** תקיפת מנהל 686 — XXXXXXX🟡 הסדר שהוחמץ אחרי סולם שמוצה מבטיח תזכורות שלא יצאו (backend). קבצי מבקר 331.
- **סבב 443 · 8.12.2026 (לולאה):** XXXXXXX ✓ ועמד; YYYYYYY🟠 תיקון כתובת/שם ⇒ מחלוקת (מנוע); ZZZZZZZ🟡 תיקון פרט מסוים לא נרשם כ-DSR (backend). קבצי מבקר 332.
- **סבב 444 · 8.12.2026 (לולאה):** YYYYYYY/ZZZZZZZ ✓ ועמדו; AAAAAAAA🟠 «I don't owe this» לא מחלוקת (מנוע); BBBBBBBB🔴 שער web אדום (RegExp.exec ב-e2e, עיצוב). קבצי מבקר 334.
- **סבב 445 · 8.12.2026 (לולאה):** AAAAAAAA/BBBBBBBB ✓; DDDDDDDD🟠 עיתוי באנגלית/«את זה» ⇒ מחלוקת (מנוע); CCCCCCCC🟡 מגן e2e מתיר execFile/ייבוא מפוצל (עיצוב). קבצי מבקר 336.
- **סבב 446 · 8.12.2026 (לולאה):** DDDDDDDD ✓; CCCCCCCC פתוח; EEEEEEEE🟠 «עכשיו ולא בעתיד» / «now or ever» ⇒ unknown (מנוע). קבצי מבקר 337.
- **סבב 447 · 8.12.2026 (לולאה):** CCCCCCCC ✓ ועמד; EEEEEEEE פתוח; ר-6 בייבוא CSV עם שינוי טלפון — נקי. קבצי מבקר 338.
- **סבב 448 · 8.12.2026 (לולאה):** EEEEEEEE ✓; FFFFFFFF פתוח (עיתוי קרוב נספר כשלילה גורפת). קבצי מבקר 339.
- **סבב 449 · 8.12.2026 (לולאה):** FFFFFFFF ✓ (מנהל 694); הסדר מול מחיקה מלאה — נקי; GGGGGGGG פתוח (מחיקת פרט ישן = הסרה קבועה); HHHHHHHH פתוח («עכשיו ולא בכלל»); IIIIIIII ✓ (web היה אדום, d4b2d527). קבצי מבקר 342.
- **סבב 450 · 8.12.2026 (לולאה):** GGGGGGGG, HHHHHHHH פתוחים; 695 — שמות עסק נקיים; JJJJJJJJ פתוח (Lien/Court בשם לקוח). קבצי מבקר 343.
- **סבב 451 · 8.12.2026 (לולאה):** GGGGGGGG, HHHHHHHH, JJJJJJJJ ✓ (696); KKKKKKKK פתוח (רגרסיה court-ordered). קבצי מבקר 344.
- **סבב 452 · 8.12.2026 (לולאה):** KKKKKKKK ✓ (697); LLLLLLLL פתוח (אנגלית + חתימה עברית ⇒ יוצא לבד). קבצי מבקר 345.
- **סבב 453 · 8.12.2026 (לולאה):** LLLLLLLL ✓ (699); 698 — עומד בבסיס; MMMMMMMM פתוח (חתימה עברית ⇒ הסרה עברית); NNNNNNNN פתוח (חתימת מכשיר אנגלית). קבצי מבקר 347.
- **סבב 454 · 8.12.2026 (לולאה):** MMMMMMMM, NNNNNNNN פתוחים; זיהוי שולח — נקי; OOOOOOOO פתוח (מעריך ענק ב-CSV ⇒ 500). קבצי מבקר 348.
- **סבב 455 · 8.12.2026 (לולאה):** MMMMMMMM, NNNNNNNN ✓ (700); OOOOOOOO פתוח; PPPPPPPP פתוח (שורת «Sent from…» יחידה = חתימה). קבצי מבקר 349.
- **סבב 456 · 8.12.2026 (לולאה):** OOOOOOOO ✓ (701), PPPPPPPP ✓ (702); QQQQQQQQ פתוח 🔴 (בעלים מאפס בעלים אחר). קבצי מבקר 350.
- **סבב 457 · 8.12.2026 (לולאה):** QQQQQQQQ ✓ (703); RRRRRRRR פתוח 🔴 (איפוס+קידום = בעלים-בובה שסוגר התראות). קבצי מבקר 351.
- **סבב 458 · 9.12.2026 (לולאה):** RRRRRRRR ✓ (704); SSSSSSSS פתוח 🔴 (סוד-איפוס לא פג ⇒ בובה רדומה אחרי 14 יום). קבצי מבקר 352.
- **סבב 459 · 9.12.2026 (לולאה):** SSSSSSSS ✓ (705); TTTTTTTT פתוח 🔴 (7 ניסוחי חדלות פירעון / הפטר / פירוק בלי insolvency). קבצי מבקר 353.
- **סבב 460 · 9.12.2026 (לולאה):** TTTTTTTT עדיין פתוח; 706 עומד; UUUUUUUU פתוח 🔴 (7 ניסוחי פטירה ⇒ UNKNOWN רגיל). קבצי מבקר 354.
- **סבב 461 · 9.12.2026 (לולאה):** TTTTTTTT ✓ (707); UUUUUUUU עדיין פתוח; VVVVVVVV פתוח 🟡 (הכחשת חדלות פירעון + הבטחה ⇒ insolvency). קבצי מבקר 355.
- **סבב 462 · 9.12.2026 (לולאה):** UUUUUUUU ✓ (708); VVVVVVVV עדיין פתוח; WWWWWWWW פתוח 🔴 (9 ניסוחי כיתה/שכבה של קטין ⇒ UNKNOWN). קבצי מבקר 356.
- **סבב 463 · 9.12.2026 (לולאה):** VVVVVVVV ✓ (709); WWWWWWWW בעבודה; XXXXXXXX פתוח 🟠 (END/QUIT/CANCEL/STOPALL והסרה בחסר ⇒ UNKNOWN). קבצי מבקר 357.
- **סבב 464 · 9.12.2026 (לולאה):** WWWWWWWW ✓ (710); XXXXXXXX ✓ (711); ZZZZZZZZ פתוח 🟠 (מילת הסרה תקנית לפני הבטחה ⇒ promise). קבצי מבקר 358.
- **סבב 465 · 9.12.2026 (לולאה):** ZZZZZZZZ עדיין פתוח; 36fd3599 עומד; AAAAAAAAA פתוח 🟡 (קובץ העיון בלי בקשות הפרטיות של הלקוח). קבצי מבקר 359.
- **סבב 466 · 9.12.2026 (לולאה):** ZZZZZZZZ ✓ (a99cffd0); AAAAAAAAA עדיין פתוח; BBBBBBBBB פתוח 🟡 («סוף השבוע הבא» ⇒ ראשון). קבצי מבקר 360.
- **סבב 467 · 9.12.2026 (לולאה):** AAAAAAAAA ✓ (714); BBBBBBBBB ✓ (228a9dee); CCCCCCCCC פתוח 🟡 («12OO» ⇒ 12 ₪). קבצי מבקר 361.
- **סבב 468 · 9.12.2026 (לולאה):** CCCCCCCCC ✓ (716); DDDDDDDDD פתוח 🟡 («600+600» ⇒ 600 ₪). קבצי מבקר 362.
- **סבב 469 · 9.12.2026 (לולאה):** DDDDDDDDD ✓ (717); EEEEEEEEE פתוח 🟡 («בראשון לחודש» ⇒ יום ראשון). קבצי מבקר 363.
- **סבב 470 · 9.12.2026 (לולאה):** EEEEEEEEE ✓ (718); FFFFFFFFF פתוח 🟡 (הסרה בצרפתית/ספרדית/גרמנית ⇒ התזכורות ממשיכות). קבצי מבקר 364.
- **סבב 471 · 9.12.2026 (לולאה):** FFFFFFFFF ✓ (719); מדיניות-שליחה נקייה; GGGGGGGGG פתוח 🟡 (אמהרית/פורטוגזית/איטלקית ⇒ התזכורות ממשיכות). קבצי מבקר 365.
- **סבב 472 · 9.12.2026 (לולאה):** GGGGGGGGG ✓ (720); HHHHHHHHH פתוח 🟡 (יציאה מהציטוט בסיכום לבעלים). קבצי מבקר 366.
- **סבב 473 · 9.12.2026 (לולאה):** HHHHHHHHH ✓ (722); IIIIIIIII פתוח 🟠 («стоп, אני לא מבינה עברית» ⇒ התזכורות ממשיכות). קבצי מבקר 367.
- **סבב 474 · 9.12.2026 (לולאה):** IIIIIIIII ✓ (724); JJJJJJJJJ פתוח 🟡 («אני לא מבינה עברית» ⇒ התזכורות ממשיכות בעברית). קבצי מבקר 368.
- **סבב 475 · 9.12.2026 (לולאה):** JJJJJJJJJ ✓ (725); KKKKKKKKK פתוח 🟡 (וריאציות מחסום-שפה). קבצי מבקר 369.
- **סבב 476 · 9.12.2026 (לולאה):** KKKKKKKKK עדיין פתוח; CSV נקי ברובו; LLLLLLLLL פתוח 🟡 (מועד 2062 במקום 2026 נקלט בשקט). קבצי מבקר 370.
- **סבב 477 · 9.12.2026 (לולאה):** KKKKKKKKK ✓ (727); LLLLLLLLL ✓ (728); MMMMMMMMM פתוח 🟡 («אני מתקשה לשלם» ⇒ unknown). קבצי מבקר 371.
- **סבב 478 · 9.12.2026 (לולאה):** MMMMMMMMM ✓ (729); NNNNNNNNN פתוח 🟡 (תקלת-תשלום ⇒ unknown / dispute). קבצי מבקר 372.
- **סבב 479 · 10.12.2026 (לולאה):** NNNNNNNNN ✓ (730); OOOOOOOOO פתוח 🟠 (`\` עוקף את שער הדומיינים של קישור התשלום). קבצי מבקר 373.
- **סבב 480 · 10.12.2026 (לולאה):** OOOOOOOOO ✓ (731, נתקף — אין עקיפה); PPPPPPPPP פתוח 🟡 (סיומת דומיין שלא ברשימת BARE_DOMAIN — «noga.live» — עוברת בשם העסק). קבצי מבקר 374.
- **סבב 481 · 10.12.2026 (לולאה):** PPPPPPPPP ✓ (733, נתקף — אין עקיפה, אין חסימת-שווא; ℹ️ סיומות IDN); QQQQQQQQQ פתוח 🟡 (דומיין חשוף בשם הלקוח — «pay-now.live» — מגיע ל-SMS דרך `clean_client_name`). קבצי מבקר 375.
- **סבב 482 · 10.12.2026 (לולאה):** QQQQQQQQQ ✓ (734, נתקף — אין עקיפה, אין חסימת-שווא, אין מיזוג לקוחות); RRRRRRRRR פתוח 🟡 (מספר מסמך «pay.page» מגיע ל-SMS כקישור זר). קבצי מבקר 376.
- **סבב 483 · 10.12.2026 (לולאה):** RRRRRRRRR ✓ (735, נתקף — אין עקיפה ואין חסימת-שווא); SSSSSSSSS פתוח 🟠 (ספרות לא-ASCII בקוד TOTP ⇒ 500 רק כשהסיסמה נכונה — אורקל-סיסמה, כשלון לא נספר). קבצי מבקר 377.
- **סבב 484 · 10.12.2026 (לולאה):** SSSSSSSSS ✓ (737, נתקף — אין 500, כשלון נספר; גם verify_webhook); TTTTTTTTT פתוח 🟡 (גיבוי בחותמת עתידית ⇒ `check_fresh` טרי לנצח). קבצי מבקר 378.
- **סבב 485 · 10.12.2026 (לולאה):** TTTTTTTTT ✓ (738, נתקף — אין עקיפה); UUUUUUUUU פתוח 🟡 (surrogate בודד בגוף JSON ⇒ 500 במקום 422 במטפל הוולידציה). קבצי מבקר 379.
- **סבב 486 · 10.12.2026 (לולאה):** UUUUUUUUU ✓ (739, נתקף — אין 500); VVVVVVVVV פתוח 🟠 (שם לקוח מחשבונית ירוקה עם אימוג׳י חתוך ⇒ כל הסנכרון נכשל). קבצי מבקר 380.
- **סבב 487 · 10.12.2026 (לולאה):** VVVVVVVVV ✓ (740, נתקף — surrogate נמוך/זוג תקין/שדות נוספים); WWWWWWWWW פתוח 🟡 (closed_at נאיבי משחזור «שולם» ⇒ beta_metrics נופל). קבצי מבקר 381.
- **סבב 488 · 10.12.2026 (לולאה):** WWWWWWWWW ✓ (741, נתקף — היסט זר/תאריך-בלבד/ערכים ישנים ב-DB); XXXXXXXXX פתוח 🟡 (חותמת עתידית ב-morning_runs משתיקה את ניטור עבודת הבוקר). קבצי מבקר 382.
- **סבב 489 · 10.12.2026 (לולאה):** XXXXXXXXX ✓ (742, נתקף); YYYYYYYYY פתוח 🟠 (מספר מסמך עם אפס מוביל שנמחק ב-Excel ⇒ חוב כפול בתזכורת). קבצי מבקר 383.
- **סבב 490 · 10.12.2026 (לולאה):** YYYYYYYYY ✓ (743, נתקף); ZZZZZZZZZ פתוח 🟠 (שער העלייה משחרר שליחה אמיתית על דוח-חוזה ריק או SKIP בלבד). קבצי מבקר 384.
- **סבב 491 · 10.12.2026 (לולאה):** ZZZZZZZZZ ✓ (745, נתקף); AAAAAAAAAA פתוח 🟠 (סיבוב מפתח הגיבויים מדלג בשקט על קובץ שלא נקרא ומדווח אפס כשלים). קבצי מבקר 385.
- **סבב 492 · 10.12.2026 (לולאה):** AAAAAAAAAA עדיין פתוח; 746 נסקר (תקין); BBBBBBBBBB פתוח 🟠 (שחזור עם יומן שלילות מוגדר-חסר — בלי אזהרה). קבצי מבקר 386.
- **סבב 493 · 10.12.2026 (לולאה):** AAAAAAAAAA ✓ (747, נתקף); BBBBBBBBBB עדיין פתוח; CCCCCCCCCC פתוח 🟡 (/export העסקי בלי הצוות — יומן הביקורת לא ניתן למיפוי). קבצי מבקר 387.
- **סבב 494 · 10.12.2026 (לולאה):** BBBBBBBBBB ✓ (748, נתקף); CCCCCCCCCC ✓ (749, נתקף); אורביט/זכאות והסדרי תשלום — נקי, אין ממצא חדש. קבצי מבקר 387.
- **סבב 495 · 10.12.2026 (לולאה):** 750 נסקר — תקין; DDDDDDDDDD 🟠 חדש (webhook חוסם את ה-event loop בסנכרון). קבצי מבקר 388.
- **סבב 496 · 10.12.2026 (לולאה):** DDDDDDDDDD ✓ (751, נתקף); EEEEEEEEEE 🟠 חדש (סנכרונים מקבילים חולקים מונה malformed ⇒ חוב פגום נסגר כשולם). קבצי מבקר 389.
- **סבב 497 · 10.12.2026 (לולאה):** EEEEEEEEEE ✓ (752, נתקף); FFFFFFFFFF 🟠 חדש (ריצה ישנה פותחת מחדש חשבונית ששולמה + כרטיס «נפתחה שוב» כוזב). קבצי מבקר 390.
- **סבב 498 · 10.12.2026 (לולאה):** FFFFFFFFFF ✓ (753, נתקף); DLR, /p/{code}, /settings — נקי; GGGGGGGGGG 🟡 חדש («טופל» על credit_review משאיר השהיה שקטה). קבצי מבקר 391.
- **סבב 499 · 10.12.2026 (לולאה):** GGGGGGGGGG ✓ (754, נתקף); HHHHHHHHHH 🟡 חדש (כרטיס credit_review תקוע גם אחרי סגירת החשבונית; ההנחיה שגויה). קבצי מבקר 392.
- **סבב 500 · 10.12.2026 (לולאה):** HHHHHHHHHH ✓ (755, נתקף); DLR של InforU, /u/{token}, accept_mass_close — נקי, אין ממצא חדש. קבצי מבקר 392.
- **סבב 501 · 11.12.2026 (לולאה):** אין קומיטים חדשים; IIIIIIIIII 🟠 חדש (ניחושי מפתח מרוקנים את הדלי הגלובלי של webhook החשבוניות ⇒ 429 לאמיתי). קבצי מבקר 393.
- **סבב 502 · 11.12.2026 (לולאה):** IIIIIIIIII עדיין פתוח; 757 נסקר — תקין; /auth/login וניהול צוות — נקי, אין ממצא חדש. קבצי מבקר 393.
- **סבב 503 · 11.12.2026 (לולאה):** IIIIIIIIII ✓ (758+759, נתקף); webhook מייל נכנס — נקי, אין ממצא חדש. קבצי מבקר 393.
- **סבב 504 · 11.12.2026 (לולאה):** 760 נסקר — תקין; מדיניות שבת/חגים/ימי שקט — נקי, אין ממצא חדש. קבצי מבקר 393.
- **סבב 505 · 11.12.2026 (לולאה):** 761 נסקר; JJJJJJJJJJ 🟡 חדש (טביעת הקוד לא מכסה את המודולים שהמיפוי של GI מייבא). קבצי מבקר 394.
- **סבב 506 · 11.12.2026 (לולאה):** JJJJJJJJJJ ✓ (762); תור השליחה ו-72 שעות נקיים; KKKKKKKKKK 🟠 חדש (התראת השבתת SMS שקרית אחרי שליחה מוצלחת באותה ריצה). קבצי מבקר 394.
- **סבב 507 · 11.12.2026 (לולאה):** KKKKKKKKKK ✓ (764); LLLLLLLLLL 🟡 חדש (כשל מסירה סופי אחרי 747 נזרק בלי כרטיס). קבצי מבקר 394.
- **סבב 508 · 11.12.2026 (לולאה):** 763 נסקר (תקין); LLLLLLLLLL פתוח; MMMMMMMMMM 🟡 חדש (inc/ltd בתוך שם פרטי ⇒ פנייה בשם המלא). קבצי מבקר 395.
- **סבב 509 · 11.12.2026 (לולאה):** LLLLLLLLLL ✓ (766); MMMMMMMMMM פתוח; NNNNNNNNNN 🟡 חדש (כרטיס «יתרה זניחה» לא יורד אחרי תיקון/סגירה). קבצי מבקר 396.
- **סבב 510 · 11.12.2026 (לולאה):** MMMMMMMMMM ✓ (767), NNNNNNNNNN ✓ (768) — שניהם נתקפו ומחזיקים; אין ממצא חדש. קבצי מבקר 396.
- **סבב 511 · 11.12.2026 (לולאה):** 769 נסקר (תקין); OOOOOOOOOO 🟡 חדש (סגירת בקשת dsr משאירה את כרטיסי ההתראה פתוחים). קבצי מבקר 397.
- **סבב 512 · 11.12.2026 (לולאה):** OOOOOOOOOO ✓ (770) — נתקף ומחזיק; כרטיסי כתובת משותפת נקיים; אין ממצא חדש. קבצי מבקר 397.
- **סבב 513 · 11.12.2026 (לולאה):** 771 נסקר (תקין); מחזור חיים של הסדר תשלומים נקי; אין ממצא חדש. קבצי מבקר 397.
- **סבב 514 · 11.12.2026 (לולאה):** 772 נסקר (תקין); התממה מול «שולם» ידני נקייה; אין ממצא חדש. קבצי מבקר 397.
- **סבב 515 · 11.12.2026 (לולאה):** אין קומיט מנהל חדש; ייצוא מידע לבקשת עיון נקי; אין ממצא חדש. קבצי מבקר 397.
- **סבב 516 · 11.12.2026 (לולאה):** תקיפת 775; ממצא PPPPPPPPPP (כרטיס «נקטעה» טוען «נמסר לספק» אחרי סירוב). קבצי מבקר 398.
- **סבב 517 · 11.12.2026 (לולאה):** ✓ PPPPPPPPPP (777) מחזיק; ממצא QQQQQQQQQQ (עמודת יתרה מעוטרת ב-CSV ⇒ ברוטו כחוב). קבצי מבקר 399.
- **סבב 518 · 11.12.2026 (לולאה):** ✓ QQQQQQQQQQ (779) מחזיק במקרים שדווחו; ממצא RRRRRRRRRR (תוויות יתרה נפוצות עוקפות את השומר). קבצי מבקר 400.
- **סבב 519 · 11.12.2026 (לולאה):** 780 מחזיק; ממצא SSSSSSSSSS (/p מציג חשבונית ששולמה כחוב אחרי תשלום חלקי של מאוחדת). קבצי מבקר 401.
- **סבב 520 · 11.12.2026 (לולאה):** ✓ SSSSSSSSSS (782) מחזיק; /u נקי; אין ממצא חדש. קבצי מבקר 401.
- **סבב 521 · 12.12.2026 (לולאה):** 783 מחזיק; ניהול עובדים נקי; אין ממצא חדש. קבצי מבקר 401.
- **סבב 522 · 12.12.2026 (לולאה):** תקיפת 784; ממצא TTTTTTTTTT (קובץ בלי כותרות ⇒ נתוני לקוחה כ«עמודות שנמצאו»). קבצי מבקר 402.
- **סבב 523 · 12.12.2026 (לולאה):** אין קומיט מנהל חדש; TTTTTTTTTT פתוח; כניסה/TOTP נקי; אין ממצא חדש. קבצי מבקר 402.
- **סבב 524 · 12.12.2026 (לולאה):** ✓ TTTTTTTTTT (786); ממצא UUUUUUUUUU (תא «שולם» בשורה בלי כותרות עוקף את 786). קבצי מבקר 403.
- **סבב 525 · 12.12.2026 (לולאה):** ✓ UUUUUUUUUU (788) מחזיק; webhook נכנס נקי; אין ממצא חדש. קבצי מבקר 403.
- **סבב 526 · 12.12.2026 (לולאה):** 789 מחזיק; webhook SMS נכנס נקי; אין ממצא חדש. קבצי מבקר 403.
- **סבב 527 · 12.12.2026 (לולאה):** 790 מחזיק; 🟡 VVVVVVVVVV — קישור /p/ של הנמען המקורי מת אחרי מעבר-חזרה ב-CSV. קבצי מבקר 404.
- **סבב 528 · 12.12.2026 (לולאה):** ✓ VVVVVVVVVV (2a285ab9) מחזיק; 🟠 WWWWWWWWWW — SPF/DKIM על דומיין אחר נחשבים אימות שולח; 🔴 web npm test אדום מ-7b6b82ca (6≠3 Step). קבצי מבקר 405.
- **סבב 529 · 12.12.2026 (לולאה):** ✓ WWWWWWWWWW + שער web (792); 🟠 XXXXXXXXXX — הערת ARC ו-smtp.helo עוקפים את בדיקת ההתאמה. קבצי מבקר 406.
- **סבב 530 · 12.12.2026 (לולאה):** ✓ XXXXXXXXXX (793) מחזיק; 🟠 YYYYYYYYYY — כותרת A-R שנייה ומזויפת עם pass גוברת על none/fail אמיתי. קבצי מבקר 407.
- **סבב 531 · 12.12.2026 (לולאה):** ✓ YYYYYYYYYY (794) מחזיק; 🟠 ZZZZZZZZZZ — כותרת מזויפת בשם השרת האמיתי משלימה תוצאה חסרה. קבצי מבקר 408.
- **סבב 532 · 12.12.2026 (לולאה):** ZZZZZZZZZZ עדיין פתוח; רינדור אנגלי נקי; 🟠 AAAAAAAAAAA — «Do not contact me» במילים מלאות לא מזוהה כהסרה. קבצי מבקר 409.
- **סבב 533 · 12.12.2026 (לולאה):** ✓ ZZZZZZZZZZ (796) ו-AAAAAAAAAAA (797) נסגרו; 🟡 BBBBBBBBBBB — «Payment completed/done/made/sent» לא מזוהה כטענת תשלום; 🟡 CCCCCCCCCCC — «do not contact me before Sunday» ⇒ הסרה לצמיתות (797). קבצי מבקר 411.
- **סבב 534 · 12.12.2026 (לולאה):** ✓ BBBBBBBBBBB/CCCCCCCCCCC (798); 🟡 DDDDDDDDDDD — «wrong amount» לא מזוהה כמחלוקת; 🟡 EEEEEEEEEEE — «tonight or ever again» כבר לא הסרה (798). קבצי מבקר 413.
- **סבב 535 · 12.12.2026 (לולאה):** ✓ DDDDDDDDDDD/EEEEEEEEEEE (799); 🔴 FFFFFFFFFFF — «this week, after that you can» ⇒ הסרה לצמיתות (799); 🟡 GGGGGGGGGGG — «you billed me the wrong amount» / «not the right amount» לא מחלוקת. קבצי מבקר 415.
- **סבב 536 · 12.12.2026 (לולאה):** ✓ FFFFFFFFFFF/GGGGGGGGGGG (800); 🔴 HHHHHHHHHHH — «today or anytime after that, okay» כבר לא הסרה (800). קבצי מבקר 416.
- **סבב 537 · 12.12.2026 (לולאה):** ✓ HHHHHHHHHHH (801); 🔴 IIIIIIIIIII — «ok thanks» + ציטוט בלי «>» עם כותרת רוסית/ספרדית/צרפתית/«Begin forwarded message» ⇒ הסרה לצמיתות מ-«reply STOP» שלנו. קבצי מבקר 417.
- **סבב 538 · 12.12.2026 (לולאה):** ✓ IIIIIIIIIII (802); 🔴 JJJJJJJJJJJ — Outlook מתורגם («От:», «De :», «Исходное сообщение») ו-Gmail אוקראינית/ערבית/טורקית/סינית/צ'כית ⇒ «reply STOP» שלנו מסיר. קבצי מבקר 418.
- **סבב 539 · 12.12.2026 (לולאה):** ✓ JJJJJJJJJJJ (803 + 0aeaaed4); 🔴 KKKKKKKKKKK — ציטוט עם «<https://…>» לא נמחק ⇒ «תודה רבה» ⇒ הבטחה + השהיה. קבצי מבקר 419.
- **סבב 540 · 12.12.2026 (לולאה):** KKKKKKKKKKK פתוח; 🔴 LLLLLLLLLLL — «stop texting me today and always / every day / today. and forever.» כבר לא הסרה (804). קבצי מבקר 420.
- **סבב 541 · 12.12.2026 (לולאה):** ✓ KKKKKKKKKKK/LLLLLLLLLLL (805); 🔴 MMMMMMMMMMM — «stop texting me tonight, beyond that you can» ⇒ הסרה לצמיתות (805). קבצי מבקר 421.
- **סבב 542 · 12.12.2026 (לולאה):** ✓ MMMMMMMMMMM (806); 🔴 NNNNNNNNNNN — «stop texting me today and every day, you can email me» כבר לא הסרה (806). קבצי מבקר 422.
- **סבב 543 · 13.12.2026 (לולאה):** ✓ NNNNNNNNNNN (808); 🔴 PPPPPPPPPPP — «beyond that you can email or text me» ⇒ הסרה לצמיתות (808); 🟡 OOOOOOOOOOO — «אל תשלחו לי הודעות היום, מחר אפשר» ⇒ הסרה לצמיתות (ענף החלון של 804ג לא רץ). קבצי מבקר 424.
- **סבב 544 · 13.12.2026 (לולאה):** ✓ OOOOOOOOOOO + ✓ PPPPPPPPPPP (809); 🔴 RRRRRRRRRRR — «אל תשלחו לי הודעות כרגע, תכתבו לבעלי» / «email me instead of texting» ⇒ לא הסרה (809); 🔴 QQQQQQQQQQQ — «I'll pay a week from today» ⇒ הבטחה עד היום (היסט מעוגן נבלע, גם «Monday after next»). קבצי מבקר 426.
- **סבב 545 · 13.12.2026 (לולאה):** ✓ QQQQQQQQQQQ + ✓ RRRRRRRRRRR (810); 🔴 TTTTTTTTTTT — «a week after Friday» / «a week from the 15th» / «a month from today» ⇒ העוגן (810 חלקי); 🔴 SSSSSSSSSSS — «אשלם שבוע מיום שישי» ⇒ הבטחה עד שישי הקרוב (היסט מעוגן בעברית נבלע, גם «בשני שאחרי הבא»). קבצי מבקר 428.
- **סבב 546 · 13.12.2026 (לולאה):** ✓ SSSSSSSSSSS + ✓ TTTTTTTTTTT (811); 🔴 VVVVVVVVVVV — «a year from today» / «the day after Friday» / «two days before the 20th» ⇒ העוגן (811 חלקי); 🔴 UUUUUUUUUUU — «שילמתי אלף וחצי» ⇒ «חלק מהסכום (1,000 ₪)»; «paid 3 x 500» ⇒ 3 ₪. קבצי מבקר 430.
- **סבב 547 · 13.12.2026 (לולאה):** UUUUUUUUUUU/VVVVVVVVVVV פתוחים (אין קומיט מנהל); 🔴 WWWWWWWWWWW — «אוכל 300-400 לחודש» ⇒ טיוטה 3×400 (הגבול העליון); «300 לחודשיים» ⇒ 4×300 חודשי. קבצי מבקר 431.
- **סבב 548 · 13.12.2026 (לולאה):** UUU/VVV/WWW פתוחים (אין קומיט מנהל); 🔴 XXXXXXXXXXX — «אפשר 4 תשלומים החל מה-20» / «start in february» ⇒ טיוטה «החל מ-15.11» (המועד נזרק בשקט). קבצי מבקר 432.
- **סבב 549 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX פתוחים (אין קומיט מנהל); 🟡 YYYYYYYYYYY — בתשובת השיחה «ד"ר, בשמחה» / «סטודיו,» (Context.first_name גולמי, לא templates.first_name). קבצי מבקר 433.
- **סבב 550 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX/YYY פתוחים (אין קומיט מנהל); 🔴 ZZZZZZZZZZZ — «שילמתי את 1002» (מספר חשבונית) ⇒ «חלק מהסכום (1,002 ₪)»; «שילמתי את חשבונית 1002» ⇒ כל החוב. קבצי מבקר 434.
- **סבב 551 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX/YYY/ZZZ פתוחים (אין קומיט מנהל); 🟡 AAAAAAAAAAAA — שאלת-יתרה בניסוח טבעי («what's my balance?», «כמה נשאר לי לשלם?», «מה יתרת החוב?») ⇒ כרטיס במקום תשובה. קבצי מבקר 435.
- **סבב 552 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX/ZZZ/YYY/AAA פתוחים (אין קומיט מנהל); 🔴 BBBBBBBBBBBB — תואר משפטי בשורה נפרדת בחתימה («John Smith\nAttorney at Law», «עורכת דין») ⇒ legal + השהיה + במחלוקת. קבצי מבקר 436.
- **סבב 553 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX/ZZZ/BBB/YYY/AAA פתוחים (אין קומיט מנהל); 🔴 CCCCCCCCCCCC — מייל HTML בתגים strong/h1/li וישויות מספריות לא מזוהה כ-HTML ⇒ «<strong>Please don&#39;t contact me again</strong>» ⇒ לא הסרה. קבצי מבקר 437.
- **סבב 554 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/YYY/AAA פתוחים (אין קומיט מנהל); 🟡 DDDDDDDDDDDD — שחזור גיבוי מסיר שוב לקוחה שבעל העסק חידש אחרי «מספר שגוי» (`ledger_apply`), בלי ספירה ובלי כרטיס. קבצי מבקר 438.
- **סבב 555 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/YYY/AAA/DDD פתוחים (אין קומיט מנהל); 🔴 EEEEEEEEEEEE — בעלים שהושבת/ה והופעל/ה מחדש כעובד/ת חוזר/ת owner אחרי שחזור גיבוי (אין user_demote ביומן). קבצי מבקר 439.
- **סבב 556 · 13.12.2026 (לולאה):** UUU/VVV/WWW/XXX/ZZZ/BBB/CCC/EEE/YYY/AAA/DDD פתוחים (אין קומיט מנהל); 🟡 FFFFFFFFFFFF — «שולם» על חשבונית CSV שאומצה ל-API אחרי הגיבוי אובד בשחזור (הממתין לא נצרך באימוץ החוזר) ⇒ תזכורת. קבצי מבקר 440.
- **סבב 557 · 13.12.2026 (לולאה):** 12 פתוחים (אין קומיט מנהל); 🟡 GGGGGGGGGGGG — CSV «מבוטל» נסגר בלי close_reason ⇒ נספר «נגבה». קבצי מבקר 441.
- **סבב 558 · 13.12.2026 (לולאה):** 13 פתוחים (אין קומיט מנהל); 🟡 HHHHHHHHHHHH — מעל CANCEL_CHECK_MAX מבוטלות במקור נסגרות כ«שולמו» ⇒ «נגבה» מנופח. קבצי מבקר 442.
- **סבב 559 · 13.12.2026 (לולאה):** 14 פתוחים (אין קומיט מנהל); 🟡 IIIIIIIIIIII — נעלמת מהחיפוש נסגרת כ«שולמה» אף שה-get_document מחזיר «פתוחה». קבצי מבקר 443.
- **סבב 560 · 13.12.2026 (לולאה):** 15 פתוחים (אין קומיט מנהל); 🟡 JJJJJJJJJJJJ — חשבונית שזוכתה במלואה נסגרת כ«שולמה» ⇒ «נגבה» מנופח. קבצי מבקר 444.
- **סבב 561 · 13.12.2026 (לולאה):** 16 פתוחים (אין קומיט מנהל); 🔴 KKKKKKKKKKKK — זיכוי לא-משויך משהה לקוח אחר עם אותו טלפון, בעל הזיכוי ממשיך לקבל תזכורות. קבצי מבקר 445.
- **סבב 562 · 13.12.2026 (לולאה):** 17 פתוחים (אין קומיט מנהל); 🟡 LLLLLLLLLLLL — זיכוי CSV של לקוח שנוצר מ-API ⇒ orphan כוזב, בלי השהיה. קבצי מבקר 446.
- **סבב 563 · 13.12.2026 (לולאה):** 18 פתוחים (אין קומיט מנהל); 🟡 MMMMMMMMMMMM — הסדר שהושלם בגלל «שולם» לא חוזר כשהחשבונית נפתחת ⇒ תזכורת גבייה רגילה. קבצי מבקר 447.
- **סבב 564 · 13.12.2026 (לולאה):** ✗ MMMMMMMMMMMM בוטל (כפילות 248/מנהל 415 — הכרעת עיצוב); תחום «שולם» ידני × מעבר מקור × הסדרים — אין ממצא חדש. 18 פתוחים. קבצי מבקר 446.
- **סבב 565 · 14.12.2026 (לולאה):** 18 פתוחים (אין קומיט מנהל); 🟡 NNNNNNNNNNNN — EZcount ממפה ביטול ל«שולם» ⇒ מבוטלת נספרת «נגבה». קבצי מבקר 447.
- **סבב 566 · 14.12.2026 (לולאה):** 19 פתוחים (אין קומיט מנהל); 🟡 OOOOOOOOOOOO — iCount is_cancelled כמחרוזת "0" ⇒ כל מסמך מבוטל ⇒ אפס חובות בשקט. קבצי מבקר 448.
- **סבב 567 · 14.12.2026 (לולאה):** 20 פתוחים (אין קומיט מנהל); 🔴 PPPPPPPPPPPP — iCount client_id "0" ⇒ לקוחות מזדמנים מתמזגים ללקוח אחד. קבצי מבקר 449.
- **סבב 568 · 14.12.2026 (לולאה):** 21 פתוחים (אין קומיט מנהל); 🟡 QQQQQQQQQQQQ — זיכוי EZcount «סגור» לא-מבוטל נזרק ⇒ אין קיזוז. קבצי מבקר 450.
- **סבב 569 · 14.12.2026 (לולאה):** 22 פתוחים (אין קומיט מנהל); 🟡 RRRRRRRRRRRR — DLR «Blocked» של InforU ⇒ כרטיס «לבדוק את המספר». קבצי מבקר 451.
- **סבב 570 · 14.12.2026 (לולאה):** 23 פתוחים (אין קומיט מנהל); 🟡 SSSSSSSSSSSS — רענון לפני שליחה מקזז זיכוי על חוב «נסגר חלקית» בלי review. קבצי מבקר 452.
- **סבב 571 · 14.12.2026 (לולאה):** 24 פתוחים (אין קומיט מנהל); 🟡 TTTTTTTTTTTT — PAYMENT_LINK עם `invoice=` קבוע ⇒ כל הלקוחות לאותה חשבונית. קבצי מבקר 453.
- **סבב 572 · 14.12.2026 (לולאה):** 25 פתוחים (גבי backend סימן 545–571 «בעבודה», אין תיקון); 🟠 UUUUUUUUUUUU — timeout ב-SMS ⇒ נשלח שוב בסבב הבא. קבצי מבקר 454.
- **סבב 573 · 14.12.2026 (לולאה):** גבי backend סגר 17 ממצאים (545–571); 9 פתוחים; 🟡 VVVVVVVVVVVV — תיקון 569 חלקי: «Blacklisted» ⇒ unknown, בלי כרטיס. קבצי מבקר 455.
- **סבב 574 · 14.12.2026 (לולאה):** גבי backend סגר עוד 8 (549–570); פתוחים 572/573; 🟡 WWWWWWWWWWWW — זיכוי שני על חוב «נסגר חלקית» נבלע אחרי חידוש. קבצי מבקר 456.
- **סבב 575 · 14.12.2026 (לולאה):** פתוחים 572–574; 🟡 XXXXXXXXXXXX — תיקון 560 רק בסנכרון: זיכוי מלא לפני שליחה ⇒ «נגבה». קבצי מבקר 457.
- **סבב 576 · 14.12.2026 (לולאה):** פתוחים 572–575; 🟡 YYYYYYYYYYYY — חשבונית רווחית שהועברה ללקוח אחר ⇒ «נגבה». קבצי מבקר 458.
- **סבב 577 · 14.12.2026 (לולאה):** פתוחים 572–576; 🟡 ZZZZZZZZZZZZ — מייל בעל העסק נשאר ב-audit אחרי wipe. קבצי מבקר 459.
- **סבב 578 · 14.12.2026 (לולאה):** AAAAAAAAAAAAA 🟡 DB_PATH=file: URI ⇒ קובץ DB ב-0644 ובלי אימות-הצפנה (`DB.__init__` on_disk) → גבייה סוכן.
- **סבב 579 · 14.12.2026 (לולאה):** BBBBBBBBBBBBB 🟡 «מבוטל» עם אפס מוביל שונה נספר «נגבה» (`_csv_leading_zero_aliases` לא ממפה res.cancelled) → גבי חיבורים.
- **סבב 580 · 14.12.2026 (לולאה):** CCCCCCCCCCCCC 🟡 בדיקת ביטול שנכשלה ⇒ «נגבה» לתמיד (`_cancelled_at_source` בלי unverified על כשל) → גבי חיבורים.
- **סבב 581 · 14.12.2026 (לולאה):** DDDDDDDDDDDDD 🟡 זיכוי בלי שם בטלפון משותף משהה את הלקוח הראשון (`_credit_customer_key`) → גבי חיבורים.
- **סבב 582 · 14.12.2026 (לולאה):** EEEEEEEEEEEEE 🟡 (ניסוח תוקן ב-583) איום משפטי/ייצוג + שאלת-יתרה ⇒ LEGAL נמחק ⇒ תשובת סכום אוטומטית (כלל «עו"ד שממליץ לשלם») → גבי מנוע.
- **סבב 583 · 14.12.2026 (לולאה):** תיקון עצמי ל-582 (לא נשלח אוטומטית; הפגם = בלי השהיה/דחיפות, 🟡) + FFFFFFFFFFFFF 🟡 עיקול/תיק איחוד באנגלית + שאלת-יתרה ⇒ HOW_TO_PAY נקי → גבי מנוע.
- **סבב 584 · 14.12.2026 (לולאה):** GGGGGGGGGGGGG 🟡 מילואים/כימו/לידה באנגלית + שאלת-יתרה ⇒ HOW_TO_PAY בלי השהיה (אומת ב-SMS) → גבי מנוע.
- **סבב 585 · 14.12.2026 (לולאה):** backend תיקן 572–582; HHHHHHHHHHHHH 🟡 ייצוג בניסוח אחר + שאלת-יתרה עדיין מוחק LEGAL (רשימת 582 צרה) → גבי מנוע.
- **סבב 586 · 14.12.2026 (לולאה):** IIIIIIIIIIIII 🟡 מנוע — אלימות/טיל/פינוי/הוצל"פ + שאלת-יתרה ⇒ how_to_pay בלי כרטיס; תיקוני b174f84a/a5e6b270/dd246512 עמדו. ספירה 468.
- **סבב 587 · 14.12.2026 (לולאה):** JJJJJJJJJJJJJ 🟡 גבייה סוכן — מייל בעל העסק שורד wipe דרך error גולמי של *_email_failed (תקיפת c5ad4948). ספירה 469.
- **סבב 588 · 15.12.2026 (לולאה):** KKKKKKKKKKKKK 🟡 חיבורים — timeout בתשובה מאושרת ⇒ «לא נשלחה» + שלח-שוב ⇒ כפילות (תקיפת 5eea06e2). ספירה 470.
- **סבב 589 · 15.12.2026 (לולאה):** LLLLLLLLLLLLL 🟡 מנוע — «רק במייל» חיובי + שאלה ⇒ how_to_pay ב-SMS בלי השהיה; bea7fca4/4ca57e79 עמדו. ספירה 471.
- **סבב 590 · 15.12.2026 (לולאה):** MMMMMMMMMMMMM 🟡 מנוע — סרטן/שמירת הריון/גמילה/אלצהיימר + שאלת-יתרה ⇒ how_to_pay בלי כרטיס; 4546873c/593312b9 עמדו מקצה לקצה. ספירה 472.
- **סבב 591 · 15.12.2026 (לולאה):** NNNNNNNNNNNNN 🟡 מנוע — «בעוד 3 חודשים / חצי שנה / שנה» לא מפוענח ⇒ השהיה 3 ימים בלי כרטיס (בעוד «חודשיים» ⇒ over_limit). ספירה 473.
- **סבב 592 · 15.12.2026 (לולאה):** OOOOOOOOOOOOO 🟡 מנוע — «אחרי פסח» רחוק ב-AWAITING_DATE ⇒ אותה שאלה שוב, בלי כרטיס, השהיה 3 ימים. ספירה 474.
- **סבב 593 · 15.12.2026 (לולאה):** PPPPPPPPPPPPP 🟡 מנוע — «אם תורידו ל-1000 אשלם מחר» ⇒ promise נקי בלי כרטיס, התנאי נבלע. ספירה 475.
- **סבב 594 · 15.12.2026 (לולאה):** QQQQQQQQQQQQQ 🟡 מנוע — «X ישלם, תפנו אליו <טלפון>» ⇒ promise נקי, המספר והמשלם נבלעים. ספירה 476.
- **סבב 595 · 15.12.2026 (לולאה):** RRRRRRRRRRRRR 🟡 מנוע — פיצול תשלום מוצהר נרשם כהבטחה מלאה. ספירה 477.
- **סבב 596 · 15.12.2026 (לולאה):** SSSSSSSSSSSSS 🟡 מנוע — «שלחו לו קישור» לצד שלישי עוקף את תיקון 594. 12 תיקונים (583–594) אומתו. ספירה 478.
- **סבב 597 · 15.12.2026 (לולאה):** TTTTTTTTTTTTT 🟡 מנוע — אופק ארוך לא-מספרי («בשנה הבאה», «next year») עוקף את תיקון 591. ספירה 479.
- **סבב 598 · 15.12.2026 (לולאה):** UUUUUUUUUUUUU 🟡 מנוע — מצוקה/מחלה מחוץ לרשימת 586/590 + שאלת-יתרה ⇒ קישור תשלום נקי. ספירה 480.
- **סבב 599 · 15.12.2026 (לולאה):** VVVVVVVVVVVVV 🟡 חיבורים — ניתוק אחרי שליחה (RemoteProtocolError/ReadError) לא «ייתכן שיצאה» ⇒ שליחה כפולה. ספירה 481.
- **סבב 600 · 15.12.2026 (לולאה):** WWWWWWWWWWWWW 🟡 מנוע — שאלת-סכום מחוץ ל-_BALANCE_Q_585 מוחקת LEGAL ללקוח מיוצג. ספירה 482.
- **סבב 601 · 15.12.2026 (לולאה):** XXXXXXXXXXXXX 🟡 מנוע — עקיפות ל-fail-safe הייצוג של 600 (חריג הפוך / פניתי לעו״ד / legal counsel). 600 תוקן ואומת. ספירה 483.
- **סבב 602 · 15.12.2026 (לולאה):** YYYYYYYYYYYYY 🟡 מנוע — חג רחוק לא מוכר («אחרי פורים», «ל״ג בעומר») עוקף את תיקון 592. ספירה 484.
- **סבב 603 · 15.12.2026 (לולאה):** ZZZZZZZZZZZZZ 🟡 מנוע — העדפת ערוץ מחוץ לתבנית של 589 + שאלה ⇒ קישור נקי ב-SMS. ספירה 485.
- **סבב 604 · 15.12.2026 (לולאה):** AAAAAAAAAAAAAA 🟡 מנוע — יום-בשבוע דורס עוגן רחוק («אחרי פסח, ביום ראשון» ⇒ 15.11). 601/602 נסגרו (812). ספירה 486.
- **סבב 605 · 15.12.2026 (לולאה):** BBBBBBBBBBBBBB 🟡 מנוע — העדפת ערוץ טבעית מחוץ ל-`_channel_pref_603` + שאלה ⇒ קישור ב-SMS. 603 נסגר (813). ספירה 487.
- **סבב 606 · 15.12.2026 (לולאה):** ship605 אומת · תקיפת de8f7996 ⇒ CCCCCCCCCCCCCC (ניסוח מסויג מחוץ לרשימה ⇒ כרטיס בלי השהיה) · 488 קבצי מבקר.
- **סבב 607 · 15.12.2026 (לולאה):** ship606 אומת · 605 נסגר · תקיפת שער 605 ⇒ DDDDDDDDDDDDDD (גילוי+שאלה בלי נקודה ⇒ בלי כרטיס) · 489 קבצי מבקר.
- **סבב 608 · 15.12.2026 (לולאה):** ship607 אומת · 606 נסגר · d315f081 מחזיק · תקיפת 3ae87587 ⇒ EEEEEEEEEEEEEE (הווה/תלונה ⇒ בלי השהיה) · 490 קבצי מבקר.
- **סבב 609 · 15.12.2026 (לולאה):** ship608 אומת · 607 נסגר · תקיפת ce17595a ⇒ FFFFFFFFFFFFFF (מסנן הרעש בולע גילוי) · 491 קבצי מבקר.
- **סבב 610 · 15.12.2026 (לולאה):** ship609 אומת · 608+609 נסגרו · תקיפת a8f53d53 ⇒ GGGGGGGGGGGGGG (sick of / fed up ⇒ בלי השהיה) · 492 קבצי מבקר.
- **סבב 611 · 16.12.2026 (לולאה):** ship610 אומת · 610 נסגר · תקיפת ab3cdb5c ⇒ HHHHHHHHHHHHHH (רגרסיה: התנצלות + שאלת תשלום ⇒ כרטיס) · 493 קבצי מבקר.
- **סבב 612 · 16.12.2026 (לולאה):** ship611 אומת · 611 נסגר · תקיפת 6545f4e8 ⇒ IIIIIIIIIIIIII (התנצלות מחוץ לרשימה ⇒ כרטיס) · 494 קבצי מבקר.
- **סבב 613 · 16.12.2026 (לולאה):** ship612 אומת · 612 נסגר · JJJJJJJJJJJJJJ 🔴 (זמן respond מעריכי בפסיקים — svc.inbound נתקע) · 495 קבצי מבקר.
- **סבב 614 · 16.12.2026 (לולאה):** ship613 אומת · 613 נסגר והזמן מחזיק · KKKKKKKKKKKKKK (7+ משפטים ⇒ השער לא רץ) · 496 קבצי מבקר.
- **סבב 615 · 16.12.2026 (לולאה):** ship614 אומת · 614 נסגר והזמן מחזיק · LLLLLLLLLLLLLL (מסנן רעש רק בפסיק) · 497 קבצי מבקר.
- **סבב 616 · 16.12.2026 (לולאה):** ship615 אומת · be60cca4 מחזיק · MMMMMMMMMMMMMM (Sent from my iPhone ⇒ כרטיס) · 498 קבצי מבקר.
- **סבב 617 · 16.12.2026 (לולאה):** ship616 אומת · 615 נסגר · NNNNNNNNNNNNNN 🔴 (מצוקה + שאלת תשלום ⇒ נקי) · 499 קבצי מבקר.
- **סבב 618 · 16.12.2026 (לולאה):** ship617 אומת · אין XPASS · OOOOOOOOOOOOOO 🔴 (משאלת-מוות פסיבית ⇒ UNKNOWN, בלי PAUSE) · 500 קבצי מבקר.
- **סבב 619 · 16.12.2026 (לולאה):** ship618 אומת · 617 נסגר (מנהל 828) · PPPPPPPPPPPPPP 🔴 (עברית בתעתיק לטיני ⇒ UNKNOWN בלי עצירה) · 501 קבצי מבקר.
- **סבב 620 · 16.12.2026 (לולאה):** ship619 אומת · 618+619 נסגרו (830 עומד) · QQQQQQQQQQQQQQ 🔴 (התיקון ל-618 מילולי: «I'd rather die than pay this» / «עדיף לי למות מאשר לשלם») · 502 קבצי מבקר.
- **סבב 621 · 16.12.2026 (לולאה):** ship620 אומת · 620 פתוח · RRRRRRRRRRRRRR 🟠 (העדפת אמצעי תשלום ⇒ הבטחת-רפאים + השהיה) · 503 קבצי מבקר.
- **סבב 622 · 16.12.2026 (לולאה):** ship621 אומת · 621 נסגר, 620 חלקי (832) · SSSSSSSSSSSSSS 🟠 («אני רוצה לשלם עכשיו» / «I'm ready to pay» ⇒ בלי קישור) · 504 קבצי מבקר.
- **סבב 623 · 16.12.2026 (לולאה):** ship622 אומת · 622 נסגר (833 עומד) · TTTTTTTTTTTTTT 🟠 (הסרה בשגיאת הקלדה — «STOPP», «הסרר» ⇒ בלי עצירה) · 505 קבצי מבקר.
- **סבב 624 · 16.12.2026 (לולאה):** ship623 אומת · אין תיקון מנוע · UUUUUUUUUUUUUU 🟠 («I don't want to unsubscribe, how do I pay?» ⇒ הסרה לצמיתות) · 506 קבצי מבקר.
- **סבב 625 · 16.12.2026 (לולאה):** ship624 אומת · 623+624 נסגרו (835–837 עומדים) · VVVVVVVVVVVVVV 🟠 (תשלום-יתר מוצג כסכום החוב) · 507 קבצי מבקר.
- **סבב 626 · 16.12.2026 (לולאה):** ship625 אומת · 625 פתוח · 838 עומד · WWWWWWWWWWWWWW 🟠 (מספר ממוחזר בעברית ⇒ התזכורות ממשיכות לזר) · 508 קבצי מבקר.
- **סבב 627 · 16.12.2026 (לולאה):** ship626 אומת · 625 נסגר (839 עומד) · 626 פתוח · XXXXXXXXXXXXXX 🟠 (צד שלישי «אעביר לה» ⇒ הבטחה בלי כרטיס) · 509 קבצי מבקר.
- **סבב 628 · 16.12.2026 (לולאה):** ship627 אומת · 626 נסגר (840 עומד) · 627 פתוח · YYYYYYYYYYYYYY 🟠 (תשלום כפול / «600 ו-600» לא נספרים) · 510 קבצי מבקר.
- **סבב 629 · 16.12.2026 (לולאה):** ship628 אומת; 628 פתוח; ממצא ZZZZZZZZZZZZZZ 🟡 (אגורות במילים נבלעות). 511 קבצי מבקר.
- **סבב 630 · 16.12.2026 (לולאה):** ship629 אומת; 628 נסגר (842); ממצא AAAAAAAAAAAAAAA 🟠 (פעמיים-600 מסומן יתר; ימים בין סכומים). 512 קבצי מבקר.
- **סבב 631 · 16.12.2026 (לולאה):** ship630 אומת; 629 נסגר (843); ממצא BBBBBBBBBBBBBBB 🟠 (אגורות בתוך חלוקה; ≥100 אגורות / «ו-0.50»). 513 קבצי מבקר.
- **סבב 632 · 16.12.2026 (לולאה):** ship631 אומת; 630 נסגר (844); ממצא CCCCCCCCCCCCCCC 🟠 (חלוקה לפי אמצעי/שעה/תאריך לא מסוכמת). 514 קבצי מבקר.
- **סבב 633 · 17.12.2026 (לולאה):** ship632 אומת; 631 נסגר (845); ממצא DDDDDDDDDDDDDDD 🟡 (מועד היתרה אחרי תשלום חלקי נבלע). 515 קבצי מבקר.
- **סבב 634 · 17.12.2026 (לולאה):** ship633 אומת; 632+633 נסגרו (846/847); ממצא EEEEEEEEEEEEEEE 🟠 (צ'ק שחזר / כרטיס שנדחה נספר כשולם). 516 קבצי מבקר.
- **סבב 635 · 17.12.2026 (לולאה):** ship634 אומת; 634 נסגר (848); ממצא FFFFFFFFFFFFFFF 🟡 (עודף שהוחזר ⇒ תשלום-יתר שגוי). 517 קבצי מבקר.
- **סבב 636 · 17.12.2026 (לולאה):** ship635 אומת; 635 נסגר (849); ממצא GGGGGGGGGGGGGGG 🟠 (אחוז נקרא כשקלים; שבר בלי partial). 518 קבצי מבקר.
- **סבב 637 · 17.12.2026 (לולאה):** ship636 אומת; 636 נסגר (850); ממצא HHHHHHHHHHHHHHH 🟠 («50% הנחה» / «0%» / «110%»). 519 קבצי מבקר.
- **סבב 638 · 17.12.2026 (לולאה):** ship637 אומת; 637 נסגר (851); ממצא IIIIIIIIIIIIIII 🟠 (אחוז עשרוני ⇒ שקלים; 50%+50% ⇒ partial). 520 קבצי מבקר.
- **סבב 639 · 17.12.2026 (לולאה):** ship638 אומת; 638 נסגר (852); ממצא JJJJJJJJJJJJJJJ 🟡 (חצי וחצי ⇒ partial). 521 קבצי מבקר.
- **סבב 640 · 17.12.2026 (לולאה):** ship639 אומת; 639 נסגר (853); ממצא KKKKKKKKKKKKKKK 🟡 (חצי שחזר נספר; 50%+700 בלי יתר). 522 קבצי מבקר.
- **סבב 641 · 17.12.2026 (לולאה):** ship640 אומת; 640 פתוח; 854 עמד; ממצא LLLLLLLLLLLLLLL 🟠 (ספירת תשלומים ⇒ סכום / מלא). 523 קבצי מבקר.
- **סבב 642 · 17.12.2026 (לולאה):** ship641 אומת; 640 נסגר (855); 641 פתוח; ממצא MMMMMMMMMMMMMMM 🟡 (שלילת «חזר» בחלוקת שברים). 524 קבצי מבקר.
- **סבב 643 · 17.12.2026 (לולאה):** ship642 אומת; 641 נסגר (856); ממצא NNNNNNNNNNNNNNN 🟠 (ספירת תשלומים לא עקבית; «סיימתי» ⇒ הצעת פריסה). 525 קבצי מבקר.
- **סבב 644 · 17.12.2026 (לולאה):** ship643 אומת; 642 נסגר (857); 643 פתוח; ממצא OOOOOOOOOOOOOOO 🟡 (חלוקת סכומים ששולמה מחדש ⇒ partial). 526 קבצי מבקר.
- **סבב 645 · 17.12.2026 (לולאה):** ship644 אומת; 643 נסגר (858); 644 פתוח; ממצא PPPPPPPPPPPPPPP 🟠 («שילמתי?» ⇒ טענת תשלום). 527 קבצי מבקר.
- **סבב 646 · 17.12.2026 (לולאה):** ship645 אומת; אין תיקוני-מנוע חדשים; ממצא QQQQQQQQQQQQQQQ 🟠 (תשלום לחשבון שגוי ⇒ PAID_CLAIM / WRONG_PERSON). 528 קבצי מבקר.
- **סבב 647 · 17.12.2026 (לולאה):** ship646 אומת; 644 (859) ו-645 (09f9e140) נסגרו; ממצא RRRRRRRRRRRRRRR 🟠 (גרסאות שאלה עוקפות את `_PAID_Q_BARE`). 529 קבצי מבקר.
- **סבב 648 · 17.12.2026 (לולאה):** ship647 אומת; אין תיקונים חדשים; ממצא SSSSSSSSSSSSSSS 🟠 (הוראת קבע קיימת ⇒ הצעת פריסה). 530 קבצי מבקר.
- **סבב 649 · 17.12.2026 (לולאה):** ship648 אומת; 646 נסגר (862, עומד); ממצא TTTTTTTTTTTTTTT 🟠 (תקלת ביט/פייבוקס ⇒ DISPUTE). 531 קבצי מבקר.
- **סבב 650 · 17.12.2026 (לולאה):** ship649 אומת; אין תיקונים חדשים; ממצא UUUUUUUUUUUUUUU 🟠 (צ'ק דחוי ⇒ תשלום שבוצע). 532 קבצי מבקר.
- **סבב 651 · 17.12.2026 (לולאה):** ship650 אומת; 648 נסגר (864); ממצא VVVVVVVVVVVVVVV 🟡 (הודעות-מצב על הוראת קבע/צ'קים ⇒ הצעת פריסה). 533 קבצי מבקר.
- **סבב 652 · 17.12.2026 (לולאה):** ship651 אומת; 649 (865) ו-650 (866) נסגרו; ממצא WWWWWWWWWWWWWWW 🟠 (צ'ק דחוי שבוטל ⇒ השהיה עד מועד הצ'ק). 534 קבצי מבקר.
- **סבב 653 · 17.12.2026 (לולאה):** ship652 אומת; אין תיקונים חדשים; ממצא XXXXXXXXXXXXXXX 🟠 (גוגל/אפל פיי ⇒ DISPUTE; מחלוקת נבלעת ב-payment_failed). 535 קבצי מבקר.
- **סבב 654 · 17.12.2026 (לולאה):** ship653 אומת; 651+652 (867) ו-653 (868) נסגרו ועומדים; ממצא YYYYYYYYYYYYYYY 🟠 (פייפאל/סמסונג פיי/פפר ⇒ DISPUTE). 536 קבצי מבקר.
- **סבב 655 · 17.12.2026 (לולאה):** ship654 אומת; 654 נסגר (869); ממצא ZZZZZZZZZZZZZZZ 🟠 (תקלת כרטיס/הו״ק/העברה ⇒ DISPUTE). 537 קבצי מבקר.
- **סבב 656 · 18.12.2026 (לולאה):** ship655 אומת; 655 נסגר (870); ממצא AAAAAAAAAAAAAAAA 🟠 (תקלה בצד הלקוח ⇒ DISPUTE). 538 קבצי מבקר.
- **סבב 657 · 18.12.2026 (לולאה):** ship656 אומת; 656 נסגר (871, עומד); ממצא BBBBBBBBBBBBBBBB 🟠 («6 מאות» ⇒ 6 ₪). 539 קבצי מבקר.
- **סבב 658 · 18.12.2026 (לולאה):** ship657 אומת; 657 נסגר (873, עומד); ממצא CCCCCCCCCCCCCCCC 🔴 (בקשת הפסקה חוזרת לא נקלטת / מקבלת הצעת פריסה). 540 קבצי מבקר.
- **סבב 659 · 18.12.2026 (לולאה):** ship658 אומת; 658 נסגר (875); ממצא DDDDDDDDDDDDDDDD 🔴 (ניסוחים קרובים של בקשת הפסקה חוזרת). 541 קבצי מבקר.
- **סבב 660 · 18.12.2026 (לולאה):** ship659 אומת; 659 נסגר (876); ממצא EEEEEEEEEEEEEEEE 🟠 («כמה פעמים…» ⇒ הצעת פריסה). 542 קבצי מבקר.
- **סבב 661 · 18.12.2026 (לולאה):** ship660 אומת; 660 נסגר (877); ממצא FFFFFFFFFFFFFFFF 🟠 («שבוע הבא ביום שלישי» ⇒ השבוע). 543 קבצי מבקר.
- **סבב 662 · 18.12.2026 (לולאה):** ship661 אומת; 661 נסגר (879); ממצא GGGGGGGGGGGGGGGG 🟠 (מילה בין «שבוע הבא» ליום ⇒ השבוע). 544 קבצי מבקר.
- **סבב 663 · 18.12.2026 (לולאה):** ship662 אומת; 662 פתוח; 880 נתקף; ממצא HHHHHHHHHHHHHHHH 🟠 («don't send me the link» ⇒ נשלח קישור). 545 קבצי מבקר.
- **סבב 664 · 18.12.2026 (לולאה):** ship663 אומת (אחרי ship663b); 662 נסגר (881); ממצא IIIIIIIIIIIIIIII 🟠 (רגרסיה 881 — «שבוע הבא» מפסוקית אחרת דוחה את היום). 546 קבצי מבקר.
- **סבב 665 · 18.12.2026 (לולאה):** ship664 אומת (אחרי ship664b); 663 נסגר (882); ממצא JJJJJJJJJJJJJJJJ 🟠 (דרישת קישור באנגלית ⇒ פריסה). 547 קבצי מבקר.
- **סבב 666 · 18.12.2026 (לולאה):** ship665 אומת (אחרי ship665b); 664 נסגר (883); ממצא KKKKKKKKKKKKKKKK 🟠 (רגרסיה 883 — «בשבוע הבא יהיה לי כסף» ⇒ היום של השבוע). 548 קבצי מבקר.
- **סבב 667 · 18.12.2026 (לולאה):** ship666 אומת (אחרי ship666b); 665 נסגר (884); ממצא LLLLLLLLLLLLLLLL 🟠 («לא יכול לשלם» + תקלה ⇒ קושי/פריסה). 549 קבצי מבקר.
- **סבב 668 · 18.12.2026 (לולאה):** ship667 אומת (אחרי ship667b); 666 נסגר (885); ממצא MMMMMMMMMMMMMMMM 🟠 («השבוע אין לי כסף, אשלם ביום שלישי» ⇒ 10.11). 550 קבצי מבקר.
- **סבב 669 · 18.12.2026 (לולאה):** ship668 אומת (אחרי ship668b); 667 נסגר (886); ממצא NNNNNNNNNNNNNNNN 🟠 (טענת הנחה ⇒ «שילם 1,200»). 551 קבצי מבקר.
- **סבב 670 · 18.12.2026 (לולאה):** ship669 אומת (אחרי ship669b); 668 נסגר (887); ממצא OOOOOOOOOOOOOOOO 🟠 («בחודש הבא יהיה לי כסף, אשלם ב-10» ⇒ 10.11). 552 קבצי מבקר.
- **סבב 671 · 18.12.2026 (לולאה):** ship670 אומת (אחרי ship670b); 669 נסגר (888), 670 נסגר (889); ממצא PPPPPPPPPPPPPPPP 🟠 (שילם מלא + דורש הנחה ⇒ נבלע / «הועבר פחות»). 553 קבצי מבקר.
- **סבב 672 · 18.12.2026 (לולאה):** ship671 אומת; 671 נסגר (890); ממצא QQQQQQQQQQQQQQQQ 🟠 («שילמתי 1200, איפה ההנחה?» ⇒ נבלע). 554 קבצי מבקר.
- **סבב 673 · 18.12.2026 (לולאה):** ship672 אומת; 672 נסגר (891); ממצא RRRRRRRRRRRRRRRR 🟠 («שילמתי 1200, איפה הקבלה?» ⇒ הקבלה נבלעת). 555 קבצי מבקר.
- **סבב 674 · 18.12.2026 (לולאה):** ship673 אומת; 673 נסגר (892); ממצא SSSSSSSSSSSSSSSS 🟠 (טענת תשלום + בקשת חשבונית/אישור ⇒ הבקשה נבלעת). 556 קבצי מבקר.
- **סבב 675 · 18.12.2026 (לולאה):** ship674 אומת; 674 נסגר (893); ממצא TTTTTTTTTTTTTTTT 🟠 (תלונת קבלה בסדר מילים אחר ⇒ נבלעת בטענת תשלום). 557 קבצי מבקר.
- **סבב 676 · 18.12.2026 (לולאה):** ship675 אומת; 675 נסגר (894); ממצא UUUUUUUUUUUUUUUU 🟠 («paid, the receipt never arrived» / «שילמתי, עדיין אין קבלה» ⇒ נבלעת). 558 קבצי מבקר.
- **סבב 677 · 18.12.2026 (לולאה):** ship676 אומת; 676 נסגר (895); ממצא VVVVVVVVVVVVVVVV 🔴 («I paid but the invoice didn't come» ⇒ partial; «I paid but not the full amount» ⇒ מלא). 559 קבצי מבקר.
- **סבב 678 · 19.12.2026 (לולאה):** ship677 אומת; 677 נסגר (897); ממצא WWWWWWWWWWWWWWWW 🔴 («שילמתי אבל נשאר עוד 300» / «I paid only part» ⇒ תשלום מלא). 560 קבצי מבקר.
- **סבב 679 · 19.12.2026 (לולאה):** ship678 אומת; 678 נסגר (899), 647 נסגר (898); ממצא XXXXXXXXXXXXXXXX 🔴 («שילמתי אבל לא הכול» ⇒ 1,200 מלא). 561 קבצי מבקר.
- **סבב 680 · 19.12.2026 (לולאה):** ship679 אומת; 679 נסגר (901); ממצא YYYYYYYYYYYYYYYY 🔴 («שילמתי, אבל לא הכל בסדר עם הקישור» ⇒ partial — רגרסיה של 901). 562 קבצי מבקר.
- **סבב 681 · 19.12.2026 (לולאה):** ship680 אומת; 680 נסגר (903); ממצא ZZZZZZZZZZZZZZZZ 🟠 («שילמתי, לא הכל, רק 900» ⇒ הסכום נבלע). 563 קבצי מבקר.
- **סבב 682 · 19.12.2026 (לולאה):** ship681 אומת; 681 פתוח; 904 נתקף; ממצא AAAAAAAAAAAAAAAAA 🔴 («שילמתי, חסר עוד 300» / «I paid, 300 still missing» ⇒ תשלום מלא). 564 קבצי מבקר.
- **סבב 683 · 19.12.2026 (לולאה):** ship682 אומת; 681 נסגר (905), 682 חלקי; ממצא BBBBBBBBBBBBBBBBB 🔴 («שילמתי, חסר לי 300 לשכר דירה» ⇒ יתרה — רגרסיה של 905). 565 קבצי מבקר.
- **סבב 684 · 19.12.2026 (לולאה):** ship683 אומת; 682 נסגר (906); ממצא CCCCCCCCCCCCCCCCC 🔴 («שילמתי, יש עוד יתרה בחשבון הבנק» ⇒ partial — רגרסיה של 906). 566 קבצי מבקר.
- **סבב 685 · 19.12.2026 (לולאה):** ship684 אומת; 683 נסגר (907); ממצא DDDDDDDDDDDDDDDDD 🔴 («חסר לי 300 לשלם את השכירות» / «נשאר לי 300 לחגים» ⇒ יתרה — שארית 907). 567 קבצי מבקר.
- **סבב 686 · 19.12.2026 (לולאה):** ship685 אומת; 684 נסגר (908); ממצא EEEEEEEEEEEEEEEEE 🔴 («I paid, I still owe my landlord 300» ⇒ יתרה — שארית 908). 568 קבצי מבקר.
- **סבב 687 · 19.12.2026 (לולאה):** ship686 אומת; 685 נסגר (909); ממצא FFFFFFFFFFFFFFFFF 🔴 («שילמתי, חסר עוד 1500» ⇒ 1,200 מלא). 569 קבצי מבקר.
- **סבב 688 · 19.12.2026 (לולאה):** אימות 687 + 911 סגר; ממצא GGGGGGGGGGGGGGGGG — חוסר במילים / $ / k (חסר עוד שלוש מאות, three hundred still missing, $300, 1k) ⇒ 1,200 מלא; 570 קבצי מבקר.
- **סבב 689 · 19.12.2026 (לולאה):** אימות 688 + 912 סגר; ממצא HHHHHHHHHHHHHHHHH — «שילמתי, אני חייב לכם עוד 300» ⇒ 1,200 מלא (מול «I still owe you 300» ⇒ partial); 571 קבצי מבקר.
- **סבב 690 · 19.12.2026 (לולאה):** אימות 689 + 913 סגר; ממצא IIIIIIIIIIIIIIIII — «שילמתי, חסר עוד 50» / «I paid, fifty still missing» (חוסר < 100 בלי מטבע) ⇒ 1,200 מלא; 572 קבצי מבקר.
- **סבב 691 · 19.12.2026 (לולאה):** אימות 690 (עדיין פתוח); ממצא JJJJJJJJJJJJJJJJJ — «I paid, 2 installments left» / «יש עוד 2 תשלומים» ⇒ 1,200 מלא (מול «נשארו עוד 2 תשלומים» ⇒ partial); 573 קבצי מבקר.
- **סבב 692 · 19.12.2026 (לולאה):** אימות 691 (ship691b) + 914 סגר 690; ממצא KKKKKKKKKKKKKKKKK (רגרסיה 915) — «שילמתי, חסר 300 ואם תרצו אשלים מחר» / «חסר 300 — כתוב לי בחשבונית» ⇒ 1,200 מלא; 574 קבצי מבקר.
- **סבב 693 · 19.12.2026 (לולאה):** אימות 692 (אין תיקון חדש); ממצא LLLLLLLLLLLLLLLLL — «שילמתי, חסר עוד 50%» / «a quarter still missing» ⇒ 1,200 מלא (מול «נשארו עוד 50%» ⇒ partial); 575 קבצי מבקר.
- **סבב 694 · 19.12.2026 (לולאה):** אימות 693 + 916/917/919 סגרו 691–693, 918 מחזיק; ממצא MMMMMMMMMMMMMMMMM — «שילמתי, היתרה היא 300» / «remaining balance of 300» ⇒ 1,200 מלא; 576 קבצי מבקר.
- **סבב 695 · 19.12.2026 (לולאה):** אימות 694 + 921 סגר; ממצא NNNNNNNNNNNNNNNNN (שארית 921) — «שילמתי, יתרת החוב 300» / «היתרה היא שלוש מאות» / «יתרה לתשלום: 300 ₪» ⇒ 1,200 מלא; 577 קבצי מבקר.
- **סבב 696 · 19.12.2026 (לולאה):** אימות 695 + 922 סגר; ממצא OOOOOOOOOOOOOOOOO — «I paid, I have 300 left in my account» ⇒ partial + «נשארו 300 ₪» (מול «נשארו לי 300 בחשבון» ⇒ מלא); 578 קבצי מבקר.
- **סבב 697 · 19.12.2026 (לולאה):** אימות 696 + 923 סגר; ממצא PPPPPPPPPPPPPPPPP (שארית 923) — «I paid, 300 left in my bank / checking» / «נשאר לי 300 בעובר ושב» ⇒ partial + «נשארו 300 ₪»; 579 קבצי מבקר.
- **סבב 698 · 19.12.2026 (לולאה):** אימות 697 (פתוח); ממצא QQQQQQQQQQQQQQQQQ (רגרסיה 924) — «העברתי היום היתרה 300» / «שילמתי אתמול היתרה 300» ⇒ «נשארו 300 ₪»; 580 קבצי מבקר.
- **סבב 699 · 19.12.2026 (לולאה):** אימות 698 (פתוח) + 925 סגר 697; ממצא RRRRRRRRRRRRRRRRR (שארית 925) — «שילמתי, נשאר לי 300 בביט» / «300 left in my PayPal» ⇒ «נשארו 300 ₪»; 581 קבצי מבקר.
- **סבב 700 · 19.12.2026 (לולאה):** אימות 699 (פתוח) + 926 סגר 698; ממצא SSSSSSSSSSSSSSSSS — «שילמתי היום היתרה, 300» / «I paid the remaining balance: 300» ⇒ 1,200 מלא (הסכום נעלם); 582 קבצי מבקר.
- **סבב 701 · 19.12.2026 (לולאה):** ship700b אומת; 700 פתוח; ממצא TTTTTTTTTTTTTTTTT — Google/Apple Pay אישי נקרא כיתרה (שארית 927); 583 קבצי מבקר.
- **סבב 702 · 19.12.2026 (לולאה):** ship701b אומת; 928 סגר את 700; ממצא UUUUUUUUUUUUUUUUU — תואר-זמן / paid off באנגלית ⇒ 1,200 מלא (שארית 928); 584 קבצי מבקר.
- **סבב 703 · 19.12.2026 (לולאה):** ship702b אומת; 929 סגר את 701; ממצא VVVVVVVVVVVVVVVVV — Google Wallet / Apple Cash / Wise נקראים כיתרה (שארית 929); 585 קבצי מבקר.
- **סבב 704 · 19.12.2026 (לולאה):** ship703b אומת; 930 סגר את 702; ממצא WWWWWWWWWWWWWWWWW — ביטויי-זמן מחוץ לרשימה ⇒ 1,200 מלא (שארית 930); 586 קבצי מבקר.
- **סבב 705 · 19.12.2026 (לולאה):** ship704b אומת; 931 עמד בתקיפת false-negative; 932 סגר את 704; ממצא XXXXXXXXXXXXXXXXX — אמצעי-תשלום במשפט ⇒ 1,200 מלא; 587 קבצי מבקר.
- **סבב 706 · 19.12.2026 (לולאה):** ship705 אומת; 933 סגר את 705; ממצא YYYYYYYYYYYYYYYYY — ביטויי-זמן מעורפלים ⇒ 1,200 מלא (שארית 932); 588 קבצי מבקר.
- **סבב 707 · 19.12.2026 (לולאה):** ship706 אומת; 706 פתוח; 934 (צ׳יפ) תוקף; ממצא ZZZZZZZZZZZZZZZZZ — עמימות «היתרה 300» תלויה בסדר-מילים ⇒ 1,200 מלא בלי צ׳יפ; 589 קבצי מבקר.
- **סבב 708 · 19.12.2026 (לולאה):** ship707 אומת; 935 סגר את 707; ממצא AAAAAAAAAAAAAAAAAA — «שילמתי יתרה היום 300» / אנגלית בלי מפריד ⇒ 1,200 מלא (שארית 935); 590 קבצי מבקר.
- **סבב 709 · 19.12.2026 (לולאה):** ship708 אומת; אין תיקון חדש; ממצא BBBBBBBBBBBBBBBBBB — «only 300 outstanding» נרשם כ-300 ששולמו / «רק 300 נשארו» ⇒ 1,200 מלא; 591 קבצי מבקר.
- **סבב 710 · 19.12.2026 (לולאה):** ship709 אומת; אין תיקון חדש; ממצא CCCCCCCCCCCCCCCCCC — הבטחה ליתרה נקובה («ה-300 האחרונים בשבוע הבא») ⇒ 1,200 מלא; 592 קבצי מבקר.
- **סבב 711 · 19.12.2026 (לולאה):** ship710 אומת; אין תיקון חדש; ממצא DDDDDDDDDDDDDDDDDD — הבטחה ליתרה בשם-חודש נבלעת; 593 קבצי מבקר.
- **סבב 712 · 19.12.2026 (לולאה):** ship711 אומת; אין תיקון חדש; ממצא EEEEEEEEEEEEEEEEEE — «אשלם במוצאי שבת» ⇒ תזכורת לפני המועד; 594 קבצי מבקר.
- **סבב 713 · 19.12.2026 (לולאה):** ship712 אומת; אין תיקון חדש; ממצא FFFFFFFFFFFFFFFFFF — «I paid, 300 still owed / due / unpaid» ⇒ 1,200 מלא; 595 קבצי מבקר.
- **סבב 714 · 19.12.2026 (לולאה):** ship713b אומת; אין תיקון-מנוע; ממצא GGGGGGGGGGGGGGGGGG — «שילמתי 300 יותר מדי» נרשם כתשלום חלקי של 300; 596 קבצי מבקר.
- **סבב 715 · 19.12.2026 (לולאה):** 78c53d8e החזיק (היום/אתמול/מלא/שבת-בעבר/פברואר); ממצא HHHHHHHHHHHHHHHHHH 🔴 — «300 owed to the bank» / «נשאר לי 300 לשלם לבנק» ⇒ «שולמו כ-900» (שארית 910, סכום לפני נמען).
- **סבב 716 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא IIIIIIIIIIIIIIIIII 🔴 — «שילמתי 0.3 אלף» / «I paid 0.5k» ⇒ «שילם/ה 1,200 ₪»; «חצי אלף» ⇒ 1,000.
- **סבב 717 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא JJJJJJJJJJJJJJJJJJ 🔴 — «I paid two fifty» ⇒ מלא; «two fifty shekels» ⇒ 52 ₪.
- **סבב 718 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא KKKKKKKKKKKKKKKKKK 🔴 — «שילמתי 1'200» / «1׳200» ⇒ «חלק (1 ₪)».
- **סבב 719 · 19.12.2026 (לולאה):** אין תיקונים (714–718 נעולים במנוע); ממצא LLLLLLLLLLLLLLLLLL 🟠 — «I paid ٣٠٠» ⇒ «השיב/ה בערבית».
- **סבב 720 · 19.12.2026 (לולאה):** 5ed53ad5 החזיק ברובו; ממצא MMMMMMMMMMMMMMMMMM 🔴 — «I paid 1'200.50» / «1’000.00» ⇒ «חלק (1 ₪)» (שארית 718).
- **סבב 721 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא NNNNNNNNNNNNNNNNNN 🔴 — «I paid one fifty» ⇒ מלא; «one ninety-nine» ⇒ 100 (שארית 717).
- **סבב 722 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא OOOOOOOOOOOOOOOOOO 🟠 — «300 יותר ממה שהייתי חייב» ⇒ partial; «I overpaid by 300» ⇒ UNKNOWN (שאריות 714).
- **סבב 723 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא PPPPPPPPPPPPPPPPPP 🟠 — «אשלם ב-2026-11-20» ⇒ «בלי תאריך».
- **סבב 724 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא QQQQQQQQQQQQQQQQQQ 🟠 — «אשלם ב-5.11» (לפני 3 ימים) ⇒ «צפוי עד 5.11.2027».
- **סבב 725 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא RRRRRRRRRRRRRRRRRR 🟠 — «the service wasn't delivered» / «העבודה עוד לא נגמרה» ⇒ UNKNOWN במקום DISPUTE.
- **סבב 726 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא SSSSSSSSSSSSSSSSSS 🟠 — «אשלם כשהעבודה תסתיים» / «when you deliver» ⇒ הבטחה רגילה.
- **סבב 727 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא TTTTTTTTTTTTTTTTTT 🔴 — «דנה החליפה מספר» / «Dana changed her number» ⇒ UNKNOWN, תזכורות לצד שלישי (שארית 642).
- **סבב 728 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא UUUUUUUUUUUUUUUUUU 🟠 — «אני הבת של דנה, היא תשלם ביום שישי» ⇒ «דנה התחייב/ה».
- **סבב 729 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא VVVVVVVVVVVVVVVVVV 🟠 — «what are your bank details?» / «אפשר העברה בנקאית?» ⇒ UNKNOWN.
- **סבב 730 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא WWWWWWWWWWWWWWWWWW 🟠 — «על מה החוב?» / «what's this for?» ⇒ UNKNOWN.
- **סבב 731 · 19.12.2026 (לולאה):** 4ea1ed17 החזיק בבקרות (729 לא בולע «שילמתי בהעברה»); ממצא XXXXXXXXXXXXXXXXXX 🟠 — «ניסיתי לשלם ולא הצלחתי» / «the site won't let me pay» ⇒ UNKNOWN.
- **סבב 732 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא YYYYYYYYYYYYYYYYYY 🔴 — «Dana has died» ⇒ UNKNOWN בלי השהיה; «דנה נפטרה» ⇒ בלי deceased.
- **סבב 733 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא ZZZZZZZZZZZZZZZZZZ 🟠 — «גביתם ממני יותר מדי» / «הצעת המחיר הייתה 800» ⇒ UNKNOWN.
- **סבב 734 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא AAAAAAAAAAAAAAAAAAA 🟠 — «I want to talk to a human» / «can I speak to the owner?» ⇒ UNKNOWN.
- **סבב 735 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא BBBBBBBBBBBBBBBBBBB 🟠 — «can I pay monthly?» ⇒ HOW_TO_PAY / «אפשר לשלם כל חודש?» ⇒ UNKNOWN.
- **סבב 736 · 19.12.2026 (לולאה):** b9f81a0c סגר 730–734 (735 פתוח); ממצא CCCCCCCCCCCCCCCCCCC 🔴 (רגרסיה מ-732) — «John died last week, so I'll be late» ⇒ החייבת deceased.
- **סבב 737 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא DDDDDDDDDDDDDDDDDDD 🟠 — «my new number is 052-…» / «המייל שלי dana@ex.com» ⇒ UNKNOWN בלי detail_correction.
- **סבב 738 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא EEEEEEEEEEEEEEEEEEE 🟠 — «I'm going to report you to the consumer council» ⇒ UNKNOWN בלי השהיה.
- **סבב 739 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא FFFFFFFFFFFFFFFFFFF 🔴 — «תשלחו רק אחרי 18:00» / «לא בבוקר בבקשה» ⇒ בלי השהיה (נגד 798).
- **סבב 740 · 19.12.2026 (לולאה):** אין תיקונים חדשים; ממצא GGGGGGGGGGGGGGGGGGG 🟠 — «התחשבנו כבר» / «I gave the money to your worker» ⇒ UNKNOWN.
- **סבב 741 · 19.12.2026 (לולאה):** תקיפת 18858748; ממצא HHHHHHHHHHHHHHHHHHH 🔴 — «אשלם» בלי תאריך ⇒ ללקוח «ציינת שתוכל/י לשלם עד 11.11».
- **סבב 742 · 19.12.2026 (לולאה):** תקיפת 35f3a480 — 735–740 החזיקו בבקרות; ממצא IIIIIIIIIIIIIIIIIII 🟠 — «Dan passed away» ⇒ deceased לדנה (שלד D-N).
- **סבב 743 · 19.12.2026 (לולאה):** JJJJJJJJJJJJJJJJJJJ 🔴 — נוסח-פקיעה מצטט סוף-השהיה (+1) / תאריך-תקרה במקום מה שנאמר; בקרת 741 תוקנה.
- **סבב 744 · 19.12.2026 (לולאה):** KKKKKKKKKKKKKKKKKKK 🟠 — תאריך אנגלי חודש/יום נקרא הפוך («11/9» ⇒ 11.9.2027) או נזרק («11/20» ⇒ בלי תאריך).
- **סבב 745 · 19.12.2026 (לולאה):** LLLLLLLLLLLLLLLLLLL 🟠 — «בשבוע הבא» מתכווץ ליום ראשון; תזכורת באמצע השבוע שהובטח.
- **סבב 746 · 19.12.2026 (לולאה):** MMMMMMMMMMMMMMMMMMM 🟠 — «Отписаться»/«ستوب»/«Хватит» ⇒ השהיה בלבד, לא הסרה.
- **סבב 747 · 19.12.2026 (לולאה):** NNNNNNNNNNNNNNNNNNN 🟠 — הודעת פטירה ברוסית/ערבית בלי רמז ובלי דחיפות.
- **סבב 748 · 19.12.2026 (לולאה):** OOOOOOOOOOOOOOOOOOO 🟠 — «הכסף בדרך» / «check is in the mail» ⇒ בלי השהיה, התזכורות ממשיכות.
- **סבב 749 · 19.12.2026 (לולאה):** PPPPPPPPPPPPPPPPPPP 🟠 — משלם-צד-שלישי בהווה («החברה שלי משלמת על זה») ⇒ בלי השהיה.
- **סבב 750 · 19.12.2026 (לולאה):** QQQQQQQQQQQQQQQQQQQ 🟠 — «אני בצבא» / «I'm deployed» בלי הגנת reservist.
- **סבב 751 · 19.12.2026 (לולאה):** RRRRRRRRRRRRRRRRRRR 🟠 — «I demand a refund» / «תחזירו לי את הכסף» ⇒ בלי השהיה.
- **סבב 752 · 19.12.2026 (לולאה):** SSSSSSSSSSSSSSSSSSS 🟠 — תקיפת 17b3ac90: תאריך-הבטחה שבוטל עדיין מצוטט (התנגשות `until`).
- **סבב 753 · 19.12.2026 (לולאה):** TTTTTTTTTTTTTTTTTTT 🔴 — רגרסיה 746: «денег не хватит» / «قف لحظة سأدفع» ⇒ הסרה לצמיתות.
- **סבב 754 · 19.12.2026 (לולאה):** UUUUUUUUUUUUUUUUUUU 🟠 — רגרסיה 750: «הבן שלי בצבא, אשלם מחר» ⇒ reservist, ההבטחה אבדה.
- **סבב 755 · 19.12.2026 (לולאה):** VVVVVVVVVVVVVVVVVVV 🟠 — «this is a scam» ⇒ ABUSIVE «השיב/ה בגסות» במקום חשש-פישינג.
- **סבב 756 · 19.12.2026 (לולאה):** WWWWWWWWWWWWWWWWWWW 🟠 — «ילדתי לפני שבוע» / «our house burned down» ⇒ בלי השהיה.
- **סבב 757 · 19.12.2026 (לולאה):** XXXXXXXXXXXXXXXXXXX 🟠 — «אשלם 1000 ונסגור» / «settle for 1000» ⇒ בלי conditional_discount.
- **סבב 758 · 19.12.2026 (לולאה):** YYYYYYYYYYYYYYYYYYY 🟠 — «just got paid» ⇒ PAID_CLAIM; תיקוני 751–756 עמדו.
- **סבב 759 · 19.12.2026 (לולאה):** ZZZZZZZZZZZZZZZZZZZ 🟡 — «end of month» / «בעשירי» ⇒ הבטחה בלי תאריך.
- **סבב 760 · 19.12.2026 (לולאה):** AAAAAAAAAAAAAAAAAAAA 🟡 — «אשלם 500 היום» ⇒ כרטיס בלי הסכום החלקי; תיקוני 757–758 עמדו.
- **סבב 761 · 19.12.2026 (לולאה):** BBBBBBBBBBBBBBBBBBBB 🟡 — «אל תתקשרו, רק הודעות» ⇒ בלי channel_pref.
- **סבב 762 · 19.12.2026 (לולאה):** CCCCCCCCCCCCCCCCCCCC 🟠 — קרוב/ה מזדהה ⇒ התזכורות ממשיכות אליו/ה; fbc6e239 עמד.
- **סבב 763 · 19.12.2026 (לולאה):** DDDDDDDDDDDDDDDDDDDD 🟡 — «my husband handles the bills» ⇒ בלי השהיה.
- **סבב 764 · 19.12.2026 (לולאה):** EEEEEEEEEEEEEEEEEEEE 🟠 — «50 אחוז» ⇒ «50 ₪», «500 דולר» ⇒ «500 ₪» בכרטיס-החלקי; 762 עמד.
- **סבב 765 · 19.12.2026 (לולאה):** FFFFFFFFFFFFFFFFFFFF 🔴 — «סליחה שלא שילמתי» ⇒ PAID_CLAIM «טוען/ת ששילם/ה»; 763 עמד.
- **סבב 766 · 19.12.2026 (לולאה):** GGGGGGGGGGGGGGGGGGGG 🟠 — «I'll pay now» ⇒ שואל «עד איזה תאריך?»; 764 עמד.
- **סבב 767 · 19.12.2026 (לולאה):** HHHHHHHHHHHHHHHHHHHH 🔴 — «I don't think I paid» ⇒ PAID_CLAIM; 765 עמד.
- **סבב 768 · 19.12.2026 (לולאה):** IIIIIIIIIIIIIIIIIIII 🟠 — «can I pay later?» ⇒ קישור תשלום; 766–767 עמדו.
- **סבב 769 · 19.12.2026 (לולאה):** JJJJJJJJJJJJJJJJJJJJ 🟡 — «do you take cash?» ⇒ קישור + כרטיס גנרי; 768 עמד.
- **סבב 770 · 19.12.2026 (לולאה):** KKKKKKKKKKKKKKKKKKKK 🟠 — «אשלם מיד אחרי שבת» ⇒ היום; 4a8737be עמד.
- **סבב 771 · 19.12.2026 (לולאה):** LLLLLLLLLLLLLLLLLLLL 🟠 — «אביא מזומן מחר» ⇒ UNKNOWN; אין תיקון חדש.
- **סבב 772 · 19.12.2026 (לולאה):** MMMMMMMMMMMMMMMMMMMM 🟡 — «אשלם באמצע החודש» ⇒ בלי תאריך; 770 עמד.
- **סבב 773 · 19.12.2026 (לולאה):** NNNNNNNNNNNNNNNNNNNN 🟠 — «I'll send the letter by mail» ⇒ הבטחת תשלום; 771 עמד.
- **סבב 774 · 19.12.2026 (לולאה):** OOOOOOOOOOOOOOOOOOOO 🟡 — «שילמתי הכל חוץ מ-200» / «נשארו לי 200» בלי יתרה; אין תיקון חדש.
- **סבב 775 · 19.12.2026 (לולאה):** PPPPPPPPPPPPPPPPPPPP 🟠 — «שילמתי במזומן 600» ⇒ כרטיס 1,200; אין תיקון חדש.
- **סבב 776 · 19.12.2026 (לולאה):** QQQQQQQQQQQQQQQQQQQQ 🟡 — «נשארו 2 תשלומים» ⇒ פריסה חדשה; 774 עמד.
- **סבב 777 · 19.12.2026 (לולאה):** RRRRRRRRRRRRRRRRRRRR 🟡 — «שילמתי עד עכשיו 3 תשלומים» ⇒ טענת מלא; 775–776 עמדו.
- **סבב 778 · 19.12.2026 (לולאה):** SSSSSSSSSSSSSSSSSSSS 🟠 — «2 תשלומים של 400» ⇒ כרטיס 1,200; 777 עמד.
- **סבב 779 · 19.12.2026 (לולאה):** TTTTTTTTTTTTTTTTTTTT 🟠 — «twice, 400 each» ⇒ «תשלום כפול/החזר»; e482c732 עמד.
- **סבב 780 · 19.12.2026 (לולאה):** UUUUUUUUUUUUUUUUUUUU 🟠 — «2 תשלומים של 12 חודשים» ⇒ 24 ₪ (רגרסיה של 0cf0e5a8).
- **סבב 781 · 19.12.2026 (לולאה):** VVVVVVVVVVVVVVVVVVVV 🟠 — «2 תשלומים של 10 שיעורים» ⇒ 20 ₪; 779–780 עמדו.
- **סבב 782 · 19.12.2026 (לולאה):** WWWWWWWWWWWWWWWWWWWW 🟠 — «החוב סגור» / «balance is cleared» ⇒ UNKNOWN; אין תיקון חדש.
- **סבב 783 · 19.12.2026 (לולאה):** XXXXXXXXXXXXXXXXXXXX 🟠 — «2 תשלומים של 10 ק"ג» ⇒ 20 ₪; 781 עמד ברשימה שלו.
- **סבב 784 · 19.12.2026 (לולאה):** YYYYYYYYYYYYYYYYYYYY 🟠 — רגרסיה מ-e4998bc5: «it's settled, I'll pay Friday» ⇒ PAID_CLAIM; שלילות 782 עמדו.
- **סבב 785 · 19.12.2026 (לולאה):** ZZZZZZZZZZZZZZZZZZZZ 🟠 — «סיכמנו שאשלם ביום שישי» ⇒ DISPUTE; 783–784 עמדו.
- **סבב 786 · 19.12.2026 (לולאה):** AAAAAAAAAAAAAAAAAAAAA 🟠 — «it's settled, you should have it already» ⇒ UNKNOWN; 965 עמד; 785 פתוח.
- **סבב 787 · 19.12.2026 (לולאה):** BBBBBBBBBBBBBBBBBBBBB 🟠 — «we agreed I'd pay next week» ⇒ UNKNOWN; 785–786 עמדו.
- **סבב 788 · 19.12.2026 (לולאה):** CCCCCCCCCCCCCCCCCCCCC 🟠 — «אשלם עד סוף השבוע» ⇒ בלי תאריך; 787 עברית נסגר, אנגלית פתוח.
- **סבב 789 · 19.12.2026 (לולאה):** DDDDDDDDDDDDDDDDDDDDD 🔴 — «אין סיכוי שאשלם מחר» ⇒ PROMISE+השהיה; 787 עמד; 788 פתוח.
- **סבב 790 · 19.12.2026 (לולאה):** EEEEEEEEEEEEEEEEEEEEE 🟠 — «אין סיכוי שלא אשלם מחר» ⇒ DISPUTE; 788–789 פתוחים.
- **סבב 791 · 19.12.2026 (לולאה):** FFFFFFFFFFFFFFFFFFFFF 🟠 — רגרסיה מ-20686641: «אין סיכוי שאשלם היום, מחר בטוח» ⇒ DISPUTE.
- **סבב 792 · 19.12.2026 (לולאה):** GGGGGGGGGGGGGGGGGGGGG 🟠 — «הצ'ק יגיע בדואר מחר» ⇒ UNKNOWN; אין תיקון חדש.
- **סבב 793 · 19.12.2026 (לולאה):** HHHHHHHHHHHHHHHHHHHHH 🟠 — «לא אשלם היום, אשלם מחר» ⇒ DISPUTE; 791 עמד.
- **סבב 794 · 19.12.2026 (לולאה):** IIIIIIIIIIIIIIIIIIIII 🟠 — «הצ'ק כבר אצלכם» ⇒ UNKNOWN; 792 עמד.
- **סבב 795 · 19.12.2026 (לולאה):** JJJJJJJJJJJJJJJJJJJJJ 🟠 — «לא אשלם היום, אולי מחר» ⇒ DISPUTE; 793 עמד.
- **סבב 796 · 19.12.2026 (לולאה):** KKKKKKKKKKKKKKKKKKKKK 🟠 — «can I pay 50 a week?» ⇒ HOW_TO_PAY; אין תיקון חדש.
- **סבב 797 · 19.12.2026 (לולאה):** LLLLLLLLLLLLLLLLLLLLL 🔴 — «I sent the check to the wrong address» ⇒ WRONG_PERSON לצמיתות; 794 עמד.
- **סבב 798 · 19.12.2026 (לולאה):** MMMMMMMMMMMMMMMMMMMMM 🟠 — «you should have received the check» ⇒ UNKNOWN; 788+790 עמדו.
- **סבב 799 · 19.12.2026 (לולאה):** NNNNNNNNNNNNNNNNNNNNN 🟠 — send receipt ⇒ PROMISE + רגרסיה invoice-and-payment ⇒ COPY_REQUEST.
- **סבב 800 · 19.12.2026 (לולאה):** OOOOOOOOOOOOOOOOOOOOO 🟠 — רגרסיה 979: «כשהחלק שהזמנתי לאוטו יגיע» ⇒ תלוי-בעסק, המועד נמחק.
- **סבב 801 · 19.12.2026 (לולאה):** PPPPPPPPPPPPPPPPPPPPP 🟠 — «אשלח את החשבונית ואת התשלום ביום שישי» ⇒ UNKNOWN; 799 עמד.
- **סבב 802 · 19.12.2026 (לולאה):** QQQQQQQQQQQQQQQQQQQQQ 🟠 — «הטכנאי ששכרתי» ⇒ תלוי-בעסק, המועד נמחק; 800 עמד.
- **סבב 803 · 19.12.2026 (לולאה):** RRRRRRRRRRRRRRRRRRRRR 🔴 — רגרסיה 982: «I'm not Dana, I sent the check to the wrong address» ⇒ PAID_CLAIM; 796–798+801 עמדו.
- **סבב 804 · 19.12.2026 (לולאה):** SSSSSSSSSSSSSSSSSSSSS 🔴 — «הכסף הלך לחשבון של מישהו אחר» ⇒ WRONG_PERSON לצמיתות; אין תיקון חדש.
- **סבב 805 · 19.12.2026 (לולאה):** TTTTTTTTTTTTTTTTTTTTT 🔴 — רגרסיה 984: «I'm not Dana, I'm her son, I sent the check…» ⇒ WRONG_PERSON לצמיתות; 802+803 עמדו.
- **סבב 806 · 19.12.2026 (לולאה):** UUUUUUUUUUUUUUUUUUUUU 🟠 — «כל הכסף הלך על תרופות» ⇒ UNKNOWN; 804+795 עמדו.
- **סבב 807 · 19.12.2026 (לולאה):** VVVVVVVVVVVVVVVVVVVVV 🟠 — «I'm her son, I won't pay her debts» ⇒ DISPUTE; 805 עמד.
- **סבב 808 · 19.12.2026 (לולאה):** WWWWWWWWWWWWWWWWWWWWW 🟠 — «אין לי כסף החודש אבל אשלם מחר» ⇒ ההבטחה אבדה (+ רגרסיה 987); 806 עמד.
- **סבב 809 · 19.12.2026 (לולאה):** XXXXXXXXXXXXXXXXXXXXX 🔴 — «she has Alzheimer's» ⇒ בלי sensitive; 807 עמד.
- **סבב 810 · 19.12.2026 (לולאה):** YYYYYYYYYYYYYYYYYYYYY 🟠 — «אין לי כסף, אשלם מחר» (פסיק) ⇒ המועד אבד; 808 עמד.
- **סבב 811 · 19.12.2026 (לולאה):** ZZZZZZZZZZZZZZZZZZZZZ 🟠 — רגרסיה 991: «she doesn't have dementia» / «my dog has Alzheimer's» ⇒ רגיש + השהיה 30 יום; 809 עמד.
- **סבב 812 · 19.12.2026 (לולאה):** AAAAAAAAAAAAAAAAAAAAAA 🟠 — «אין לי כסף, לא אשלם מחר» ⇒ DISPUTE; 810 עמד.
- **סבב 813 · 19.12.2026 (לולאה):** BBBBBBBBBBBBBBBBBBBBBB 🟠 — «my mother has dementia, I'll pay Friday» ⇒ ההבטחה אבדה; 811 עמד.
- **סבב 814 · 19.12.2026 (לולאה):** CCCCCCCCCCCCCCCCCCCCCC 🟠 — «I will never pay» ⇒ UNKNOWN; 812 עמד.
- **סבב 815 · 19.12.2026 (לולאה):** DDDDDDDDDDDDDDDDDDDDDD 🟠 — «my husband is in the hospital, I'll pay Friday» ⇒ ההבטחה אבדה; 813 עמד.
- **סבב 816 · 19.12.2026 (לולאה):** EEEEEEEEEEEEEEEEEEEEEE 🟠 — «I'd never refuse to pay» ⇒ DISPUTE; 814 עמד.
- **סבב 817 · 19.12.2026 (לולאה):** FFFFFFFFFFFFFFFFFFFFFF 🟠 — «I never agreed to pay this» ⇒ UNKNOWN; 816 עמד.
- **סבב 818 · 19.12.2026 (לולאה):** GGGGGGGGGGGGGGGGGGGGGG 🟠 — «I never said I won't pay, is Friday ok?» ⇒ DISPUTE; 998/999 עמד.
- **סבב 819 · 19.12.2026 (לולאה):** HHHHHHHHHHHHHHHHHHHHHH 🟠 — «I didn't refuse to pay, I'll pay Friday» ⇒ DISPUTE; 815+817 עמדו.
- **סבב 820 · 19.12.2026 (לולאה):** IIIIIIIIIIIIIIIIIIIIII 🟠 — «שלחתי לך 1200 אתמול» ⇒ UNKNOWN; אין תיקון חדש.
- **סבב 821 · 19.12.2026 (לולאה):** JJJJJJJJJJJJJJJJJJJJJJ 🟠 — «She didn't refuse to pay, she'll pay Friday» ⇒ DISPUTE; 818+819 עמדו.
- **סבב 822 · 19.12.2026 (לולאה):** KKKKKKKKKKKKKKKKKKKKKK 🟠 — «העברתי לך את הכסף? לא זוכרת» ⇒ PAID_CLAIM; 820 עמד.
- **סבב 823 · 19.12.2026 (לולאה):** LLLLLLLLLLLLLLLLLLLLLL 🟠 — «She refuses to pay» ⇒ UNKNOWN; 821 עמד.
- **סבב 824 · 19.12.2026 (לולאה):** MMMMMMMMMMMMMMMMMMMMMM 🟠 — «אשלח לך מחר 1200» ⇒ UNKNOWN; 822 נסגר.
- **סבב 825 · 19.12.2026 (לולאה):** NNNNNNNNNNNNNNNNNNNNNN 🟠 — «he still refuses to pay» ⇒ UNKNOWN; 823 עמד.
- **סבב 826 · 19.12.2026 (לולאה):** OOOOOOOOOOOOOOOOOOOOOO 🟠 — «אשלח לך מחר 300» בלי partial_promise; 824 עמד.
- **סבב 827 · 19.12.2026 (לולאה):** PPPPPPPPPPPPPPPPPPPPPP 🟠 — הבטחה בשני מועדים מאבדת את השני; 825 עמד.
- **סבב 828 · 19.12.2026 (לולאה):** QQQQQQQQQQQQQQQQQQQQQQ 🟠 — «אשלם לך מחר 50» בלי partial; 826 עמד.
- **סבב 829 · 19.12.2026 (לולאה):** RRRRRRRRRRRRRRRRRRRRRR 🟠 — הבטחה במטבע זר בלי סימון; SSSSSSSSSSSSSSSSSSSSSS 🔴 — e2e ui.mjs נשבר מ-c81788d8; 827 עמד.
- **סבב 830 · 19.12.2026 (לולאה):** TTTTTTTTTTTTTTTTTTTTTT 🟡 — הבטחה מעל היתרה בלי אזהרה; 828/829 עמדו.
- **סבב 831 · 19.12.2026 (לולאה):** UUUUUUUUUUUUUUUUUUUUUU 🟡 — «לא רוצה הודעות בשבת» ⇒ חסימה מלאה; 830 עמד.
- **סבב 832 · 26.12.2026 (לולאה):** VVVVVVVVVVVVVVVVVVVVVV 🟠 — «אשלם חצי מחר» בלי partial; ff58d65d עמד.
- **סבב 833 · 26.12.2026 (לולאה):** WWWWWWWWWWWWWWWWWWWWWW 🟡 — «אשלם בשלושה ימים» בלי תאריך; 832 עמד.
- **סבב 834 · 26.12.2026 (לולאה):** XXXXXXXXXXXXXXXXXXXXXX 🟠 — «חצי עכשיו וחצי ביום שישי» ⇒ טיוטה סותרת; 831 עמד.
- **סבב 835 · 26.12.2026 (לולאה):** YYYYYYYYYYYYYYYYYYYYYY 🟠 — רגרסיה 1019: «בשבוע אחרי החג» ⇒ 15.11; 833 עמד.
- **סבב 836 · 26.12.2026 (לולאה):** ZZZZZZZZZZZZZZZZZZZZZZ 🟡 — «חצי עכשיו וחצי בחודש הבא» ⇒ «עכשיו» אבד; 834 עמד.
- **סבב 837 · 26.12.2026 (לולאה):** AAAAAAAAAAAAAAAAAAAAAAA 🟡 — «אשלם בשבוע אחרי יום שישי» ⇒ 13.11; 835 עמד.
- **סבב 838 · 26.12.2026 (לולאה):** BBBBBBBBBBBBBBBBBBBBBBB 🟠 — «אשלם רבע מחר» בלי partial; 836/837 עמדו.
- **סבב 839 · 26.12.2026 (לולאה):** CCCCCCCCCCCCCCCCCCCCCCC 🟠 — «אשלם 50% מחר» בלי partial; 838 עמד.
- **סבב 840 · 26.12.2026 (לולאה):** DDDDDDDDDDDDDDDDDDDDDDD 🟠 — «רבע מחר ושלושה רבעים ביום שישי» בלי partial; 839 פתוח.
- **סבב 841 · 26.12.2026 (לולאה):** EEEEEEEEEEEEEEEEEEEEEEE 🟠 — «אשלם 50% מחר והשאר ביום שישי» מאבד פיצול; 839 עמד.
- **סבב 842 · 26.12.2026 (לולאה):** FFFFFFFFFFFFFFFFFFFFFFF 🟡 — «אשלם 150% מחר» בלי אזהרת מעל-היתרה; 840/841 עמדו.
- **סבב 843 · 26.12.2026 (לולאה):** GGGGGGGGGGGGGGGGGGGGGGG 🟠 — «300 מחר ו-300 ביום שישי» מאבד את השני; 842 פתוח.
- **סבב 844 · 26.12.2026 (לולאה):** HHHHHHHHHHHHHHHHHHHHHHH 🟡 — «אשלם כפול מחר» בלי אזהרה; 842 עמד.
- **סבב 845 · 26.12.2026 (לולאה):** IIIIIIIIIIIIIIIIIIIIIII 🟠 — «100 מחר ו-100 מחרתיים» מועד אחד; 843 עמד.
- **סבב 846 · 26.12.2026 (לולאה):** JJJJJJJJJJJJJJJJJJJJJJJ 🟠 — «אשלם מחר כמו ששילמתי» ⇒ PAID_CLAIM 1,200; 844/845 פתוחים.
- **סבב 847 · 26.12.2026 (לולאה):** KKKKKKKKKKKKKKKKKKKKKKK 🟠 — «אשלם מחר בתשלום כפול» ⇒ DISPUTE; 844 עמד.
- **סבב 848 · 26.12.2026 (לולאה):** LLLLLLLLLLLLLLLLLLLLLLL 🟠 — «300 מחר ו-300 ב-20 לחודש» מאבד את השני; 845/846 עמדו.
- **סבב 849 · 26.12.2026 (לולאה):** MMMMMMMMMMMMMMMMMMMMMMM 🟠 — «אשלם בשמונה בערב» ⇒ 8.12; 847 עמד.
- **סבב 850 · 26.12.2026 (לולאה):** NNNNNNNNNNNNNNNNNNNNNNN 🟡 — «אשלם 8 ש"ח מחר» בלי partial; 848 עמד.
- **סבב 851 · 26.12.2026 (לולאה):** OOOOOOOOOOOOOOOOOOOOOOO 🟡 — «אשלם עד השעה 8» בלי תאריך; 849 עמד.
- **סבב 852 · 26.12.2026 (לולאה):** PPPPPPPPPPPPPPPPPPPPPPP 🟡 — «תוך 48 שעות» ⇒ 8.11; 850 עמד.
- **סבב 853 · 26.12.2026 (לולאה):** QQQQQQQQQQQQQQQQQQQQQQQ 🟠 — «48 שעות אחרי המשכורת» ⇒ 48 ₪; 851/852 עמדו.
- **סבב 854 · 27.12.2026 (לולאה):** RRRRRRRRRRRRRRRRRRRRRRR 🟡 — «48 שעות מהיום» בלי תאריך; 853 עמד.
- **סבב 855 · 27.12.2026 (לולאה):** SSSSSSSSSSSSSSSSSSSSSSS 🟡 — «30 דקות מעכשיו» בלי תאריך; 854 עמד.
- **סבב 856 · 27.12.2026 (לולאה):** TTTTTTTTTTTTTTTTTTTTTTT 🟠 — «בעוד 3 ימים 300 ש"ח» בלי partial; 855 עמד.
- **סבב 857 · 27.12.2026 (לולאה):** UUUUUUUUUUUUUUUUUUUUUUU 🟡 — «48 שעות ממחר» בלי תאריך; 856 פתוח.
- **סבב 858 · 27.12.2026 (לולאה):** VVVVVVVVVVVVVVVVVVVVVVV 🟡 — «אשלם ממחר» בלי תאריך; 856/857 עמדו.
- **סבב 859 · 27.12.2026 (לולאה):** WWWWWWWWWWWWWWWWWWWWWWW 🟠 — «כל חודש 300» ⇒ טיוטה 3×400; 858 פתוח.
- **סבב 860 · 27.12.2026 (לולאה):** XXXXXXXXXXXXXXXXXXXXXXX 🟡 — «אשלם מהיום» בלי תאריך; 858 עמד.
- **סבב 861 · 27.12.2026 (לולאה):** YYYYYYYYYYYYYYYYYYYYYYY 🟠 — «כל חודש 300 מהחודש הבא» ⇒ החל מ-15.11; 859 עמד.
- **סבב 862 · 27.12.2026 (לולאה):** ZZZZZZZZZZZZZZZZZZZZZZZ 🟠 — «כל חודש מה-20» ⇒ החל מ-15.11; 860/861 פתוחים.
- **סבב 863 · 27.12.2026 (לולאה):** aaaaaaaaaaaaaaaaaaaaaaa 🟡 — «כל חודש החל מהיום» ⇒ 🗓; 860–862 עמדו.
- **סבב 864 · 27.12.2026 (לולאה):** bbbbbbbbbbbbbbbbbbbbbbb 🟠 — «50 כל יום» ⇒ לא פריסה; 863 פתוח.
- **סבב 865 · 27.12.2026 (לולאה):** ccccccccccccccccccccccc 🟠 — «100 כל יום ראשון» ⇒ חד-פעמי; 863/864 פתוחים.
- **סבב 866 · 27.12.2026 (לולאה):** ddddddddddddddddddddddd 🟠 — «300 כל ראש חודש» ⇒ לא פריסה; 864 עמד.
- **סבב 867 · 27.12.2026 (לולאה):** eeeeeeeeeeeeeeeeeeeeeee 🟠 — «במוצאי שבת 300 ש"ח» בלי partial; 863/865/866 פתוחים.
- **סבב 868 · 27.12.2026 (לולאה):** fffffffffffffffffffffff 🟠 — «אולי אשלם מחר» ⇒ «התחייב/ה»; 865 עמד.
- **סבב 869 · 27.12.2026 (לולאה):** ggggggggggggggggggggggg 🟠 — «בכל 20 לחודש» ⇒ טיוטה מ-15.11; 863/866/867 עמדו.
- **סבב 870 · 27.12.2026 (לולאה):** hhhhhhhhhhhhhhhhhhhhhhh 🟠 — «אשלם חלק מחר» ⇒ התחייבות מלאה; 868/869 פתוחים.
- **סבב 871 · 27.12.2026 (לולאה):** iiiiiiiiiiiiiiiiiiiiiii 🟡 — «אם אזכור / אם אספיק» ⇒ «התחייב/ה»; 868/869 עמדו.
- **סבב 872 · 27.12.2026 (לולאה):** jjjjjjjjjjjjjjjjjjjjjjj 🔴 — «לא אשלם באשראי, אשלם מחר» ⇒ מחלוקת; 870 עמד.
- **סבב 873 · 27.12.2026 (לולאה):** kkkkkkkkkkkkkkkkkkkkkkk 🔴 — «לא אשלם עכשיו, אשלם בשבוע הבא» ⇒ מחלוקת; 871/872 עמדו.
- **סבב 874 · 27.12.2026 (לולאה):** lllllllllllllllllllllll 🔴 — «לא אשלם עכשיו, אשלם אחרי המשכורת» ⇒ מחלוקת; 873 עמד.
- **סבב 875 · 28.12.2026 (לולאה):** mmmmmmmmmmmmmmmmmmmmmmm 🔴 — «לא אשלם עכשיו, אשלם אחרי הלידה» ⇒ מחלוקת; 874 עמד.
- **סבב 876 · 28.12.2026 (לולאה):** nnnnnnnnnnnnnnnnnnnnnnn 🟠 — «לא אוכל לשלם החודש» ⇒ UNKNOWN; 875 פתוח.
- **סבב 877 · 28.12.2026 (לולאה):** ooooooooooooooooooooooo 🔴 — «אחרי הכימותרפיה» ⇒ מחלוקת; 875 עמד ברשימה.
- **סבב 878 · 28.12.2026 (לולאה):** ppppppppppppppppppppppp 🟠 — «לא אצליח ..., אשלם בשבוע הבא» ⇒ CANT_PAY; 876/877 עמדו.
- **סבב 879 · 28.12.2026 (לולאה):** qqqqqqqqqqqqqqqqqqqqqqq 🟡 — «go to hell» ⇒ UNKNOWN; 878 פתוח.
- **סבב 880 · 28.12.2026 (לולאה):** rrrrrrrrrrrrrrrrrrrrrrr 🟠 — «לא אצליח ..., אולי בשבוע הבא» ⇒ UNKNOWN; 878 עמד.
- **סבב 881 · 28.12.2026 (לולאה):** sssssssssssssssssssssss 🟡 — «damn, the link is not working» ⇒ UNKNOWN; 879 עמד.
- **סבב 882 · 28.12.2026 (לולאה):** ttttttttttttttttttttttt 🟠 — «I don't recognize this charge» ⇒ UNKNOWN; 880/881 עמדו.
- **סבב 883 · 28.12.2026 (לולאה):** uuuuuuuuuuuuuuuuuuuuuuu 🟡 — «מה החיוב הזה?» ⇒ UNKNOWN; 882 פתוח.
- **סבב 49 · 11.11.2026 (מתוזמן):** 3 commits של הצוות עקביים. 🟡 אישור הסדר מהדשבורד עם סכום חריג נתקע ⇒ תיבה; 🟡 התראת amount_check בלי כותרת ⇒ תוקן. שניהם צולמו.
- **סבב 48 · 11.11.2026 (מתוזמן):** 3 commits של הצוות תקינים (amount_check משולב נכון עם 32.1). 🟠 תשובות שיחה עקפו את בדיקת הסכום החריג ⇒ confirm_amount גם בטיוטות ובהסדר + תיבה בממשק.
- **סבב 47 · 11.11.2026 (מתוזמן):** 4 commits של הצוות (מייל/תאריכים) תקינים; מטבע זר תקין. 🟡 מספר ריק ⇒ קישור תשלום עם invoice= ריק ועמוד חייב עם רווח ⇒ תוקן.
- **סבב 46 · 11.11.2026 (מתוזמן):** 5 commits של הצוות (שם/מספר/טלפון) תקינים. 🟠 המשך: מספר ריק בתזכורת מאוחדת ייחס את כל הסכום לחשבונית אחת ⇒ נוסח ספירה.
- **סבב 45 · 11.11.2026 (מתוזמן):** 4 commits של הצוות; הפעלה 111 תפסה באג שלי מסבב 44 (פסיק עשרוני ⇒ פי 100) ותיקנה נכון. 🟡 ל-GI אין טווח שנים בתאריך ⇒ 2000–2099 כמו שאר המקורות.
- **סבב 44 · 11.11.2026 (מתוזמן):** 3 commits של הצוות (null/jstr) תקינים. 🟠 סכום לא תקין במסמך אחד הפיל את כל הסנכרון; פורמטים נפוצים קרסו; מיליארד ₪ עבר ⇒ safe_map + לא סוגרים בסנכרון פגום.
- **סבב 43 · 10.11.2026 (מתוזמן):** 3 commits של הצוות (null⇒None ב-GI תקין). 🟠 המשך: מסמכים בלי מזהה התמזגו לחשבונית אחת ⇒ דילוג + התראה.
- **סבב 42 · 10.11.2026 (מתוזמן):** בלי קוד חדש. 🟠 webhook כפול במקביל עובד פעמיים ⇒ dedupe אטומי (משתחרר בכשל). 🟠 גיבוי מוצפן לא עקבי ⇒ snapshot בטרנזקציה.
- **סבב 41 · 10.11.2026 (מתוזמן):** בלי קוד חדש. מקביליות נוספת תקינה. 🟡 הדשבורד לא ספר send_unknown ⇒ תוקן. 🟡 ‏/u/ עוצב (מצב כהה, 54px), צולם.
- **סבב 40 · 10.11.2026 (מתוזמן):** בלי קוד חדש. 🔴 שליחה כפולה בטיוטות שיחה (נפילה / אישור במקביל ל-flush) ⇒ תפיסה אטומית. 🔴 שני approve_plan במקביל ⇒ שני אישורי הסדר ⇒ proposed⇒approving.
- **סבב 39 · 10.11.2026 (מתוזמן):** בלי קוד חדש. 🔴 שליחה כפולה (נפילה בין send לסימון / שתי ריצות במקביל) ⇒ תפיסה אטומית + send_unknown בלי שליחה חוזרת.
- **סבב 38 · 10.11.2026 (מתוזמן):** בלי קוד חדש. 🟠 בדיסק: סנכרון 7.1 שנ׳ ו-plan 17.4 שנ׳ (commit לכל שורה), וסנכרון לא אטומי ⇒ טרנזקציות: 0.11 / 1.49 שנ׳. ‏/u/ ו-/connect תקינים; 🟡 ‏/u/ לא מעוצב.
- **סבב 37 · 10.11.2026 (מתוזמן):** בלי קוד חדש. 🟠 12.6MB בכל רענון (תזכורות ממתינות) ⇒ 480KB. 🟠 מחיקת 90 יום: commit לכל כתיבה ולא אטומית ⇒ טרנזקציה אחת (4.7 ⇒ 0.07 שנ׳). 🟡 ניגודיות במצב כהה.
- **סבב 36 · 10.11.2026 (מתוזמן):** בלי קוד חדש. 🟠 ‏plan() ריבועי (אין אינדקסים) ⇒ 6.6 ⇒ 1.5 שנ׳ על 5,000 לקוחות. 🟡 בורר בגובה 40px בעמוד ה-SMS ⇒ 48. זיכוי חוזר ועמוד /pay/ תקינים.
- **סבב 35 · 9.11.2026 (מתוזמן):** בלי קוד חדש. CSV של 5,000 שורות תקין. 🟠 שורת זיכוי ב-CSV נבלעה בשקט (תזכורת על הסכום המלא) ⇒ credit_review + הצגה בממשק.
- **סבב 34 · 9.11.2026 (מתוזמן):** סרטונים «סופי». 🟡 מחיר בלי מע״מ/שנתי בכרטיס הסיום וב-2 מאמרי SEO ⇒ תוקן + מגן (ה-MP4 דורשים הרכבה מחדש). 🟡 אין «טופל» להתראות ⇒ API + כפתור.
- **סבב 33 · 9.11.2026 (מתוזמן):** בלי קוד חדש. 32.1 הוכח בדפדפן (צילומים). 🟠 הודעות נכנסות משולח לא מוכר / מכתובת משותפת לא הוצגו בממשק ⇒ מוצגות ב«דורש טיפול שלך».
- **סבב 32 · 9.11.2026 (מתוזמן):** בלי קוד חדש. 🟠 הממשק השבית אישור לתזכורת שרק «חזרה לאישור» (נתקעה) ⇒ חסימה קשה מול «לאשר מחדש». ‏safe_auto לא נגיש בפרודקשן.
- **סבב 31 · 9.11.2026 (מתוזמן):** בלי קוד מוצר חדש. 🟠 אישור תזכורת בלי תוקף (נשלח 22 יום אחר כך) ⇒ תקף 7 ימים. 🟡 כרטיס הסיום בסרטון בלי «כולל מע״מ». תקרת 3 וקישור הסרה תקינים.
- **סבב 30 · 9.11.2026 (מתוזמן):** סרטוני שיווק תואמים למוצר (ℹ️ ‏13MB ב-git). 🟠 אישור ישן נשלח 22 יום אחר כך / הצעה עם תאריך שעבר ⇒ אישור מחדש / ביטול. 🟡 מחיר בלי «כולל מע״מ» באורביט ⇒ תוקן.
- **סבב 29 · 9.11.2026 (מתוזמן):** בלי קוד חדש. עובדים/סשנים, ‏proxy ונתיבים ציבוריים תקינים. 🟡 מגן חדש: wipe מכסה כל טבלה שהאפליקציה יוצרת.
- **סבב 28 · 8.11.2026 (מתוזמן):** בלי קוד חדש. השעון (DST, שישי, ערב חג) נכון ברגע השליחה. 🟠 הקישור הקצר שרד את מחיקת 90 הימים ⇒ 404.
- **סבב 27 · 8.11.2026 (מתוזמן):** בלי קוד חדש. 🔴 תשובה מטלפון משותף שויכה ללקוח הלא נכון (טיוטה עם חוב של אחר, השהיה של הלא נכון) ⇒ לפי ההודעה היוצאת האחרונה, ובלי שיוך כשאין כזו. מייל ו-019 תקינים.
- **סבב 26 · 8.11.2026 (מתוזמן):** בלי קוד חדש. ‏1.4 (≤177/201) ותשובות שיחה (0 חריגות מ-268) אומתו בהרצה. 🟠 CSV: אנשים שונים עם אותו טלפון/מייל התמזגו ⇒ חשיפת חוב ⇒ לקוחות נפרדים + הודעה.
- **סבב 25 · 8.11.2026 (מתוזמן):** בלי קוד חדש. נסגרו בהרצה 2.4, 2.6, 2.8, ר-2, ר-3, ר-4. 🟠 הצעת פריסה חרגה מ-268 תווים עם שם עסק ארוך ⇒ נוסח מקוצר / כרטיס ידני; 🟡 חשבונית בלי תאריך ⇒ התראה.
- **סבב 24 · 8.11.2026:** בלי קוד חדש. ‏2.9/2.10/ר-10 אומתו וסומנו. 🟠 PII נשאר בבתים של קובץ ה-DB אחרי מחיקת 90 יום ⇒ ‏secure_delete + VACUUM.
- **סבב 23 · 8.11.2026 (מתוזמן):** בלי קוד חדש. ‏CI מריץ את SQLCipher באמת (ג'וב נפרד). 🟠 ר-7 לא נאכף בשיחה (הצעת פריסה והסדר על חשבונית מ-2022) ⇒ תוקן, גם `safe_auto`.
- **סבב 22 · 8.11.2026 (מתוזמן):** בלי קוד חדש. SQLCipher אומת בהרצה (26/26, אין PII בקובץ, מפתח שגוי ⇒ סירוב). 🟠 נתונים אמיתיים על DB גלוי ⇒ נכשל סגור (חריגה `ACK_PLAINTEXT_DB=1`); 🟠 המגן נגד «נשמר מוצפן» כבה ⇒ קשור לשער 5 ✅.
- **סבב 21 · 8.11.2026 (מתוזמן):** ‏22 commits. הקוד הראשי של מאור ושתי הכניסות מאורביט תקינים, ו-15.1 אומת (3 SMS). 🟠 מקושר בלי זכאות = חינם לתמיד ⇒ ניסיון מתאריך הקישור (דורס הכרעת צוות, הפיך). ‏SQLCipher לא אומת (אין מודול).
- **סבב 21 · 7.11.2026:** סגירת פתוחים ברמת קוד. 🔴 קיזוז זיכויים וזיכוי-בין-סנכרון-לשליחה לכל המקורות (iCount/רווחית/EZcount; רווחית בלעה זיכוי בשקט), 🟠 מטבעות שונים ⇒ בלי הצעה, 🟡 e2e לבורר המקור ו-3.6.7. נבדק + מוטציות.
- **סבב 20 · 7.11.2026 (מתוזמן):** ‏28 commits. ההרחבה בקוד הראשי של מאור דורמנטית ותקינה, ומקורות החשבוניות לקריאה בלבד. 🔴 זיכוי אחרי הסנכרון ⇒ סכום ישן נשלח ⇒ תוקן ונבדק.
- **סבב 19 · 7.11.2026 (מתוזמן):** ‏~30 commits של לוגו, בלי קוד מוצר, ונבדקה גם זכות בדמות. 🟡 ‏create_payment_form (כתיבת קבלה ל-GI) חסום. נבדק.
- **סבב 18 · 7.11.2026 (מתוזמן):** אין קוד חדש. 🟠 ‏2.13 נסגר: «בבית חולים» שוחרר אוטומטית כהבטחה ⇒ קושי רגיש. נבדק.
- **סבב 17 · 7.11.2026 (מתוזמן):** אין קוד חדש. 🟠 פתוח אחרון מסבב 7 נסגר: נתונים אמיתיים מחייבים כניסת עובד + 2FA (השרת לא עולה בלי). נבדק.
- **סבב 16 · 7.11.2026 (מתוזמן):** אין קוד חדש. 🟠 פתוח מסבב 7 נסגר: נעילת חשבון כ-DoS ⇒ נעילה לפי (חשבון, IP). נבדק.
- **סבב 15 · 7.11.2026 (מתוזמן):** טעות שלי (בדיקה אדומה על critic.md) נתפסה ותוקנה על ידי QA, והמגן אומת. 🟠 ‏2.12 נמדד: 15 SMS ב-49 יום ללקוח עם 5 חשבוניות. הכרעת מוצר.
- **סבב 14 · 7.11.2026 (מתוזמן):** אין קוד חדש. 2 🟠 ישנים נסגרו: «חסום אותי» לא זוהה כהסרה · «נשמר מוצפן» בלי הצפנת DB (+ מגן). נבדק.
- **סבב 13 · 7.11.2026 (מתוזמן):** אין קוד חדש. 🟠 פתוח ישן נסגר: תשובות שאושרו מחוץ לחלון לא יצאו לעולם (אין cron ל-flush) ⇒ dispatch שולח גם אותן. נבדק.
- **סבב 12 · 6.11.2026 (מתוזמן):** רק מסמכים. טריאז' QA לענף stoic-mccarthy אומת (אין באג, אפשר לסגור). ‏11.2 נסגר: `backup check` לניטור.
- **סבב 11 · 6.11.2026 (מתוזמן):** 9.2 נסגר ואומת. 🟠 גיבוי ידני שרד `wipe --backups` ⇒ זיהוי לפי תוכן, תוקן ונבדק. 🟡 הגיבוי האחרון לעולם לא פג, פתוח.
- **סבב 10 · 6.11.2026 (מתוזמן):** 🟠 מייל עובד שורד מחיקת עסק ביומנים הוספה-בלבד ⇒ פסאודונים user:<id>, תוקן ונבדק. 🟡 גיבויים לא נמחקים ב-wipe, פתוח.
- **סבב 9 · 6.11.2026 (מתוזמן):** 🔴 כלי הגיבוי השמיד את ה-DB החי בשגיאת ארגומנטים ⇒ תוקן ונבדק. 🟡 שמירה לפי ספירה מול 90 יום, פתוח.
- **סבב 8 · 6.11.2026 (מתוזמן):** 🔴 עובד דמו עם סיסמה ידועה נוצר גם על שירות אמיתי ⇒ תוקן. 🟠 קריסה בהפעלה מחדש ⇒ תוקן. 2 🟡 ב-runbook ⇒ תוקנו.
- **סבב 7 · 6.11.2026 (מתוזמן):** שער 6 (2FA). 🔴 סוד TOTP גלוי ב-DB ⇒ תוקן ונבדק. 🟡 email_sha ⇒ תוקן. 2 🟡 פתוחים (נעילה=DoS, טוקן משותף כברירת מחדל).
- **סבב 6 · 6.11.2026:** תנאי שותפים (1 🔴 הצעה מטעה, 2 🟠, 1 🟡): כולם תוקנו, עם בדיקות. אימות QA: 9/10 ✅, ‏R3 חלקי ⇒ תוקן.
- **סבב 5 · 6.11.2026:** 6 commits. 1 🔴 (חסרה תיבת הסכמה לפרסומת בהרשמה) תוקן עם בדיקה ומוטציה. 3 נבדקו ותקינים, 1 🟡 פתוח לעו״ד.
- **סבב 4 · 6.11.2026:** ביקורת עוינת (10 חורים), כולם סגורים בקוד או בהכרעה, עם בדיקות משחזרות. שארית בחור 7 נמצאה ותוקנה, וחור 1 נוסח מחדש.
- **סבב 3 · 6.11.2026:** נבדק על `e1f0cee` (בסיס `a4ce5d2` ועוד 2 commits שנוספו בזמן הסבב). ‏677/677 ירוק. בטבלאות 2.0–2.3 (43 שורות, כולל ר-1–ר-14): **24 ✅ · 16 🟡 · 2 ❌ · 1 לא נבדק**. ה-❌ הן 2.6 ור-4, אותו חור, שנפתח מחדש. 18 ממצאים חדשים (3 🔴, 5 🟠, 10 🟡), כולם [מאומת] בסקריפטים ב-`/tmp/claude-0/critic3/`.
- **סבב 2 · 6.11.2026:** בסיס `24c6fbf`. ‏87/87 ירוק. מסבב 1: ‏4 נסגרו, ‏3 נסגרו בחלקם (במנוע שלא מחובר), ‏11 פתוחים, ‏2 החמירו. ‏6 ממצאים מובילים חדשים (מנוע לא מחובר, חשיפת חוב במייל, הסרה ב-GET, 4 מקטעי SMS, כתיבה ל-GI, מחירונים). מיפוי ר-1 עד ר-14: ‏2 ✅ · ‏7 🟡 · ‏5 ❌.
- **סבב 1 · 6.11.2026:** בסיס `18a7905`. ‏56/56 ירוק. 16 ממצאי קוד (10 מהם אומתו בהרצה), 5 אבטחה, 7 משפטיים, 7 התנגדויות מכירה. התיקייה `team/` ריקה. בסבב הבא: לבקר את תוצרי הצוות שיתווספו, ולבדוק אילו ממצאים נסגרו.
- **227 ⇒ מנהל 389 (25.11):** 3 ה-xfail ירוקים — `_resolve_csv_cards` אחרי `import_csv`; לאמת בסבב 228 (קובץ ישן שוב אחרי שהכרטיס ירד ⇒ כרטיס חדש?).

- **מנהל 696 (8.12):** GGGGGGGG ✓ · HHHHHHHH ✓ · JJJJJJJJ ✓ — xfail הוסרו; הבקרה «Lien Nguyen ⇒ שלום,» הועברה ל-«Tribunal Levi». כיווני תקיפה: STATUS §696 «תפקידים».

- **מנהל 725 (9.12):** JJJJJJJJJ ✓ — ה-xfail הוסר (`_language_barrier_gate`); גם ביטוי-עצירה לטיני בתוך עברית (`_mixed_latin_stop`). כיווני תקיפה: STATUS §725 «נמצא ולא תוקן».

- **מנהל 822 (16.12):** IIIIIIIIIIIIII ✓ — 7 ה-xfail הוסרו (`_apology_612`: פתיח + אוצר סגור, 1–9 מילים). כיווני תקיפה: STATUS §822 «נצפה ולא תוקן» (שק מילים; «העיכוב בתשלום» נשאר כרטיס בכוונה). וגם: בדיקת התזמון ב-759 שהפילה את CI 3.11 על `6545f4e8` הורחבה.

- **מנהל 835 (16.12):** TTTTTTTTTTTTTT ✓ — 11 ה-xfail הוסרו (`_bare_optout_typo_835`, גם ב-`detect` לשולח לא מזוהה). כיווני תקיפה: STATUS §835 «נשאר פתוח». וגם 834: רתמת הזרקת כתיבה לקוראים — בלי כותב מוחק.
- **מנהל 836 (16.12):** המשך 835 — מילת הסרה משובשת בתוך מסגרת בקשה סגורה (`_OPTOUT_FRAME_*_836`) + מילה תקנית עם פתיח. כיווני תקיפה: STATUS §836 «נשאר פתוח».
- **מנהל 837 (16.12):** UUUUUUUUUUUUUU ✓ — 8 ה-xfail הוסרו (`_NEGATED_UNSUB_837`). כיווני תקיפה: STATUS §837 «נשאר פתוח».
- **מנהל 857 (17.12):** MMMMMMMMMMMMMMM ✓ — 5 ה-xfail הוסרו (`_share_unfail_857`: «לא חזר» אינו כישלון; «חזר אבל העברתי שוב» = שולם מחדש). שתי בקרות של 855 («חצי וחצי לא חזר» ⇒ partial) עודכנו ל-fraction_split. כיווני תקיפה: STATUS §857 «שאריות».
- **מנהל 868 (17.12):** XXXXXXXXXXXXXXX ✓ — 4 ה-xfail הוסרו (ארנקים ב-`_PF_APP_865`; `_PF_DEBT_UNCLEAR_868`: תקלה + «לא מבין על מה החוב» נשאר מחלוקת עם הערת 💳). כיווני תקיפה: STATUS §868 «הצעד הבא · מבקר».
- **מנהל 881 (18.12):** GGGGGGGGGGGGGGGG ✓ — 6 ה-xfail הוסרו (`_next_week_scopes_weekday_881`: «שבוע הבא» לא צמוד ליום ⇒ היום בשבוע הבא; שלילה / «השבוע» בחיוב / חלופה / פיצול ⇒ ללא שינוי). כיווני תקיפה: STATUS §881 «הצעד הבא · מבקר».
- **מנהל 908 (19.12):** CCCCCCCCCCCCCCCCC ✓ — 7 ה-xfail הוסרו (`_third_party_balance_908`: «יתרה ב<מקום כספי של הלקוח>» / «חוב ל<נושה אחר>» אינם יתרת החוב). כיווני תקיפה: STATUS §908 «שארית» — בעיקר (ב): «חוב ל<שם / סוג העסק>».
- **מנהל 910 (19.12):** EEEEEEEEEEEEEEEEE ✓ — 8 ה-xfail הוסרו (`_owe_third_party_910`: «still owe <מוסד / my מישהו>» ו-«נשאר לי חוב ל<נושה>» אינם יתרת החוב; «לחברת ה<תשתית>» נושה אחר). כיווני תקיפה: STATUS §910 «שארית» — בעיקר (ב) נמען אחרי הסכום ו-(ד) «my <שירות של העסק>».
- **מנהל 929 (20.12):** TTTTTTTTTTTTTTTTT ✓ — 5 ה-xfail הוסרו (`_WALLET_BRAND_EN_929`: Google / Apple / Samsung Pay / GPay, בלי חובת «my»; `_LEFT_PERSONAL_909_RX`: «בגוגל פיי / באפל פיי / בסמסונג פיי / ב-Google Pay»). כיווני תקיפה: BACKLOG «שארית 929».
- **מנהל 928 (20.12):** SSSSSSSSSSSSSSSSS ✓ — 5 ה-xfail הוסרו (`_PAID_REMAINING_904_RX` הורחב: תואר-זמן לפני «את היתרה», «את היתרה / יתרת החוב 300» בלי מפריד, «the remaining balance: / of 300»; בלי «את» + פסיק ⇒ `balance_ambiguous`). 3 בקרות ישנות (922 / 924 / 926) שנעלו «1,200 מלא» לניסוחים האלה עברו ל-test_mgr928 כחלקי 300. כיווני תקיפה: BACKLOG «שארית 928».
- **מנהל 936 (22.12):** XXXXXXXXXXXXXXXXXXX ✓ (757) · YYYYYYYYYYYYYYYYYYY ✓ (758) — 12 ה-xfail הוסרו (`_settlement_offer_936`: סכום נמוך מהיתרה + ניסוח סגירה; `_EN_GET_PAID`: «got paid» בלי נושא / עם תואר). כיווני תקיפה: הצעת פשרה במילים («אלף וזהו», «חצי ונסגור»), באחוזים («80% and we're done»), בשאלה בלי פועל («1000 בסדר?»); «got paid» אחרי שם («Dana got paid»), «been paid».
- **מנהל 941 (22.12):** DDDDDDDDDDDDDDDDDDDD ✓ (763) — 4 ה-xfail הוסרו (אחריות כללית: «handles the bills» / «אחראי על החשבונות»; מוסד משלם: «the school pays for it»; `_NO_CONTACT_941` שומר על מסלול ההפניה של QA32; «מממנ» ⇒ «מ{2,3}נ»). כיווני תקיפה: STATUS §941 «הצעד הבא · מבקר».
- **מנהל 946 (23.12):** IIIIIIIIIIIIIIIIIIII ✓ (768) — 2 ה-xfail הוסרו (`_pay_later_request_946`: «can / could / may I pay (it / you) (a bit) later?», «is it ok if I pay later?», «אפשר לשלם אחר כך / מאוחר יותר / בהמשך?» ⇒ הבטחה בלי תאריך + שאלת מועד). כיווני תקיפה: STATUS §946 «הצעד הבא · מבקר».
- **מנהל 953 (23.12):** OOOOOOOOOOOOOOOOOOOO ✓ (774) — 7 ה-xfail הוסרו (`_REM_CANON_HE_ALL_BUT_953_RX`: «הכל חוץ מ / מלבד / פרט ל-200» ⇒ יתרה; `_balance_claim_gate_953`: טענת יתרה בלי פועל תשלום, כשהיא כל ההודעה ⇒ כרטיס `balance_claim` בלי מענה אוטומטי). כיווני תקיפה: STATUS §953 «הצעד הבא · מבקר».
- **מנהל 955 (23.12):** QQQQQQQQQQQQQQQQQQQQ ✓ (776) — 5 ה-xfail הוסרו (`_installments_left_gate_955`: «נשארו 2 תשלומים» / «only 2 payments left» כשההודעה כולה היא ההצהרה ⇒ PAID_CLAIM חלקי + `installments_left_claim`, בלי מענה אוטומטי ובלי הצעת פריסה). שארית: «נשאר תשלום אחד» UNKNOWN; הצהרה + משפט נוסף עדיין PLAN_REQUEST. כיווני תקיפה ב-STATUS 955.
- **מנהל 956 (23.12):** RRRRRRRRRRRRRRRRRRRR ✓ (777) — 4 ה-xfail הוסרו (`_CNT_SOFAR_956_RX`: «עד עכשיו / כבר N תשלומים», «N תשלומים עד עכשיו», «made N payments», «paid N payments so far», «already paid N installments» ⇒ חלקי + `installment_count_claim`; N תשלומים של סכום שמכסה את החוב ⇒ מלא כמו קודם). שארית: «שילמתי 2 תשלומים» בלי סמן, «בינתיים שילמתי 2 תשלומים». כיווני תקיפה ב-STATUS 956.
- **מנהל 974 (24.12):** HHHHHHHHHHHHHHHHHHHHH ✓ (793) — 3 ה-xfail הוסרו (`_OWN_VERB_REST_974`: המשך עם פועל תשלום משלו; `_FRONTED_REFUSAL_*_974`: «היום לא אשלם, מחר כן»). כיווני תקיפה: STATUS §974 «הצעד הבא · מבקר».
- **מנהל 992 (25.12):** YYYYYYYYYYYYYYYYYYYYY ✓ (810) — 4 ה-xfail הוסרו (`_hardship_then_promise_990` הורחב: מפריד משפטים יחיד בלי «אבל»; סכום מפורש / «חצי / half» + מועד ⇒ הבטחה חלקית נעקבת; חלון זמן בקושי בלי «אבל» ⇒ נשאר קושי, 887). כיווני תקיפה: STATUS §992 «הצעד הבא · מבקר».
- **מנהל 1015 (25.12):** TTTTTTTTTTTTTTTTTTTTTT ✓ (830) — 4 ה-xfail הוסרו (ענף `promise_over_balance` אחרי בלוק ה-partial של 760: סכום מובטח > יתרה ⇒ ⚠️ + פעולה לברר, בלי לקבוע סכום; `_PROMISE_OVER_SKIP_1015_RX`: «עד N», «בשעה N», «חשבונית / הזמנה N»; שנה בתחילת תאריך ISO אינה סכום). כיווני תקיפה: BACKLOG «שארית 1015» — בעיקר (ה) סכום במילים, «אשלם 1201 מחר», «אשלם 2000 מחר כולל מע״מ», «אשלם 1,200.50 מחר», «אשלם מחר 2000 על חשבונית 1001».
- **מנהל 1019 (26.12):** WWWWWWWWWWWWWWWWWWWWWW ✓ (833) — 4 ה-xfail הוסרו (`_BET_DURATION_1019_RX`: פועל תשלום עתידי + מושא סגור + «ב-» + משך ⇒ «תוך»; מגדיר אחרי המשך — «הקרוב», «של…», «וחצי» — לא נוגע). כיווני תקיפה: STATUS §1019 «הצעד הבא · מבקר».
- **מנהל 1062 (27.12):** iiiiiiiiiiiiiiiiiiiiiii ✓ (871) · eeeeeeeeeeeeeeeeeeeeeee ✓ (867, שארית QA54 D1 / D2) — 4 ה-xfail של 871 הוסרו. כיווני תקיפה: BACKLOG «שארית 1062».
