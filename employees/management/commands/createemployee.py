import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from employees.models import Employee


class Command(BaseCommand):
    help = "Create an employee. The password is asked for at a hidden prompt."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        employee = Employee(username=options["username"])
        try:
            employee.full_clean(exclude=["password"])
            password = getpass.getpass("Password: ")
            validate_password(password, employee)
        except ValidationError as error:
            raise CommandError("\n".join(error.messages)) from error
        if getpass.getpass("Password (again): ") != password:
            raise CommandError("The passwords do not match.")
        employee.set_password(password)
        employee.save()
        self.stdout.write(self.style.SUCCESS(f"Employee {employee} created."))
