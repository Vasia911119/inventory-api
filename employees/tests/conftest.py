import getpass

import pytest
from django.core.management import call_command

PASSWORD = "correct-horse-battery"


@pytest.fixture
def create_employee(db, monkeypatch):
    """Run the createemployee command, typing the password at its prompts."""

    def create(username, password=PASSWORD, repeated=None):
        answers = iter([password, password if repeated is None else repeated])
        monkeypatch.setattr(getpass, "getpass", lambda prompt: next(answers))
        call_command("createemployee", username)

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
