from django.core.management.base import BaseCommand

from employees.management.helpers import get_employee


class Command(BaseCommand):
    help = "Take away an employee's access and end all of their sessions."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        employee = get_employee(options["username"])
        employee.deactivate()
        self.stdout.write(self.style.SUCCESS(f"Employee {employee} deactivated."))
