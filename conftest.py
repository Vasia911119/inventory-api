import getpass

import pytest
from django.core.cache import cache
from django.core.management import call_command

PASSWORD = "correct-horse-battery"


@pytest.fixture(autouse=True)
def clear_rate_limit_counters():
    """All tests in a process share the cache that holds the counters."""
    cache.clear()


@pytest.fixture
def run_with_password(db, monkeypatch):
    """Run a management command, typing the password at its prompts."""

    def run(command, username, password=PASSWORD, repeated=None):
        answers = iter([password, password if repeated is None else repeated])
        monkeypatch.setattr(getpass, "getpass", lambda prompt: next(answers))
        call_command(command, username)

    return run


@pytest.fixture
def create_employee(run_with_password):
    def create(username, password=PASSWORD, repeated=None):
        run_with_password("createemployee", username, password, repeated)

    return create


@pytest.fixture
def login(client):
    def post(username, password=PASSWORD, **extra):
        return client.post(
            "/login",
            {"username": username, "password": password},
            content_type="application/json",
            **extra,
        )

    return post
