import pytest
from django.core.management import CommandError, call_command

NEW_PASSWORD = "another-horse-battery"


def test_employee_can_log_in_with_only_the_new_password(
    create_employee, run_with_password, login
):
    create_employee("anna")
    call_command("deactivateemployee", "anna")

    run_with_password("activateemployee", "anna", NEW_PASSWORD)

    assert login("anna").status_code == 401
    assert login("anna", NEW_PASSWORD).status_code == 200


def test_old_tokens_still_do_not_work(
    create_employee, run_with_password, login, logout
):
    create_employee("anna")
    token = login("anna").json()["token"]
    call_command("deactivateemployee", "anna")

    run_with_password("activateemployee", "anna", NEW_PASSWORD)

    assert logout(token).status_code == 401


def test_does_not_affect_other_employees(
    create_employee, run_with_password, login, logout
):
    create_employee("anna")
    create_employee("boris")
    boris = login("boris").json()["token"]
    call_command("deactivateemployee", "anna")

    run_with_password("activateemployee", "anna", NEW_PASSWORD)

    assert logout(boris).status_code == 204


def test_letter_case_of_the_username_does_not_matter(
    create_employee, run_with_password, login
):
    create_employee("Anna")
    call_command("deactivateemployee", "anna")

    run_with_password("activateemployee", "aNNa", NEW_PASSWORD)

    assert login("anna", NEW_PASSWORD).status_code == 200


def test_rejects_an_unknown_username(run_with_password):
    with pytest.raises(CommandError, match="Employee 'boris' does not exist"):
        run_with_password("activateemployee", "boris", NEW_PASSWORD)


def test_rejects_an_active_employee(create_employee, run_with_password, login, logout):
    create_employee("anna")
    token = login("anna").json()["token"]

    with pytest.raises(CommandError, match="already active"):
        run_with_password("activateemployee", "anna", NEW_PASSWORD)

    assert logout(token).status_code == 204
    assert login("anna").status_code == 200


@pytest.mark.parametrize(
    ("password", "repeated", "message"),
    [
        ("short-horse", None, "at least 12 characters"),
        (NEW_PASSWORD, "another-horse-batter", "do not match"),
    ],
)
def test_rejected_password_changes_nothing(
    create_employee, run_with_password, login, password, repeated, message
):
    create_employee("anna")
    call_command("deactivateemployee", "anna")

    with pytest.raises(CommandError, match=message):
        run_with_password("activateemployee", "anna", password, repeated)

    assert login("anna").status_code == 401
    assert login("anna", password).status_code == 401


def test_does_not_accept_a_password_as_an_argument(db):
    with pytest.raises(CommandError, match="unrecognized arguments"):
        call_command("activateemployee", "anna", NEW_PASSWORD)
