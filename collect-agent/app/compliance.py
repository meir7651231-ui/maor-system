"""מסנן ניסוח לכל טקסט יוצא (דרישה ר-1 ב-team/legal.md, כללים §3.1).

טהור. מחזיר רשימת הפרות; רשימה ריקה = מותר לשלוח. זו **חסימה**, לא אזהרה:
הקוד שקורא לזה לא שולח טקסט עם הפרה (מנוע השיחה חוזר לנוסח קבוע / לבעל העסק).

מה נבדק:
  • רשימה שחורה משפטית ולחץ (§3.1 סעיף 4)
  • רשימה שחורה שיווקית (§3.1 סעיף 5) — אחרת ההודעה עלולה להיחשב "דבר פרסומת" (30א)
  • מותגים/בנקים/רשויות (critic 3.6.5) — אחרת הודעה "מטעם" בנק/ביט/רשות המסים = התחזות
  • קישורים: רק קישור התשלום של העסק או קישור ההסרה
  • זיהוי: שם העסק בתחילת ההודעה (§3.1 סעיף 1)
  • אורך SMS (UCS-2, 67 תווים למקטע)
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .confusables import skeleton

LEGAL_BLACKLIST: tuple[tuple[str, str], ...] = (
    ("enforcement", r"הוצאה לפועל|הוצל[\"']?פ"),
    ("lawyer", r"עו[\"״']ד|עוה[\"״']ד|עור[כך]\w*[\s\-]+ה?דין|משרד עורכי|פרקליט"),   # "עוד" ≠ עו"ד
    ("court", r"תביע|לתבוע|נתבע(?![\w])|בית ה?משפט|(?<![\w])[לבמו]?בית ה?דין|הליכים משפטיים|צעדים משפטיים|"
              r"הליך משפטי"),
    ("warning_letter", r"התראה לפני נקיטת|מכתב דרישה"),
    ("seizure", r"עיקול|(?<![\w])[נלתי]?עקל(?![\w])"),
    ("police", r"משטרה"),
    ("credit", r"רשימה שחורה|BDI|דירוג אשראי|נתוני אשראי"),
    ("third_party", r"מעסיק|מעביד|מקום העבודה|ה?משפחה שלך|לבני המשפחה|משפחת(?:ך|כם|כן)(?![\w])"),
    ("shaming", r"נפרסם|פרסום (?:שמ|ה?חוב)"),
    ("fees", r"ריבי(?:ת|ות)|דמי ה?פיגור|דמי טיפול|קנס"),
    ("threat", r"אחרת ני?אלץ|נאלץ ל|לא תהיה (?:לנו )?ברירה"),
    ("judgmental", r"(?<![\w])חייב(?:ת|ים)?(?![\w])|בפיגור|התעלמת|לא שילמת"),
    # מנהל 286: אמוג׳י אזעקה/אזהרה («🚨», «⚠️», «🆘», «❗❗», «!❗») = לחץ, כמו «!!»
    ("pressure", r"!!|[!\u2757\u2755]{2,}|\U0001F6A8|\u26A0|\U0001F198|"
                 r"דחוף|מיידי|מייד(?![\w])|ללא דיחוי|\b[A-Z]{4,}\b"),
)
# משפט 8.12 §5 ממצא 1 (הכרעת Grok §3ב): אותן הגנות §3.1 גם באנגלית — לפני שתבנית אנגלית ראשונה יוצאת, ולכל טיוטה
# אנגלית שבעל העסק עורך. אותם שמות קטגוריה. נבדק case-insensitive על הנוסח **בלי שם העסק המדויק** («Food Court
# Cafe», «Interest Studio» הם שמות, לא איום) ובלי קישורים.
EN_LEGAL_BLACKLIST: tuple[tuple[str, str], ...] = (
    ("enforcement", r"(?i:\b(?:collection\s+agenc(?:y|ies)|debt\s+collect\w*|bailiffs?"
                    r"|enforcement\s+(?:office|agency|proceedings)"
                    # מנהל 695: «sent to collections», «goes into collections», «collection department/company»
                    r"|(?:to|in|into)\s+collections|collections?\s+(?:department|compan(?:y|ies)|firm|proceedings))\b)"),
    ("lawyer", r"(?i:\b(?:lawyers?|attorneys?|solicitors?|legal\s+counsel|law\s+firm|law\s+offices?"
               r"|legal\s+(?:team|department)|our\s+legal)\b)"),
    # מנהל 695: «sue» רק כפועל («will sue», «sue you») — «Sue Cohen» הוא שם לקוחה, ותזכורת עברית אליה
    # («שלום Sue, …») נחסמה כולה (אין תזכורת בכלל). «SUE YOU» / «we'll sue» עדיין חוסמים.
    ("court", r"(?i:\b(?:(?:sue|suing)\s+(?:you|u|him|her|them|your)|(?:will|shall|to|can|may|could|might|gonna|"
              r"we'?ll|i'?ll)\s+sue|suing|sued|lawsuits?|tribunal"
              # מנהל 696 · מבקר 450 JJJJJJJJ: «court» רק בהקשר — «שלום Court, …» הוא שם לקוח (כמו Sue)
              r"|(?:in|to|at|the|a|by|before|small\s+claims|magistrates?'?|district|supreme|civil)\s+courts?"
              # מנהל 697 · מבקר 451 KKKKKKKK (רגרסיה של 696): «court-ordered» / «Court ordered payment» — הסיומת גם אחרי
              # מקף, וגם «ordered / appointed / mandated…»; «courtroom» / «courthouse» הן מילים, לא שמות
              r"|courts?[\s\-]+(?:orders?|ordered|ordering|appointed|mandated|imposed|enforced|supervised|approved"
              r"|cases?|dates?|actions?|proceedings?|hearings?|summons|rulings?|fees?|costs?"
              r"|judg(?:e)?ments?|claims?|filings?|papers|documents|will|may|can|could|shall|has|is)"
              r"|courtrooms?|courthouses?"
              r"|legal\s+(?:action|actions|proceedings|steps|measures|recourse)"
              r"|litigation|small\s+claims|(?:file|filing)\s+(?:a\s+)?(?:claim|suit))\b)"),
    ("warning_letter", r"(?i:\b(?:final|last)\s+(?:warning|notice|demand|reminder)\b|\bdemand\s+letter\b"
                       r"|\b(?:formal|legal)\s+(?:warning|notice|demand)\b|\bletter\s+before\s+(?:action|claim)\b"
                       r"|\bnotice\s+of\s+default\b)"),
    ("seizure", r"(?i:\b(?:seiz\w*|garnish\w*|repossess\w*"
                # מנהל 696 · JJJJJJJJ: «lien» רק בהקשר — «Lien Nguyen» הוא שם פרטי נפוץ
                r"|(?:a|the|any|tax|property|place|placing|file|filing|put|putting|register|registering)\s+liens?"
                r"|liens?\s+(?:on|against|upon|over|will|shall|may|can|could|is|was|has|holder)|liens|liened)\b)"),
    ("police", r"(?i:\bpolice\b|\bcriminal\s+(?:charges?|complaint|proceedings?|offen[cs]e)\b)"),
    ("credit", r"(?i:\b(?:credit\s+(?:score|rating|report|record|bureau)s?|blacklist\w*)\b)"),
    ("third_party", r"(?i:\b(?:employers?|your\s+(?:boss|manager|workplace|family|relatives|spouse|wife|husband|"
                    r"partner|parents|mother|father|neighbou?rs|landlord|colleagues|co-?workers|friends|customers|clients))\b)"),
    ("shaming", r"(?i:\b(?:publicly|make\s+(?:this|it)\s+public|publish\s+(?:your|the)\s+(?:name|debt))\b)"),
    ("fees", r"(?i:\b(?:interest(?:\s+rate)?|late\s+(?:fees?|charges?)|penalt(?:y|ies)|surcharges?"
             r"|collection\s+(?:fees?|costs?)|(?:handling|administrative|admin)\s+(?:fees?|charges?)"
             r"|a\s+fine|fines|fined)\b)"),
    ("threat", r"(?i:\bor\s+else\b|\bforced\s+to\b|\bno\s+(?:other\s+)?(?:choice|option)\b|\bconsequences\b"
               r"|\botherwise\s+we\b|\bescalat\w+\b|\bfurther\s+action\b|\byou\s+will\s+regret\b)"),
    ("judgmental", r"(?i:\b(?:you\s+(?:still\s+)?owe|overdue|past[\s\-]due|delinquen\w+|debtors?|dead[\s\-]?beat"
                   r"|in\s+arrears|in\s+default|you\s+(?:ignored|failed\s+to\s+pay)|you(?:'ve|\s+have)\s+ignored"
                   r"|you\s+(?:still\s+)?(?:did\s*n'?t|did\s+not|have\s+not|haven'?t)\s+pa(?:y|id))\b)"),
    ("pressure", r"(?i:\b(?:urgent\w*|immediately|right\s+away|asap|act\s+now|pay\s+now|last\s+chance"
                 r"|without\s+delay|right\s+now|at\s+once|action\s+required"
                 r"|within\s+\d+\s+(?:hours?|minutes?))\b)"),
)
EN_MARKETING_BLACKLIST: tuple[tuple[str, str], ...] = (
    ("marketing", r"(?i:\b(?:special\s+offers?|promo\w*|coupons?|sign\s+up|join\s+(?:now|us)"
                  r"|new\s+(?:products?|services?)|limited\s+time"
                  # מנהל 695: «subscribe» (לא «unsubscribe» — \b), חתימת פלטפורמה («sent via …» = «נשלח באמצעות»)
                  r"|subscribe|vouchers?|(?:sent|delivered|powered)\s+(?:via|using|with|by))\b)"),
    ("discount", r"(?i:\b(?:discounts?|\d+\s*%\s*off|waive\w*|write\s+(?:it\s+)?off|forgiv\w*)\b)"),
)
# מבקר 356 RRR: «צעקה» באותיות גדולות נבדקת על הנוסח **בלי** שם העסק המדויק — «FREE Spirit» הוא שם, לא צעקה.
# מילות הלחץ («דחוף», «!!», 🚨) נבדקות כרגיל גם בתוך השם.
PRESSURE_CAPS = r"\b[A-Z]{4,}\b"
# מנהל 695: גם «ERAN 1201» — שם קו הסיוע בנוסח ער״ן שהמשפטי קבע (§5, חריג ער״ן) אינו צעקה; רק בצירוף המדויק
_OPTOUT_KW = re.compile(r"\b(?:reply|text|send|write|answer)\s+(?:with\s+)?['\"]?STOP\b|\bERAN\s+1201\b"
                        # מנהל 792: נוסח המשפטי 12.12 §2.3 — «ERAN (emotional first aid)»; רק בצירוף המדויק
                        r"|\bERAN(?=\s+\(emotional first aid\))", re.I)
# גבי מנוע (legal 12.12 §3): נוסח ער״ן האנגלי הקבוע — «the payment doesn't matter right now» מוריד לחץ, לא מפעיל
# אותו. פטור רק בצירוף המדויק (כמו ERAN למעלה); «pay right now» וכל «right now» אחר נשארים לחץ.
_EN_CRISIS_CALM = re.compile(r"\bthe\s+payment\s+doesn['’]?t\s+matter\s+right\s+now\b", re.I)
_PRESSURE_NOCAPS = dict(LEGAL_BLACKLIST)["pressure"].replace("|" + PRESSURE_CAPS, "")
# כינויי קניין (חובך/חובכם/חובו/חובותיך) — "חובה" (=חובה, mandatory) לא נחסמת
DEBT_WORD = ("debt_word", r"(?<![\w])(?:ה|ו|ב|ל)?חוב(?:ות(?:י\w*)?|כם|כן|ך|ו|נו)?(?![\w])")
MARKETING_BLACKLIST: tuple[tuple[str, str], ...] = (
    ("marketing", r"מבצע|קופון|הצטרפ\w*|הירשמו|הרשמו|נשלח באמצעות|מוצר חדש|שירות חדש|"
                  r"(?<![\w])חדש(?:ים|ות)?(?![\w])"),
    ("discount", r"הנחה|הנחות|מחילה|נוותר|לוותר על|נמחק את|פטור מ"),
)
# critic 3.6.5 (הכרעת מאיר 7.11.2026): שמות בנקים, אפליקציות תשלום ורשויות חסומים בניסוח — הודעת
# גבייה שמזכירה "בנק לאומי"/"ביט"/"רשות המסים" נראית כהודעה מטעמם (התחזות/פישינג).
# שמרני מול חיובי-שווא: נחסמים **צירופי בנק** ("בנק ירושלים", "בנק מזרחי") ולא מילים כלליות — "ירושלים"
# בכתובת, "מזרחי"/"פפר" כשם משפחה של לקוח, "לאומי" ב"ביטוח לאומי" ו"מביט"/"הביט" (פעלים) מותרים.
# שמות ייחודיים (מזרחי טפחות, אוצר החייל, פאג״י, מרכנתיל, וואן זירו, פייבוקס) נחסמים גם לבד.
# הוצאה לפועל / משטרה / בית משפט כבר חסומים ב-LEGAL_BLACKLIST (enforcement/police/court) — כאן משלימים
# "משטרת", "בית דין" ו"רשות המסים".
# **שם העסק עצמו** (המדויק, כפי שהוגדר) מותר גם אם מכיל מילה מהרשימה ("Pepper Grill", "ביט סטודיו") —
# הוא מוסר מהטקסט לפני הבדיקה הזו בלבד (לא לפני הרשימה המשפטית). אבל שם עסק שמכיל **צירוף מוסד**
# (בנק/רשות — `INSTITUTION`) נחסם כבר בהגדרות (`business_name_violations`), כי זו בדיוק ההתחזות
# שהמבקר הדגים ("בנק לאומי - מחלקת גבייה").
_HEB_BANKS = (r"ה?פועלים|לאומי|דיסקונט|מזרחי|טפחות|ה?בינלאומי|מרכנתיל|ירושלים|יהב|מסד|אוצר החייל|"
              r"פאג[\"״']?י|פועלי אגודת ישראל|ה?דואר|פפר|ישראל|וואן\s?זירו")
INSTITUTION: tuple[tuple[str, str], ...] = (
    ("brand_bank", r"(?<![\w])[מלבו]?ה?בנק[\s\-]+(?:" + _HEB_BANKS + r")(?![\w])"
                   r"|מזרחי[\s\-]+טפחות|אוצר החייל|פאג[\"״']י(?![\w])|פועלי אגודת ישראל|מרכנתיל"
                   r"|ה?בינלאומי הראשון|וואן\s?זירו|פפר\s+(?:בנק|פיי)"
                   r"|(?i:\b(?:bank[\s\-]+(?:hapoalim|leumi|discount|mizrahi|tefahot|jerusalem|yahav|massad|"
                   r"otsar|otzar|pagi|pepper|of\s+israel|of\s+jerusalem)|hapoalim|leumi|mizrahi[\s\-]?tefahot|"
                   r"discount\s+bank|mercantile\s+bank|first\s+international\s+bank|"
                   r"one\s?zero(?:\s+bank)?|pepper\s+bank)\b)"),
    ("brand_authority", r"רשות ה?מי?סים|משטרת|(?<![\w])בית ה?דין|לשכת ההוצאה לפועל"
                        r"|(?i:\b(?:police|tax\s+authority)\b)"),
)
PAYMENT_APPS: tuple[tuple[str, str], ...] = (
    # "ביט" כמילה (גם "בביט"/"לביט"/"וביט"), לא "ביטוח"/"מביט"/"הביט"
    ("brand_payapp", r"(?<![\w])[בלו]?ביט(?![\w])|פיי[\s\-]?בוקס|(?i:\bpay[\s\-]?box\b|\bbit\b|\bpepper\b)"),
)
BRANDS = INSTITUTION + PAYMENT_APPS
# שם שולח (Sender ID, לטיני עד 11 תווים): "BankLeumi"/"PayBox" = התחזות. ללא גבולות מילה (אין רווחים)
_SENDER_BRANDS = re.compile(r"bank|leumi|poalim|discount|mizrahi|tefahot|mercantile|otsar|otzar|"
                            r"yahav|massad|pagi|onezero|paybox|pepper|police|misim|^bit\d*$|^bitpay|"
                            # מבקר 347 KKK: חברות אשראי/תשלום ורשויות — «Isracard», «Visa», «TaxIL», «Gov», «BTL»
                            r"isracard|paypal|mastercard|diners|(?<![a-z])visa(?!ge)|(?<![a-z])amex|"
                            r"(?<![a-z])idf|(?<![a-z])gov(?!in)|(?<![a-z])btl|bituach|(?<![a-z])tax(?!i(?!l))|"
                            r"israelpost|mishtara|tzahal|"
                            # מבקר 348 MMM: תעתיק עברי של רשויות גובות/אוכפות — «Hotzlap», «MasHachnasa», «Arnona»,
                            # «Iriya», «Bituah», «DoarIsrael», «IEC» (חברת החשמל)
                            r"hotz[ae]?lap|hozlap|hotsalap|hachnasa|hahnasa|arnona|(?<![a-z])iriy?a(?![a-z])|(?<![a-z])iriyat|"
                            r"bituah|(?<![a-z])doar(?:israel|$|\d)|(?<![a-z])iec(?![a-z])", re.I)


# critic 167: רשויות שמותרות בגוף הודעה («ביטוח לאומי» בהסבר) אבל לא כ**שם השולח/פותח** («מס הכנסה: שלום…»)
NAME_ONLY_AUTHORITIES = (
    r"מס[\s\-]+(?:ה)?הכנסה|ה?ביטוח[\s\-]+(?:ה)?לאומי|רשות[\s\-]+ה?אכיפה|מע[\"״']מ[\s\-]+ו?מכס|"
    r"(?:אגף|מינהל|רשות)[\s\-]+ה?מכס"
    r"|(?i:\b(?:income\s+tax|national\s+insurance|bituach\s+leumi)\b)"
)


def invisible_chars(text: str) -> bool:
    """critic 167: תווי Cf (zero-width, בקרת כיווניות RLO/LRI…, BOM, soft hyphen) — מה שנבדק ≠ מה שמוצג."""
    return any(unicodedata.category(ch) == "Cf" for ch in text or "")


# מבקר 356 RRR: שם העסק פטור מ-MARKETING_BLACKLIST (מילה כמו «מבצע»/«חדש»/«הנחה» בשם לגיטימי). מה שעדיין
# הופך את השם לפרסומת שפותחת כל SMS: מילת קריאה לפעולה/ויתור — תמיד; מילת מבצע **עם הצעה** (מספר, %, ₪, !, חינם).
_PROMO_ALWAYS = (r"קופון|הצטרפ\w*|הירשמו|הרשמו|נשלח באמצעות|מוצר חדש|שירות חדש|מחילה|נוותר|לוותר על|נמחק את|"
                 r"פטור מ|(?i:\b(?:coupon|promo\s*code|subscribe|sign\s*up|join\s+now)\b)")
_PROMO_WORD = (r"מבצע|הנחה|הנחת|הנחות|(?<![\w])חדש(?:ה|ים|ות)?(?![\w])|"
               r"(?<![\w])(?:ה|ב|ו)?(?:סייל|ספיישל|דיל)(?:ים)?(?![\w])|"
               # מנהל 560 VVV: מחלקת «מחיר/הצעה» — מילה אחת עדיין מותרת («מחיר למשתכן יעוץ», «מחיר טוב שיווק»);
               # רק עם מגביר/מילת מבצע נוספת: «מחיר מבצע», «מחיר מיוחד», «הצעה בלעדית», «מחירי רצפה»
               r"(?<![\w])(?:ה|ב|ו|וה|בה)?(?:מחיר|מחירי|מחירים|הצעה|הצעת|הצעות)(?![\w])|"
               r"(?i:\b(?:sale|free|discount|promo|deal|offer|price|prices)\b)")
_PROMO_OFFER = r"\d|%|₪|\$|!|חינם|מתנה|(?i:\b(?:off|now)\b)"
# מבקר 357 SSS: צירוף פרסומי בלי ספרה/«!» — שתי מילות מבצע («מבצע הנחה», «מבצע חדש»), מילת מבצע + מגביר
# («הנחה מיוחדת», «מבצעי סוף שנה»), או קריאה לקנייה («קנו עכשיו»). מילת מבצע אחת בשם («מבצע אריזות») — מותרת.
_PROMO_CTA = (r"(?:קנו|קנה|הזמינו|הזמן|רכשו|מהרו|תזמינו|תקנו|תרכשו|הזמיני|קני)[\s\-]+(?:עוד[\s\-]+)?"
              r"(?:עכשיו|היום|מיד|מהר|בזול|ותחסכו|ותרוויחו)"
              # מנהל 560 VVV — מחלקות שהן פרסומת **בפני עצמן** (בלי מילת מבצע):
              # דחיפות: «רק היום», «לזמן מוגבל», «עד גמר המלאי», «אל תפספסו»
              r"|(?<![\w])רק[\s\-]+(?:היום|עכשיו|השבוע|החודש|הלילה|בסופ[\"״']?ש)(?![\w])|לזמן מוגבל|"
              r"עד[\s\-]+(?:גמר|סוף|תום)[\s\-]+ה?מלאי|לפני שנגמר|(?<![\w])אל[\s\-]+ת(?:פספס|חמיצ|חכ)\w*"
              # חינם (בעברית — אין שם עסק שזו קריאתו; «FREE Spirit» באנגלית נשאר מותר)
              r"|(?<![\w])[בו]?חינם(?![\w])|שובר(?:י)?[\s\-]+(?:מתנה|הנחה|קנייה|זיכוי)|"
              # חיסול: «מכירת חיסול», «חיסול מלאי/כללי/מוחלט» (לא «חיסול מזיקים»)
              r"מכיר(?:ת|ות)[\s\-]+(?:חיסול|סוף|ענק)|חיסול[\s\-]+(?:ה)?(?:מלאי|כללי|כולל|מוחלט|סופי|עונה|קולקציה)|"
              # נוסחאות מחיר: «1+1», «קנה 1 קבל 1», «2 ב-100», «הכל ב-10» (לא «24 ב-7», לא «הכל בשקל»)
              r"\d+\s*\+\s*\d+|(?:קנה|קנו|קני)[\s\-]+\S+[\s\-]+(?:קבל|קבלו|קבלי)(?![\w])|"
              r"(?<![\w])\d+[\s\-]*ב[\s\-־]*\d{2,}(?!\d)|(?<![\w])הכל[\s\-]+ב[\s\-־]*(?:\d|חצי)|"
              # אירועי-מכירה בשם: «בלאק פריידי», «Black Friday», «Cyber Monday»
              r"בלאק[\s\-]+פריי?די|סייבר[\s\-]+מאנדיי|(?i:\b(?:black[\s\-]+friday|cyber[\s\-]+monday)\b)|"
              # מילת מבצע באנגלית צועקת (אותיות גדולות): «SALE», «DEAL» — «Sale Engineering» נשאר מותר
              r"\b(?:SALE|SALES|DEAL|DEALS|PROMO|DISCOUNT)\b"
              # מנהל 559 UUU: ציווי-קנייה שאין לו קריאה לגיטימית כשם עסק — תמיד פרסומת («חסלו מלאי», «רוצו לקנות»)
              r"|(?<![\w])(?:חסלו|נצלו|תפסו|רוצו|מהרו|הזדרזו|תזדרזו|מהרי|רוצי)(?![\w])"
              r"|(?i:\b(?:buy|shop|order)\s+(?:now|today)\b|\bhurry\b)")
# מנהל 561 WWW (מבקר 360 — התאמת-יתר: 13/30 בסט מוחזק): מחלקת **תנאי-הצעה** — ביטוי שמתאר את תנאי העסקה
# ולא את העסק עצמו; פרסומת בפני עצמו (בלי מילת מבצע). כל מחלקה מנוסחת כמבנה תחבירי, לא כרשימת דוגמאות:
# הזדמנות+נדירות · הגבלת-זמן/דדליין · «בלי/ללא» + עלות · החזר כספי · מתנה/הטבה «לכל קונה»/«בקנייה מעל» ·
# אידיומים באנגלית (last chance / flash sale / free shipping / today only…).
_PROMO_TERMS = (r"(?<![\w])הזדמנו(?:ת|יות)[\s\-]+"
                r"(?:אחרונ\w*|חד[\s\-]?פעמי\w*|נדיר\w*|של[\s\-]+פעם|שלא[\s\-]+תחזור|בלעדי\w*)"
                # הגבלת זמן: «מוגבל ל-24 שעות», «48 שעות בלבד», «72 שעות אחרונות» (לא «מוקד 24 שעות»)
                r"|מוגב(?:ל|לת|לים|לות)[\s\-]+ל[\s\-־]*(?:\d|שע|יומ|ימ|זמן|כמות|מלאי)"
                r"|\d+[\s\-]*(?:שעות|ימים|דקות|שעה|יום)[\s\-]+(?:בלבד|אחרונ\w*|נותר\w*)"
                # דדליין: «עד חצות», «עד מחר», «עד מוצ"ש», «עד סוף היום/השבוע» (לא «עד הבית»)
                r"|(?<![\w])רק[\s\-]+עד(?![\w])"
                r"|(?<![\w])עד[\s\-]+(?:חצות|מחר|הערב|הלילה|מוצ[\"״']?ש|מוצאי[\s\-]+שבת|ה?שעה[\s\-]+\d|"
                r"סוף[\s\-]+ה(?:יום|שבוע|חודש|ערב))(?![\w])"
                # «בלי/ללא» + עלות: «בלי מע"מ», «תשלומים ללא ריבית», «ללא דמי משלוח» (לא «ללא גבולות הפקות»)
                r"|(?<![\w])(?:בלי|ללא|אפס)[\s\-]+(?:מע[\"״']?מ|ריבית|עמל(?:ה|ות)|דמי[\s\-]+\w+|התחייבות|מקדמה|"
                r"תוספת[\s\-]+(?:מחיר|תשלום)|תשלום[\s\-]+נוסף|עלות)(?![\w])"
                # החזר כספי: «החזר כספי מלא», «כסף בחזרה» (לא «החזר מס יועצים»)
                r"|החזר[\s\-]+(?:ה)?כספי|כסף[\s\-]+בחזרה|(?:100|מאה)[\s\-]*%?[\s\-]*(?:אחריות|שביעות)"
                # הטבה לפי קנייה: «מתנה לכל קונה», «בכל הזמנה», «בקנייה מעל 200» (לא «כל קונה יועצים»)
                r"|(?<![\w])(?:ל|ב|עם[\s\-]+)כל[\s\-]+ה?(?:קונה|קונים|רוכש\w*|מזמי\w*|לקוח\w*|נרש\w*|קני(?:י)?ה|"
                r"רכישה|הזמנה)(?![\w])|(?<![\w])ב(?:קני(?:י)?ה|רכישה|הזמנה|קנית)[\s\-]+(?:מעל|של|ב|מ)"
                # אנגלית: אידיומים של מבצע (לא «Last Mile», «Flash Studio», «Free Lancers», «Limited Edition»)
                r"|(?i:\b(?:last[\s\-]+chance|final[\s\-]+sale|flash[\s\-]+(?:sale|deal|offer)|today[\s\-]+only|"
                r"limited[\s\-]+(?:time|offer|stock|quantit\w*)|while[\s\-]+(?:supplies|stocks?)[\s\-]+last|"
                r"act[\s\-]+fast|don['’]?t[\s\-]+miss|free[\s\-]+(?:shipping|delivery|gift|trial|returns|"
                r"consultation|installation|sample)|money[\s\-]+back|no[\s\-]+(?:vat|interest|fees?)|"
                r"(?:\d+\s*%|half)[\s\-]+off)\b)")
# מנהל 559 UUU (שארית SSS — משפחת «רשימת מילים»): במקום מילים בודדות — **מחלקות** עם כל הנטיות
# (זכר/נקבה/רבים, ה-הידיעה): תואר-הייפ (מטורף/ענקית/מדהים/לוהט…) ומילת-זמן-מבצעית (השבוע/החודש/היום/לזמן מוגבל).
# הכלל עצמו נשאר מבני: רק **יחד עם** מילת מבצע — «ענק הבנייה»/«בית מיוחד» (בלי מילת מבצע) מותרים.
_ADJ_SFX = r"(?:ה|ת|י|ית|ים|ות|יים|יות)?"
_PROMO_INTENS = (r"(?<![\w])ה?(?:מיוחד|בלעדי|ענק|ענקי|מטורף|מטורפ|משוגע|מדהים|אדיר|לוהט|מטריף|מטריפ|הורס|"
                 r"שווה|שוו|חם|חמ|פצצה|פצצת|מושלם|בטירוף|מטורפים|קטלני|קטלנ|היסטורי|ענקיות|ענקיים|"
                 # מנהל 560 VVV: אחרון/מיוחד-מחיר/זול/רצפה/חצי + חג/עונה לא-מיודעים (רק עם מילת מבצע)
                 r"אחרון|אחרונ|זול|נמוך|נמוכ|רצפה|חצי|מנצח|חג|חגי|חגים|ראש השנה|פסח|סוכות|חנוכה|פורים|"
                 r"קיץ|חורף|אביב|סתיו|"
                 # מנהל 561 WWW: תואר-מחיר («מחיר היכרות/השקה/עלות») — רק עם מילת מבצע («השקה מערכות» מותר)
                 r"היכרות|הכרות|השקה|עלות|מבצעי|חד[\s\-]?פעמי)"
                 + _ADJ_SFX + r"(?![\w])"
                 r"|סוף[\s\-]+ה?(?:שנה|עונה|שבוע)|חיסול|לזמן מוגבל|לפני שנגמר|עד גמר המלאי|"
                 r"(?<![\w])(?:ה|לה|של ה)(?:שבוע|חודש|יום|לילה|סופ[\"״']?ש|חג|קיץ|חורף|שנה)(?![\w])|"
                 r"(?<![\w])ש?לא[\s\-]+(?:תאמינו|תאמין|יאמן|ייאמן|יחזור|יחזרו|היה|היו|תמצאו|נראה|נראו)(?![\w])|"
                 r"(?<![\w])הכי[\s\-]+\w+|ל?חברי[\s\-]+ה?מועדון|(?<![\w])ל(?:חברים|מנויים|לקוחות)(?![\w])|"
                 r"(?i:\b(?:special|mega|super|hot|best|lowest|big|great|limited|exclusive|clearance|crazy|huge|amazing|"
                 r"(?:of\s+the|this)\s+(?:week|day|month)|weekend|today)\b)")
# אותיות גדולות בשם מותרות (מותג), אבל לא מילות לחץ באנגלית
_NAME_PRESSURE = (r"(?i:\b(?:pay[\s\-_]*(?:now|today|immediately)|act[\s\-_]*now|urgent|asap|final\s+notice|"
                  r"warning|alert|action\s+required|immediately|overdue)\b)")


def _promo_count(name: str) -> int:
    pf = _PROMO_WORD.translate(_FINALS)
    return max((max(len(re.findall(_PROMO_WORD, v)), len(re.findall(pf, v.translate(_FINALS))))
                for v in _variants(name)), default=0)


# מנהל 560: «הצעת מחיר» הוא צירוף אחד (שירות — «הצעות מחיר בע"מ»), לא שתי מילות מבצע
_QUOTE_PHRASE = re.compile(r"(?<![\w])(הצע(?:ה|ת|ות))[\s\-]+(ה?מחיר(?:ים)?)(?![\w])")


def _promo_name(name: str) -> bool:
    name = _QUOTE_PHRASE.sub(r"\1_\2", name)
    if _hit(_PROMO_ALWAYS, name) or _hit(_PROMO_CTA, name) or _hit(_PROMO_TERMS, name):
        return True
    if not _hit(_PROMO_WORD, name):
        return False
    return _hit(_PROMO_OFFER, name) or _hit(_PROMO_INTENS, name) or _promo_count(name) >= 2


# מנהל 565 (הכרעת Grok על XXX): מסווג שם-ההצעה **מוקפא** — לא מרחיבים מחלקות. שם שסומן כפרסומי ("marketing")
# אינו חסימה שקטה אלא דורש אישור חד-פעמי מפורש של בעל העסק (`settings_api.PROMO_ACK_KEY`). שיעור ההחטאה הנמדד
# (סט מוחזק 361: 20/30) הוא מגבלה ידועה ומוצהרת ב-STATUS. ויתור/מחילה על חוב בשם העסק — לא ניתן לאישור (טענה
# מטעה על החוב, לא פרסומת).
PROMO_ACKABLE = "marketing"
_NAME_WAIVER = r"מחילה|נוותר|לוותר על|נמחק את|פטור מ|נשלח באמצעות"


def promo_business_name(name: str) -> bool:
    """המסווג הקיים (מוקפא) — האם שם העסק נראה כפרסומת. שימוש: שער האישור החד-פעמי."""
    return _promo_name(name or "")


def business_name_violations(name: str) -> list[str]:
    """שם העסק (בהגדרות): צירוף בנק/רשות ⇒ חסום (התחזות). אפליקציות תשלום בשם העסק — מותרות."""
    out = [n for n, pat in INSTITUTION if re.search(pat, name or "")]
    if _promo_name(name or ""):
        out.append("marketing")
        if _hit(_NAME_WAIVER, name or ""):
            out.append("waiver_claim")   # מנהל 565: לא ניתן לאישור
    if _hit(_NAME_PRESSURE, name or ""):
        out.append("pressure")
    if "brand_authority" not in out and re.search(NAME_ONLY_AUTHORITIES, name or ""):
        out.append("brand_authority")
    if invisible_chars(name):
        out.append("invisible_chars")
    return out


# מבקר 347 III: מילה אסורה באותיות מופרדות («ת ב י ע ה», «ד ח ו ף») או עם מקף/נקודה בתוך המילה («תבי-עה»)
_SPACED_RUN = re.compile(r"(?<!\S)\w(?:[\s.\-_]+\w(?!\w)){1,}")
_INWORD_SEP = re.compile(r"(?<=\w)[\-._\u05be](?=\w)")
# מבקר 347 JJJ: דומיין בלי www/http («x.co») — בטלפון הוא קישור לחיץ
BARE_DOMAIN = re.compile(r"(?i)(?<![\w.@])[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.(?:co\.il|org\.il|com|net|org|info|io|"
                         r"me|ly|il|co|biz|app|xyz|link|site|online|shop|store|to|gl|cc|tv|ai|dev|us|uk|ru|de)(?![\w])")


# מבקר 480 PPPPPPPPP: הרשימה למעלה סגורה וחלקית («noga.live», «.club», «.pro», «pay.page» עברו), וטלפון
# הופך לקישור כל סיומת של IANA. לכן: כל «תווית.תווית» שאחת התוויות שאחרי הראשונה היא סיומת IANA
# (app/tlds.py) ⇒ דומיין חשוף. «Dr.Cohen» / «St.Tropez» — לא סיומות ⇒ לא נתפסים.
_DOTTED = re.compile(r"(?i)(?<![\w.@])[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+(?![\w])")


def has_bare_domain(text: str) -> bool:
    """דומיין בלי www / http בתוך טקסט — הרשימה ההיסטורית (BARE_DOMAIN) או כל סיומת IANA."""
    from .tlds import IANA_TLDS
    if BARE_DOMAIN.search(text or ""):
        return True
    return any(lab.lower() in IANA_TLDS
               for m in _DOTTED.finditer(text or "") for lab in m.group(0).split(".")[1:])


def despaced_variants(name: str) -> list[str]:
    """עותקים «מכווצים» של שם: רצף אותיות בודדות מחובר, מפרידים בתוך מילה מוסרים. רק לבדיקה — מחמיר, לא מקל."""
    a = _SPACED_RUN.sub(lambda m: re.sub(r"[\s.\-_]+", "", m.group(0)), name or "")
    b = _INWORD_SEP.sub("", a)
    return [v for v in dict.fromkeys((a, b)) if v != name]


def business_name_evasions(name: str) -> list[str]:
    """מבקר 347: עקיפות של מסנן הניסוח בשם העסק — אותיות מופרדות / מקף בתוך מילה (III), דומיין חשוף (JJJ)."""
    out: list[str] = []
    for v in despaced_variants(name):
        out += [n for n, pat in LEGAL_BLACKLIST if _hit(pat, v) and n not in out]
    if has_bare_domain(_qnorm(skeleton(name or ""))) or has_bare_domain(name or ""):
        out.append("foreign_link")
    return out


# הכרעת Grok 5.12: שם השולח = העסק (הנושה), לא הפלטפורמה. «Gabi»/«GabiApp» כשם שולח = החייב חושב שגבי היא
# הגובה (הטעיה לגבי זהות הנושה; וגם המסגור «גבייה עבור אחר», ע״א 5502/16). עסק ששמו מכיל Gabi (GabiCafe) — מותר.
_PLATFORM_SENDER = re.compile(r"^(?:gabi|gabiapp|gabipay|gabiil|gabiinfo|gabisms|gabibot)$", re.I)


def sender_id_violations(sender: str) -> list[str]:
    out = ["brand_sender"] if sender and _SENDER_BRANDS.search(sender) else []
    if sender and _PLATFORM_SENDER.match(sender.replace(" ", "")):
        out.append("platform_sender")
    return out


_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
SMS_SEGMENT = 67
SMS_TEMPLATE_MAX = 201      # תזכורות יזומות (§3.1 סעיף 6)
SMS_REPLY_MAX = 268         # תשובות בשיחה — עד 4 מקטעים


@dataclass(frozen=True)
class Rules:
    business: str
    payment_link: str = ""
    unsubscribe_url: str = ""
    channel: str = "sms"
    allow_debt_word: bool = True     # False בתזכורת 1–2 (§3.1 סעיף 4)
    allow_discount: bool = False     # רק הנחה שבעל העסק אישר על החשבונית עצמה
    max_sms_chars: int = SMS_REPLY_MAX
    subject: str = ""                # במייל: שם העסק בנושא = "בתחילת ההודעה"
    own_name: str = ""               # שם העסק המדויק שמותר גם אם מכיל מותג (ברירת מחדל: business)
    # מנהל 565 (מבקר 363 · AAAA): מספרי המסמכים כפי שהוצגו — מזהה מהמקור («ORDER-12», «SALES-001») אינו צעקה.
    # הפטור הוא מבדיקת האותיות-הגדולות בלבד; מילת לחץ באנגלית במספר («URGENT-1», «PAYNOW») עדיין חוסמת.
    doc_numbers: tuple[str, ...] = ()


def sms_units(text: str) -> int:
    """אורך ה-SMS ביחידות UTF-16 — כמו שהספק סופר (integrations.sms.sms_segments). מבקר 297: המסנן ספר תווים,
    ואימוג'י (מחוץ ל-BMP) = 2 יחידות ⇒ תשובה של 266 «תווים» עם 7 אימוג'י = 273 יחידות = 5 מקטעים ⇒ עברה את
    האישור ונדחתה רק בשליחה. כל התקרות (SMS_TEMPLATE_MAX / SMS_REPLY_MAX) נמדדות ביחידות האלה."""
    return sum(2 if ord(c) > 0xFFFF else 1 for c in text)


def sms_segments(text: str) -> int:
    n = sms_units(text)
    return 1 if n <= 70 else -(-n // SMS_SEGMENT)


# אותיות סופיות (גבי שיווק 15.11): דפוס שנכתב «דחוף»/«קופון»/«עורך» לא תפס «דחופה»/«קופונים»/«עורכי»
# ולהפך. מנרמלים סופיות גם בטקסט וגם בדפוס ובודקים בנוסף לבדיקה המקורית — רק מחמיר, לא מקל.
_FINALS = str.maketrans("ךםןףץ", "כמנפצ")


# מנהל 283: וריאנטי גרשיים/גרש וסימנים בלתי-נראים עקפו את המעקה היוצא. «נעביר להוצל״פ» (גרשיים עבריים — הכתיב
# התקני!) לא נחסם כי הדפוס הכיר רק `"`; «נפנה לעו”ד» (מרכאות חכמות — פלט נפוץ של LLM), «עו„ד», «עו″ד», «עו׳׳ד»,
# «עו''ד», «עו’ד», ניקוד («הוֹצָאָה לַפֹּועַל»), מקף עברי («עורך־דין») ותו רוחב-אפס בתוך מילה — כולם עברו.
# מנרמלים לעותק נוסף ובודקים **בנוסף** למקור — רק מחמיר, לא מקל.
_NIKUD = re.compile("[\u0591-\u05BD\u05BF-\u05C7]")
_INVIS = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
_QUOTES = str.maketrans({"״": '"', "”": '"', "“": '"', "„": '"', "‟": '"', "″": '"', "＂": '"', "«": '"', "»": '"',
                         "׳": "'", "’": "'", "‘": "'", "′": "'", "‚": "'", "‛": "'", "＇": "'", "`": "'",
                         "\u05be": "-", "–": "-", "—": "-", "‐": "-", "‑": "-"})


def _qnorm(t: str) -> str:
    t = _INVIS.sub("", _NIKUD.sub("", t)).translate(_QUOTES)
    return t.replace("''", '"')


def _variants(t: str) -> tuple[str, ...]:
    n = _qnorm(t)
    k = _qnorm(skeleton(t))   # מנהל 284: «！！», «‼», «ＵＲＧＥＮＴ», «ВDI», «Ваnk Lеumi»
    return tuple(dict.fromkeys((t, n, k)))


def _hit(pat: str, t: str) -> bool:
    pf = pat.translate(_FINALS)
    return any(re.search(pat, v) or re.search(pf, v.translate(_FINALS)) for v in _variants(t))


def _qhit(pat: str, t: str) -> bool:
    """מותגים: אותה בדיקה כמו קודם (בלי נרמול סופיות), גם על העותק המנורמל-גרשיים."""
    return any(re.search(pat, v) for v in _variants(t))


def violations(text: str, r: Rules) -> list[str]:
    out: list[str] = []
    # הרשימות השחורות נבדקות על הטקסט בלי הקישורים: קוד אקראי בקישור ("…/p/XKQZWbt") אינו
    # "צעקה" ו-"BDI" בתוך טוקן אינו אשראי. (באג שנתפס כבדיקה מהבהבת: 0.26% מהקודים נחסמו.)
    # הקישורים עצמם נבדקים בנפרד מול רשימת המותרים.
    prose = _URL.sub(" ", text)
    own = r.own_name or r.business
    branded = prose.replace(own, " ") if own else prose
    for name, pat in LEGAL_BLACKLIST:
        if name == "pressure":
            # משפט 8.12 §5 תנאי 3: «Reply STOP to opt out» היא הוראת ההסרה הנדרשת — לא צעקה
            prose_p, branded_p = _OPTOUT_KW.sub(" ", prose), _OPTOUT_KW.sub(" ", branded)
        if name == "pressure" and not (own or r.doc_numbers):
            if _hit(pat, prose_p):
                out.append(name)
        elif name == "pressure":
            # מבקר 356 RRR: אותיות גדולות בשם העסק המדויק אינן צעקה; מנהל 565 AAAA: גם לא במספר המסמך
            caps = branded_p
            for n in sorted((n for n in r.doc_numbers if n), key=len, reverse=True):
                caps = caps.replace(n, " ")
            if _hit(_PRESSURE_NOCAPS, prose_p) or _hit(PRESSURE_CAPS, caps) or \
                    any(n and _hit(_NAME_PRESSURE, n) for n in r.doc_numbers):
                out.append(name)
        elif _hit(pat, prose):
            out.append(name)
    for name, pat in EN_LEGAL_BLACKLIST:
        if name not in out and _hit(pat, _EN_CRISIS_CALM.sub(" ", branded) if name == "pressure" else branded):
            out.append(name)
    for name, pat in EN_MARKETING_BLACKLIST:
        if name == "discount" and r.allow_discount:
            continue
        if _hit(pat, branded):
            out.append(name)
    for name, pat in BRANDS:
        if _qhit(pat, branded):
            out.append(name)
    if not r.allow_debt_word and _hit(DEBT_WORD[1], prose):
        out.append(DEBT_WORD[0])
    for name, pat in MARKETING_BLACKLIST:
        if name == "discount" and r.allow_discount:
            continue
        # מבקר 356 RRR: שם העסק המדויק («מבצע אריזות», «דור חדש», «הנחה פלוס») אינו פרסומת — נבדק בנוסח בלעדיו.
        # שם שהוא עצמו הצעה («מבצע 50%!», «קופון») נחסם כבר בהגדרות (`business_name_violations` → promo).
        if _hit(pat, branded):
            out.append(name)
    allowed = {u.rstrip(".,)") for u in (r.payment_link, r.unsubscribe_url) if u}
    for m in _URL.finditer(text):
        if m.group(0).rstrip(".,)") not in allowed:
            out.append("foreign_link")
            break
    in_subject = r.channel == "email" and r.business and r.business in r.subject
    if r.business and not in_subject and not text.lstrip().startswith(r.business):
        out.append("no_business_first")
    if r.channel == "sms" and sms_units(text) > r.max_sms_chars:
        out.append("sms_too_long")
    return out


# critic 165: סימון ב-messages.payload להודעה נכנסת של צד שלישי («מספר שגוי», גם ככוונה משנית ליד הסרה/גיל).
# נכתב ב-inbox.handle_customer ונקרא ב-service.customer_data_export (תוכן הזר לא נמסר בבקשת עיון).
THIRD_PARTY_PAYLOAD = '{"third_party": "wrong_person"}'
