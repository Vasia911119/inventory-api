import pytest
from django.core.management import CommandError, call_command

NEW_PASSWORD = "another-horse-battery"


def test_only_the_new_password_works(create_employee, run_with_password, login):
    create_employee("anna")

    run_with_password("changepassword", "anna", NEW_PASSWORD)

    assert login("anna").status_code == 401
    assert login("anna", NEW_PASSWORD).status_code == 200


def test_ends_all_sessions_of_only_that_employee(
    create_employee, run_with_password, login, logout
):
    create_employee("anna")
    create_employee("boris")
    tablet = login("anna").json()["token"]
    computer = login("anna").json()["token"]
    boris = login("boris").json()["token"]

    run_with_password("changepassword", "anna", NEW_PASSWORD)

    assert logout(tablet).status_code == 401
    assert logout(computer).status_code == 401
    assert logout(boris).status_code == 204


def test_letter_case_of_the_username_does_not_matter(
    create_employee, run_with_password, login
):
    create_employee("Anna")

    run_with_password("changepassword", "aNNa", NEW_PASSWORD)

    assert login("anna", NEW_PASSWORD).status_code == 200


def test_rejects_an_unknown_username(run_with_password):
    with pytest.raises(CommandError, match="Employee 'boris' does not exist"):
        run_with_password("changepassword", "boris", NEW_PASSWORD)


@pytest.mark.parametrize(
    ("password", "repeated", "message"),
    [
        ("short-horse", None, "at least 12 characters"),
        ("qwerty123456", None, "too common"),
        ("my-ANNA-password", None, "too similar to the username"),
        (NEW_PASSWORD, "another-horse-batter", "do not match"),
    ],
)
def test_rejected_password_changes_nothing(
    create_employee, run_with_password, login, logout, password, repeated, message
):
    create_employee("anna")
    token = login("anna").json()["token"]

    with pytest.raises(CommandError, match=message):
        run_with_password("changepassword", "anna", password, repeated)

    assert logout(token).status_code == 204
    assert login("anna").status_code == 200


def test_does_not_accept_a_password_as_an_argument(db):
    with pytest.raises(CommandError, match="unrecognized arguments"):
        call_command("changepassword", "anna", NEW_PASSWORD)
