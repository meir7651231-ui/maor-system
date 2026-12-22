"""מבקר 752 · SSSSSSSSSSSSSSSSSSS (צד הבעלים): אותו שורש בצ׳יפ «💔» של `/reminders` (`promise_said_many`) —
«אשלם ביום שלישי» ואז «אשלם כשאוכל» באותו יום ⇒ הצ׳יפ לא מציג את 10.11 שבוטל. בקרה: מתוארכת לבד ⇒ 10.11."""
import pytest

from tests.test_critic_round752_retracted_promise_date_still_quoted import _after_lapse, api  # noqa: F401


def _lapsed_rows(client, view):
    return [r for r in client.get(f"/reminders?status=pending_approval&view={view}").json() if r.get("promise_lapsed")]


@pytest.mark.parametrize("view", ["summary", "list"])
def test_retracted_not_in_owner_chip(api, svc, clock, view):  # noqa: F811
    _after_lapse(api, svc, clock, ["אשלם ביום שלישי", "בעצם לא בטוחה, אשלם כשאוכל"])
    rows = _lapsed_rows(api, view)
    assert rows and all("promise_said" not in r for r in rows), rows


@pytest.mark.parametrize("view", ["summary", "list"])
def test_dated_in_owner_chip(api, svc, clock, view):  # noqa: F811
    _after_lapse(api, svc, clock, ["אשלם ביום שלישי"])
    assert any(r.get("promise_said") == "2026-11-10" for r in _lapsed_rows(api, view))
