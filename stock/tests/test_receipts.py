from datetime import datetime, timedelta

import pytest
from django.utils import timezone


def test_recorded_receipt_is_returned(create_product, record_receipt):
    product = create_product().json()
    before = timezone.now()

    response = record_receipt(product, quantity="1.25", note="From the mill")

    assert response.status_code == 201
    receipt = response.json()
    assert isinstance(receipt.pop("id"), int)
    recorded_at = datetime.fromisoformat(receipt.pop("recorded_at"))
    assert recorded_at.utcoffset() == timedelta(0)
    assert before <= recorded_at <= timezone.now()
    assert receipt == {
        "type": "receipt",
        "quantity": "1.250",
        "note": "From the mill",
        "recorded_by": "anna",
    }


def test_client_cannot_set_the_author_the_time_or_the_type(
    create_employee, create_product, record_receipt
):
    create_employee("boris")
    product = create_product().json()

    response = record_receipt(
        product,
        quantity=1,
        type="withdrawal",
        recorded_by="boris",
        recorded_at="2020-01-01T00:00:00Z",
    )

    assert response.status_code == 201
    receipt = response.json()
    assert receipt["type"] == "receipt"
    assert receipt["recorded_by"] == "anna"
    assert not receipt["recorded_at"].startswith("2020")


@pytest.mark.parametrize(
    ("sent", "returned"),
    [
        ("0.001", "0.001"),
        (0.3, "0.300"),
        (1.005, "1.005"),
        (7, "7.000"),
        ("7", "7.000"),
        (1_000_000, "1000000.000"),
    ],
)
def test_quantity_can_be_a_string_or_a_number(
    create_product, record_receipt, sent, returned
):
    product = create_product(unit="kg").json()

    response = record_receipt(product, quantity=sent)

    assert response.status_code == 201
    assert response.json()["quantity"] == returned


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"quantity": None},
        {"quantity": ""},
        {"quantity": "many"},
        {"quantity": "1_5"},
        {"quantity": True},
        {"quantity": "NaN"},
        {"quantity": "Infinity"},
        {"quantity": 0},
        {"quantity": "0.000"},
        {"quantity": -1},
        {"quantity": "1000000.001"},
        {"quantity": 1_000_001},
        {"quantity": "1e999999"},
        {"quantity": "0.0001"},
        {"quantity": 1.2345},
    ],
)
def test_invalid_quantity_gives_400(create_product, record_receipt, fields):
    product = create_product(unit="kg").json()

    response = record_receipt(product, **fields)

    assert response.status_code == 400
    assert response.json().keys() == {"quantity"}


@pytest.mark.parametrize("unit", ["kg", "l", "m"])
def test_quantity_can_be_fractional(create_product, record_receipt, unit):
    product = create_product(unit=unit).json()

    assert record_receipt(product, quantity="0.5").status_code == 201


def test_fractional_pieces_give_400(create_product, record_receipt):
    product = create_product(unit="pcs").json()

    response = record_receipt(product, quantity="1.5")

    assert response.status_code == 400
    assert response.json().keys() == {"quantity"}


@pytest.mark.parametrize("quantity", [2, "2.000"])
def test_whole_pieces_are_accepted(create_product, record_receipt, quantity):
    product = create_product(unit="pcs").json()

    response = record_receipt(product, quantity=quantity)

    assert response.status_code == 201
    assert response.json()["quantity"] == "2.000"


def test_receipt_without_a_note_has_an_empty_note(create_product, record_receipt):
    product = create_product().json()

    assert record_receipt(product, quantity=1).json()["note"] == ""


def test_note_can_have_200_characters(create_product, record_receipt):
    product = create_product().json()

    response = record_receipt(product, quantity=1, note="n" * 200)

    assert response.status_code == 201


def test_too_long_note_gives_400(create_product, record_receipt):
    product = create_product().json()

    response = record_receipt(product, quantity=1, note="n" * 201)

    assert response.status_code == 400
    assert response.json().keys() == {"note"}


# The second ID does not fit into the database column.
@pytest.mark.parametrize("product_id", [1, 10**30])
def test_receipt_for_a_product_that_does_not_exist_gives_404(
    record_receipt, product_id
):
    response = record_receipt({"id": product_id}, quantity=1)

    assert response.status_code == 404
    assert response.json().keys() == {"detail"}
