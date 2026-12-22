def test_get_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_post_health_is_not_allowed(client):
    response = client.post("/health")

    assert response.status_code == 405


def test_invalid_token_does_not_affect_health(client):
    response = client.get("/health", headers={"Authorization": "Bearer invalid"})

    assert response.status_code == 200
