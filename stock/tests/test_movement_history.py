import pytest
from django.core.management import call_command
from django.utils import timezone

from stock.models import Movement


def history(api, product, query=""):
    return api.get(f"/products/{product['id']}/movements{query}")


def test_history_shows_the_movements_of_that_product_newest_first(
    api, create_product, record_receipt, record_withdrawal
):
    flour = create_product(sku="FL-1").json()
    sugar = create_product(sku="SG-1").json()
    receipt = record_receipt(flour, quantity=5, note="From the mill").json()
    record_receipt(sugar, quantity=5)
    withdrawal = record_withdrawal(flour, quantity="1.25").json()

    response = history(api, flour)

    assert response.status_code == 200
    assert response.json()["results"] == [
        {
            "id": withdrawal["id"],
            "type": "withdrawal",
            "quantity": "1.250",
            "note": "",
            "recorded_at": withdrawal["recorded_at"],
            "recorded_by": "anna",
        },
        {
            "id": receipt["id"],
            "type": "receipt",
            "quantity": "5.000",
            "note": "From the mill",
            "recorded_at": receipt["recorded_at"],
            "recorded_by": "anna",
        },
    ]


def test_movements_recorded_at_the_same_time_have_a_stable_order(
    api, create_product, record_receipt
):
    product = create_product().json()
    ids = [record_receipt(product, quantity=1).json()["id"] for _ in range(3)]
    # The API always sets the current time, so only the database can make a tie.
    Movement.objects.update(recorded_at=timezone.now())

    movements = history(api, product).json()["results"]

    assert [movement["id"] for movement in movements] == ids[::-1]


def test_history_comes_in_pages_of_50(api, create_product, record_receipt):
    product = create_product().json()
    ids = [record_receipt(product, quantity=1).json()["id"] for _ in range(51)]

    first = history(api, product).json()
    second = api.get(first["next"]).json()

    assert first["count"] == second["count"] == 51
    assert first["previous"] is None
    assert [movement["id"] for movement in first["results"]] == ids[:0:-1]
    assert second["next"] is None
    assert [movement["id"] for movement in second["results"]] == ids[:1]


def test_page_that_does_not_exist_gives_404(api, create_product):
    response = history(api, create_product().json(), "?page=2")

    assert response.status_code == 404
    assert response.json().keys() == {"detail"}


def test_movements_of_a_deactivated_employee_keep_their_author(
    api, create_employee, login, create_product
):
    product = create_product().json()
    create_employee("boris")
    token = login("boris").json()["token"]
    response = api.post(
        f"/products/{product['id']}/receipts",
        {"quantity": 1},
        content_type="application/json",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201

    call_command("deactivateemployee", "boris")

    movements = history(api, product).json()["results"]
    assert [movement["recorded_by"] for movement in movements] == ["boris"]


def test_product_without_movements_has_an_empty_history(api, create_product):
    response = history(api, create_product().json())

    assert response.status_code == 200
    assert response.json() == {
        "count": 0,
        "next": None,
        "previous": None,
        "results": [],
    }


# The second ID does not fit into the database column.
@pytest.mark.parametrize("product_id", [1, 10**30])
def test_history_of_a_product_that_does_not_exist_gives_404(api, product_id):
    response = history(api, {"id": product_id})

    assert response.status_code == 404
    assert response.json().keys() == {"detail"}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "movements"),
        ("put", "movements"),
        ("patch", "movements"),
        ("delete", "movements"),
        ("put", "receipts"),
        ("patch", "receipts"),
        ("delete", "receipts"),
        ("put", "withdrawals"),
        ("patch", "withdrawals"),
        ("delete", "withdrawals"),
    ],
)
def test_movements_cannot_be_changed_or_deleted(
    api, create_product, record_receipt, method, path
):
    product = create_product().json()
    record_receipt(product, quantity=1)
    before = history(api, product).json()

    response = getattr(api, method)(
        f"/products/{product['id']}/{path}",
        {"quantity": 2},
        content_type="application/json",
    )

    assert response.status_code == 405
    assert history(api, product).json() == before
