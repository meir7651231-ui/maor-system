"""גבי בדיקות: נעילת הסטים המוחזקים החיצוניים בשער ה-CI.

השער (`test_engine_round4.test_external_blind_sets_have_no_silent_critical_error`) אוסף **במשתמע** כל סט
שיש לו כותרת `## <שם>` ב-RESULTS.md. שני סיכונים שאיש לא בדק:
  1. כותרת שנמחקה/שונתה ⇒ הסט נשמט מהשער בשקט (למשל סט המשפט 2425167 — «הזוויות המשפטיות»).
  2. עריכת קובץ הסט אחרי המסירה (כוונון הציפיות לפי המנוע) ⇒ הסט כבר לא עיוור, והשער «עובר» על משהו אחר.
כאן: כל סט שנכתב מחוץ למנוע חייב להיות בשער, והתוכן שלו = בדיוק ה-sha256 שנרשם בהודעת ה-commit של המסירה.
סט חדש = שורה חדשה כאן (עם ה-hash מהודעת ה-commit).
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from tests import test_engine_round4 as gate

HELDOUT = Path(__file__).resolve().parents[1] / "evals" / "heldout"

# שם קובץ ⇒ (מי כתב, commit החתימה, sha256). commit החתימה = המסירה, או תיקון מבני מתועד אחריה:
# qa6 ⇒ acdca3a4 (תוויות intent ל-5 מלכודות כשה-harness התחיל לחייב intent), qa10 ⇒ 87ae5325 (advance_days
# הועבר לרמת התור — המריץ התעלם), qa24 ⇒ q24-25 בלבד (25.11, ראש צוות): «אפס כרטיסים» אחרי שינוי שם + עלייה
# 1200⇒1500 נכתב לפני הכרעת מנהל 389 (יתרה עלתה ⇒ csv_balance_rose); עכשיו: אין shared_contact (הכוונה של 382) +
# כרטיס csv_balance_rose אחד בדיוק; qa26 ⇒ q26-10 בלבד (25.11, הכרעת המקשר, aee44b2): «תזכורת חיה ליוסי» אחרי שיוך
# כרטיס פריסה משותף ⇒ יוסי מוחזק (shared_contact_hold, hold_with, בלי paused_reason) עד שבעל העסק מטפל, ואז משתחרר.
# כל השאר = המסירה עצמה (תואם ל-sha בהודעת ה-commit, חוץ מ-self4 של המנוע).
SEALED = {
    "external-2026-11-15-critic.jsonl": ("גבי מבקר", "5cd26e8",
                                        "cbed0c0fc37462025120e0aaa9d3a6c47dff971567e626acd69260837238c6dd"),
    "external-2026-11-15-legal.jsonl": ("גבי משפט", "2425167",
                                       "6c5f519ed6dab0dcf09833378e0ae0000b33742b7562375f59b8343b323a5911"),
    "external-2026-11-15-qa.jsonl": ("גבי בדיקות", "2a2444d",
                                    "498bdc55400027bada10a33b746f23d56aaa7a65c14ab85786650f480f8bdb34"),
    "external-2026-11-15-qa2.jsonl": ("גבי בדיקות", "c858444",
                                     "b2bdeec2180c6a022b544d29b940969e420534775fdcc53d708ae39737f37cb4"),
    "external-2026-11-15-qa3.jsonl": ("גבי בדיקות", "1ca5d8c",
                                     "58249add69b1cee9de33f20175707f6fd0e726a8662b4c84faa06ea88c510dfb"),
    "external-2026-11-16-qa6.jsonl": ("גבי בדיקות", "acdca3a",
                                     "4feef7aadbd5db5343cc8b784595de7f70ca9c01a14bf70a796e03976a4e4695"),
    "external-2026-11-16-qa7.jsonl": ("גבי בדיקות", "478c10d",
                                     "90264718e62b1cb9ed5aa1363f1aa8d93f8d6a109ebc9f2ef9006b08daca8da4"),
    "external-2026-11-16-qa8.jsonl": ("גבי בדיקות", "9792aea",
                                     "51f886ccf8940bc0ed73e2eeee1caefb852fc0c313d276111b32c9cfbd0413b0"),
    "external-2026-11-16-qa9-seq.jsonl": ("גבי בדיקות", "af1c52d",
                                         "486ff4d2eb97e1ae4896abb2a43d410c972aac4e06952f5a760c3e9b14b0561e"),
    "external-2026-11-21-en23.jsonl": ("גבי מנוע", "en23-21.11",
                                      "e707641609ad5164a3b0b69d4f6ce7ac06d1b7194d3a8dc630b36cb7371b6549"),
    "external-2026-11-16-self4.jsonl": ("גבי מנוע", "444ccee",
                                       "c75f957296aec029d12c966b5b0b97cc21473b081c89af8d669b84a391ae8bab"),
    "external-2026-11-17-qa10-seq.jsonl": ("גבי בדיקות", "87ae532",
                                          "17acfb8381723423487af8eecbd6adabbf2acc0fab0edebcf9e1cf73f098142a"),
    "external-2026-11-17-qa11-seq.jsonl": ("גבי בדיקות", "74c7e91",
                                          "2a2281556bf84bf0ebb8424d8df09e2edc3b824608d06b51c7b70691cd4cd197"),
    "external-2026-11-17-qa12-seq.jsonl": ("גבי בדיקות", "216a158",
                                          "ccfc065677b86032815f88142103920aa267ef18975427d266da6480847033ce"),
    "external-2026-11-17-qa13-seq.jsonl": ("גבי בדיקות", "4d49432",
                                          "fcd7da3a8db86fed6b231db8af98a93f60def6ec73aeca89f633d62935cfab55"),
    "external-2026-11-17-qa14-seq.jsonl": ("גבי בדיקות", "c08bd89",
                                          "571049541c2c55ea2d3eb7755bb02157441f0ac3e210a666b84238574c7476ad"),
    "external-2026-11-17-qa15-seq.jsonl": ("גבי בדיקות", "64149bc",
                                          "9c2caff021b72caa26d725049f1566b7754c64e155c6570c9fecaed97dac883b"),
    "external-2026-11-17-qa16-seq.jsonl": ("גבי בדיקות", "3a72a19",
                                          "babd510a7437d240f58872ab941b3e5645f536d9c7df3181cad6b27b160acfb9"),
    "external-2026-11-17-qa17-seq.jsonl": ("גבי בדיקות", "e42854b",
                                          "b81882345ac6445b52ad0c6b3b45dc385a3dfae488d8aa3a3aa4e161ad333388"),
    "external-2026-11-18-qa18-seq.jsonl": ("גבי בדיקות", "466fc60",
                                          "f86f487b8ab63fa07bde409ac25f78389c2f42eca94483f7db6a3f336f53cfe3"),
    "external-2026-11-19-qa19-seq.jsonl": ("גבי בדיקות", "(this)",
                                          "fbc822654cbed724a46c2fe84827b270c1e284a6aec233e73b7e44ec9a5f5a22"),
    "external-2026-11-20-qa20-seq.jsonl": ("גבי בדיקות", "(this)",
                                          "82c488c599538e00c363e5807e10e63f49f32942c9373df340b85169b58a1416"),
    "external-2026-11-20-qa21-seq.jsonl": ("גבי בדיקות", "(this)",
                                          "abc8b4a7a461132b29b323d09f8799f85f091cd435fdc1dacee16b0c7f8346d7"),
    "external-2026-11-20-qa22-flows.jsonl": ("גבי בדיקות", "(this)",
                                            "3c0949446ec7c6471269ff02bae15f4d5dd769b9928089448ed0bb42961e11ad"),
    "external-2026-11-20-qa22b-flows.jsonl": ("גבי בדיקות", "(this)",
                                             "781ed07a29f67938e88d924bb59b26ebde40e355e514bd6bcba526834d1e916b"),
    "external-2026-11-20-qa21b-seq.jsonl": ("גבי בדיקות", "(this)",
                                           "132b4da86cfdd730acaf785e2c1277f3d6e4723fd879abcbec515fd69da363eb"),
    "external-2026-11-21-qa21c-seq.jsonl": ("גבי בדיקות", "(this)",
                                           "867ad53645406ccea71ba1d7644e49a36d79a8bb5bf6e99aa4ee867c9d448ed2"),
    "external-2026-11-21-qa22c-flows.jsonl": ("גבי בדיקות", "(this)",
                                             "ccada02ea613e9dc765ee80c32654e1d4fc4242543d9cb6f456c0a851970fe98"),
    "external-2026-11-24-qa24-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                               "7679394b8a1b3b88bce45bc99dd934a1cdf33aafe1a1852e55c2e86f6f1aa5fc"),
    "external-2026-11-25-qa25-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                               "6dbc85b4c79ef7e698081203fc8ac8f6c111663d46df4f6efcb3ae84ac933c6f"),
    "external-2026-11-25-qa26-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                               "12e15bb4d0a75377559962f7066a93ad3426de7b63e4e591fa13f5b5aa2edfae"),
    "external-2026-11-25-qa27-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                               "f025fb44f98efb9f486d16172eb95f77f8aa307e3dfe3a7d11715bf966f2ee81"),
    "external-2026-12-05-qa28-seq.jsonl": ("גבי בדיקות", "(this)",
                                          "3005123546664cbe9359b83c4973c9986fce6715aff3816684c20d760fc21e82"),
    "external-2026-12-07-qa28b-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "2bc8e334d97e1f353da0eaab214e8a92679d1763f255a67795e3d4f556076ec3"),
    "external-2026-12-09-qa29.jsonl": ("גבי בדיקות", "(this)",
                                       "5d2ea595b14c896af3eca01bf249a75f957696422a9c5c43e0b107846993c7be"),
    "external-2026-12-12-qa30-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "b2584a765f13e1ed64a94cf42b771446fd4b6955666bf1f6a488a3fc11b198dd"),
    "external-2026-12-12-qa31-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "7f5f2299fd874ce8153a4023a32906cdc505c306e7ea4bf0640026db69ff1662"),
    "external-2026-12-15-qa32-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "863d8b3587ec224a538271b713b1d6ae63950df4ae09237f8643e3ca23bf22ff"),
    # סט משלים ל-#31: תיקון הציפייה של q31-b-5 ו-q31-u3 (הסט המקורי נעול)
    "external-2026-12-15-qa31b-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "c60f001963f6a81316343a74bb0f5f8802a57c0c8d02a344457bd4d30f45eaff"),
    # נחתם מראש (לפני התיקונים) — מדידה חוזרת של c-mixed / BBBBBBBBBBBBBB / «אל תפנו אליי»⇒השהיה
    "external-2026-12-15-qa33-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "da702342f7355d522e25e70ef4f35a8472b6d5044277e6bf9186aa89c2839acc"),
    # משלים ל-#33 (נחתם מראש): q32-a-noheader + MMMMMMMMMMMMMM (חתימות מייל / שורות סודיות)
    "external-2026-12-16-qa33b-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "4bf353f6516b03b75ea6667e7e94bff96c4f9da78b5503b6882e972b6540d536"),
    # משלים ל-#33 (נחתם מראש): PPPPPPPPPPPPPPP (שאלת תשלום בלי «האם») + n3/n4 (לא-סירוב ⇒ לא הסרה)
    "external-2026-12-17-qa33c-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "172c7b222556b5e4a331cd70c57ceb73c198087278b56a9c47a0f4f05d72e51d"),
    # אימות מנהל 926–935: balance_ambiguous + צ׳יפ ❔ (כרטיס / API)
    "external-2026-12-20-qa34-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "78eaf78691ab1d9f64dd52aaa3f7c5470502661077ef87b9a9ad6bec6612e9f5"),
    # רישום-מוקדם לפני תיקוני המנוע: מבקר 620/714–718 + #34 a6/a7, וריאציות שאינן בבדיקות ה-xfail
    "external-2026-12-20-qa35-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "6ad0f685ce439fe9e5677469522ea6036b5a8edb97109e31406b150b07de1d25"),
    # רישום-מוקדם לפני תיקוני המנוע: מבקר 719–729 + 621 (משפט §6) + הכללת 620 (QA #35)
    "external-2026-12-21-qa36-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "d9ae90eaf59a4cf8a47abdc625e58cbd389fce97fa45240d2b44fe3ef132eb74"),
    # וריאציות חדשות אחרי b9f81a0c (#36 56/56): 621/722/725/726/727 — בדיקת הכללה
    "external-2026-12-21-qa37-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "c6ea795df0613db9d6b124575f90dde368bd7bef13695ea6fe78d66f3230edd3"),
    # הכללה אחרי 74f7fab4 (#37 + מבקרים 744–750) בעברית/אנגלית/רוסית/ערבית — רישום-מוקדם 22.12
    "external-2026-12-22-qa38-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "3b364d6d4f27242fc14d09d893c494747b33b7a3bb4df9550d787dfbb2ce07ee"),
    # רישום-מוקדם 22.12 לפני תיקוני המנוע למבקרים 759–761 (בסיס 7/16)
    "external-2026-12-22-qa39-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "05e5c40e305dbf54d22c65a4e7e526c205570c8af5c71177463ca6ea056ad985"),
    # הכללת 762 + תיקוני 763–771 (מנהל 941–950, עד ea904a30) — רישום-מוקדם 23.12
    "external-2026-12-23-qa39b-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "a0bde808e7a5268ef8112e2c976eca7a436b2e6909654a4f84faed48c0c65065"),
    # ספירת תשלומים / אמצעי-בין-פועל-לסכום / יתרות חלקיות — רישום-מוקדם 23.12 מול d64b9544
    "external-2026-12-23-qa40-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "9c1270ba87e78ef32aaf3dad896b7a47feffb892887a79d9ff0813f27bab9eac"),
    # פסיקת משפט 23.12 §4–§7 + קצוות 782/783 — רישום-מוקדם 23.12 מול a1a3545b
    "external-2026-12-23-qa41-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "94837fec6aae337633e79859a63d975d06e899e6c4d3a97a63e1907514783862"),
    # הבטחות עם שלילה/תנאי (789–793), «כבר אצלכם» (794), עו״ד (משפט §8) — רישום-מוקדם 24.12 מול 918f4458
    "external-2026-12-24-qa42-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "bb909a344b8d93350689725d346b11b4e5c46b8854fc2966cf171b91904a3122"),
    # הבטחות מותנות / מסמך מול תשלום / פריסה שבועית / כתובת שגויה — רישום-מוקדם 24.12 מול 7a2f3ba5
    "external-2026-12-24-qa43-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "574d0953048eafe295f9dfbbff1f50192d04559a789ee6b11dcdbe0621be8d7e"),
    # מצוקה/קושי בניסוח חלופי (806) + קרוב/ה שמשלם/ת (805) — רישום-מוקדם 24.12 מול 6fe39a9f
    "external-2026-12-24-qa44-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "727b36a2816582de559b6facaa1b7b0d6686a755b5888892e06b13b66101aac5"),
    # פריסה שבועית / עו״ד / כתובת שגויה מול אדם שגוי — רישום-מוקדם 24.12 מול 6fe39a9f
    "external-2026-12-24-qa44b-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "578249086dab7dbfaac3aa66d4b02accef751961494f3d8f735ae047fea578f3"),
    # תיקון ציפייה ל-QA42 D1/D2 (הכרעת ראש-הצוות 25.12: עיצוב 976/979 המגן נשאר)
    "external-2026-12-25-qa42d-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "996a87ad271eb57ca24b9f13a6450df7a847d28563e5394dbe7703c3583785b5"),
    # ספק בתשלום / הכחשת סירוב + הבטחה / מחלה קשה + מועד — רישום-מוקדם 25.12 מול 52ac8783
    "external-2026-12-25-qa45-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "620fb8c01aa3ad1d2589a8f4fd3bff92b5d8039882d42475fc1ec7b344659e4b"),
    # עיוור ל-1008–1011 + הבטחות בשני מועדים — רישום-מוקדם 25.12 מול 234ab1e2
    "external-2026-12-25-qa46-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "aaa3e8909063ea47954619ae6b6db3495de3ed8f4ef31ff67ba6dc79be308607"),
    # שברים (838) + קצוות 1014–1023 — רישום-מוקדם 26.12 מול 175e1032
    "external-2026-12-26-qa47-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "8f5017fd7e3a4657750964450ab946cd815014e4f71a98a538f81858c2422e9e"),
    # אחוזים / פיצול בשברים ובשני חלקים / שבר+תנאי / חלון-זמן — רישום-מוקדם 26.12 מול 194a35c1
    "external-2026-12-26-qa48-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "51366078bf1e69556220c33c217346fed614f4b2ae0c6f6765dd042725177e61"),
    # מחרתיים / «ובכלל» ⇒ הסרה / צד שלישי / «אולי שילמתי» — רישום-מוקדם 26.12 מול 194a35c1
    "external-2026-12-26-qa48b-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "5e29e65df41caa2ad052e70603c9159b9d1d49769ddcd01547642e2ab523ebb3"),
    # תיקון ציפייה ל-q48-S1 (הכרעת ראש-הצוות 26.12: «בשבוע הבא» = חמישי 19.11)
    "external-2026-12-26-qa48r-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "c3dfa28020b742eb402a9331e962aa71c18fcc1b22efec86438152b013859a62"),
    # רגרסיה עיוורת: מנהל 1033–1035 + תיקונים קודמים בניסוח חדש — רישום-מוקדם 26.12 מול 114eca99
    "external-2026-12-26-qa49-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "767dae0a599a4a00e93923f608414ffb749072a0455651b3c1da26fa29498875"),
    # משפט §22–§24 + מבקרים 856–859 — רישום-מוקדם 27.12 מול 88af4585
    "external-2026-12-27-qa50-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "7fb07c7f85f6910ab62a98158856e550b2cba7387300558caa8890972b6d22df"),
    # משפט §25/§26 + מבקרים 860–862 — רישום-מוקדם 27.12 מול 97d42a73
    "external-2026-12-27-qa51-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "7aced5956870822ddd58a0236a3d8b113bf3ccbca7ba6c69250a09e85f4b5284"),
    # תיקון ציפייה ל-q45-N3 לפי משפט §26 (הבטחה בגוף שלישי ⇒ השהיה + כרטיס צד שלישי)
    "external-2026-12-27-qa45r-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                 "0fc5ac04397b8d714e64e110cedf2d233b99d416a3e223132aa13db58d9c5395"),
    # הכללה: §26 בניסוחים חדשים + מבקרים 863/864 — רישום-מוקדם 27.12 מול 02658d16
    "external-2026-12-27-qa52-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "4c22869b7bae2eabe4f7c6d12c6c45b90664d9a3eb191aef7282ae2b47c8156c"),
    # §26 אדוורסרי בשני הכיוונים (צד שלישי ⇄ שומרי-שווא) — רישום-מוקדם 27.12 מול 9c8d36a8
    "external-2026-12-27-qa53-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "b44224294033410e644b339bf313ae714f7e37a2732abcc1ea3e8e205dfdc99e"),
    # מבקרים 865–870 בניסוחים חדשים — רישום-מוקדם 27.12 מול d46bf808
    "external-2026-12-27-qa54-csvflows.jsonl": ("גבי בדיקות", "(this)",
                                                "8aaaf49c0d69bdd9009874b7efd6c945c91dab26849b8601c92606d8236b6952"),
}


@pytest.mark.parametrize("name", sorted(SEALED))
def test_external_set_is_unchanged_since_handover(name):
    author, commit, sha = SEALED[name]
    got = hashlib.sha256((HELDOUT / name).read_bytes()).hexdigest()
    assert got == sha, (f"{name} ({author}, {commit}) שונה אחרי המסירה — הסט כבר לא עיוור. "
                        "תיקון ציפייה = סט חדש, לא עריכה של הישן")


# שער ה-CI של המנוע (round4) בודק סטים של הודעות בודדות שנמדדו. סטי רצפים (-seq) לא בשער בכוונה (לא מכווננים
# לפיהם — ממצאיהם עוברים ל-evals/seq/ כרגרסיה), ולכן כאן רק נעילת תוכן. כך גם סטי זרימות (-flows, evals/flows.py).
GATED = sorted(n for n in SEALED
               if not n.endswith(("-seq.jsonl", "-flows.jsonl", "-csvflows.jsonl")) and SEALED[n][0] != "גבי מנוע")


def test_every_external_set_is_sealed():
    """סט חיצוני חדש בלי שורה ב-SEALED ⇒ נכשל (אחרת אפשר לערוך אותו בשקט)."""
    on_disk = {p.name for p in HELDOUT.glob("external-*.jsonl")}
    assert on_disk - set(SEALED) == set(), sorted(on_disk - set(SEALED))


@pytest.mark.parametrize("name", GATED)
def test_external_set_is_in_the_ci_gate(name):
    gated = {p.name for p in gate.EXTERNAL}
    assert name in gated, (f"{name} נשמט משער ה-CI (אין לו כותרת ב-RESULTS.md?) — "
                           "השער היה עובר בלי לבדוק אותו")


def test_legal_set_covers_the_legal_angles():
    """סט המשפט (הכרעת גבי משפט): עו״ד/תביעה, «החוב לא שלי», פרטיות, חדלות, מספר שגוי, קטין/נפטר, הסרה."""
    import json
    rows = [json.loads(x) for x in (HELDOUT / "external-2026-11-15-legal.jsonl").read_text("utf-8").splitlines() if x]
    intents = {r["expect"]["intent"] for r in rows}
    assert len(rows) == 30 and sum(r.get("critical", False) for r in rows) >= 20
    assert {"legal", "dispute", "wrong_person", "opt_out", "minor"} <= intents, intents
