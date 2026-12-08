"""גבי מנוע · BACKLOG מנהל 680 🟡: «מי זה דני? אין פה דני» כשדני איש הקשר שבמסמך (`doc_contacts`) ⇒ היה who_is_this
בלבד (תשובה כללית, בלי השהיה). «אין פה <שם>» = סימן «טעות במספר» — כמו עם שם הלקוח. «מי זה דני?» לבדו נשאר שאלת 673."""
from dataclasses import replace

import pytest

from app.conversation import Intent, detect
from evals.harness import build_ctx

CTX = replace(build_ctx({}), doc_contacts=("דני כהן",))

NOT_HERE = ["מי זה דני? אין פה דני", "אין פה דני", "אין כאן דני", "זה לא דני", "דני לא גר פה", "לא מכיר שום דני",
            "אני לא דני, אני אחיו"]


@pytest.mark.parametrize("t", NOT_HERE)
def test_doc_contact_not_here_is_wrong_person(t):
    assert Intent.WRONG_PERSON in detect(t, CTX)


@pytest.mark.parametrize("t", ["מי זה דני?", "מי זה דני שחתום על החשבונית?", "דני ישלם מחר"])
def test_question_or_mention_is_not_wrong_person(t):
    assert Intent.WRONG_PERSON not in detect(t, CTX)


@pytest.mark.parametrize("t", ["אין פה דני", "זה לא דני"])
def test_without_doc_contacts_unchanged(t):
    assert Intent.WRONG_PERSON not in detect(t, build_ctx({}))
