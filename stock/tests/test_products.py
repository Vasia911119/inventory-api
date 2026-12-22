import pytest


def test_created_product_is_returned(create_product):
    response = create_product(name="Flour", sku="FL-1", unit="kg")

    assert response.status_code == 201
    product = response.json()
    assert isinstance(product.pop("id"), int)
    assert product == {"name": "Flour", "sku": "FL-1", "unit": "kg"}


@pytest.mark.parametrize("missing", ["name", "sku", "unit"])
def test_missing_field_gives_400(api, missing):
    data = {"name": "Flour", "sku": "FL-1", "unit": "kg"}
    del data[missing]

    response = api.post("/products", data, content_type="application/json")

    assert response.status_code == 400
    assert response.json().keys() == {missing}


@pytest.mark.parametrize("name", ["", "   ", "n" * 201])
def test_invalid_name_gives_400(create_product, name):
    response = create_product(name=name)

    assert response.status_code == 400
    assert response.json().keys() == {"name"}


def test_name_can_have_200_characters(create_product):
    assert create_product(name="n" * 200).status_code == 201


def test_two_products_can_have_the_same_name(create_product):
    assert create_product(name="Flour", sku="FL-1").status_code == 201
    assert create_product(name="Flour", sku="FL-2").status_code == 201


@pytest.mark.parametrize("unit", ["pcs", "kg", "l", "m"])
def test_known_unit_is_accepted(create_product, unit):
    response = create_product(unit=unit)

    assert response.status_code == 201
    assert response.json()["unit"] == unit


@pytest.mark.parametrize("unit", ["", "g", "KG"])
def test_unknown_unit_gives_400(create_product, unit):
    response = create_product(unit=unit)

    assert response.status_code == 400
    assert response.json().keys() == {"unit"}


@pytest.mark.parametrize(
    ("sent", "stored"),
    [
        ("  fl-1 ", "FL-1"),
        ("aZ09._-/", "AZ09._-/"),
        ("s" * 50, "S" * 50),
    ],
)
def test_sku_is_stored_in_upper_case_without_spaces_around_it(
    create_product, sent, stored
):
    response = create_product(sku=sent)

    assert response.status_code == 201
    assert response.json()["sku"] == stored


@pytest.mark.parametrize(
    "sku",
    [
        "",
        "   ",
        "S" * 51,
        "FL 1",
        "FL#1",
        "\u0421\u041e\u041a",  # Cyrillic letters.
        "\u00df1",  # Becomes the Latin "SS1" in upper case.
        "\u0661",  # A digit, but not a Latin one.
    ],
)
def test_invalid_sku_gives_400(create_product, sku):
    response = create_product(sku=sku)

    assert response.status_code == 400
    assert response.json().keys() == {"sku"}


@pytest.mark.parametrize("sku", ["FL_1", "fl_1", " Fl_1 "])
def test_taken_sku_gives_400(create_product, sku):
    create_product(sku="fl_1")

    response = create_product(sku=sku)

    assert response.status_code == 400
    assert response.json() == {"sku": ["This SKU is already taken."]}


def test_sku_similar_to_a_taken_one_is_free(create_product):
    create_product(sku="FL-1")

    assert create_product(sku="FL_1").status_code == 201


def test_products_are_listed_by_name(api, create_product):
    for sku, name in [("A", "Sugar"), ("B", "Flour"), ("C", "Milk")]:
        create_product(sku=sku, name=name)

    response = api.get("/products")

    assert response.status_code == 200
    assert [product["name"] for product in response.json()] == [
        "Flour",
        "Milk",
        "Sugar",
    ]
    assert response.json()[0].keys() == {"id", "name", "sku", "unit"}


def test_no_products_give_an_empty_list(api):
    response = api.get("/products")

    assert response.status_code == 200
    assert response.json() == []


def test_one_product_is_returned(api, create_product):
    create_product(sku="FL-1")
    product = create_product(sku="FL-2").json()

    response = api.get(f"/products/{product['id']}")

    assert response.status_code == 200
    assert response.json() == product


