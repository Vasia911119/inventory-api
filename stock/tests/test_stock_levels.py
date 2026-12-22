def stock_levels(api):
    return [entry["stock_level"] for entry in api.get("/stock-levels").json()]


def test_stock_levels_of_all_products_are_listed_by_name(
    api, create_product, record_receipt
):
    sugar = create_product(name="Sugar", sku="SG-1", unit="kg").json()
    flour = create_product(name="Flour", sku="FL-1", unit="kg").json()
    eggs = create_product(name="Eggs", sku="EG-1", unit="pcs").json()
    record_receipt(sugar, quantity="1.25")
    record_receipt(eggs, quantity=10)

    response = api.get("/stock-levels")

    assert response.status_code == 200
    assert response.json() == [
        {**eggs, "stock_level": "10.000"},
        {**flour, "stock_level": "0.000"},
        {**sugar, "stock_level": "1.250"},
    ]


def test_receipts_add_up_exactly(api, create_product, record_receipt):
    product = create_product(unit="kg").json()

    record_receipt(product, quantity=0.1)
    record_receipt(product, quantity=0.2)

    assert stock_levels(api) == ["0.300"]


def test_rejected_receipt_does_not_change_the_stock_level(
    api, create_product, record_receipt
):
    product = create_product().json()
    record_receipt(product, quantity=1)

    record_receipt(product, quantity=2, note="n" * 201)

    assert stock_levels(api) == ["1.000"]


def test_stock_level_can_be_larger_than_the_largest_quantity(
    api, create_product, record_receipt
):
    product = create_product().json()

    for _ in range(11):
        record_receipt(product, quantity=1_000_000)

    assert stock_levels(api) == ["11000000.000"]


def test_no_products_give_an_empty_list(api):
    response = api.get("/stock-levels")

    assert response.status_code == 200
    assert response.json() == []
