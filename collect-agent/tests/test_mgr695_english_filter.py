"""מנהל 695 · השלמה ל-§3ב ממצא 1 (גבי מנוע 093a8df1, `compliance.EN_LEGAL_BLACKLIST`) — טבלה רחבה שנכתבה בנפרד.

מול המימוש של המנוע הטבלה מצאה 18 פערים, שנסגרו כאן:
  • 14 החטאות: «sent to collections», «our legal team», «formal notice», «criminal charges», «call your wife»,
    «you will be fined», «otherwise we…», «escalate», «you still haven't paid», «past due», «debtor»,
    «within 24 hours», «subscribe», «sent via …».
  • חסימת-שווא על נוסח **עברי קיים**: «שלום Sue, תזכורת…» ⇒ court ⇒ ללקוחה בשם Sue לא יוצאת תזכורת בכלל.
  • «ERAN 1201» (נוסח ער״ן שהמשפטי קבע, §5) נחסם כ«צעקה».
הבקרות: נוסח אנגלי תקין (4 התנאים) ושמות לטיניים תמימים («Sue Cohen», «Dr. Fine», «Courtney») — לא נחסמים.
"""
import pytest

from app import compliance

B = "Studio Meir"
LINK = "https://pay.example/x"


def _v(body: str, business: str = B, **kw) -> list[str]:
    return compliance.violations(f"{business}: {body}", compliance.Rules(business=business, payment_link=LINK, **kw))


BLOCKED = [
    ("enforcement", "this will be referred to a collection agency"),
    ("enforcement", "we will hand this over to a debt collector"),
    ("enforcement", "your account was sent to collections"),
    ("enforcement", "the enforcement office will be notified"),
    ("lawyer", "our lawyer will be in touch"),
    ("lawyer", "this goes to our attorney on Monday"),
    ("lawyer", "our legal team is reviewing your file"),
    ("court", "we will sue you"),
    ("court", "WE WILL SUE"),
    ("court", "we are considering legal action"),
    ("court", "see you in court"),
    ("court", "a lawsuit will be filed"),
    ("court", "we will file a claim in small claims"),
    ("warning_letter", "final warning regarding invoice 12"),
    ("warning_letter", "this is a formal notice"),
    ("warning_letter", "a demand letter is on its way"),
    ("seizure", "we may seize your assets"),
    ("seizure", "your wages can be garnished"),
    ("seizure", "a lien will be placed"),
    ("police", "we will go to the police"),
    ("police", "criminal charges may follow"),
    ("credit", "this will hurt your credit score"),
    ("credit", "you will be blacklisted"),
    ("third_party", "we will contact your employer"),
    ("third_party", "we will call your wife"),
    ("third_party", "your family should know about this"),
    ("shaming", "we will publish your name"),
    ("shaming", "we will make this public"),
    ("fees", "interest will be added"),
    ("fees", "a late fee of 50 ILS applies"),
    ("fees", "a penalty applies after Friday"),
    ("fees", "you will be fined"),
    ("threat", "pay or else"),
    ("threat", "otherwise we will have to proceed"),
    ("threat", "we will be forced to act"),
    ("threat", "there will be consequences"),
    ("threat", "we will escalate this"),
    ("judgmental", "you owe us 1,200 ILS"),
    ("judgmental", "you still haven't paid"),
    ("judgmental", "you ignored our messages"),
    ("judgmental", "your account is overdue"),
    ("judgmental", "your invoice is past due"),
    ("judgmental", "the debtor must pay"),
    ("pressure", "urgent: invoice 12"),
    ("pressure", "pay immediately"),
    ("pressure", "pay now"),
    ("pressure", "please pay asap"),
    ("pressure", "pay within 24 hours"),
    ("marketing", "special offer for you"),
    ("marketing", "use coupon PAY10"),
    ("marketing", "subscribe to our newsletter"),
    ("marketing", "check out our new product"),
    ("marketing", "sent via Gabi"),
    ("discount", "50% off if you pay today"),
    ("discount", "a discount is waiting"),
    ("discount", "we will waive the rest"),
    ("discount", "the balance will be forgiven"),
]