@pytest.mark.parametrize(
    ("change", "result"),
    [
        ({"name": "Rye flour"}, {"name": "Rye flour"}),
        ({"sku": " rf-1 "}, {"sku": "RF-1"}),
        ({"sku": "fl-1"}, {"sku": "FL-1"}),  # Its own SKU is not taken.
        ({"unit": "pcs"}, {"unit": "pcs"}),
        ({"id": 999}, {}),
    ],
)
def test_product_can_be_changed(api, create_product, change, result):
    product = create_product(name="Flour", sku="FL-1", unit="kg").json()
    url = f"/products/{product['id']}"

    response = api.patch(url, change, content_type="application/json")

    assert response.status_code == 200
    assert response.json() == {**product, **result}
    assert api.get(url).json() == {**product, **result}


@pytest.mark.parametrize(
    "change", [{"name": ""}, {"sku": "FL 1"}, {"sku": "sg-1"}, {"unit": "g"}]
)
def test_invalid_change_gives_400_and_changes_nothing(api, create_product, change):
    create_product(sku="SG-1")
    product = create_product(sku="FL-1").json()
    url = f"/products/{product['id']}"

    # The valid name must not be saved either.
    response = api.patch(
        url, {"name": "Rye flour", **change}, content_type="application/json"
    )

    assert response.status_code == 400
    assert response.json().keys() == change.keys()
    assert api.get(url).json() == product


def test_deleted_product_is_gone(api, create_product):
    kept = create_product(sku="FL-1").json()
    deleted = create_product(sku="FL-2").json()

    response = api.delete(f"/products/{deleted['id']}")

    assert response.status_code == 204
    assert api.get("/products").json() == [kept]


def test_product_with_movements_cannot_be_deleted(api, create_product, record_receipt):
    product = create_product().json()
    record_receipt(product, quantity="1.5")

    response = api.delete(f"/products/{product['id']}")

    assert response.status_code == 409
    assert response.json().keys() == {"detail"}
    assert api.get("/stock-levels").json() == [{**product, "stock_level": "1.500"}]


def test_unit_of_a_product_with_movements_cannot_change(
    api, create_product, record_receipt
):
    product = create_product(name="Flour", unit="kg").json()
    record_receipt(product, quantity=1)
    url = f"/products/{product['id']}"

    # The valid name must not be saved either.
    response = api.patch(
        url, {"name": "Rye flour", "unit": "l"}, content_type="application/json"
    )

    assert response.status_code == 409
    assert response.json().keys() == {"detail"}
    assert api.get(url).json() == product


def test_name_and_sku_of_a_product_with_movements_can_change(
    api, create_product, record_receipt
):
    product = create_product(name="Flour", sku="FL-1", unit="kg").json()
    record_receipt(product, quantity=1)

    # The same unit is not a change.
    change = {"name": "Rye flour", "sku": "RF-1", "unit": "kg"}
    response = api.patch(
        f"/products/{product['id']}", change, content_type="application/json"
    )

    assert response.status_code == 200
    assert response.json() == {**product, **change}


def test_movements_of_another_product_do_not_matter(
    api, create_product, record_receipt
):
    record_receipt(create_product(sku="FL-1").json(), quantity=1)
    other = create_product(sku="FL-2", unit="kg").json()
    url = f"/products/{other['id']}"

    response = api.patch(url, {"unit": "l"}, content_type="application/json")

    assert response.status_code == 200
    assert api.delete(url).status_code == 204


# The second ID does not fit into the database column.
@pytest.mark.parametrize("product_id", [1, 10**30])
@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_product_that_does_not_exist_gives_404(api, method, product_id):
    response = getattr(api, method)(f"/products/{product_id}")

    assert response.status_code == 404
    assert response.json().keys() == {"detail"}


def test_put_is_not_allowed(api, create_product):
    product = create_product().json()

    response = api.put(
        f"/products/{product['id']}", product, content_type="application/json"
    )

    assert response.status_code == 405
