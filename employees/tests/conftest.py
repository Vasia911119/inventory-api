import pytest


@pytest.fixture
def logout(client):
    def post(token):
        return client.post("/logout", headers={"Authorization": f"Bearer {token}"})

    return post
