import hashlib
import secrets

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.utils import timezone


class EmployeeManager(BaseUserManager):
    def get_by_natural_key(self, username):
        return super().get_by_natural_key(self.model.normalize_username(username))


class Employee(AbstractBaseUser):
    # Always stored in lowercase: full_clean() normalizes it.
    username = models.CharField(
        max_length=150,
        unique=True,
        validators=[
            RegexValidator(
                r"^[A-Za-z0-9._-]+\Z",
                "A username can contain only Latin letters, digits, '.', '_' and '-'.",
            )
        ],
        error_messages={"unique": "This username is already taken."},
    )
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = EmployeeManager()

    USERNAME_FIELD = "username"

    @classmethod
    def normalize_username(cls, username):
        return username.lower()


class Session(models.Model):
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="sessions"
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()

    @staticmethod
    def hash_token(token):
        return hashlib.sha256(token.encode()).hexdigest()

    @classmethod
    @transaction.atomic
    def start(cls, employee):
        """Create a session and return it with its plain token.

        Only the hash is stored, so the token cannot be read again later.
        The employee's expired sessions are deleted.
        """
        now = timezone.now()
        employee.sessions.filter(expires_at__lte=now).delete()
        token = secrets.token_urlsafe(32)
        session = cls.objects.create(
            employee=employee,
            token_hash=cls.hash_token(token),
            expires_at=now + settings.SESSION_LIFETIME,
        )
        return session, token

    @classmethod
    def find_active(cls, token):
        """Return the session that the plain token gives access to, or None."""
        return (
            cls.objects.select_related("employee")
            .filter(
                token_hash=cls.hash_token(token),
                expires_at__gt=timezone.now(),
                employee__is_active=True,
            )
            .first()
        )
