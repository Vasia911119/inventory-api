from datetime import datetime, timedelta

import pytest
from django.utils import timezone


def test_recorded_withdrawal_is_returned(
    create_product, record_receipt, record_withdrawal
):
    product = create_product().json()
    record_receipt(product, quantity=5)
    before = timezone.now()

    response = record_withdrawal(product, quantity="1.25", note="Damaged")

    assert response.status_code == 201
    withdrawal = response.json()
    assert isinstance(withdrawal.pop("id"), int)
    recorded_at = datetime.fromisoformat(withdrawal.pop("recorded_at"))
    assert recorded_at.utcoffset() == timedelta(0)
    assert before <= recorded_at <= timezone.now()
    assert withdrawal == {
        "type": "withdrawal",
        "quantity": "1.250",
        "note": "Damaged",
        "recorded_by": "anna",
    }


def test_stock_level_is_receipts_minus_withdrawals(
    create_product, record_receipt, record_withdrawal, stock_level
):
    flour = create_product(sku="FL-1").json()
    sugar = create_product(sku="SG-1").json()
    record_receipt(flour, quantity=5)
    record_receipt(flour, quantity=2)
    record_receipt(sugar, quantity=5)

    record_withdrawal(flour, quantity="1.5")
    record_withdrawal(flour, quantity="0.25")

    assert stock_level(flour) == "5.250"
    assert stock_level(sugar) == "5.000"


def test_fractional_withdrawals_are_exact(
    create_product, record_receipt, record_withdrawal, stock_level
):
    product = create_product(unit="kg").json()
    record_receipt(product, quantity=0.3)

    assert record_withdrawal(product, quantity=0.1).status_code == 201
    assert record_withdrawal(product, quantity=0.2).status_code == 201

    assert stock_level(product) == "0.000"


def test_client_cannot_set_the_author_the_time_or_the_type(
    create_employee, create_product, record_receipt, record_withdrawal
):
    create_employee("boris")
    product = create_product().json()
    record_receipt(product, quantity=1)

    response = record_withdrawal(
        product,
        quantity=1,
        type="receipt",
        recorded_by="boris",
        recorded_at="2020-01-01T00:00:00Z",
    )

    assert response.status_code == 201
    withdrawal = response.json()
    assert withdrawal["type"] == "withdrawal"
    assert withdrawal["recorded_by"] == "anna"
    assert not withdrawal["recorded_at"].startswith("2020")


@pytest.mark.parametrize(
    ("fields", "invalid"),
    [
        ({}, "quantity"),
        ({"quantity": 0}, "quantity"),
        ({"quantity": -1}, "quantity"),
        ({"quantity": "0.0001"}, "quantity"),
        ({"quantity": 1_000_001}, "quantity"),
        ({"quantity": "1.5"}, "quantity"),  # Fractional pieces.
        ({"quantity": 1, "note": "n" * 201}, "note"),
    ],
)
def test_invalid_data_gives_400_and_records_nothing(
    create_product, record_receipt, record_withdrawal, stock_level, fields, invalid
):
    product = create_product(unit="pcs").json()
    record_receipt(product, quantity=5)

    response = record_withdrawal(product, **fields)

    assert response.status_code == 400
    assert response.json().keys() == {invalid}
    assert stock_level(product) == "5.000"


# The second ID does not fit into the database column.
@pytest.mark.parametrize("product_id", [1, 10**30])
def test_withdrawal_of_a_product_that_does_not_exist_gives_404(
    record_withdrawal, product_id
):
    response = record_withdrawal({"id": product_id}, quantity=1)

    assert response.status_code == 404
    assert response.json().keys() == {"detail"}


def test_exactly_the_stock_level_can_be_withdrawn(
    create_product, record_receipt, record_withdrawal, stock_level
):
    product = create_product().json()
    record_receipt(product, quantity="1.5")

    assert record_withdrawal(product, quantity="1.5").status_code == 201
    assert stock_level(product) == "0.000"


def test_withdrawal_larger_than_the_stock_level_gives_409_and_records_nothing(
    create_product, record_receipt, record_withdrawal, stock_level
):
    product = create_product(unit="kg").json()
    record_receipt(product, quantity=2)
    record_withdrawal(product, quantity="0.5")

    response = record_withdrawal(product, quantity="1.501")

    assert response.status_code == 409
    assert response.json().keys() == {"detail"}
    assert "1.500 kg" in response.json()["detail"]
    assert stock_level(product) == "1.500"


def test_product_without_movements_has_nothing_to_withdraw(
    create_product, record_receipt, record_withdrawal
):
    record_receipt(create_product(sku="FL-1").json(), quantity=5)
    product = create_product(sku="SG-1", unit="pcs").json()

    response = record_withdrawal(product, quantity=1)

    assert response.status_code == 409
    assert "0.000 pcs" in response.json()["detail"]
