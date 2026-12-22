import pytest
from django.core.management import CommandError, call_command


@pytest.mark.parametrize("username", ["anna", "Anna.K_2-b", "a" * 150])
def test_accepts_a_valid_username(create_employee, login, username):
    create_employee(username)

    assert login(username).status_code == 200


@pytest.mark.parametrize(
    "username",
    [
        "anna k",
        "anna@shop",
        "анна",
        "аnna",  # The first letter is Cyrillic.
        "ａnna",  # The first letter is full-width.
        "\u212aate",  # The Kelvin sign, which becomes "k" in lowercase.
        "anna\n",
    ],
)
def test_rejects_a_username_with_other_characters(create_employee, username):
    with pytest.raises(CommandError, match="only Latin letters, digits"):
        create_employee(username)


def test_rejects_an_empty_username(create_employee):
    with pytest.raises(CommandError, match="cannot be blank"):
        create_employee("")


def test_rejects_a_username_that_is_too_long(create_employee):
    with pytest.raises(CommandError, match="at most 150 characters"):
        create_employee("a" * 151)


@pytest.mark.parametrize("taken", ["anna", "ANNA"])
def test_rejects_a_taken_username_in_any_letter_case(create_employee, login, taken):
    create_employee("Anna")

    with pytest.raises(CommandError, match="already taken"):
        create_employee(taken, "another-horse-battery")

    assert login("anna").status_code == 200


@pytest.mark.parametrize(
    ("password", "message"),
    [
        ("short-horse", "at least 12 characters"),
        ("qwerty123456", "too common"),
        ("Anna.Kovalenko1", "too similar to the username"),
    ],
)
def test_rejects_a_weak_password(create_employee, login, password, message):
    with pytest.raises(CommandError, match=message):
        create_employee("anna.kovalenko", password)

    assert login("anna.kovalenko", password).status_code == 401


@pytest.mark.parametrize("password", ["anna12345678", "my-ANNA-password"])
def test_rejects_a_password_that_contains_a_short_username(create_employee, password):
    with pytest.raises(CommandError, match="too similar to the username"):
        create_employee("Anna", password)


def test_accepts_a_password_that_contains_a_very_short_username(create_employee, login):
    create_employee("co")

    assert login("co").status_code == 200


def test_rejects_passwords_that_do_not_match(create_employee, login):
    with pytest.raises(CommandError, match="do not match"):
        create_employee("anna", repeated="correct-horse-batter")

    assert login("anna").status_code == 401


def test_does_not_accept_a_password_as_an_argument(db):
    with pytest.raises(CommandError, match="unrecognized arguments"):
        call_command("createemployee", "anna", "correct-horse-battery")
