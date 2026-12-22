import hashlib

from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from rest_framework import serializers, status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle, SimpleRateThrottle

from employees.models import Employee, Session


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class LoginIPThrottle(SimpleRateThrottle):
    """Limit the login attempts from one IP address."""

    scope = "login_ip"
    rate = "30/min"

    def get_cache_key(self, request, view):
        return f"{self.scope}:{self.get_ident(request)}"


class LoginUsernameThrottle(SimpleRateThrottle):
    """Limit the login attempts for one username from one IP address."""

    scope = "login_username"
    rate = "5/min"

    def get_cache_key(self, request, view):
        # Validated in the same way as in the view, so that another spelling
        # of the same username does not avoid the limit.
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return None  # The view responds with 400 without checking a password.
        username = Employee.normalize_username(serializer.validated_data["username"])
        # A client can send a username of any length, so the key holds its hash.
        username_hash = hashlib.sha256(username.encode()).hexdigest()
        return f"{self.scope}:{self.get_ident(request)}:{username_hash}"


class LoginThrottle(BaseThrottle):
    """Apply both login limits, the one for the IP address first.

    The framework runs every throttle of a view even after one refuses. An
    attempt above the IP address limit would then use up the username limit too,
    and keep the employee out for longer than a minute.
    """

    def allow_request(self, request, view):
        for throttle in (LoginIPThrottle(), LoginUsernameThrottle()):
            if not throttle.allow_request(request, view):
                self.refused_by = throttle
                return False
        return True

    def wait(self):
        return self.refused_by.wait()


@api_view(["POST"])
@authentication_classes([])  # An old token must not stop an employee logging in.
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    employee = authenticate(request, **serializer.validated_data)
    if employee is None:
        # Not AuthenticationFailed: without authentication classes, the
        # framework would turn it into a 403.
        return Response(
            {"detail": "Incorrect username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    update_last_login(None, employee)
    session, token = Session.start(employee)
    return Response({"token": token, "expires_at": session.expires_at})


@api_view(["POST"])
def logout(request):
    request.auth.delete()  # Only the current session.
    return Response(status=status.HTTP_204_NO_CONTENT)
