from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from rest_framework import serializers, status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from employees.models import Session


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


@api_view(["POST"])
@authentication_classes([])  # An old token must not stop an employee logging in.
@permission_classes([AllowAny])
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
