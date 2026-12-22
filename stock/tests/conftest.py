import pytest
from django.test import Client


@pytest.fixture
def api(create_employee, login):
    """A client that sends the token of a logged-in employee."""
    create_employee("anna")
    token = login("anna").json()["token"]
    return Client(headers={"Authorization": f"Bearer {token}"})


@pytest.fixture
def create_product(api):
    def post(**fields):
        data = {"name": "Flour", "sku": "FL-1", "unit": "kg", **fields}
        return api.post("/products", data, content_type="application/json")

    return post


@pytest.fixture
def record_receipt(api):
    def post(product, **fields):
        return api.post(
            f"/products/{product['id']}/receipts",
            fields,
            content_type="application/json",
        )

    return post


@pytest.fixture
def record_withdrawal(api):
    def post(product, **fields):
        return api.post(
            f"/products/{product['id']}/withdrawals",
            fields,
            content_type="application/json",
        )

    return post


@pytest.fixture
def stock_level(api):
    def get(product):
        levels = {
            entry["id"]: entry["stock_level"]
            for entry in api.get("/stock-levels").json()
        }
        return levels[product["id"]]

    return get
