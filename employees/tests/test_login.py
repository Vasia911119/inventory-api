import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from django.core.management import call_command
from django.db import connection

from employees import views
from employees.models import Session


def assert_expires_in(response, lifetime):
    expires_at = datetime.fromisoformat(response.json()["expires_at"])
    assert expires_at.utcoffset() == timedelta(0)
    assert abs(expires_at - datetime.now(UTC) - lifetime) < timedelta(minutes=1)


def test_created_employee_can_log_in(create_employee, login):
    create_employee("anna")

    response = login("anna")

    assert response.status_code == 200
    assert response.json().keys() == {"token", "expires_at"}
    assert response.json()["token"]


@pytest.mark.parametrize(
    ("created", "typed"), [("anna", "ANNA"), ("Anna", "anna"), ("Anna", "aNNa")]
)
def test_letter_case_of_the_username_does_not_matter(
    create_employee, login, created, typed
):
    create_employee(created)

    assert login(typed).status_code == 200


def test_unknown_username_and_wrong_password_give_the_same_401(create_employee, login):
    create_employee("anna")

    wrong_password = login("anna", "wrong-horse-battery")
    unknown_username = login("boris")

    assert wrong_password.status_code == 401
    assert wrong_password.json() == {"detail": "Incorrect username or password."}
    assert unknown_username.status_code == wrong_password.status_code
    assert unknown_username.json() == wrong_password.json()
    assert unknown_username.headers == wrong_password.headers


@pytest.mark.parametrize("command", ["changepassword", "deactivateemployee"])
def test_command_that_runs_during_a_login_stops_it(
    create_employee, run_with_password, login, monkeypatch, command
):
    """The command runs after the password check, before the session starts."""
    create_employee("anna")
    authenticate = views.authenticate

    def authenticate_then_run_command(*args, **kwargs):
        employee = authenticate(*args, **kwargs)
        if command == "changepassword":
            run_with_password(command, "anna", "another-horse-battery")
        else:
            call_command(command, "anna")
        return employee

    monkeypatch.setattr(views, "authenticate", authenticate_then_run_command)

    response = login("anna")

    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect username or password."}


def test_spaces_around_the_password_matter(create_employee, login):
    create_employee("anna", " correct-horse-battery ")

    assert login("anna", "correct-horse-battery").status_code == 401
    assert login("anna", " correct-horse-battery ").status_code == 200


@pytest.mark.parametrize("missing", ["username", "password"])
def test_missing_field_gives_400(client, missing):
    data = {"username": "anna", "password": "correct-horse-battery"}
    del data[missing]

    response = client.post("/login", data, content_type="application/json")

    assert response.status_code == 400
    assert response.json().keys() == {missing}


def test_invalid_token_in_the_header_does_not_stop_a_login(create_employee, login):
    create_employee("anna")

    response = login("anna", headers={"Authorization": "Bearer invalid"})

    assert response.status_code == 200


def test_session_expires_after_12_hours_by_default(create_employee, login):
    create_employee("anna")

    assert_expires_in(login("anna"), timedelta(hours=12))


def test_setting_changes_the_session_lifetime(create_employee, login, settings):
    settings.SESSION_LIFETIME = timedelta(hours=3)
    create_employee("anna")

    assert_expires_in(login("anna"), timedelta(hours=3))


def test_database_contains_only_the_hash_of_the_token(create_employee, login):
    create_employee("anna")

    token = login("anna").json()["token"]

    connection.ensure_connection()
    dump = "\n".join(connection.connection.iterdump())
    assert token not in dump
    assert hashlib.sha256(token.encode()).hexdigest() in dump


def test_login_deletes_only_expired_sessions_of_that_employee(
    create_employee, login, settings
):
    # No endpoint shows sessions, so this test reads them from the database.
    create_employee("anna")
    create_employee("boris")
    lifetime = settings.SESSION_LIFETIME
    settings.SESSION_LIFETIME = timedelta(seconds=-1)
    login("anna")
    login("boris")
    settings.SESSION_LIFETIME = lifetime
    tokens = [login("anna").json()["token"], login("anna").json()["token"]]

    hashes = {hashlib.sha256(token.encode()).hexdigest() for token in tokens}
    anna = Session.objects.filter(employee__username="anna")
    boris = Session.objects.filter(employee__username="boris")
    assert set(anna.values_list("token_hash", flat=True)) == hashes
    assert boris.count() == 1
