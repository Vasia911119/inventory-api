from django.core.management.base import BaseCommand

from employees.management.helpers import get_employee, prompt_for_password


class Command(BaseCommand):
    # Replaces the command of the same name in django.contrib.auth, which leaves
    # sessions alive. For this, "employees" comes first in INSTALLED_APPS.
    help = (
        "Set a new password for an employee and end all of their sessions. "
        "The password is asked for at a hidden prompt."
    )

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        employee = get_employee(options["username"])
        employee.change_password(prompt_for_password(employee))
        self.stdout.write(
            self.style.SUCCESS(f"Password of employee {employee} changed.")
        )
