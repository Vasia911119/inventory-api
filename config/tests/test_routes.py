from django.test import RequestFactory
from django.urls import URLResolver, get_resolver
from rest_framework.views import APIView

PUBLIC_ROUTES = {"health", "login"}
METHODS = ["GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"]


def walk_routes(patterns, prefix=""):
    """Yield the full route and the view of every URL pattern."""
    for pattern in patterns:
        route = prefix + str(pattern.pattern)
        if isinstance(pattern, URLResolver):
            yield from walk_routes(pattern.url_patterns, route)
        else:
            yield route, pattern.callback


def is_framework_view(view):
    return issubclass(getattr(view, "cls", object), APIView)


def open_methods(view):
    # The framework checks access before it looks at the method or the URL
    # arguments, so a closed view gives 401 to any request without a token.
    factory = RequestFactory()
    return [
        method
        for method in METHODS
        if view(factory.generic(method, "/")).status_code != 401
    ]


def test_every_route_except_health_and_login_requires_authentication():
    # A list, not a dict: one route can be listed twice with different views.
    routes = list(walk_routes(get_resolver().url_patterns))

    assert {route for route, _ in routes} >= PUBLIC_ROUTES
    assert [route for route, view in routes if not is_framework_view(view)] == []
    open_routes = [
        (route, methods)
        for route, view in routes
        if route not in PUBLIC_ROUTES and (methods := open_methods(view))
    ]
    assert open_routes == []
