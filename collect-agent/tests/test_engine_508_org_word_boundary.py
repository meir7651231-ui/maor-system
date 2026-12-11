"""גבי מנוע · מבקר 508 MMMMMMMMMM (תוקן במנהל 767; כאן כיסוי נוסף):
«Vincent Cohen» / «Prince Adebayo» / «Lincoln Shapiro» זוהו כארגון
(inc/ltd/llc כתת-מחרוזת) ⇒ «שלום Vincent Cohen,» ועקיפת FIRST_MAX. עכשיו ltd/inc/llc רק כמילה שלמה."""
import pytest

from app import templates


@pytest.mark.parametrize("name,first", [
    ("Vincent Cohen", "Vincent"), ("Prince Adebayo", "Prince"), ("Lincoln Shapiro", "Lincoln"),
    ("Saltdean Levi", "Saltdean"), ("Quincy Adams", "Quincy"), ("Wincenty Nowak", "Wincenty"),
])
def test_names_containing_org_letters_get_first_name(name, first):
    assert templates.first_name(name) == first


@pytest.mark.parametrize("name", ["IKEA Inc", "IKEA Inc.", "Acme Ltd.", "ACME LTD", "Foo LLC", "Foo,LLC",
                                  "Acme Ltd (Israel)", 'כהן ושות׳ בע"מ', "סטודיו נוגה"])
def test_real_orgs_keep_full_name(name):
    assert templates.first_name(name) == name


def test_long_first_name_with_org_letters_is_truncated():
    assert templates.first_name("Vincentiusmaximilianus Cohen") == ""
