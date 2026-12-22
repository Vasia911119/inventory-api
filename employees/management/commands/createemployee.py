from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from employees.management.helpers import prompt_for_password
from employees.models import Employee


class Command(BaseCommand):
    help = "Create an employee. The password is asked for at a hidden prompt."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        employee = Employee(username=options["username"])
        try:
            employee.full_clean(exclude=["password"])
        except ValidationError as error:
            raise CommandError("\n".join(error.messages)) from error
        employee.set_password(prompt_for_password(employee))
        employee.save()
        self.stdout.write(self.style.SUCCESS(f"Employee {employee} created."))
