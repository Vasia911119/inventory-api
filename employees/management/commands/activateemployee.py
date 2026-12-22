from django.core.management.base import BaseCommand, CommandError

from employees.management.helpers import get_employee, prompt_for_password


class Command(BaseCommand):
    help = (
        "Give a deactivated employee access again, with a new password. "
        "The password is asked for at a hidden prompt."
    )

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        employee = get_employee(options["username"])
        if employee.is_active:
            raise CommandError(
                f"Employee {employee} is already active. "
                "To set a new password, use changepassword."
            )
        employee.activate(prompt_for_password(employee))
        self.stdout.write(self.style.SUCCESS(f"Employee {employee} activated."))
