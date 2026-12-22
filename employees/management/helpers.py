"""Shared parts of the commands that manage employees."""

import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import CommandError

from employees.models import Employee


def get_employee(username):
    """Return the employee with this username, typed in any letter case."""
    try:
        return Employee.objects.get_by_natural_key(username)
    except Employee.DoesNotExist as error:
        raise CommandError(f"Employee '{username}' does not exist.") from error


def prompt_for_password(employee):
    """Ask for a new password twice at a hidden prompt and return it."""
    password = getpass.getpass("Password: ")
    try:
        validate_password(password, employee)
    except ValidationError as error:
        raise CommandError("\n".join(error.messages)) from error
    if getpass.getpass("Password (again): ") != password:
        raise CommandError("The passwords do not match.")
    return password
