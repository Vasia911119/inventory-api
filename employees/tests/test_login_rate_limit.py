import time

import pytest
from rest_framework.throttling import SimpleRateThrottle

WRONG_PASSWORD = "wrong-horse-battery"


@pytest.fixture
def pass_time(monkeypatch):
    """Move the clock of the rate limit and of its cache forward."""
    real_time = time.time
    passed = 0

    def advance(seconds):
        nonlocal passed
        passed += seconds

    def now():
        return real_time() + passed

    monkeypatch.setattr(time, "time", now)
    monkeypatch.setattr(SimpleRateThrottle, "timer", staticmethod(now))
    return advance


def assert_too_many_attempts(response):
    assert response.status_code == 429
    assert response.json().keys() == {"detail"}
    assert isinstance(response.json()["detail"], str)


def test_sixth_attempt_gives_429_even_with_the_correct_password(create_employee, login):
    create_employee("anna")

    for _ in range(5):
        assert login("anna", WRONG_PASSWORD).status_code == 401

    assert_too_many_attempts(login("anna"))


def test_successful_attempts_count(create_employee, login):
    create_employee("anna")

    for _ in range(5):
        assert login("anna").status_code == 200

    assert_too_many_attempts(login("anna"))


@pytest.mark.parametrize("variant", ["ANNA", " anna "])
def test_other_spelling_of_the_same_username_counts(create_employee, login, variant):
    create_employee("anna")

    for _ in range(5):
        assert login(variant).status_code == 200

    assert_too_many_attempts(login("anna"))


def test_limit_for_one_username_does_not_stop_another_employee(create_employee, login):
    create_employee("anna")
    create_employee("boris")

    for _ in range(6):
        login("anna", WRONG_PASSWORD)

    assert login("boris").status_code == 200


def test_limit_for_one_username_does_not_reach_another_ip_address(
    create_employee, login
):
    create_employee("anna")

    for _ in range(6):
        login("anna", WRONG_PASSWORD, REMOTE_ADDR="203.0.113.1")

    assert login("anna", REMOTE_ADDR="203.0.113.2").status_code == 200


def test_31st_attempt_from_one_ip_address_gives_429(create_employee, login):
    create_employee("anna")

    for number in range(30):
        assert login(f"employee{number}").status_code == 401

    assert_too_many_attempts(login("anna"))
    assert login("anna", REMOTE_ADDR="203.0.113.2").status_code == 200


def test_login_works_again_when_the_minute_has_passed(
    create_employee, login, pass_time
):
    create_employee("anna")
    for _ in range(5):
        login("anna", WRONG_PASSWORD)

    pass_time(50)
    assert_too_many_attempts(login("anna"))
    pass_time(11)
    assert login("anna").status_code == 200


def test_login_works_again_after_the_ip_address_limit(
    create_employee, login, pass_time
):
    create_employee("anna")
    for number in range(30):
        login(f"employee{number}")

    pass_time(50)
    assert_too_many_attempts(login("anna"))
    pass_time(11)
    assert login("anna").status_code == 200


def test_attempts_above_the_ip_address_limit_do_not_use_up_the_username_limit(
    create_employee, login, pass_time
):
    create_employee("anna")
    for number in range(30):
        login(f"employee{number}")

    pass_time(50)
    for _ in range(5):
        assert_too_many_attempts(login("anna"))
    pass_time(11)
    assert login("anna").status_code == 200


def test_forged_header_does_not_avoid_the_username_limit(create_employee, login):
    create_employee("anna")

    for number in range(5):
        login("anna", headers={"X-Forwarded-For": f"203.0.113.{number}"})

    response = login("anna", headers={"X-Forwarded-For": "203.0.113.99"})
    assert_too_many_attempts(response)


def test_forged_header_does_not_avoid_the_ip_address_limit(create_employee, login):
    create_employee("anna")

    for number in range(30):
        login(f"employee{number}", headers={"X-Forwarded-For": f"203.0.113.{number}"})

    response = login("anna", headers={"X-Forwarded-For": "203.0.113.99"})
    assert_too_many_attempts(response)


@pytest.mark.parametrize(
    "body",
    [
        "[]",
        "{",
        '{"username": ["anna"], "password": "x"}',
        r'{"username": "\ud800", "password": "x"}',
    ],
)
def test_malformed_request_gives_400_and_counts_for_the_ip_address(client, login, body):
    for _ in range(30):
        response = client.post("/login", body, content_type="application/json")
        assert response.status_code == 400

    assert_too_many_attempts(login("anna"))
