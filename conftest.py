import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def clear_rate_limit_counters():
    """All tests in a process share the cache that holds the counters."""
    cache.clear()
