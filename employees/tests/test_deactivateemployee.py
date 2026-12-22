import pytest
from django.core.management import CommandError, call_command

from employees.models import Session


def test_ends_all_sessions_of_only_that_employee(create_employee, login, logout):
    create_employee("anna")
    create_employee("boris")
    tablet = login("anna").json()["token"]
    computer = login("anna").json()["token"]
    boris = login("boris").json()["token"]

    call_command("deactivateemployee", "anna")

    assert logout(tablet).status_code == 401
    assert logout(computer).status_code == 401
    assert logout(boris).status_code == 204


def test_deletes_the_sessions(create_employee, login):
    # A token of a deactivated employee gives 401 even if its session exists, so
    # this test reads the sessions from the database.
    create_employee("anna")
    login("anna")

    call_command("deactivateemployee", "anna")

    assert not Session.objects.exists()


def test_login_gives_the_same_401_as_a_wrong_password(create_employee, login):
    create_employee("anna")
    wrong_password = login("anna", "wrong-horse-battery")

    call_command("deactivateemployee", "anna")
    deactivated = login("anna")

    assert deactivated.status_code == wrong_password.status_code == 401
    assert deactivated.json() == wrong_password.json()
    assert deactivated.headers == wrong_password.headers


def test_username_stays_taken(create_employee):
    create_employee("anna")

    call_command("deactivateemployee", "anna")

    with pytest.raises(CommandError, match="already taken"):
        create_employee("Anna")


def test_letter_case_of_the_username_does_not_matter(create_employee, login):
    create_employee("Anna")

    call_command("deactivateemployee", "aNNa")

    assert login("anna").status_code == 401


def test_rejects_an_unknown_username(db):
    with pytest.raises(CommandError, match="Employee 'boris' does not exist"):
        call_command("deactivateemployee", "boris")
