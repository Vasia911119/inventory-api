from rest_framework import authentication, exceptions

from employees.models import Session


class SessionTokenAuthentication(authentication.TokenAuthentication):
    """Authenticate an employee by the `Authorization: Bearer <token>` header.

    Sets `request.user` to the employee and `request.auth` to the session.
    """

    keyword = "Bearer"

    def authenticate_credentials(self, key):
        session = Session.find_active(key)
        if session is None:
            raise exceptions.AuthenticationFailed("Invalid or expired token.")
        return session.employee, session
