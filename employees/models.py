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

    # The methods below save only the fields they change. The employee may have
    # been read long before, while the administrator was typing a password.

    @transaction.atomic
    def change_password(self, password):
        """Set a new password and end all of the employee's sessions."""
        self.set_password(password)
        self.save(update_fields=["password"])
        self.sessions.all().delete()

    @transaction.atomic
    def deactivate(self):
        """Take away the employee's access and end all of their sessions."""
        self.is_active = False
        self.save(update_fields=["is_active"])
        self.sessions.all().delete()

    @transaction.atomic
    def activate(self, password):
        """Give the employee access again, with a new password."""
        self.change_password(password)
        self.is_active = True
        self.save(update_fields=["is_active"])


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

        Return None if the employee's password has changed or they have been
        deactivated since `employee` was read. Checking a password is slow, so
        this can happen during a login, and the session must not outlive it.

        Only the hash is stored, so the token cannot be read again later.
        The employee's expired sessions are deleted.
        """
        now = timezone.now()
        # An update, not a read: it locks the row (in SQLite, the database), so
        # that neither can change before the session is saved.
        unchanged = Employee.objects.filter(
            pk=employee.pk, password=employee.password, is_active=True
        ).update(last_login=now)
        if not unchanged:
            return None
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
