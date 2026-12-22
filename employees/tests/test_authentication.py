from datetime import timedelta

import pytest

from employees.models import Employee


def assert_unauthorized(response):
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json().keys() == {"detail"}


@pytest.fixture
def logout(client):
    def post(token):
        return client.post("/logout", headers={"Authorization": f"Bearer {token}"})

    return post


def test_missing_token_gives_401(client):
    assert_unauthorized(client.post("/logout"))


@pytest.mark.parametrize(
    "header",
    [
        "Bearer invalid",
        "Bearer",
        "Bearer two parts",
        "Bearer \u00ff",
        "Basic YW5uYTpwYXNzd29yZA==",
    ],
)
def test_invalid_token_gives_401(db, client, header):
    assert_unauthorized(client.post("/logout", headers={"Authorization": header}))


def test_expired_token_gives_401(create_employee, login, logout, settings):
    settings.SESSION_LIFETIME = timedelta(seconds=-1)
    create_employee("anna")

    assert_unauthorized(logout(login("anna").json()["token"]))


def test_token_of_a_deactivated_employee_gives_401(create_employee, login, logout):
    create_employee("anna")
    token = login("anna").json()["token"]
    # There is no command that deactivates an employee yet.
    Employee.objects.filter(username="anna").update(is_active=False)

    assert_unauthorized(logout(token))


def test_logout_ends_the_session(create_employee, login, logout):
    create_employee("anna")
    token = login("anna").json()["token"]

    response = logout(token)

    assert response.status_code == 204
    assert response.content == b""
    assert_unauthorized(logout(token))


def test_logout_leaves_other_sessions_working(create_employee, login, logout):
    create_employee("anna")
    tablet = login("anna").json()["token"]
    computer = login("anna").json()["token"]

    assert logout(tablet).status_code == 204

    assert logout(computer).status_code == 204
