import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest
from django.db import connection, connections

# One round can pass by luck, because the requests may not overlap.
ROUNDS = 20


@pytest.fixture
def run_together(tmp_path, monkeypatch):
    """Run functions at the same moment, each with its own database connection.

    The in-memory test database cannot show how connections wait for each other's
    locks. The functions therefore use a copy of it in a file, which keeps its
    changes until the end of the test. The test itself still sees the original.
    """
    path = tmp_path / "db.sqlite3"

    def run(*functions):
        if not path.exists():
            with closing(sqlite3.connect(path)) as copy:
                connection.connection.backup(copy)
            # New threads open their connections with these settings.
            monkeypatch.setitem(
                connections.settings,
                "default",
                {**connections.settings["default"], "NAME": path},
            )
        barrier = Barrier(len(functions))

        def call(function):
            try:
                barrier.wait(timeout=10)
                return function()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(len(functions)) as pool:
            futures = [pool.submit(call, function) for function in functions]
            return [future.result() for future in futures]

    return run


@pytest.mark.django_db(transaction=True)
def test_only_one_of_two_simultaneous_withdrawals_takes_the_same_goods(
    create_product, record_receipt, record_withdrawal, stock_level, run_together
):
    products = [create_product(sku=f"FL-{n}").json() for n in range(ROUNDS)]
    for product in products:
        record_receipt(product, quantity=5)

    for product in products:
        responses = run_together(
            lambda product=product: record_withdrawal(product, quantity=3),
            lambda product=product: record_withdrawal(product, quantity=4),
        )

        statuses = [response.status_code for response in responses]
        assert sorted(statuses) == [201, 409]
        # Only run_together() sees the copy that the withdrawals changed.
        [level] = run_together(lambda product=product: stock_level(product))
        assert level == ("2.000" if statuses[0] == 201 else "1.000")
