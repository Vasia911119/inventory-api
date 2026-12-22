def test_get_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_post_health_is_not_allowed(client):
    response = client.post("/health")

    assert response.status_code == 405