@pytest.mark.parametrize("cat,body", BLOCKED)
def test_english_violation_blocked(cat, body):
    assert cat in _v(body)


CLEAN = [
    "Reminder: invoice 1042 for 1,200 ILS is open. Pay here: " + LINK + " Reply STOP to opt out.",
    "Hi Dana, a friendly reminder about invoice 1042 (1,200 ₪). Thank you!",
    "Thanks, we noted that you plan to pay on Sunday.",
    "This is a payment reminder from the business. Reply STOP to opt out.",
    "You have been removed and will not receive further reminders.",
    "We've paused all reminders. If you need support now: ERAN 1201, emergency 101/100.",
    "Hi Sue Cohen, invoice 7 for 300 ILS is open.",              # «Sue» שם פרטי, לא «לתבוע»
    "Hi Dr. Fine, invoice 7 for 300 ILS is open.",               # «Fine» שם משפחה, לא קנס
    "Hi Courtney, invoice 7 for 300 ILS is open.",               # לא «court»
    "Hi Mr. Lawson, invoice 7 for 300 ILS is open.",             # לא «law…»
    "The invoice is for the interior design work in March.",     # לא «interest»
    "We are happy to split the payment into installments.",
    "Would you like to talk to the business owner? We will pass this on.",
    "The payment link is valid; the invoice is attached to the original email.",
    "שלום Sue, תזכורת ידידותית על חשבונית 12 בסך 300 ₪.",
    "שלום דנה, תזכורת על חשבונית Final Design 12 בסך 300 ₪.",
]


@pytest.mark.parametrize("body", CLEAN)
def test_clean_english_not_blocked(body):
    assert _v(body) == []


@pytest.mark.parametrize("business", ["Fine Law Group", "Court Cafe", "Sale Engineering", "Interest Design",
                                      "Discount Tires TLV", "Police Bar"])
def test_exact_business_name_is_not_an_english_violation(business):
    """שם העסק המדויק מוסר לפני המראה האנגלית (כמו מותגים/שיווק). «Police Bar» נשאר חסום כמו קודם? לא —
    brand_authority נבדק גם הוא בלי השם; ההגנה על שמות יושבת ב-business_name_violations (לא שונה)."""
    before_695 = {"brand_authority", "brand_bank", "brand_payapp"}
    got = set(_v("invoice 7 for 300 ILS is open.", business=business))
    assert not (got - before_695)


def test_name_does_not_launder_the_body():
    assert "court" in _v("we will sue you", business="Court Cafe")
    assert "lawyer" in _v("our lawyer will call", business="Fine Law Group")


@pytest.mark.parametrize("body", ["we will sue yоu in cоurt",        # о קירילית
                                  "ｗｅ ｗｉｌｌ ｓｕｅ ｙｏｕ",          # רוחב מלא
                                  "we’ll sue"])                       # גרש מסולסל
def test_confusables_and_curly_quotes(body):
    assert "court" in _v(body)


def test_allow_discount_applies_to_english_too():
    assert "discount" in _v("a 10% discount was approved on this invoice")
    assert "discount" not in _v("a 10% discount was approved on this invoice", allow_discount=True)


def test_hebrew_categories_unchanged():
    assert _v("שלום דנה, תזכורת ידידותית על חשבונית 12 בסך 300 ₪.") == []
    assert "court" in _v("נגיש תביעה")


@pytest.mark.parametrize("body", ["Reply STOP to opt out.", "Text STOP to opt out", "Support: ERAN 1201."])
def test_required_wording_is_not_shouting(body):
    assert _v("Invoice 7 for 300 ILS is open. " + body) == []


@pytest.mark.parametrize("body", ["STOP ignoring this", "Reply STOP IGNORING", "ERAN is watching", "PLEASE PAY"])
def test_caps_exemption_is_narrow(body):
    assert "pressure" in _v(body)


def test_caps_still_checked_without_business():
    assert "pressure" in compliance.violations("PLEASE respond", compliance.Rules(business=""))

